extends Control
## Начало съёмки: под героем открывается портал цвета выбранного фильма, за спиной у него из портала вырастает Цензор,
## хватает и ныряет вместе с ним, а если герой выглянул — возвращается и заталкивает его ладонью. Сцена у каждого своя
## (pull_scenes.gd): Лео цепляется и просит помощи, Искра удирает и бьёт Цензора битой, Потап застревает,
## Кронид останавливает время, а потом отматывает его назад.
## Потом портал
## проглатывает экран (сигнал swallowed: пора начинать забег) и открывается уже на арене. Нажатие проматывает.
## Свой первый раз за запуск игры герой играет сцену целиком, дальше — её же, но быстрее. Кадры не пропускаются никогда:
## выброшенные куски выглядели рывками.

signal started  # лист догрузился, первый кадр на экране: картинку героя под сценой пора прятать
signal swallowed

const Art := preload("res://core/art.gd")
const Cells := preload("res://ui/pull_cells.gd")
const Scenes := preload("res://ui/pull_scenes.gd")
const Shows := preload("res://ui/hero_shows.gd")
const LampBeam := preload("res://ui/lamp_beam.gd")
const PortalShader := preload("res://ui/portal.gdshader")
const ClipShader := preload("res://ui/portal_clip.gdshader")
const SHEET := "res://assets/heroes/%s_pull.webp"
const SHEET_TWO := "res://assets/heroes/%s_pull2.webp"

const NIGHT := Color("0b0416")
const INK := Color("120a26")
# Глубина, цвет рукавов и горящий край портала каждого фильма.
const FILMS := {
	"horror": [Color("2a0640"), Color("b8146e"), Color("ff4aa0")],
	"action": [Color("4a0a08"), Color("e0401a"), Color("ffb42e")],
	"western": [Color("4a200c"), Color("d8782a"), Color("ffe48a")],
	"cyber": [Color("04283a"), Color("0fa860"), Color("a4ff4a")],
}
const HERO_METERS := 1.70  # как в menu_hero.gd
const WIDTH := 0.76  # половина портала в метрах героя
const SQUASH := 0.46

const FPS := 12.0
const QUICK := 21.0  # кадров в секунду, когда сцену этого героя уже видели
const LONGEST := 0.05  # с: лист попадает в видеопамять с заминкой, и время за неё не должно убежать вперёд
# Герой, у которого своей сценки ещё нет, ходит картинкой: кадр, вправо и вниз в метрах, наклон, вытяжка.
const PATH := [
	[0, 0.0, 0.0, 0.0, 1.0],
	[3, 0.0, 0.0, 0.0, 0.94],
	[4, 0.0, -0.09, 0.0, 1.06],
	[5, 0.03, 0.0, 0.10, 1.0],
	[7, 0.05, 0.0, 0.16, 1.0],
	[9, 0.07, 0.0, 0.10, 1.0],
	[11, 0.05, -0.05, -0.05, 1.04],
	[13, 0.18, -0.27, -0.13, 1.03],
	[15, 0.22, -0.22, 0.09, 1.0],
	[17, 0.23, -0.24, -0.05, 1.0],
	[22, 0.23, -0.23, 0.03, 1.0],
	[26, 0.23, -0.23, -0.02, 1.0],
	[28, 0.21, -0.37, 0.05, 1.04],
	[30, 0.15, 0.10, 0.0, 1.10],
	[32, 0.03, 1.10, 0.0, 1.06],
	[33.5, 0.0, 0.92, 0.0, 0.97],
	[36, 0.0, 0.98, 0.05, 1.0],
	[39, 0.0, 0.98, -0.05, 1.0],
	[42, 0.0, 0.98, 0.0, 1.0],
	[43, 0.0, 1.02, 0.0, 0.92],
	[45, 0.0, 1.08, 0.0, 0.92],
	[47, 0.0, 2.4, 0.0, 1.0],
]
const TORN := 26  # на столько полос рвётся кадр при отмотке
const SIGN := Vector2(66, 200)  # значок плеера, как на экране магнитофона: слева от бейджа
const SIGN_SIZE := 26.0
const DIVE_TIME := 0.34  # портал вырастает на весь экран
const REVEAL := 0.55

var is_playing := false
var _time := 0.0
var _scene: Dictionary = {}
var _pace := FPS
var _frame := 0
var _dive_at := 0.0
var _feet := Vector2.ZERO
var _metre := 247.0
var _sheet: Texture2D  # null — ещё читается: сцена ждёт
var _path := ""
var _more := ""  # второй лист длинной сцены: догружается, пока играет первый
var _sheet_two: Texture2D
var _still: Texture2D
var _still_height := 420.0
var _rows: Array = []
var _is_own := false  # у героя есть своя сценка; иначе в листе один Цензор, а герой ходит картинкой
var _seen := {}  # чью сцену уже показывали
var _reveal := -1.0  # секунды с открытия арены
var _heard := 0  # сколько кадров уже показано
var _flow := 1.0  # как идёт время портала: 0 — пауза, минус — назад
var _clock := 0.0
var _hole: ColorRect
var _look: ShaderMaterial
var _side_hole: ColorRect  # второй портал: он есть не у всех
var _side_look: ShaderMaterial
var _clip: ShaderMaterial
var _lamp := Color.WHITE
var _actors: Control
var _front: Control
var _beam: Control
var _hero := ""
var _motes: Array = []
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	visible = false
	mouse_filter = Control.MOUSE_FILTER_STOP
	z_index = 10  # выбранный кадр на плёнке героев приподнят над остальными
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	process_mode = Node.PROCESS_MODE_ALWAYS
	_look = ShaderMaterial.new()
	_look.shader = PortalShader
	_side_look = ShaderMaterial.new()
	_side_look.shader = PortalShader
	_clip = ShaderMaterial.new()
	_clip.shader = ClipShader
	_hole = ColorRect.new()
	_hole.material = _look
	_side_hole = ColorRect.new()
	_side_hole.material = _side_look
	_beam = LampBeam.new()
	_actors = Control.new()
	_actors.material = _clip
	_actors.draw.connect(_draw_actors)
	_front = Control.new()
	_front.draw.connect(_draw_front)
	for layer: Control in [_side_hole, _hole, _actors, _beam, _front]:
		layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
		layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		add_child(layer)


## Лист большой: его начинают читать с нажатия, пока хлопает хлопушка.
func prepare(hero: String) -> void:
	ResourceLoader.load_threaded_request(SHEET % (hero if Cells.CELLS.has(hero) else "censor"))
	if Scenes.of(hero).has("split"):
		ResourceLoader.load_threaded_request(SHEET_TWO % hero)


## films — один жанр или все, если фильм случайный. feet и height — где и какого роста герой на экране выбора.
func play(hero: String, films: Array, feet: Vector2, height: float) -> void:
	_hero = hero
	_scene = Scenes.of(hero)
	_frame = 0
	is_playing = true
	visible = true
	_time = 0.0
	_heard = 0
	_flow = 1.0
	_reveal = -1.0
	_feet = feet
	_metre = height / HERO_METERS
	_still_height = height
	if Shows.SHOWS.has(hero):  # нарисованный герой того же роста, что и в сценке
		var row: Array = Shows.SHOWS[hero][0]
		_still_height = row[3] * (row[7] if row.size() > 7 else 1.0) * _metre / Shows.PX_PER_METER
	_is_own = Cells.CELLS.has(hero)
	var who := hero if _is_own else "censor"
	_rows = Cells.CELLS[who]
	_path = SHEET % who
	_sheet = null
	_sheet_two = null
	_more = SHEET_TWO % who if _scene.has("split") else ""
	if _more != "" and ResourceLoader.load_threaded_get_status(_more) == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
		ResourceLoader.load_threaded_request(_more)
	if ResourceLoader.load_threaded_get_status(_path) == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
		ResourceLoader.load_threaded_request(_path)
	_still = Art.hero_texture(hero)
	_pace = QUICK if _seen.has(hero) else FPS
	_dive_at = _scene["length"] / _pace
	_seen[hero] = true
	_motes.clear()
	_paint(films)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_place()


func cancel() -> void:
	is_playing = false
	visible = false
	_drop_sheets()


## Забег начался: портал открывается посреди экрана, где стоит герой, и пропадает.
func release(film: String = "") -> void:
	if not is_playing:
		return
	if FILMS.has(film):
		_paint([film])
	is_playing = false
	_drop_sheets()
	_reveal = 0.0
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _drop_sheets() -> void:
	_sheet = null
	if _more != "" and _sheet_two == null:  # проматывали: догруженный лист надо забрать, иначе он повиснет в памяти
		ResourceLoader.load_threaded_get(_more)
	_sheet_two = null
	_more = ""


## Лист, на котором лежит кадр.
func _sheet_of(cell: int) -> Texture2D:
	if _more == "" or cell < _scene["split"]:
		return _sheet
	if _sheet_two == null:
		_sheet_two = ResourceLoader.load_threaded_get(_more)
	return _sheet_two


func _paint(films: Array) -> void:
	var tones := [PackedVector3Array(), PackedVector3Array(), PackedVector3Array()]
	for i in 4:
		var film: Array = FILMS[films[i % films.size()]]
		for tone in 3:
			tones[tone].append(Vector3(film[tone].r, film[tone].g, film[tone].b))
	for tone in 3:
		for look: ShaderMaterial in [_look, _side_look]:
			look.set_shader_parameter(["deep", "middle", "bright"][tone], tones[tone])
	_lamp = FILMS[films[0]][2]
	_clip.set_shader_parameter("lamp", Vector3(_lamp.r, _lamp.g, _lamp.b))


func _gui_input(event: InputEvent) -> void:
	var press := event as InputEventMouseButton
	if press != null and press.pressed and is_playing and _time > 0.25:
		_time = maxf(_time, _dive_at)


func _process(delta: float) -> void:
	if not visible:
		return
	if _reveal >= 0.0:
		_reveal += delta
		if _reveal >= REVEAL:
			_reveal = -1.0
			visible = false
			return
	elif is_playing and _sheet == null:
		_wait_sheet()
		return
	elif is_playing:
		_time += minf(delta, LONGEST)
		_run_frames()
		_flow = Scenes.pace_of(_scene, _frame) if _time <= _dive_at else 1.0
		_run_motes(delta * _flow)
		if _time >= _dive_at + DIVE_TIME:
			swallowed.emit()
	_clock += delta * _flow
	for look: ShaderMaterial in [_look, _side_look]:
		look.set_shader_parameter("clock", _clock)
	_place()
	_beam.shine(_hero + "_pull" if is_playing and _time <= _dive_at else "", _frame, _ground(), _metre)
	for layer: Control in [self, _actors, _front]:
		layer.queue_redraw()


func _wait_sheet() -> void:
	match ResourceLoader.load_threaded_get_status(_path):
		ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return
		ResourceLoader.THREAD_LOAD_LOADED:
			_sheet = ResourceLoader.load_threaded_get(_path)
		_:
			_sheet = load(_path)
	started.emit()


func _run_frames() -> void:
	var step := mini(int(_time * _pace), _scene["length"] - 1)
	while _heard <= step:
		_frame = _heard
		if step - _heard < 2:  # промотанное не звучит
			for cue: Array in _scene["sounds"]:
				if cue[0] == _frame:
					Sound.play(cue[1], cue[2], cue[3])
		_heard += 1


## Доля кадра: по ней движется картинка героя и гаснут удары.
func _part() -> float:
	return clampf(_time * _pace - (_heard - 1), 0.0, 1.0)


## Где середина портала: он открывается под героем и может поехать за ним, если тот удирает (drift в pull_scenes.gd).
func _ground() -> Vector2:
	var drift: Array = _scene.get("drift", [0, 1, 0.0])
	return _feet + Vector2(smoothstep(drift[0], drift[1], _frame + _part()) * drift[2] * _metre, 0.0)


## Размер из расписания сцены на этот миг.
func _wide_at(rows: Array) -> float:
	var now := _frame + _part()
	for i in range(1, rows.size()):
		if now <= rows[i][0]:
			return lerpf(rows[i - 1][1], rows[i][1], clampf(inverse_lerp(rows[i - 1][0], rows[i][0], now), 0.0, 1.0))
	return rows[-1][1]


## Половина портала в точках: у кого-то он не обычный и меняется по кадрам.
func _usual() -> float:
	return (_wide_at(_scene["wide"]) if _scene.has("wide") else WIDTH) * _metre


func _place_second() -> void:
	var second: Array = _scene.get("second", [0.0, [[0, 0.0]]])
	var wide := _wide_at(second[1]) * _metre if is_playing and _time <= _dive_at else 0.0
	var centre := _ground() + Vector2(second[0] * _metre, 0.0)
	_side_hole.visible = wide > 1.0
	_side_look.set_shader_parameter("centre", centre)
	_side_look.set_shader_parameter("radius", maxf(wide, 1.0))
	_side_look.set_shader_parameter("squash", SQUASH)
	_clip.set_shader_parameter("side_centre", centre)
	_clip.set_shader_parameter("side_half", Vector2(wide, wide * SQUASH) * 0.95)


## Где портал и какого он размера: открывается, дрожит, в конце растёт на весь экран.
func _place() -> void:
	var open := clampf(_time / 0.30, 0.0, 1.0)
	var usual := _usual()
	var wide := usual * (1.0 - pow(1.0 - open, 3.0) + 0.16 * sin(PI * open))
	var centre := _ground()
	var squash := SQUASH
	var hollow := 0.0
	var reach := size.length()
	if _time > _dive_at or _reveal >= 0.0:
		var k := clampf((_time - _dive_at) / DIVE_TIME, 0.0, 1.0)
		k = k * k if _reveal < 0.0 else 1.0
		wide = lerpf(usual, reach * 0.75, k)
		squash = lerpf(SQUASH, 1.0, minf(k * 1.6, 1.0))
		centre = _ground().lerp(size / 2.0, k)
	if _reveal >= 0.0:
		var k := _reveal / REVEAL
		hollow = 0.06 + 1.1 * k * k
	_look.set_shader_parameter("centre", centre)
	_look.set_shader_parameter("radius", maxf(wide, 1.0))
	_look.set_shader_parameter("squash", squash)
	_look.set_shader_parameter("hollow", hollow)
	_place_second()
	_clip.set_shader_parameter("centre", centre)
	_clip.set_shader_parameter("half_size", Vector2(maxf(wide, 1.0), wide * squash) * 0.95)


func _run_motes(delta: float) -> void:
	if delta > 0.0 and _time < _dive_at and _motes.size() < 46:
		var x := _rng.randf_range(-0.9, 0.9)
		var usual := _usual()
		var spot := _ground() + Vector2(x, _rng.randf_range(-0.3, 0.8) * SQUASH) * usual
		_motes.append([spot, _rng.randf_range(120.0, 340.0), 0.0, _rng.randf_range(0.4, 0.9)])
	for mote: Array in _motes:
		mote[0].y -= mote[1] * delta
		mote[2] += delta
	_motes = _motes.filter(func(mote: Array): return mote[2] < mote[3])


## Комната темнеет: светит только портал.
func _draw() -> void:
	if is_playing:
		var dark := 0.74 if _flow == 0.0 else 0.58  # на паузе гаснет и портал
		draw_rect(Rect2(Vector2.ZERO, size), Color(NIGHT, dark * clampf(_time / 0.3, 0.0, 1.0)))


func _draw_actors() -> void:
	if not is_playing or _sheet == null or _time > _dive_at:
		return
	var cell := Scenes.cell_of(_scene, _frame)
	var picture := _sheet_of(cell)
	var row: Array = _rows[cell]
	var zoom: float = _metre / Cells.PX_PER_METER * (row[6] if row.size() > 6 else 1.0)
	var place := Rect2(_ground() + Vector2(row[4], row[5]) * zoom, Vector2(row[2], row[3]) * zoom)
	var source := Rect2(row[0], row[1], row[2], row[3])
	if _flow < 0.0:
		_draw_torn(picture, place, source)
	else:
		_actors.draw_texture_rect_region(picture, place, source)
	if not _is_own and _frame < 47:
		_draw_still()


## Отмотка: кадр порван на полосы, помеха бежит снизу вверх (как в ui/menu_hero.gd).
func _draw_torn(picture: Texture2D, place: Rect2, source: Rect2) -> void:
	for i in TORN:
		var part := float(i) / TORN
		var near := absf(fposmod(part + _time * 2.3, 0.5) - 0.25) * 4.0  # 0 — середина помехи
		var shift := pow(maxf(0.0, 1.0 - near * 1.8), 2.0) * 60.0 * (1.0 if i % 2 == 0 else 0.6)
		var tall := Vector2(1.0, 1.0 / TORN)
		var from := Rect2(source.position + Vector2(0.0, source.size.y * part), source.size * tall)
		var to := Rect2(place.position + Vector2(shift, place.size.y * part), place.size * tall)
		_actors.draw_texture_rect_region(picture, to, from)
		if shift > 16.0:
			var y := to.get_center().y
			var x := place.position.x + place.size.x * _rng.randf_range(-0.1, 0.3)
			var long := place.size.x * _rng.randf_range(0.4, 0.9)
			_actors.draw_line(Vector2(x, y), Vector2(x + long, y), Color(1, 1, 1, 0.8), _rng.randf_range(2.0, 5.0))


## Значок плеера в углу: пауза, вперёд или назад — что сейчас творит пульт.
func _draw_sign() -> void:
	if _flow == 1.0 or not is_playing or _time > _dive_at:
		return
	var shapes: Array = []
	if _flow == 0.0:
		for x in [-0.55, 0.55]:
			shapes.append([Vector2(x - 0.34, -1), Vector2(x + 0.34, -1), Vector2(x + 0.34, 1), Vector2(x - 0.34, 1)])
	else:
		var way := signf(_flow)
		for x in [-1.0, 0.1]:
			shapes.append([Vector2(x * way, -0.95), Vector2((x + 1.1) * way, 0.0), Vector2(x * way, 0.95)])
	var beat := 1.0 + 0.10 * sin(_time * 14.0) * absf(signf(_flow))
	for is_ink in [true, false]:
		for shape: Array in shapes:
			var points := PackedVector2Array()
			for corner: Vector2 in shape:
				points.append(SIGN + corner * SIGN_SIZE * beat)
			if is_ink:
				points.append(points[0])
				_front.draw_polyline(points, INK, 14.0)
			else:
				_front.draw_colored_polygon(points, Art.YELLOW)


func _draw_still() -> void:
	var at := _frame + _part()
	var now: Array = PATH[-1]
	for i in range(1, PATH.size()):
		if at <= PATH[i][0]:
			var k := smoothstep(PATH[i - 1][0], PATH[i][0], at)
			now = range(5).map(func(n: int): return lerpf(PATH[i - 1][n], PATH[i][n], k))
			break
	var area := Vector2(_still_height * _still.get_width() / _still.get_height(), _still_height * now[4])
	var foot := _ground() + Vector2(now[1], now[2]) * _metre
	var points := PackedVector2Array()
	for corner: Vector2 in [Vector2(-0.5, -1), Vector2(0.5, -1), Vector2(0.5, 0), Vector2(-0.5, 0)]:
		points.append(foot + (corner * area).rotated(now[3]))
	var uvs := PackedVector2Array([Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.DOWN])
	_actors.draw_primitive(points, PackedColorArray([Color.WHITE]), uvs, _still)


## Искры над порталом и звезда там, где схватили или хлопнули по макушке.
func _draw_front() -> void:
	for mote: Array in _motes:
		var fade := clampf(1.0 - mote[2] / mote[3], 0.0, 1.0)
		var top: Vector2 = mote[0] - Vector2(0.0, mote[1] * 0.07)
		_front.draw_line(mote[0], top, Color(_lamp, 0.85 * fade), 4.0 * fade + 1.0)
	if not is_playing:
		return
	_draw_sign()
	for hit: Array in _scene["hits"]:
		_burst(_ground() + hit[1] * _metre, _time - hit[0] / _pace, hit[2])


func _burst(spot: Vector2, age: float, reach: float) -> void:
	if age < 0.0 or age > 0.16:
		return
	var k := age / 0.16
	for i in 8:
		var way := Vector2.from_angle(i * TAU / 8.0 + 0.3)
		var from := spot + way * reach * (0.5 + 0.6 * k)
		var to := spot + way * reach * (0.9 + 0.9 * k)
		_front.draw_line(from, to, INK, 13.0 * (1.0 - k) + 3.0)
		_front.draw_line(from, to, Color.WHITE.lerp(_lamp, k), 7.0 * (1.0 - k) + 1.0)
