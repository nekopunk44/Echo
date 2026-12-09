extends Control
## Лео на стартовом экране: сидит в кинокресле посреди проекционной и смотрит фильм с ведром попкорна (сценка из
## tools/blender/leo_booth.py). Кресло и ноги неподвижны и лежат одной картинкой, в листе — только та часть, где что-то
## меняется. Свет от экрана красит его вместе с комнатой.
## Когда Цензор в зале щёлкает ножницами, плёнку заедает (booth_3d.gd): Лео вскакивает, роняет столик, щёлкает
## выключателями — от них только хуже — и чинит проектор кулаком. Стоит ему отвернуться, проектор снова чихает, но под
## его взглядом исправен (сценка из tools/blender/leo_jam.py, лист читается с диска, пока Цензор идёт к экрану).

signal bumped(power: float)  # стук и падение: экран вздрагивает

const Jam := preload("res://ui/booth_jam_cells.gd")
const JAM_SHOW := "res://assets/heroes/clerk_jam_show.webp"
const STILL := "res://assets/heroes/clerk_booth.webp"
const SHOW := "res://assets/heroes/clerk_booth_show.webp"
# Размеры печатает tools/art/hero_sheets.py … movie: точка пола под креслом, место подвижной части, строки листа.
const FOOT := Vector2(400.0, 600.0)
const PART := Rect2(174, 54, 496, 510)
const COLUMNS := 10
const CELL := Vector2(397, 408)  # подвижная часть в листе: он мельче рисунка
const BEATS := [
	5,
	2,
	2,
	2,
	2,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	3,
	1,
	1,
	1,
	1,
	1,
	2,
	2,
	2,
	2,
	4,
	2,
	2,
	1,
	1,
	1,
	1,
	6,
	2,
	2,
	2,
	2,
	2,
	2,
	2
]  # сколько долей держится каждый кадр
const GAP := 2.0
const GASP := 32  # кадр, где Лео ахает: на него приходится щелчок ножниц
const JAM_FROM := 37  # отсюда начинается сценка с заевшей плёнкой
# Что случается в сценке: доля, событие, а у щелчков и ударов ещё и место от точки под креслом (в точках рисунка).
const CUES := [
	[26, "trip"],
	[32, "thud"],
	[55, "switch", Vector2(492, -365)],
	[65, "switch", Vector2(492, -341)],
	[69, "switch", Vector2(492, -365)],
	[71, "switch", Vector2(492, -341)],
	[73, "switch", Vector2(492, -365)],
	[75, "switch", Vector2(492, -341)],
	[85, "knock", Vector2(585, -345)],
	[88, "fix", Vector2(585, -338)],
	[106, "stutter"],
	[113, "behave"],
	[143, "thud"],
	[152, "sit"],
	[157, "feet"],
]
const FAULTS := [1, 2, 3, 4, 5, 2]  # что ломает каждый следующий щелчок
const BUMP_TIME := 0.22
const CHEER := 90.0  # с этой доли Лео радуется, что фильм пошёл: ею же он встречает победу
const CHEER_SKIP := Vector2(104.0, 124.0)  # оглядываться на проектор после победы незачем
const TRAIL := [
	[16, 0.0, 0.0],
	[23, 0.34, 0.0],
	[32, 0.44, 0.20],
	[36, 0.32, 0.42],
	[39, 0.08, 0.60],
	[42, -0.22, 0.65],
	[49, -0.66, 0.545],
	[100, -0.66, 0.545],
	[107, -0.34, 0.67],
	[124, -0.30, 0.67],
	[130, 0.16, 0.62],
	[136, 0.34, 0.03],
	[146, 0.34, 0.0],
	[151, 0.0, 0.0],
]  # где Лео стоит (как MOVER в leo_jam.py): под ним своя тень
const REACH := Rect2(-125, -400, 260, 360)  # где палец попадает по Лео, от точки под креслом
const HALL := Vector3(-2.9, 2.45, -0.6)  # середина окна в зал
const HALL_REACH := Vector2(165, 150)

const SCALE := 0.71  # точка картинки в единицах вёрстки
const FPS := 12.0
const SPOT := Vector3(-1.05, 0.0, 0.62)  # где кресло стоит в комнате
const PX_PER_METER := 400.0  # у рисунков clerk_booth
const INK := Color("120a26")
const DARK := Color(0.66, 0.58, 0.86)  # каким Лео виден без света экрана

var booth  # booth_3d.gd: даёт место на экране и свет фильма
var _still: Texture2D
var _sheet: Texture2D
var _frame := 0
var _beat := 0.0
var _starts: Array[int] = []  # с какой доли начинается каждый кадр
var _length := 0
var _jam_sheet: Texture2D
var _jam_time := -1.0  # в долях; меньше нуля — Лео сидит и смотрит фильм
var _is_cheering := false
var _cue := 0  # следующее событие
var _switches := 0
var _bump_spot := Vector2.ZERO
var _bump_power := 0.0
var _bump_left := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_PASS
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_still = load(STILL)
	for beats: int in BEATS:
		_starts.append(_length)
		_length += beats
	visibility_changed.connect(_load_sheet)
	_load_sheet()


## Лист большой: в памяти он, только пока стартовый экран открыт.
func _load_sheet() -> void:
	_sheet = null
	_stop_jam()
	if is_visible_in_tree():
		ResourceLoader.load_threaded_request(SHOW)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if _sheet == null:
		if ResourceLoader.load_threaded_get_status(SHOW) == ResourceLoader.THREAD_LOAD_LOADED:
			_sheet = ResourceLoader.load_threaded_get(SHOW)
			queue_redraw()
		return
	_bump_left -= delta
	if _jam_time >= 0.0:
		_run_jam(delta)
	else:
		_watch(delta)
	queue_redraw()


## Обычная сценка в кресле. Она же подаёт Цензору знак войти, чтобы щелчок пришёлся на страшное место фильма.
func _watch(delta: float) -> void:
	_beat += delta * FPS
	if _beat >= BEATS[_frame]:
		_beat -= BEATS[_frame]
		_frame = (_frame + 1) % BEATS.size()
		if _frame == JAM_FROM and booth.is_jammed():
			_start_jam()
			return
	if booth.guest_waits():
		var left := fposmod(_starts[GASP] - _starts[_frame] - _beat, _length)
		if absf(left - booth.GUEST_SNIPS[-1] * FPS) < 1.0:
			booth.let_guest_in()
			if booth.will_jam():
				ResourceLoader.load_threaded_request(JAM_SHOW)


## Можно потрогать: по окну — сменить фильм, по Лео — он вздрогнет.
func _gui_input(event: InputEvent) -> void:
	var press := event as InputEventMouseButton
	if press == null or not press.pressed or press.button_index != MOUSE_BUTTON_LEFT:
		return
	if REACH.has_point(press.position - booth.on_screen(SPOT)):
		if _jam_time < 0.0 and (_frame < GASP or _frame >= JAM_FROM) and not booth.is_jammed():
			_frame = GASP
			_beat = 0.0
			Sound.play("card")
	elif ((press.position - booth.on_screen(HALL)) / HALL_REACH).abs() < Vector2.ONE and booth.next_film():
		Sound.play("switch")


## Победа: Лео скачет от радости и плюхается в кресло.
func cheer() -> void:
	_jam_sheet = load(JAM_SHOW)
	_jam_time = CHEER
	_is_cheering = true
	_cue = CUES.size()


func _start_jam() -> void:
	if ResourceLoader.load_threaded_get_status(JAM_SHOW) != ResourceLoader.THREAD_LOAD_LOADED:
		booth.mend()  # лист ещё читается: пусть плёнка починится сама
		return
	_jam_sheet = ResourceLoader.load_threaded_get(JAM_SHOW)
	_jam_time = 0.0
	_is_cheering = false
	_cue = 0
	_switches = 0


func _run_jam(delta: float) -> void:
	_jam_time += delta * FPS
	if _is_cheering and _jam_time >= CHEER_SKIP.x and _jam_time < CHEER_SKIP.y:
		_jam_time = CHEER_SKIP.y
	while _cue < CUES.size() and _jam_time >= CUES[_cue][0]:
		_play_cue(CUES[_cue])
		_cue += 1
	if _jam_cell() < 0:
		_stop_jam()
		_frame = 0
		_beat = 0.0


func _play_cue(cue: Array) -> void:
	match cue[1]:
		"trip":
			Sound.play("stamp", 1.3, -10.0)
		"thud":
			Sound.play("stamp", 0.75, -5.0)
			bumped.emit(0.35)
		"switch":
			Sound.play("switch", 0.9 + 0.12 * (_switches % 3), 4.0)
			Sound.play("glitch", 0.8 + 0.1 * _switches, -8.0)
			booth.worsen(FAULTS[_switches % FAULTS.size()])
			_switches += 1
			_hit(cue[2], 0.1)
		"knock":
			Sound.play("clap", 0.6, -6.0)
			_hit(cue[2], 0.7)
			bumped.emit(0.6)
		"fix":
			Sound.play("clap", 0.7, -3.0)
			_hit(cue[2], 1.0)
			bumped.emit(1.0)
			booth.mend()
		"stutter":
			Sound.play("glitch", 0.6, -12.0)
			booth.stutter(true)
		"behave":
			booth.stutter(false)
		"sit":
			Sound.play("card", 0.6, 2.0)
		"feet":
			Sound.play("stamp", 1.1, -9.0)


func _hit(spot: Vector2, power: float) -> void:
	_bump_spot = spot
	_bump_power = power
	_bump_left = BUMP_TIME


func _stop_jam() -> void:
	_jam_time = -1.0
	_jam_sheet = null
	_bump_left = 0.0
	if booth != null:
		booth.mend()


## Какой кадр сценки идёт; -1 — она кончилась. Нулевая строка таблицы — пустое кресло.
func _jam_cell() -> int:
	var left := _jam_time
	for i in range(1, Jam.CELLS["clerk"].size()):
		left -= Jam.CELLS["clerk"][i][6]
		if left < 0.0:
			return i
	return -1


func _draw() -> void:
	if _sheet == null:
		return
	var at: Vector2 = booth.on_screen(SPOT)
	# Мягкая тень: без неё кресло висит над полом.
	draw_set_transform(at + Vector2(-6, 8), 0.0, Vector2(1.0, 0.42))
	for i in 6:
		draw_circle(Vector2.ZERO, 215.0 - i * 26.0, Color(0.02, 0.0, 0.06, 0.13))
	if _jam_time > TRAIL[0][0] and _jam_time < TRAIL[-1][0]:
		_draw_shadow(at)
	draw_set_transform(at, 0.0, Vector2.ONE * SCALE)
	var glow: Color = booth.film_colour
	var tint := Color(
		minf(DARK.r + glow.r * 0.62, 1.25), minf(DARK.g + glow.g * 0.62, 1.25), minf(DARK.b + glow.b * 0.5, 1.25)
	)
	if _jam_time >= 0.0:
		_draw_jam(tint)
	else:
		draw_texture(_still, -FOOT, tint)
		var cell := Vector2(_frame % COLUMNS, _frame / COLUMNS) * (CELL + Vector2.ONE * GAP)
		draw_texture_rect_region(_sheet, Rect2(PART.position - FOOT, PART.size), Rect2(cell, CELL), tint)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_jam(tint: Color) -> void:
	var grow := PX_PER_METER / Jam.PX_PER_METER
	for i: int in [0, maxi(_jam_cell(), 0)]:
		var row: Array = Jam.CELLS["clerk"][i]
		var size_in_sheet := Vector2(row[2], row[3])
		var place := Rect2(Vector2(row[4], row[5]) * grow, size_in_sheet * grow)
		draw_texture_rect_region(_jam_sheet, place, Rect2(Vector2(row[0], row[1]), size_in_sheet), tint)
	if _bump_left > 0.0:
		_draw_bump(_bump_spot, _bump_power, 1.0 - _bump_left / BUMP_TIME)


## Тень идёт по полу за Лео. Кресло в рисунке стоит углом: оси комнаты повёрнуты на 135 градусов.
func _draw_shadow(at: Vector2) -> void:
	var spot := Vector2.ZERO
	for i in range(1, TRAIL.size()):
		if _jam_time <= TRAIL[i][0]:
			var a: Array = TRAIL[i - 1]
			var b: Array = TRAIL[i]
			spot = Vector2(a[1], a[2]).lerp(Vector2(b[1], b[2]), inverse_lerp(a[0], b[0], _jam_time))
			break
	var on_floor := spot.rotated(-0.75 * PI)
	var ends := clampf(minf(_jam_time - TRAIL[0][0], TRAIL[-1][0] - _jam_time) / 5.0, 0.0, 1.0)
	draw_set_transform(at + Vector2(on_floor.x, -on_floor.y * 0.528) * PX_PER_METER * SCALE, 0.0, Vector2(1.0, 0.42))
	for i in 4:
		draw_circle(Vector2.ZERO, 92.0 - i * 18.0, Color(0.02, 0.0, 0.06, 0.16 * ends))


## Рисованный удар: звезда и разлетающиеся чёрточки.
func _draw_bump(spot: Vector2, power: float, age: float) -> void:
	var reach := (24.0 + 92.0 * power) * (0.55 + 0.45 * sqrt(age))
	if age < 0.6:
		for layer: Array in [[1.0, INK], [0.80, Color("ffd23a")], [0.44, Color.WHITE]]:
			var star := PackedVector2Array()
			for i in 16:
				var far: float = reach * layer[0] * (1.0 if i % 2 == 0 else 0.52) * (0.86 + 0.14 * sin(i * 2.3))
				star.append(spot + Vector2.from_angle(i * TAU / 16.0 + 0.2) * far)
			draw_colored_polygon(star, layer[1])
	for i in 7:
		var way := Vector2.from_angle(i * TAU / 7.0 + 0.5)
		var width := 9.0 * (1.0 - age)
		draw_line(spot + way * reach * (0.9 + 0.5 * age), spot + way * reach * (1.15 + 0.8 * age), INK, width + 5.0)
		draw_line(
			spot + way * reach * (0.9 + 0.5 * age), spot + way * reach * (1.15 + 0.8 * age), Color("ffd23a"), width
		)
