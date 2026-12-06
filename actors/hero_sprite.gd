extends RefCounted
## Герой в бою. Нарисованные кадрами (hero_cells.gd) бегут, стоят, бросают своё оружие и пугаются удара. Снято девять
## ракурсов от лица до спины, левая половина круга — отражение: всего шестнадцать направлений. Остальные пока — один
## спрайт с покачиванием. Объект общий для героя и копий: копии рисуются белой маской.
## Кадры идут рывками, как в рисованном кино: между ними ничего не сглаживается.

const Art := preload("res://core/art.gd")
const Cells := preload("res://actors/hero_cells.gd")

const SCALE := 51.6 / Cells.PX_PER_METER  # точка листа в единицах игры
const FEET := 36.0  # ступни ниже середины героя на столько
const SPRITE_H := 80.0  # рост героя из одного спрайта
const WALK_FPS := 17.0  # на полном ходу
const IDLE_FPS := 7.0
const MOVE_FPS := {"toss": 15.0, "hurt": 9.0}
const THROWN := {"clerk": ["cassette", "rewind"]}  # это оружие герой бросает рукой: иконка поверх него не нужна
const TURNS := 16  # направлений на круг
const TURN := TAU / TURNS
const TURN_SPEED := 16.0  # рад/с: на другую сторону герой разворачивается через промежуточные ракурсы
const TURN_SLACK := 0.07  # рад сверх половины шага: на границе двух ракурсов герой не дрожит
const GROUND := 0.6  # во столько раз земля сжата по вертикали: направление на экране круче, чем на земле
const SLIT := 2.0  # прорези на копиях: толщина, шаг и скорость в единицах игры
const SLIT_EVERY := 12.0
const SLIT_SPEED := 24.0

var flip := false
var _cells: Dictionary = {}
var _thrown: Array = []
var _sheet: Texture2D
var _mask: Texture2D
var _clock := 0.0
var _move := ""  # разовое движение поверх бега и стойки: toss, hurt
var _move_clock := 0.0
var _stride := 0  # с какой ноги начат бросок на бегу: кадр бега, 0 или 4
var _heading := 0.0  # куда повёрнут на земле: 0 — вправо, PI / 2 — к зрителю
var _view := 4  # ракурс: 0 — лицом, 4 — боком, 8 — спиной
var _is_walking := false
var _bob := 0.0
var _bob_clock := 0.0
var _lean := 0.0
var _breath := 0.0


func _init(hero: String) -> void:
	if Cells.CELLS.has(hero):
		_cells = Cells.CELLS[hero]
		_thrown = THROWN.get(hero, [])
		_sheet = load("res://assets/heroes/%s_fight.webp" % hero)
		_mask = load("res://assets/heroes/%s_mask.png" % hero)
	else:
		_sheet = load("res://assets/hero_%s.png" % hero)
		_mask = load("res://assets/hero_%s_silhouette.png" % hero)


## Кадр анимации: speed_ratio — доля полного хода, look — куда смотрит, way — куда идёт.
func tick(speed_ratio: float, look: Vector2, way: Vector2, delta: float) -> void:
	var walking := speed_ratio > 0.05
	if _cells.is_empty():
		if absf(look.x) > 0.05:
			flip = look.x < 0.0
		_sway(speed_ratio, way, delta)
		return
	_turn_to(Vector2(look.x, look.y / GROUND).angle(), delta)
	if walking != _is_walking:
		_is_walking = walking
		_clock = 0.0
	if _move != "":
		_move_clock += delta * MOVE_FPS[_move]
		if _move_clock >= _cells[_move + "_v0"].size():
			if _move == "toss" and walking:
				_clock = _stride + 4.0  # бег продолжается с той же ноги
			_move = ""
		return
	# Идёт спиной вперёд, отстреливаясь, — шаг проигрывается назад.
	var backwards := walking and way.dot(look) < -0.3
	_clock += delta * (speed_ratio * WALK_FPS * (-1.0 if backwards else 1.0) if walking else IDLE_FPS)


## Довернуть героя к направлению и выбрать ракурс.
func _turn_to(target: float, delta: float) -> void:
	_heading = rotate_toward(_heading, target, TURN_SPEED * delta)
	var now := PI - _shown() if flip else _shown()
	if absf(angle_difference(now, _heading)) <= TURN / 2.0 + TURN_SLACK:
		return
	var step := wrapi(roundi((PI / 2.0 - _heading) / TURN), -TURNS / 4, TURNS - TURNS / 4)  # 0 — к зрителю, против часовой
	flip = step < 0 or step > 8
	_view = absi(step) if step <= 8 else TURNS - step


## Угол, под которым снят нынешний ракурс, если герой не отражён.
func _shown() -> float:
	return PI / 2.0 - _view * TURN


## Герой бросает это оружие сам — рисовать его иконкой рядом не нужно.
func throws(id: String) -> bool:
	return id in _thrown


func toss() -> void:
	if _cells.is_empty() or _move == "hurt" or (_move == "toss" and _move_clock < 2.0):
		return  # при частой стрельбе бросок успевает хотя бы выбросить руку
	var step := _stride + 4 if _move == "toss" else posmod(floori(_clock), 8)
	_stride = 4 if step % 8 >= 2 and step % 8 < 6 else 0
	_move = "toss"
	_move_clock = 0.0


func hurt() -> void:
	if not _cells.is_empty():
		_move = "hurt"
		_move_clock = 0.0


func _sway(speed_ratio: float, way: Vector2, delta: float) -> void:
	_clock += delta
	_bob_clock += speed_ratio * delta * 14.0
	_bob = sin(_bob_clock) * speed_ratio
	var smooth := 1.0 - exp(-12.0 * delta)
	_lean = lerpf(_lean, clampf(way.x * speed_ratio, -1.0, 1.0), smooth)
	# Сглаживаем дыхание, чтобы при остановке и старте не было резкого скачка по высоте.
	_breath = lerpf(_breath, sin(_clock * 2.4) if speed_ratio < 0.03 else 0.0, smooth)


## Нынешний кадр: место в листе и сдвиг от ступней.
func _cell() -> Array:
	var side := "_v%d" % _view
	if _move == "toss" and _is_walking:
		return _cells["dash" + side][_stride + mini(int(_move_clock), 3)]
	if _move != "":
		var row: Array = _cells[_move + side]
		return row[mini(int(_move_clock), row.size() - 1)]
	var cycle: Array = _cells[("walk" if _is_walking else "idle") + side]
	return cycle[posmod(floori(_clock), cycle.size())]


func draw(ci: CanvasItem, ofs: Vector2, tint: Color) -> void:
	if _cells.is_empty():
		Art.sprite(ci, _sheet, SPRITE_H, flip, _bob, tint, ofs, _lean, _breath)
		return
	_put(ci, _sheet, 1.0, ofs, tint, 0.0, _cell()[3])


## Копия прошлого дубля: красный и голубой силуэты врозь и бледный рисунок. По ней бегут прорези, как строки на плохой
## кассете; time двигает их вниз. Прорези режут сам рисунок: полосы поверх торчали бы за силуэтом на светлой земле.
func draw_copy(ci: CanvasItem, ofs: Vector2, strength: float, time: float) -> void:
	var red := Color(1.0, 0.18, 0.45, 0.6 * strength)
	var cyan := Color(0.0, 1.0, 1.0, 0.6 * strength)
	var pale := Color(1.0, 1.0, 1.0, 0.45 * strength)
	var apart := Vector2(3.0, 0.0)
	if _cells.is_empty():
		Art.sprite(ci, _mask, SPRITE_H, flip, _bob, red, ofs - apart, _lean, _breath)
		Art.sprite(ci, _mask, SPRITE_H, flip, _bob, cyan, ofs + apart, _lean, _breath)
		Art.sprite(ci, _sheet, SPRITE_H, flip, _bob, pale, ofs, _lean, _breath)
		return
	var tall: float = _cell()[3]
	var step := SLIT_EVERY / SCALE
	var top := fposmod(time * SLIT_SPEED / SCALE, step) - step
	var bands := ceili(tall / step) + 1
	for layer in 3:  # слой целиком, потом следующий: так они рисуются тремя пачками
		for i in bands:
			var from := maxf(top + i * step + SLIT / SCALE, 0.0)
			var to := minf(top + (i + 1) * step, tall)
			if to <= from:
				continue
			if layer == 2:
				_put(ci, _sheet, 1.0, ofs, pale, from, to)
			else:
				_put(ci, _mask, 0.5, ofs + apart * (layer * 2.0 - 1.0), red if layer == 0 else cyan, from, to)


## Полоса кадра от from до to (в точках листа сверху вниз); detail — во сколько раз мельче лист маски.
func _put(ci: CanvasItem, texture: Texture2D, detail: float, ofs: Vector2, tint: Color, from: float, to: float) -> void:
	var cell := _cell()
	var place := Rect2(cell[4], cell[5] + from, cell[2], to - from)
	var region := Rect2(cell[0] * detail, (cell[1] + from) * detail, cell[2] * detail, (to - from) * detail)
	ci.draw_set_transform(ofs + Vector2(0.0, FEET), 0.0, Vector2(-SCALE if flip else SCALE, SCALE))
	ci.draw_texture_rect_region(texture, place, region, tint)
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Последний кадр отдельной картинкой для анимации смерти и её середина относительно героя.
func still() -> Dictionary:
	if _cells.is_empty():
		return {"tex": _sheet, "flip": flip, "h": SPRITE_H, "middle": Vector2.ZERO}
	var cell: Array = _cells["hurt_v%d" % _view][0]
	var frame := AtlasTexture.new()
	frame.atlas = _sheet
	frame.region = Rect2(cell[0], cell[1], cell[2], cell[3])
	var middle := Vector2(cell[4] + cell[2] / 2.0, cell[5] + cell[3] / 2.0) * SCALE
	middle = Vector2(-middle.x if flip else middle.x, middle.y + FEET)
	return {"tex": frame, "flip": flip, "h": cell[3] * SCALE, "middle": middle}
