extends Node2D
## Как Цензор выглядит в бою: какой кадр листа показать, тень, плёнка-хлыст, звёзды над головой, пока он застрял, и
## кусок плёнки со здоровьем. Что он делает, решает censor_brain.gd.

const Cells := preload("res://actors/censor_cells.gd")
const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Art := preload("res://core/art.gd")

const PORTAL := Cells.PORTAL
const SHEET := "res://assets/crowd/censor.webp"
const WALK_FPS := 8.5
const HEAD := 172.0  # макушка над полом
const TURN := PI / 4.0
const TURN_SLACK := 0.10
const METRE := 70.0  # единиц игры в метре фигуры, UNITS в tools/blender/censor_set.py
const THROWS := Vector3(0.68, 0.45, 1.33)  # левая кисть в хлысте: бросил и держит, дёрнул к себе
const PULLS := Vector3(-0.12, 0.70, 1.27)
const FRAMES := 10  # кадров на плёнке здоровья
const FILM := Color("1d1030")
const HOLES := Color("fff2d8")
const HURT := Color(1.0, 0.66, 0.84)
const ROW_OF := {"hole": "frame", "pull": "whip", "snip": "frame"}  # остальные ряды зовутся как действия
const FROZEN := Color(0.62, 0.90, 1.0)

var brain
var _sheet: Texture2D
var _side := 0
var _shown_hp := 1.0
var _full := 1.0
var _clock := 0.0


## Загрузить лист заранее, в начале дубля: он большой.
static func prepare() -> void:
	if DisplayServer.get_name() != "headless":  # без экрана видеосервер не умеет принимать картинки из потока
		ResourceLoader.load_threaded_request(SHEET)


func _ready() -> void:
	add_to_group("censor")
	add_to_group("lamps")
	show_behind_parent = true  # ценник и цифры — поверх
	_sheet = load(SHEET)
	_full = brain.foe.hp


## Вокруг Цензора светло и в темноте склепа.
func lamp() -> Vector3:
	return Vector3(global_position.x, global_position.y + 40.0, 240.0)


func _process(delta: float) -> void:
	_clock += delta
	_shown_hp = move_toward(_shown_hp, clampf(brain.foe.hp / _full, 0.0, 1.0), delta * 0.8)
	queue_redraw()


## Ряд и кадр для нынешнего действия.
func _frame() -> Array:
	var t: float = brain.t
	var row: String = ROW_OF.get(brain.move, brain.move)
	var at := 0
	match brain.move:
		"walk":
			at = int(brain.gait * WALK_FPS) % 12
		"aim":  # поднял ножницы, целится, лезвия подрагивают, перед рывком — отвёл назад
			var left: float = brain.AIM_TIME * (brain.HASTE if brain.rage else 1.0) - t
			at = mini(int(t * 14.0), 2) if t < 0.22 else 2 + int(t * 16.0) % 2
			at = 4 if left < 0.10 else at
		"lunge":
			at = mini(int(t * 22.0), 2)
		"stuck":
			row = "lunge" if t < 0.12 else "stuck"
			at = 3 if t < 0.12 else int(t * 8.0) % 6
		"free":
			at = mini(int(t * 10.0), 2)
		"hole":
			at = mini(int(t * 7.6), 6)
		"whip":
			var late: float = t - brain.WHIP_WIND
			at = mini(int(t * 7.0), 2) if late < 0.0 else (3 if late < 0.09 else 4)
		"pull":
			at = 5
		"snip":
			at = mini(int(t * 9.0), 2) if t < brain.SNIP_TIME else (3 if t < brain.SNIP_TIME + 0.16 else 6)
		"dive":
			at = mini(int(t * 10.0), 5)
		"rise":
			at = mini(int(t * 13.0), 4) if t < 0.5 else 5 + int(t * 3.0) % 2
		"steal":
			at = mini(int(t * 7.0), 5)
		"rage":
			at = mini(int(t * 8.0), 6) if t < 0.75 else 5 + int(t * 14.0) % 2
	return [row, at] if Cells.ROWS.has(row) else []


## Ракурс: 0 — лицом, 4 — спиной, минус — отражён.
func _turn() -> int:
	var angle: float = brain.aim.angle()
	var shown := PI / 2.0 - _side * TURN
	if absf(angle_difference(shown, angle)) > TURN / 2.0 + TURN_SLACK:
		_side = wrapi(roundi((PI / 2.0 - angle) / TURN), -3, 5)
	return _side


func _draw() -> void:
	var foe = brain.foe
	var floor_y: float = foe.h / 2.0
	var row := _frame()
	if row.is_empty():
		return
	var info: Array = Cells.ROWS[row[0]]
	var firsts: Array = info[1]
	var side := _turn() if firsts.size() > 1 else (-1 if foe.flip else 1)
	var cell: Array = Cells.CELLS[firsts[absi(side)] + row[1] if firsts.size() > 1 else firsts[0] + row[1]]
	if not brain.move in ["dive", "rise"]:
		draw_set_transform(Vector2(0.0, floor_y), 0.0, Vector2(1.0, 0.42))
		draw_circle(Vector2.ZERO, 40.0, Color(0.04, 0.01, 0.08, 0.42))
	var ajar := Vector2(sin(_clock * 60.0) * 2.0, 0.0) if brain.move == "rage" else Vector2.ZERO
	draw_set_transform(Vector2(0.0, floor_y) + ajar, 0.0, Vector2(-1.0 if side < 0 else 1.0, 1.0))
	var tint := Color.WHITE
	if foe.sync_flash > 0.0:
		tint = Color(1.0, 0.95, 0.5)
	elif foe.hit_flash > 0.0:
		tint = HURT
	elif foe.freeze_t > 0.0:
		tint = FROZEN
	var size := Vector2(cell[2], cell[3])
	var box := Rect2(Vector2(cell[4], cell[5]) * Cells.UNITS, size * Cells.UNITS)
	draw_texture_rect_region(_sheet, box, Rect2(Vector2(cell[0], cell[1]), size), tint)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if brain.whip_at >= 0.0:
		_draw_whip(floor_y)
	if brain.move == "stuck":
		_draw_stars(floor_y - HEAD + 26.0)
	if not brain.move in ["enter", "chase", "dive"]:
		_draw_health(floor_y - HEAD - 26.0)


## Плёнка летит от кисти к герою: тёмная лента с перфорацией и цветными кадрами, на лету её волнит.
func _draw_whip(floor_y: float) -> void:
	var way := Vector2(brain.aim.x, brain.aim.y * Ground.SQUASH) * Ground.WIDE
	var from := _hand_spot(PULLS if brain.move == "pull" else THROWS) + Vector2(0.0, floor_y)
	var tip: Vector2 = Vector2(0.0, floor_y - 34.0) + way * brain.whip_at
	if brain.move == "pull":
		tip = brain.hero_feet() - brain.foe.position - Vector2(0.0, 34.0)
	var line := PackedVector2Array()
	var across := (tip - from).normalized().orthogonal()
	var sway := 4.0 if brain.move == "pull" else 15.0
	for i in 25:
		var k := i / 24.0
		line.append(from.lerp(tip, k) + across * sin(k * 9.0 - _clock * 34.0) * sway * sin(k * PI))
	draw_polyline(line, Art.DARK, 17.0)
	draw_polyline(line, FILM, 13.0)
	for i in range(1, 24):
		var step := (line[i + 1] - line[i - 1]).normalized()
		draw_set_transform(line[i], step.angle(), Vector2.ONE)
		for edge: float in [-5.4, 3.4]:
			draw_rect(Rect2(-2.0, edge, 3.0, 2.0), HOLES)
		if i % 2 == 0:
			draw_rect(Rect2(-5.0, -2.4, 8.0, 4.8), [Color("ffb42e"), Color("22d0c8"), Color("ff4a9a")][(i / 2) % 3])
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Где на экране кисть, если от ступней она вперёд, влево и вверх на spot метров: зависит от ракурса.
func _hand_spot(spot: Vector3) -> Vector2:
	var turn := -PI / 2.0 + absi(_side) * TURN
	var right := spot.x * cos(turn) - spot.y * sin(turn)
	var away := spot.x * sin(turn) + spot.y * cos(turn)
	return Vector2(-right if _side < 0 else right, -spot.z * 0.928 - away * 0.371) * METRE


func _draw_stars(y: float) -> void:
	for i in 4:
		var a := _clock * 5.0 + i * TAU / 4.0
		var size := 11.0 + 3.0 * sin(a)
		draw_set_transform(Vector2(cos(a) * 34.0, y + sin(a) * 10.0), a * 0.6, Vector2.ONE)
		draw_texture_rect(FxKit.star_texture(), Rect2(-size, -size, size * 2.0, size * 2.0), false, Color("fff44f"))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Здоровье — кусок плёнки над головой: каждый удар засвечивает его кадры один за другим.
func _draw_health(y: float) -> void:
	var cell := Vector2(11.0, 9.0)
	var wide := FRAMES * cell.x + 4.0
	var left := Vector2(-wide / 2.0, y)
	draw_rect(Rect2(left - Vector2(2, 2), Vector2(wide + 4.0, cell.y + 14.0)), Art.DARK)
	draw_rect(Rect2(left, Vector2(wide, cell.y + 10.0)), FILM)
	for i in FRAMES:
		var spot := left + Vector2(2.0 + i * cell.x, 5.0)
		for edge: float in [1.2, cell.y + 6.2]:
			draw_rect(Rect2(left.x + 4.0 + i * cell.x, y + edge, 5.0, 2.4), HOLES)
		draw_rect(Rect2(spot + Vector2(1, 0), cell - Vector2(2, 0)), Color("3b2356"))
		var full := clampf(_shown_hp * FRAMES - i, 0.0, 1.0)
		if full > 0.0:
			var paint := Art.PINK if not brain.rage else Color("ff5a2e")
			draw_rect(Rect2(spot + Vector2(1, 0), Vector2((cell.x - 2.0) * full, cell.y)), paint)
