extends RefCounted
## Проверки героев в бою (actors/hero_sprite.gd): кадры лежат внутри листа, а бросок и испуг начинаются, кончаются
## и возвращают героя к бегу с той же ноги.

const Cells := preload("res://actors/hero_cells.gd")
const Between := preload("res://actors/hero_between.gd")
const BeamScript := preload("res://weapons/beam.gd")
const LeftCells := preload("res://actors/left_cells.gd")
const HeroSprite := preload("res://actors/hero_sprite.gd")
const PauseFx := preload("res://weapons/pause_fx.gd")
const Ground := preload("res://fx/ground.gd")
const Loadout := preload("res://weapons/loadout.gd")
const ROWS := {"walk": 8, "idle": 6, "toss": 4, "dash": 8, "hurt": 3}
const BAT_ROWS := {"walk": 8, "idle": 6, "toss": 8, "hurt": 3}  # кто бьёт битой, на ходу бьёт так же
# кто бросает и ловит
const CATCH_ROWS := {"walk": 8, "idle": 6, "toss": 6, "dash": 8, "catch": 5, "snatch": 8, "hurt": 3}
const LAMP_ROWS := {"walk": 8, "idle": 6, "toss": 6, "dash": 8, "hurt": 3}  # кто светит фонарём
const LEFT_ROWS := {  # жесты левой руки: у героя и у предмета в ней
	"left": {"aim": 7, "aimdash": 16, "gain": 3},
	"throw": {"throw": 8, "winddash": 16, "throwdash": 16},
	"hit": {"hit": 11, "hitwind": 16, "hitdash": 16},
	"camera": {"aim": 7, "aimdash": 16, "gain": 3},
	"popcorn": {"aim": 7, "aimdash": 16, "gain": 3},
	"remote": {"aim": 7, "aimdash": 16, "gain": 3},
	"torch": {"aim": 7, "aimdash": 16, "gain": 3},
	"tags": {"throw": 8, "winddash": 16, "gain": 3},
	"tape": {"throw": 8, "winddash": 16, "gain": 3},
	"bat": {"hit": 11, "hitwind": 16, "hitdash": 16, "gain": 3},
	"rewind": {"throw": 8, "winddash": 16, "gain": 3},
	"clearance": {"throw": 8, "winddash": 16, "gain": 3},
	"homerun": {"hit": 11, "hitwind": 16, "hitdash": 16, "gain": 3},
	"stopframe": {"aim": 7, "aimdash": 16, "gain": 3},
}
const OWN_ITEMS := {  # своё оружие всегда в правой: левых кадров у него нет
	"clerk": ["tape", "rewind"],
	"courier": ["bat", "homerun", "hit"],
	"guard": ["torch", "stopframe"],
	"projectionist": ["remote", "stopframe"]
}
const TICK := 1.0 / 60.0

var t


func _init(host) -> void:
	t = host


func run() -> void:
	for hero in Cells.CELLS:
		_check_cells(hero)
		_check_between(hero)
		if HeroSprite.new(hero).has_lamp():
			_check_lamp(hero)
		else:
			_check_moves(hero)
		_check_turns(hero)
		_check_left(hero)
		_check_montage(hero)
	for hero in t.HEROES:  # и у тех, кто пока нарисован одним спрайтом, есть чем умирать
		t._expect(HeroSprite.new(hero).still()["tex"] != null, "герой %s: нет кадра для смерти" % hero)
	_check_ground()
	await _check_lamp_fire()
	await _check_remote_fire()
	await _check_left_fire()
	for hero in Cells.CELLS:
		await _check_left_beam(hero, "stopframe")
	await _check_left_beam("courier", "flashlight")


## Земля под углом: вбок овал дальше круга, вверх и вниз — ближе, а площадь почти та же.
func _check_ground() -> void:
	t._expect(Ground.far(Vector2(118, 0)) < 100.0 and Ground.far(Vector2(122, 0)) > 100.0, "земля: овал вбок не тот")
	t._expect(Ground.far(Vector2(0, 70)) < 100.0 and Ground.far(Vector2(0, 74)) > 100.0, "земля: овал вниз не тот")
	var main = t.main
	var spot: Vector2 = main.player.position + Vector2(4000, 0)
	var aside = main.spawner.spawn_enemy(0, spot + Vector2(112, 0))
	var above = main.spawner.spawn_enemy(0, spot + Vector2(0, -112))
	for enemy in [aside, above]:
		enemy.hp = 1000.0
	main.explode_at(spot, 100.0, 5.0, "player")
	t._expect(aside.hp < 1000.0 and above.hp == 1000.0, "взрыв: урон не совпадает с овалом на земле")
	for enemy in [aside, above]:
		enemy.queue_free()


## Потап с зажатым огнём: пусто — ищет лучом, который никого не жжёт; появился враг — вместо поиска горит настоящий луч.
func _check_lamp_fire() -> void:
	var main = t.main
	main.run_menu.campaign_requested.emit("guard")
	await t._frames(3)
	main.auto_fire = false
	for thing: Node in t.get_tree().get_nodes_in_group("enemies"):
		thing.queue_free()
	await t._frames(75)  # луч, зажжённый до того, как палец убрали, догорает свой срок
	for thing: Node in t.get_tree().get_nodes_in_group("enemies"):
		thing.queue_free()
	await t._frames(2)
	t._expect(_beams().is_empty(), "фонарь: светит без кнопки")
	main.auto_fire = true
	main.player.cds.clear()
	await t._frames(12)
	var beams := _beams()
	t._expect(beams.size() == 1 and beams[0].is_search, "фонарь: огонь зажат, а Потап не ищет лучом")
	t._expect(main.player.sprite._move == "shine", "фонарь: луч горит, а фонарь опущен")
	var enemy = main.spawner.spawn_enemy(0, main.player.position + Vector2(-150, 0))
	enemy.hp = 1e6
	await t._frames(24)
	beams = _beams()
	t._expect(beams.size() == 1 and not beams[0].is_search, "фонарь: враг рядом, а луч не зажёгся")
	t._expect(enemy.hp < 1e6 and main.player.sprite.flip, "фонарь: луч не жжёт или Потап смотрит мимо")
	main._on_menu_requested()


## Кронид: пусто — жмёт на пульт один раз, волна никого не трогает; рядом враг — тот замирает.
func _check_remote_fire() -> void:
	var main = t.main
	main.run_menu.campaign_requested.emit("projectionist")
	await t._frames(3)
	main.auto_fire = false
	await t._frames(50)
	for thing: Node in t.get_tree().get_nodes_in_group("enemies"):
		thing.queue_free()
	await t._frames(2)
	main.player.cds.clear()
	main.auto_fire = true
	await t._frames(3)
	t._expect(main.player.sprite._move == "toss", "пульт: огонь зажат, а Кронид не жмёт")
	t._expect(_waves() == 1, "пульт: волн паузы %d" % _waves())
	await t._frames(60)
	t._expect(_waves() == 0, "пульт: впустую жмёт без конца")
	var enemy = main.spawner.spawn_enemy(0, main.player.position + Vector2(-90, 0))
	enemy.hp = 1e6
	await t._frames(30)
	t._expect(enemy.hp < 1e6 and enemy.freeze_t > 0.0, "пульт: враг рядом, а время не встало")
	main._on_menu_requested()


## Фонарь и «Стоп-кадр»: пока луч горит, он выходит из предмета в руке — левой, если оружие чужое; после удара правой
## левая поднимает его снова.
func _check_left_beam(hero: String, id: String) -> void:
	var main = t.main
	main.run_menu.campaign_requested.emit(hero)
	await t._frames(3)
	main._apply_pick(id)
	main.auto_fire = true
	main.invuln = 99.0
	var enemy = main.spawner.spawn_enemy(0, main.player.position + Vector2(90, 0))
	enemy.speed = 0.0
	var lit := 0
	var held := 0
	for i in 420:
		enemy.hp = 1000.0
		await t._frames(1)
		if not _beams().is_empty():
			lit += 1
			held += 1 if main.player.sprite.light_spot(id, Vector2.RIGHT) != Vector2.ZERO else 0
	t._expect(lit > 100 and held > lit * 0.5, "%s у %s: горел %d, в руке %d" % [id, hero, lit, held])
	enemy.queue_free()
	main.auto_fire = false
	main.invuln = 0.0


## Оружие левой руки у каждого героя: оно в руке, и ни одного пропущенного выстрела, даже когда правая занята.
func _check_left_fire() -> void:
	var main = t.main
	for hero: String in t.HEROES:
		main.run_menu.campaign_requested.emit(hero)
		await t._frames(3)
		for id: String in ["flash", "popgun", "pricetags"]:
			main._apply_pick(id)
			t._expect(main.player.sprite._move == "gain", "герой %s не показал новое оружие %s" % [hero, id])
		main.auto_fire = true
		main.invuln = 99.0
		var enemy = main.spawner.spawn_enemy(0, main.player.position + Vector2(90, 0))
		enemy.speed = 0.0
		var held := 0
		var shots := {"flash": 0, "popgun": 0, "pricetags": 0}
		var was := {"flash": 0.0, "popgun": 0.0, "pricetags": 0.0}
		for i in 420:
			enemy.hp = 1000.0
			await t._frames(1)
			for id: String in shots:
				var now: float = main.player.cds.get(id, 0.0)
				if now > was[id] + 0.5:
					shots[id] += 1
					held += 1 if main.player.sprite._move == "aim" else 0
				was[id] = now
		var all: int = shots["flash"] + shots["popgun"] + shots["pricetags"]
		t._expect(
			shots["flash"] >= 2 and shots["popgun"] >= 5 and shots["pricetags"] >= 5,
			"герой %s: выстрелов %s" % [hero, shots]
		)
		t._expect(held >= all * 0.6, "герой %s: выстрелов %d, рукой %d" % [hero, all, held])
		enemy.queue_free()
	main.auto_fire = false
	main.invuln = 0.0


func _waves() -> int:
	return t.main.get_children().filter(func(n: Node) -> bool: return n is PauseFx).size()


func _beams() -> Array:
	return t.get_tree().get_nodes_in_group("bullets").filter(func(b: Node) -> bool: return b is BeamScript)


func _check_cells(hero: String) -> void:
	var sheet: Texture2D = load("res://assets/heroes/%s_fight.webp" % hero)
	var mask: Texture2D = load("res://assets/heroes/%s_mask.png" % hero)
	t._expect(mask.get_size() * 2.0 == sheet.get_size(), "герой %s: маска не вдвое мельче листа" % hero)
	var rows := BAT_ROWS if HeroSprite.WINDUP.has(hero) else ROWS
	if HeroSprite.new(hero).has_lamp():
		rows = LAMP_ROWS
	elif HeroSprite.DRAW.has(hero):
		rows = CATCH_ROWS
	for row: String in rows:
		for turn in 9:
			var side := "_v%d" % turn
			var cells: Array = Cells.CELLS[hero].get(row + side, [])
			t._expect(cells.size() == rows[row], "герой %s: в ряду %s кадров %d" % [hero, row + side, cells.size()])
			for c: Array in cells:
				var is_inside := Rect2(Vector2.ZERO, sheet.get_size()).encloses(Rect2(c[0], c[1], c[2], c[3]))
				t._expect(is_inside, "герой %s: кадр %s вне листа" % [hero, c])


## Промежуточные кадры: внутри своего листа, а круг бега — шестнадцать разных кадров, а не восемь.
func _check_between(hero: String) -> void:
	var sheet: Texture2D = load("res://assets/heroes/%s_between.webp" % hero)
	var mask: Texture2D = load("res://assets/heroes/%s_between_mask.png" % hero)
	t._expect(mask.get_size() * 2.0 == sheet.get_size(), "герой %s: вторая маска не вдвое мельче листа" % hero)
	for row: String in Cells.CELLS[hero]:
		t._expect(Between.CELLS[hero].has(row), "герой %s: ряд %s без промежуточных кадров" % [hero, row])
		for c: Array in Between.CELLS[hero].get(row, []):
			var is_inside := (
				c.is_empty() or Rect2(Vector2.ZERO, sheet.get_size()).encloses(Rect2(c[0], c[1], c[2], c[3]))
			)
			t._expect(is_inside, "герой %s: промежуточный кадр %s вне листа" % [hero, c])
	var sprite := HeroSprite.new(hero)
	var seen := {}
	for i in 60:
		_run_for(sprite, 1.0, 1)
		seen[sprite._cell()] = true
	t._expect(seen.size() == 16, "герой %s: в беге разных кадров %d" % [hero, seen.size()])


## Кадры ряда с обоих листов.
func _frames(hero: String, row: String) -> Array:
	return Cells.CELLS[hero][row] + Between.CELLS[hero][row]


func _check_moves(hero: String) -> void:
	var sprite := HeroSprite.new(hero)
	_run_for(sprite, 1.0, 20)
	sprite.toss()
	t._expect(sprite._move == "toss", "герой %s не бросает на бегу" % hero)
	var first: int = sprite._stride
	_run_for(sprite, 1.0, 3)
	sprite.toss()  # выстрелы чаще броска: рука не дёргается на месте
	t._expect(sprite._move_clock > 0.0 and sprite._stride == first, "герой %s: частый огонь сбивает бросок" % hero)
	_run_for(sprite, 1.0, ceili(sprite.toss_time() / TICK))
	t._expect(sprite._move == "", "герой %s: бросок не кончился" % hero)
	sprite.hurt()
	sprite.toss()
	t._expect(sprite._move == "hurt", "герой %s: бросок перебил испуг" % hero)
	_run_for(sprite, 0.0, 30)
	t._expect(sprite._move == "", "герой %s: испуг не кончился" % hero)
	if sprite.draws():
		_check_catch(hero)
	if not sprite.is_batter():
		return
	for i in 30:  # огонь зажат, бить некого: держит замах, не соскальзывая в удар
		sprite.wind_up()
		_run_for(sprite, 0.0, 1)
		var cell: Array = sprite._cell()
		t._expect(
			cell in Cells.CELLS[hero]["toss_v4"].slice(0, 2) + Between.CELLS[hero]["toss_v4"].slice(0, 1),
			"герой %s: замах сорвался" % hero
		)
	_run_for(sprite, 0.0, 10)
	t._expect(sprite._move == "", "герой %s: замах не отпустили" % hero)


## Левая рука: кадры внутри листов, точки на месте, испуг и занятая рука не дают поднять оружие.
func _check_left(hero: String) -> void:
	for part: String in LEFT_ROWS:
		if part in OWN_ITEMS[hero]:
			continue
		var whose := hero + "_" + part
		var sheet: Texture2D = load("res://assets/heroes/%s.webp" % whose)
		var is_aimed: bool = not HeroSprite.LeftHand.STROKES.has(part) and part != "left"
		var mark := "hand" if part in ["throw", "hit"] else "muzzle" if is_aimed else ""
		for row: String in LEFT_ROWS[part]:
			for turn in 9:
				var side := "%s_v%d" % [row, turn]
				var cells: Array = LeftCells.CELLS[whose][side]
				t._expect(cells.size() == LEFT_ROWS[part][row], "%s: в ряду %s кадров %d" % [whose, side, cells.size()])
				for c: Array in cells:  # пусто — предмет уже выпустили из руки
					var is_inside := (
						c.is_empty() or Rect2(Vector2.ZERO, sheet.get_size()).encloses(Rect2(c[0], c[1], c[2], c[3]))
					)
					t._expect(is_inside, "%s: кадр %s вне листа" % [whose, c])
				if mark != "":
					var marks: Array = LeftCells.CELLS[whose]["%s_%s" % [mark, side]]
					t._expect(marks.size() == cells.size(), "%s: точек %s %d" % [whose, side, marks.size()])
	for ratio: float in [0.0, 1.0]:
		var sprite := HeroSprite.new(hero)
		_run_for(sprite, ratio, 10)
		for id: String in ["flash", "pricetags", "bat", "cassette", "rewind", "homerun", "stopframe", "clearance"]:
			if sprite.throws(id):
				continue
			sprite.raise(id)
			t._expect(sprite._move == "raise" and sprite._cell().size() == 6, "герой %s не поднял %s" % [hero, id])
			t._expect(
				sprite.fire_left(id) and sprite.left_spot() != Vector2.ZERO, "герой %s не выстрелил %s" % [hero, id]
			)
			_run_for(sprite, ratio, 40)
			t._expect(sprite._move == "", "герой %s не опустил %s" % [hero, id])
		sprite.hurt()
		t._expect(not sprite.fire_left("flash"), "герой %s: снимает с испугу" % hero)


## Своё оружие после монтажа: слой лежит внутри листов, виден в руке на бегу и стоя, а до монтажа не рисуется.
func _check_montage(hero: String) -> void:
	var cells: Dictionary = HeroSprite.LeftHand.OwnCells.CELLS
	for part: String in HeroSprite.LeftHand.OWN_PARTS:
		var whose := hero + "_" + part
		if not cells.has(whose):  # у Лео в жестах левой кассеты в руке нет, Искра битой левой не бьёт
			t._expect(hero == "clerk" or part == "own_hit", "нет листа %s" % whose)
			continue
		var size: Vector2 = load("res://assets/heroes/%s.webp" % whose).get_size()
		var mask: Texture2D = load("res://assets/heroes/%s_mask.png" % whose)
		t._expect(mask.get_size() * 2.0 == size, "%s: маска не вдвое мельче листа" % whose)
		for row: String in cells[whose]:
			for c: Array in cells[whose][row]:
				var is_inside := c.is_empty() or Rect2(Vector2.ZERO, size).encloses(Rect2(c[0], c[1], c[2], c[3]))
				t._expect(is_inside, "%s: кадр %s вне листа" % [whose, c])
	var sprite := HeroSprite.new(hero)
	var loadout := Loadout.new()
	for is_worn: bool in [false, true]:
		if is_worn:
			loadout.levels = {HeroSprite.LeftHand.OWN[hero]: 1}
		sprite.left.wear(loadout)
		for ratio: float in [0.0] if hero == "clerk" else [0.0, 1.0]:  # на бегу кассета у Лео не в руке
			for i in 30:
				_run_for(sprite, ratio, 1)
				sprite._cell()
				t._expect(sprite._own_cell().is_empty() != is_worn, "герой %s: монтаж в руке не тот" % hero)


## Замах, бросок и поимка — на месте и на бегу: каждый кадр из своего ряда, а занятая броском рука не ловит.
func _check_catch(hero: String) -> void:
	for ratio: float in [0.0, 1.0]:
		var sprite := HeroSprite.new(hero)
		_run_for(sprite, ratio, 10)
		sprite.wind_up()
		var throws := _frames(hero, "toss_v4" if ratio == 0.0 else "dash_v4")
		var catches := _frames(hero, "catch_v4" if ratio == 0.0 else "snatch_v4")
		t._expect(sprite._cell() in throws and not sprite.catch_tape(), "герой %s: замаха нет" % hero)
		sprite.toss()
		t._expect(sprite._cell() in throws and not sprite.catch_tape(), "герой %s: ловит занятой рукой" % hero)
		_run_for(sprite, ratio, 30)
		t._expect(sprite.catch_tape() and sprite._cell() in catches, "герой %s не ловит кассету" % hero)
		_run_for(sprite, ratio, 30)
		t._expect(sprite._move == "", "герой %s: поимка не кончилась" % hero)


## Фонарь: держится, пока луч горит, на месте и на ходу; стекло всегда внутри своего кадра; испуг его опускает.
func _check_lamp(hero: String) -> void:
	var sprite := HeroSprite.new(hero)
	for ratio: float in [0.0, 1.0]:
		for i in 40:
			sprite.shine("flashlight")
			_run_for(sprite, ratio, 1)
			var row := _frames(hero, ("toss" if ratio == 0.0 else "dash") + "_v4")
			var cell: Array = sprite._cell()
			t._expect(cell in row, "герой %s: фонарь опустился, пока луч горит" % hero)
			var frame := Rect2(cell[4], cell[5], cell[2], cell[3]).grow(4.0)
			var glass := (sprite._lamp() - Vector2(0.0, HeroSprite.FEET)) / HeroSprite.SCALE
			t._expect(frame.has_point(glass), "герой %s: стекло %s не на фонаре" % [hero, glass])
	_run_for(sprite, 1.0, 12)
	t._expect(sprite._move == "", "герой %s: луч погас, а фонарь поднят" % hero)
	sprite.shine("flashlight")
	sprite.hurt()
	sprite.shine("flashlight")
	t._expect(sprite._move == "hurt", "герой %s: свет перебил испуг" % hero)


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
