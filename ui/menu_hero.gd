extends Control
## Выбранный герой на экране выбора стоит на полу своей комнаты и при смене появляется с VHS-помехой: цветные копии
## разъезжаются и сходятся, кадр рвётся на полосы. Если у героя есть сценка (hero_shows.gd), он её разыгрывает по кругу,
## иначе стоит на месте и дышит. Кронид в конце сценки отматывает себя назад: те же кадры в обратном порядке, а помехи
## перемотки рисуются здесь. Фонарь в его руке светит лучом (lamp_beam.gd). Лист сценки большой, поэтому живёт в
## памяти, только пока экран открыт.

const Art := preload("res://core/art.gd")
const Shows := preload("res://ui/hero_shows.gd")
const LampBeam := preload("res://ui/lamp_beam.gd")

const SWAP_TIME := 0.38  # сколько длится помеха при смене героя
const SLICES := 10  # на столько полос рвётся кадр в начале помехи
const BEATS := 12.0  # долей в секунду: сценка идёт рывками, как рисованное кино
const HERO_METERS := 1.70  # рост, которому на экране соответствует hero_height
# Длинная сценка лежит на двух листах.
const SHOW_PATHS := ["res://assets/heroes/%s_show.webp", "res://assets/heroes/%s_show2.webp"]

var feet := Vector2(360, 400)  # точка между ступнями в координатах узла
var hero_height := 300.0
var show_ring := true  # в 3D-комнате круг лежит на полу сцены, плоский не нужен
var frame := 0  # кадр сценки, который сейчас на экране
var _hero := ""
var _beam: Control  # луч фонаря — у кого он есть
var _texture: Texture2D
var _sheets: Array[Texture2D] = []  # пусто, пока листы не догрузились: до тех пор стоит первый кадр
var _show: Array = []
var _rewind := 0  # с какого кадра сценка идёт назад; у кого отмотки нет — за концом сценки
var _beat := 0.0
var _time := 0.0
var _swap := 1.0  # 0 — помеха только началась, 1 — кадр чистый
var _slice_shift := PackedFloat32Array()
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_slice_shift.resize(SLICES)
	_beam = LampBeam.new()
	_beam.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_beam)


func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and _hero != "":
		_start_show()


## Показать героя; animate = false — без помехи (первое открытие меню).
func show_hero(hero: String, animate: bool = true) -> void:
	if hero == _hero:
		return
	_hero = hero
	_texture = Art.hero_texture(hero)
	_show = Shows.SHOWS.get(hero, [])
	_rewind = rewind_start(_show)
	_swap = 0.0 if animate else 1.0
	for i in SLICES:
		_slice_shift[i] = _rng.randf_range(-26.0, 26.0)
	_start_show()
	queue_redraw()


## Сценка с первого кадра; лист читают фоновые потоки, а на закрытом экране он выгружается.
func _start_show() -> void:
	_sheets.clear()
	_beat = 0.0
	frame = 0
	if not _show.is_empty() and is_visible_in_tree():
		for path in _paths():
			ResourceLoader.load_threaded_request(path)


## Листы нынешнего героя: второй есть не у всех.
func _paths() -> Array:
	var is_double := _show.any(func(row: Array) -> bool: return _sheet_of(row) == 1)
	return SHOW_PATHS.slice(0, 2 if is_double else 1).map(func(path: String) -> String: return path % _hero)


static func _sheet_of(row: Array) -> int:
	return row[8] if row.size() > 8 else 0


## Кадр показан второй раз — значит, пошла отмотка.
static func rewind_start(show_rows: Array) -> int:
	var seen := {}
	for i in show_rows.size():
		var spot := Vector3i(show_rows[i][0], show_rows[i][1], _sheet_of(show_rows[i]))
		if seen.has(spot):
			return i
		seen[spot] = true
	return show_rows.size()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	_swap = minf(_swap + delta / SWAP_TIME, 1.0)
	if not _show.is_empty():
		_play(delta)
	_beam.shine(_hero if not _sheets.is_empty() and _swap >= 0.45 else "", frame, feet, hero_height / HERO_METERS)
	queue_redraw()


func _play(delta: float) -> void:
	if _sheets.is_empty():
		var paths := _paths()
		for path: String in paths:
			if ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_LOADED:
				return
		for path: String in paths:
			_sheets.append(ResourceLoader.load_threaded_get(path))
		return
	_beat += delta * BEATS
	while _beat >= _show[frame][6]:
		_beat -= _show[frame][6]
		frame = (frame + 1) % _show.size()


func _draw() -> void:
	if _texture == null:
		return
	if show_ring:
		_draw_ring()
	var picture := _texture
	var source := Rect2(Vector2.ZERO, _texture.get_size())
	var place := Rect2()
	var split := 22.0 * pow(1.0 - _swap, 2.0)
	var breathe := 1.0
	if _show.is_empty():
		var width := hero_height * source.size.x / source.size.y
		place = Rect2(-width / 2.0, -hero_height, width, hero_height)
		# Дыхание: лёгкое вытягивание вверх от ступней, ступни остаются на месте.
		breathe += 0.012 * sin(_time * 2.4)
		split += 3.0  # цветные края, как у сведённой плёнки: в покое едва заметны
	else:
		var now: Array = _show[frame]
		var zoom: float = hero_height / HERO_METERS / Shows.PX_PER_METER * (now[7] if now.size() > 7 else 1.0)
		place = Rect2(Vector2(now[4], now[5]) * zoom, Vector2(now[2], now[3]) * zoom)
		if not _sheets.is_empty():
			picture = _sheets[_sheet_of(now)]
			source = Rect2(now[0], now[1], now[2], now[3])
	var is_rewinding := not _sheets.is_empty() and frame >= _rewind
	if is_rewinding:
		split = maxf(split, 9.0 + 5.0 * sin(_time * 31.0))
	draw_set_transform(feet, 0.0, Vector2(1.0, breathe))
	if split > 0.5:  # у рисованных героев цветные края уже в самом рисунке
		for side: float in [-1.0, 1.0]:
			var tint := Color(Art.CYAN if side < 0.0 else Art.PINK, 0.55)
			draw_texture_rect_region(
				picture, Rect2(place.position + Vector2(split * side, 0), place.size), source, tint
			)
	if _swap < 0.45:
		_draw_torn(picture, place, source)
	elif is_rewinding:
		_draw_rewind(picture, place, source)
	else:
		draw_texture_rect_region(picture, place, source)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Круг под ногами, как у героя на арене, и мягкая тень.
func _draw_ring() -> void:
	draw_set_transform(feet, 0.0, Vector2(1.0, 0.3))
	var radius := hero_height * 0.34
	draw_circle(Vector2.ZERO, radius * 1.15, Color(0, 0, 0, 0.45))
	draw_circle(Vector2.ZERO, radius, Color(Art.CYAN, 0.10))
	var pulse := 0.6 + 0.25 * sin(_time * 3.0)
	draw_arc(Vector2.ZERO, radius, 0.0, TAU, 64, Color(Art.CYAN, pulse), 5.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Кадр, порванный на горизонтальные полосы: каждая сдвинута по-своему, сдвиг гаснет к концу помехи.
func _draw_torn(picture: Texture2D, place: Rect2, source: Rect2) -> void:
	var fade := 1.0 - _swap / 0.45
	for i in SLICES:
		var y0 := float(i) / SLICES
		var src := Rect2(
			source.position + Vector2(0, source.size.y * y0), Vector2(source.size.x, source.size.y / SLICES)
		)
		var dst := Rect2(
			place.position + Vector2(_slice_shift[i] * fade, place.size.y * y0),
			Vector2(place.size.x, place.size.y / SLICES)
		)
		draw_texture_rect_region(picture, dst, src)


## Перемотка: две полосы помех бегут снизу вверх, в них кадр сдвинут и перечёркнут белым.
func _draw_rewind(picture: Texture2D, place: Rect2, source: Rect2) -> void:
	var slices := 24
	for i in slices:
		var part := float(i) / slices
		var near := absf(fposmod(part + _time * 1.7, 0.5) - 0.25) * 4.0  # 0 — середина полосы, 1 — чистое место
		var shift := pow(maxf(0.0, 1.0 - near * 2.2), 2.0) * 46.0 * (1.0 if i % 2 == 0 else 0.6)
		var src := Rect2(
			source.position + Vector2(0, source.size.y * part), Vector2(source.size.x, source.size.y / slices)
		)
		var dst := Rect2(
			place.position + Vector2(shift, place.size.y * part), Vector2(place.size.x, place.size.y / slices)
		)
		draw_texture_rect_region(picture, dst, src)
		if shift > 14.0:
			var y := dst.position.y + dst.size.y * 0.5
			var from := place.position.x + place.size.x * _rng.randf_range(-0.1, 0.3)
			var long := place.size.x * _rng.randf_range(0.3, 0.8)
			draw_line(Vector2(from, y), Vector2(from + long, y), Color(1, 1, 1, 0.75), _rng.randf_range(2.0, 5.0))
