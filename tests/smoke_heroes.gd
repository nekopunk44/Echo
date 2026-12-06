extends RefCounted
## Проверки героев в бою (actors/hero_sprite.gd): кадры лежат внутри листа, а бросок и испуг начинаются, кончаются
## и возвращают героя к бегу с той же ноги.

const Cells := preload("res://actors/hero_cells.gd")
const HeroSprite := preload("res://actors/hero_sprite.gd")
const ROWS := {"walk": 8, "idle": 6, "toss": 4, "dash": 8, "hurt": 3}
const TICK := 1.0 / 60.0

var t


func _init(host) -> void:
	t = host


func run() -> void:
	for hero in Cells.CELLS:
		_check_cells(hero)
		_check_moves(hero)
		_check_turns(hero)
	for hero in t.HEROES:  # и у тех, кто пока нарисован одним спрайтом, есть чем умирать
		t._expect(HeroSprite.new(hero).still()["tex"] != null, "герой %s: нет кадра для смерти" % hero)


func _check_cells(hero: String) -> void:
	var sheet: Texture2D = load("res://assets/heroes/%s_fight.webp" % hero)
	var mask: Texture2D = load("res://assets/heroes/%s_mask.png" % hero)
	t._expect(mask.get_size() * 2.0 == sheet.get_size(), "герой %s: маска не вдвое мельче листа" % hero)
	for row: String in ROWS:
		for turn in 9:
			var side := "_v%d" % turn
			var cells: Array = Cells.CELLS[hero].get(row + side, [])
			t._expect(cells.size() == ROWS[row], "герой %s: в ряду %s кадров %d" % [hero, row + side, cells.size()])
			for c: Array in cells:
				var is_inside := Rect2(Vector2.ZERO, sheet.get_size()).encloses(Rect2(c[0], c[1], c[2], c[3]))
				t._expect(is_inside, "герой %s: кадр %s вне листа" % [hero, c])


func _check_moves(hero: String) -> void:
	var sprite := HeroSprite.new(hero)
	_run_for(sprite, 1.0, 20)
	sprite.toss()
	t._expect(sprite._move == "toss", "герой %s не бросает на бегу" % hero)
	var first: int = sprite._stride
	_run_for(sprite, 1.0, 3)
	sprite.toss()  # выстрелы чаще броска: рука не дёргается на месте
	t._expect(sprite._move_clock > 0.0 and sprite._stride == first, "герой %s: частый огонь сбивает бросок" % hero)
	_run_for(sprite, 1.0, 14)
	t._expect(sprite._move == "", "герой %s: бросок не кончился" % hero)
	sprite.hurt()
	sprite.toss()
	t._expect(sprite._move == "hurt", "герой %s: бросок перебил испуг" % hero)
	_run_for(sprite, 0.0, 30)
	t._expect(sprite._move == "", "герой %s: испуг не кончился" % hero)


## Герой обходит круг: каждое из шестнадцати направлений показывает свой ракурс, стороны не перепутаны.
func _check_turns(hero: String) -> void:
	var sprite := HeroSprite.new(hero)
	var seen := {}
	for i in HeroSprite.TURNS:
		var ground := Vector2.from_angle(i * HeroSprite.TURN)
		var look := Vector2(ground.x, ground.y * HeroSprite.GROUND).normalized()
		_run_for(sprite, 1.0, 40, look)
		seen["%d%s" % [sprite._view, sprite.flip]] = true
		if absf(ground.x) > 0.1:
			t._expect(sprite.flip == (ground.x < 0.0), "герой %s: бежит %s, а смотрит в другую сторону" % [hero, look])
		if absf(ground.y) > 0.1:
			t._expect(
				(sprite._view < 4) == (ground.y > 0.0), "герой %s: бежит %s, ракурс %d" % [hero, look, sprite._view]
			)
	t._expect(seen.size() == HeroSprite.TURNS, "герой %s: направлений %d" % [hero, seen.size()])


func _run_for(sprite: HeroSprite, ratio: float, ticks: int, look: Vector2 = Vector2.RIGHT) -> void:
	for i in ticks:
		sprite.tick(ratio, look, look, TICK)
