extends RefCounted
## Герой в бою. Нарисованные кадрами (hero_cells.gd) бегут, стоят, бросают своё оружие и пугаются удара. Снято девять
## ракурсов от лица до спины, левая половина круга — отражение: всего шестнадцать направлений. Остальные пока — один
## спрайт с покачиванием. Объект общий для героя и копий: копии рисуются белой маской.
## Между каждыми двумя кадрами основного листа есть промежуточный — на втором листе (hero_between.gd). Время движений
## считается в кадрах основного: вторая половина кадра и показывает промежуточный.

const Art := preload("res://core/art.gd")
const Cells := preload("res://actors/hero_cells.gd")
const Between := preload("res://actors/hero_between.gd")
const LeftHand := preload("res://actors/left_hand.gd")
const Lamps := preload("res://actors/hero_glass.gd")

const SCALE := 51.6 / Cells.PX_PER_METER  # точка листа в единицах игры
const FEET := 36.0  # ступни ниже середины героя на столько
const SPRITE_H := 80.0  # рост героя из одного спрайта
const WALK_FPS := 17.0  # на полном ходу
const PACE := {"guard": 14.5, "projectionist": 15.0}  # у кого шаг свой: Потап переваливается, Кронид шаркает
const IDLE_FPS := 7.0
const MOVE_FPS := {
	"toss": 15.0,
	"hurt": 9.0,
	"wind": 12.0,
	"shine": 13.0,
	"catch": 14.0,
	"raise": 1.0 / LeftHand.RAISE_TIME,
	"aim": 9.0,
	"gain": 7.0
}
const TOSS_FPS := {"projectionist": 9.0}  # на паузу Кронид жмёт с расстановкой, а не швыряет
# Кто бьёт, а не бросает: сколько первых кадров удара — замах. Его держат, пока зажат огонь и бить некого.
const WINDUP := {"courier": 2}
# Кто бросает: сколько первых кадров броска — замах. Его показывают перед самым выстрелом.
const DRAW := {"clerk": 2}
# Сколько долей держится каждый кадр удара после замаха: на самом ударе глаз останавливается.
const BLOWS := {"courier": [0.3, 0.8, 1.6, 1.8, 1.2, 1.0]}
const WIND_TIME := 0.12  # с: замах и фонарь отпускают, если их столько не подтверждали
# Кто не бросает, а светит: первые кадры ряда toss — вскинул фонарь, остальные идут по кругу, пока луч горит;
# dash — то же на ходу. Где у фонаря стекло — в hero_glass.gd.
const RAISE := 2
# Этим оружием герой орудует сам, рукой: иконка поверх него не нужна.
const THROWN := {
	"clerk": ["cassette", "rewind"],
	"courier": ["bat", "homerun"],
	"guard": ["flashlight", "stopframe"],
	"projectionist": ["remote", "stopframe"]
}
const TURNS := 16  # направлений на круг
const TURN := TAU / TURNS
const TURN_SPEED := 16.0  # рад/с: на другую сторону герой разворачивается через промежуточные ракурсы
const TURN_SLACK := 0.07  # рад сверх половины шага: на границе двух ракурсов герой не дрожит
const GROUND := 0.6  # во столько раз земля сжата по вертикали: направление на экране круче, чем на земле
const SLIT := 2.0  # прорези на копиях: толщина, шаг и скорость в единицах игры
const SLIT_EVERY := 12.0
const SLIT_SPEED := 24.0

var flip := false
var left: LeftHand  # что в левой руке
var _cells: Dictionary = {}
var _between: Dictionary = {}  # промежуточные кадры тех же рядов
var _thrown: Array = []
var _sheet: Texture2D
var _mask: Texture2D
var _between_sheet: Texture2D
var _between_mask: Texture2D
var _clock := 0.0
var _move := ""  # движение поверх бега и стойки: toss, hurt, замах wind и свет фонаря shine
var _move_clock := 0.0
var _windup := 0
var _draw := 0
var _blows: Array = []
var _glass: Dictionary = {}  # места стекла фонаря по кадрам
var _pace := WALK_FPS
var _toss_fps: float = MOVE_FPS["toss"]
var _wind_left := 0.0
var _stride := 0  # с какой ноги начат бросок на бегу: кадр бега, 0 или 4
var _heading := 0.0  # куда повёрнут на земле: 0 — вправо, PI / 2 — к зрителю
var _view := 4  # ракурс: 0 — лицом, 4 — боком, 8 — спиной
var _is_walking := false
var _bob := 0.0
var _bob_clock := 0.0
var _lean := 0.0
var _breath := 0.0
var _was_lit := false  # светил правой рукой: после дела левой луч снова в ней
var _row := ""  # какой кадр тела показан последним: по нему ищут кадр оружия поверх
var _number := 0
var _is_mid := false


func _init(hero: String) -> void:
	left = LeftHand.new(hero)
	if Cells.CELLS.has(hero):
		_cells = Cells.CELLS[hero]
		_thrown = THROWN.get(hero, [])
		_windup = WINDUP.get(hero, 0)
		_draw = DRAW.get(hero, 0)
		_blows = BLOWS.get(hero, [])
		_glass = Lamps.GLASS.get(hero, {})
		_pace = PACE.get(hero, WALK_FPS)
		_toss_fps = TOSS_FPS.get(hero, MOVE_FPS["toss"])
		_sheet = load("res://assets/heroes/%s_fight.webp" % hero)
		_mask = load("res://assets/heroes/%s_mask.png" % hero)
		if Between.CELLS.has(hero):
			_between = Between.CELLS[hero]
			_between_sheet = load("res://assets/heroes/%s_between.webp" % hero)
			_between_mask = load("res://assets/heroes/%s_between_mask.png" % hero)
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
		if _move == "aim" and left.item in LeftHand.LAMPS and _move_clock >= 2.0:
			_move_clock = maxf(_move_clock, 3.0)  # у фонаря нет отдачи: погас — и опустил
		_move_clock += delta * (_toss_fps if _move == "toss" else MOVE_FPS[_move])
		if _move in ["wind", "shine", "raise"]:
			_wind_left -= delta
			if _wind_left <= 0.0:
				_move = ""
		elif _move_clock >= _length():
			if _move in ["toss", "catch"] and walking and _windup == 0:
				_clock = _stride + 4.0  # бег продолжается с той же ноги
			_after_move()
		if not walking or (_move != "shine" and _move not in LeftHand.MOVES):
			return  # со светящим фонарём и с оружием в левой руке ноги идут как шли
	# Идёт спиной вперёд, отстреливаясь, — шаг проигрывается назад.
	var backwards := walking and way.dot(look) < -0.3
	_clock += delta * (speed_ratio * _pace * (-1.0 if backwards else 1.0) if walking else IDLE_FPS)


## Движение кончилось. Потап опускает левую руку, а фонарь в правой, если луч ещё горит, держит как держал.
func _after_move() -> void:
	var was_left := _move in LeftHand.MOVES
	_move = "shine" if was_left and _was_lit else ""
	_move_clock = RAISE
	_wind_left = 0.04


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


## Замахивается и держит биту наготове; повторять каждый кадр, пока бить некого.
func wind_up() -> void:
	if (_windup == 0 and _draw == 0) or _move in ["hurt", "toss", "raise"]:
		return
	if _move == "":
		_pick_stride()
		_move = "wind"
		_move_clock = 0.0
	_wind_left = WIND_TIME


## Замахивается перед броском, а не держит оружие наготове.
func draws() -> bool:
	return _draw > 0


## Тянется за вернувшейся кассетой и ловит её. Рука занята броском — не ловит.
func catch_tape() -> bool:
	if (
		not _cells.has("catch_v0")
		or _move in ["hurt", "wind"]
		or _is_left()
		or (_move == "toss" and _move_clock < _draw + 2.0)
	):
		return false
	_pick_stride()
	_move = "catch"
	_move_clock = 0.0
	return true


## С какой ноги начнётся движение на бегу.
func _pick_stride() -> void:
	var step := _stride + 4 if _move in ["toss", "catch"] else posmod(floori(_clock), 8)
	_stride = 4 if step % 8 >= 2 and step % 8 < 6 else 0


## Светит оружием id: своим в правой руке или чужим в левой; повторять каждый кадр, пока луч горит.
## Ложь — руки заняты другим.
func shine(id: String) -> bool:
	if not throws(id):
		return _hold_left(id)
	_was_lit = true
	if _move == "hurt" or _move in LeftHand.MOVES:
		return true
	if _move != "shine":
		_move_clock = float(RAISE) if _move == "toss" else 0.0  # Кронид уже протянул пульт, когда жал на паузу
		_move = "shine"
	_wind_left = WIND_TIME
	return true


## Свободна ли левая рука: в броске и ударе занято всё тело, но только пока он не сделан.
func can_aim() -> bool:
	match _move:
		"hurt", "wind", "gain", "aim":
			return false
		"toss":
			var key: float = _blows[0] + _blows[1] + _blows[2] if _windup > 0 else _draw + 2.0
			return _move_clock >= key
		"catch":
			return _move_clock >= 3.0
	return left.knows()


## Держит фонарь в левой руке, пока горит луч; повторять каждый кадр. Рука опустилась для удара правой — поднимет снова.
func _hold_left(id: String) -> bool:
	if not left.owns(id):
		return false
	if _move != "aim" or left.item != LeftHand.ITEMS[id]:
		if not can_aim() or _move == "raise":
			return false
		left.take(id)
		_move = "aim"
	_move_clock = 1.0
	return true


## Поднимает оружие id левой рукой; повторять каждый кадр до самого выстрела.
func raise(id: String) -> void:
	if not left.owns(id) or not can_aim():
		return
	if _move != "raise":
		left.take(id)
		_move = "raise"
		_move_clock = 0.0
	_wind_left = WIND_TIME


## Стреляет левой рукой. Рука занята — оружие сработает само, рядом с героем.
func fire_left(id: String) -> bool:
	if not left.owns(id) or throws(id) or not can_aim():
		return false
	left.take(id)
	_move = "aim"
	_move_clock = 1.0
	return true


## Показывает новое оружие над головой. На бегу руки заняты бегом.
func gain(id: String) -> void:
	if not left.knows():
		return
	left.take(id)  # лист грузится сейчас, на экране выбора, а не посреди боя
	if _move != "hurt":
		_move = "gain"
		_move_clock = 0.0


## Точка оружия в левой руке от середины героя: при выстреле — откуда он бьёт, у поднятой обновки — её середина.
## Ноль — рука ничего не показывает или в ней не тот предмет, что назван.
func left_spot(what: String = "") -> Vector2:
	if what != "" and what != left.item:
		return Vector2.ZERO
	if _move == "aim":
		return _on_body(left.shot_spot(_left_frame(), _view))
	if _move != "gain" or _is_walking:
		return Vector2.ZERO
	var place: Array = left.item_cell(_left_frame(), _view, left.item if left.item != "" else "camera")
	return _on_body(Vector2(place[4] + place[2] / 2.0, place[5] + place[3] / 2.0) * SCALE)


func _on_body(spot: Vector2) -> Vector2:
	return Vector2(-spot.x if flip else spot.x, spot.y + FEET)


func _is_left() -> bool:
	return _move in LeftHand.MOVES and not (_move == "gain" and _is_walking)


func _left_frame() -> Array:
	return left.frame(_move, _move_clock, posmod(floori(_clock * 2.0), LeftHand.LEGS) if _is_walking else -1)


func has_lamp() -> bool:
	return not _glass.is_empty()


## Где сейчас стекло фонаря относительно середины героя; фонаря в руках нет — ноль.
func _lamp() -> Vector2:
	if _glass.is_empty():
		return Vector2.ZERO
	if _is_left():
		return _on_body(left.spot("glass", _left_frame(), _view))
	var is_scared := _move == "hurt"  # луч ещё горит, а рука с фонарём взлетела
	var row: Array = _glass[("hurt" if is_scared else "dash" if _is_walking else "toss") + "_v%d" % _view]
	var last := row.size() - 1
	var now := fposmod(_half(_clock), row.size()) if _is_walking else _shine_frame(row.size())
	if is_scared:
		now = minf(_half(_move_clock), last)
	var i := int(now)
	var next := i + 1 if i < last else 0 if _is_walking else RAISE
	var from := Vector2(row[i][0], row[i][1])
	return _on_body(from.lerp(Vector2(row[next][0], row[next][1]), now - i))


## Откуда светит оружие id, от середины героя: стекло фонаря, а у пульта с фонарём — его край в сторону луча.
func light_spot(id: String, way: Vector2) -> Vector2:
	if not throws(id):
		return left_spot(LeftHand.ITEMS[id])
	if has_lamp():
		return _lamp()
	_cell()
	var held := _own_cell()
	if held.is_empty():
		return Vector2.ZERO
	var half := Vector2(held[2], held[3]) / 2.0
	var middle := Vector2(held[4], held[5]) + half
	return _on_body((middle + Vector2(-way.x if flip else way.x, way.y) * half * 0.8) * SCALE)


## Кадр света стоя: вскинул фонарь — и дальше по кругу.
func _shine_frame(count: int) -> float:
	var now := _half(_move_clock) if _move == "shine" else float(RAISE)
	if not has_lamp():
		return minf(now, RAISE)  # пульт Кронид просто держит
	return now if now < RAISE else RAISE + fmod(now - RAISE, count - RAISE)


## Герой бьёт с размаха, а не бросает.
func is_batter() -> bool:
	return _windup > 0


## Сколько секунд длится бросок или удар: столько герой смотрит на цель.
func toss_time() -> float:
	return (_length("toss") - _draw) / _toss_fps if not _cells.is_empty() and _glass.is_empty() else 0.0


## Длина движения в долях.
func _length(move: String = _move) -> float:
	if move == "toss" and _windup > 0:
		return _blows.reduce(func(sum: float, beat: float): return sum + beat, 0.0)
	if _is_walking and move in ["toss", "catch"] and _draw > 0:
		return _draw + 3.0 if move == "toss" else 4.0
	if move in LeftHand.MOVES:
		return 4.0 if move == "aim" else 5.0
	return _cells[move + "_v0"].size()


func toss() -> void:
	if _cells.is_empty() or not _glass.is_empty() or _move == "hurt" or (_move == "toss" and _move_clock < _draw + 2.0):
		return  # при частой стрельбе бросок успевает хотя бы выбросить руку
	if _move != "wind":
		_pick_stride()
	_move = "toss"
	_move_clock = _draw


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
	return left.cell(_left_frame(), _view) if _is_left() else _body_cell()


## Время с точностью до половины кадра: на второй половине показывают промежуточный.
func _half(time: float) -> float:
	return floorf(time * 2.0) / 2.0


## Кадр ряда в миг time (в кадрах основного листа).
func _at(row: String, time: float) -> Array:
	var i := int(time)
	_row = row
	_number = i
	_is_mid = time - i >= 0.5 and _between.has(row) and i < _between[row].size() and not _between[row][i].is_empty()
	return _between[row][i] if _is_mid else _cells[row][i]


## Лист и кадр собранного оружия для кадра героя, который только что выбрал _cell(). Пусто — рисовать нечего.
func _own_part() -> String:
	return "own_" + left.body(_left_frame()) if _is_left() else "own_between" if _is_mid else "own_fight"


func _own_cell() -> Array:
	if not left.is_worn:
		return []
	if _is_left():
		var place := _left_frame()
		return left.own_cell(_own_part(), "%s_v%d" % [place[0], _view], place[1])
	return left.own_cell(_own_part(), _row, _number)


func _body_cell() -> Array:
	var side := "_v%d" % _view
	if _is_walking and _windup == 0 and _move in ["toss", "catch", "wind"]:
		return _running_cell(side)
	if _move == "wind":
		return _at("toss" + side, minf(_half(_move_clock), maxi(_windup, _draw) - 1.0))
	if _move == "toss" and _windup > 0:  # на роликах бьёт на ходу так же, как стоя
		var rest := _move_clock
		var blow := 0
		while blow < _blows.size() - 1 and rest >= _blows[blow]:
			rest -= _blows[blow]
			blow += 1
		return _at("toss" + side, _windup + blow + (0.5 if rest >= _blows[blow] / 2.0 else 0.0))
	if _move == "shine":
		var lit := ("dash" if _is_walking else "toss") + side
		var count: int = _cells[lit].size()
		return _at(lit, fposmod(_half(_clock), count) if _is_walking else _shine_frame(count))
	if _move != "" and _move != "gain":
		return _at(_move + side, minf(_half(_move_clock), _cells[_move + side].size() - 1.0))
	var cycle := ("walk" if _is_walking else "idle") + side
	return _at(cycle, fposmod(_half(_clock), _cells[cycle].size()))


## То же поверх бега: на каждую ногу своя четвёрка кадров — замах (если он есть), бросок и остальное или поимка.
func _running_cell(side: String) -> Array:
	var step := _half(_move_clock)
	if _move == "wind":
		step = 0.0
	elif _move == "toss":
		step += mini(_draw, 1) - _draw
	return _at(("snatch" if _move == "catch" else "dash") + side, _stride + minf(step, 3.0))


## Лист, на котором лежит кадр: у промежуточных он второй, это их последнее число.
func _sheet_of(cell: Array, is_mask: bool = false) -> Texture2D:
	if cell.size() > 6:
		return _between_mask if is_mask else _between_sheet
	return _mask if is_mask else _sheet


func draw(ci: CanvasItem, ofs: Vector2, tint: Color) -> void:
	if _cells.is_empty():
		Art.sprite(ci, _sheet, SPRITE_H, flip, _bob, tint, ofs, _lean, _breath)
		return
	var cell := _cell()
	_put(
		ci, left.sheet(left.body(_left_frame())) if _is_left() else _sheet_of(cell), 1.0, ofs, tint, 0.0, cell[3], cell
	)
	var held := _own_cell()
	if not held.is_empty():
		_put(ci, left.sheet(_own_part()), 1.0, ofs, tint, 0.0, held[3], held)
	if _is_left() and left.item != "":
		cell = left.item_cell(_left_frame(), _view)
		if cell.is_empty():
			return
		_put(ci, left.sheet(left.item), 1.0, ofs, tint, 0.0, cell[3], cell)


## Копия прошлого дубля: красный и голубой силуэты врозь и бледный рисунок. По ней бегут прорези, как строки на плохой
## кассете; time двигает их вниз. Прорези режут сам рисунок: полосы поверх торчали бы за силуэтом на светлой земле.
## is_stolen — копию украл Цензор (stolen_take.gd): вместо красного с голубым она вся розовая.
func draw_copy(ci: CanvasItem, ofs: Vector2, strength: float, time: float, is_stolen := false) -> void:
	var red := Color(1.0, 0.18, 0.45, 0.6 * strength)
	var cyan := Color(0.0, 1.0, 1.0, 0.6 * strength)
	if is_stolen:
		red = Color(0.72, 0.04, 0.42, 0.95 * strength)
		cyan = Color(1.0, 0.30, 0.66, 0.90 * strength)
	var pale := Color(1.0, 1.0, 1.0, 0.45 * strength)
	var apart := Vector2(3.0, 0.0)
	if _cells.is_empty():
		Art.sprite(ci, _mask, SPRITE_H, flip, _bob, red, ofs - apart, _lean, _breath)
		Art.sprite(ci, _mask, SPRITE_H, flip, _bob, cyan, ofs + apart, _lean, _breath)
		Art.sprite(ci, _sheet, SPRITE_H, flip, _bob, pale, ofs, _lean, _breath)
		return
	var tints := [red, cyan, pale]
	var cell := _cell()
	if _is_left():
		var body := left.body(_left_frame())
		_slit(ci, left.sheet(body), left.sheet(body, true), cell, ofs, tints, time)
	else:
		_slit(ci, _sheet_of(cell), _sheet_of(cell, true), cell, ofs, tints, time)
	var held := _own_cell()
	if not held.is_empty():
		_slit(ci, left.sheet(_own_part()), left.sheet(_own_part(), true), held, ofs, tints, time)
	if _is_left() and left.item != "":
		held = left.item_cell(_left_frame(), _view)
		if not held.is_empty():
			_slit(ci, left.sheet(left.item), left.sheet(left.item, true), held, ofs, tints, time)


## Кадр копии в прорезях: слой красный, слой голубой, бледный рисунок.
func _slit(
	ci: CanvasItem, sheet: Texture2D, mask: Texture2D, cell: Array, ofs: Vector2, tints: Array, time: float
) -> void:
	var apart := Vector2(3.0, 0.0)
	var tall: float = cell[3]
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
				_put(ci, sheet, 1.0, ofs, tints[2], from, to, cell)
			else:
				_put(ci, mask, 0.5, ofs + apart * (layer * 2.0 - 1.0), tints[layer], from, to, cell)


## Полоса кадра от from до to (в точках листа сверху вниз); detail — во сколько раз мельче лист маски.
func _put(
	ci: CanvasItem, texture: Texture2D, detail: float, ofs: Vector2, tint: Color, from: float, to: float, cell: Array
) -> void:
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
