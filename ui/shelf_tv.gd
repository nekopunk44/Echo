extends Control
## Видеодвойка под полкой проката. На экране крутится трейлер выбранного жанра — настоящий бой, снятый в игре, — потом
## афиша; подсказка о жанре идёт субтитрами. Между кассетами экран забивает снегом. Справа щель, карточка абонемента
## со счётом и клавиши: назад, пуск, вперёд.

signal play_pressed
signal step_pressed(way: int)

const Art := preload("res://core/art.gd")
const Crt := preload("res://ui/crt.gdshader")
const FILM := "res://assets/covers/trailer_%s.webp"
const PLACE := "res://assets/covers/%s.webp"

const SIZE := Vector2(700, 326)
const GLASS := Rect2(31, 30, 332, 222)
const SLOT := Vector2(536, 53)  # середина щели
const INK := Color("120a26")
const FRAMES := 36
const FPS := 12.0
const POSTER_TIME := 1.6  # сколько афиша стоит между показами трейлера
const SNOW_TIME := 0.42
const ROWS := ["дублей", "Цензоров", "убито"]

var values: Array[Label] = []
var subtitles: Label
var osd: Label
var play_button: Button
var _body: TextureRect
var _card: TextureRect
var _stamp: TextureRect
var _screen: ColorRect
var _look: ShaderMaterial
var _film := ""  # какой трейлер нужен; пусто — у кассеты его нет
var _is_loaded := false
var _is_ready := false
var _is_random := false
var _is_playing := false  # кассета в щели: на экране афиша, сейчас начнётся кино
var _time := 0.0
var _snow := 0.0
var _flash := 0.0


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_look = ShaderMaterial.new()
	_look.shader = Crt
	_body = _picture(Vector2.ZERO, SIZE)
	_screen = ColorRect.new()
	_screen.position = GLASS.position
	_screen.size = GLASS.size
	_screen.material = _look
	_screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_screen)
	osd = _label(Vector2(56, 44), Vector2(290, 24), 18, Art.WHITE, HORIZONTAL_ALIGNMENT_LEFT)
	osd.add_theme_font_override("font", Art.OSD_FONT)
	subtitles = _label(Vector2(48, 176), Vector2(298, 62), 20, Color("ffe95a"))
	subtitles.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	subtitles.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	subtitles.add_theme_constant_override("line_spacing", -3)
	for label: Label in [osd, subtitles]:
		label.add_theme_color_override("font_outline_color", INK)
		label.add_theme_constant_override("outline_size", 8)
	_build_card()
	_build_keys()


## Картинки большие: полка включает телевизор при открытии и выключает при закрытии.
func turn_on() -> void:
	_body.texture = load(PLACE % "player")
	_card.texture = load("res://assets/menu/props/pass.webp")
	_stamp.texture = load("res://assets/menu/props/stamp.webp")
	_is_playing = false


func turn_off() -> void:
	for picture: TextureRect in [_body, _card, _stamp]:
		picture.texture = null
	_look.set_shader_parameter("film", null)
	_look.set_shader_parameter("poster", null)
	_film = ""


## id — имя афиши; stats — счёт кассеты или пусто, если она ещё не открыта; note — чем жанр отличается.
func show_tape(id: String, color: Color, stats: Dictionary, note: String) -> void:
	_is_ready = not stats.is_empty()
	_is_random = id == "random"
	_is_playing = false
	_film = id if _is_ready and not _is_random else ""
	_is_loaded = false
	_time = 0.0
	_snow = 1.0
	_look.set_shader_parameter("film", null)
	_look.set_shader_parameter("poster", load(PLACE % id) if _is_ready else null)
	_look.set_shader_parameter("tint", color)
	if _film != "":
		ResourceLoader.load_threaded_request(FILM % _film)
	subtitles.text = note
	play_button.disabled = not _is_ready
	for i in ROWS.size():
		values[i].text = str(int(stats[["takes", "censors", "kills"][i]])) if _is_ready else "—"
	_stamp.visible = _is_ready and int(stats["finals"]) > 0
	_tick_screen()


## Кассета встала в щель: вспышка, и на экране афиша фильма.
func start_film() -> void:
	_is_playing = true
	_flash = 1.0
	_time = 0.0
	_snow = 0.0
	_tick_screen()


func glass_rect() -> Rect2:
	return _screen.get_global_rect()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if _film != "" and not _is_loaded:
		var path := FILM % _film
		if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_LOADED:
			_look.set_shader_parameter("film", ResourceLoader.load_threaded_get(path))
			_is_loaded = true
			_time = 0.0
	_time += delta
	_flash = maxf(0.0, _flash - delta * 4.0)
	# Снег держится, пока трейлер не загрузился, и у кассеты, которой ещё нет.
	if _is_ready and (_is_loaded or _is_random):
		_snow = maxf(0.0, _snow - delta / SNOW_TIME)
	_tick_screen()


func _tick_screen() -> void:
	var length := FRAMES / FPS
	var at := fposmod(_time, length + POSTER_TIME)
	var is_poster := _is_playing or _is_random or at >= length
	var snow := _snow
	var pan := clampf((at - length) / POSTER_TIME, 0.0, 1.0) * 0.5 + 0.1
	if _is_playing:
		pan = 0.3
	elif _is_random:  # афиши мелькают, будто кто-то щёлкает каналы
		pan = fposmod(floorf(_time * 2.2) * 0.37, 1.0)
		snow = maxf(snow, 0.55 - 1.1 * fposmod(_time * 2.2, 1.0))
	elif _is_ready and _is_loaded:
		for cut: float in [0.0, length, length + POSTER_TIME]:  # склейки прикрыты помехой
			snow = maxf(snow, 0.75 - absf(at - cut) * 5.0)
	_look.set_shader_parameter("frame", clampi(floori(at * FPS), 0, FRAMES - 1))
	_look.set_shader_parameter("still", 1.0 if is_poster else 0.0)
	_look.set_shader_parameter("pan", pan)
	_look.set_shader_parameter("snow", clampf(snow, 0.0, 1.0) if _is_ready else 1.0)
	_look.set_shader_parameter("flash", _flash * _flash * 0.8)
	subtitles.visible = not _is_playing and (not _is_ready or _is_random or not is_poster)
	if not _is_ready:
		osd.text = "НЕТ СИГНАЛА"
	elif _is_playing:
		osd.text = "PLAY"
	else:
		osd.text = "SP 0:%02d" % (floori(_time) % 60)


func _build_card() -> void:
	_card = _picture(Vector2(394, 88), Vector2(290, 118))
	for i in ROWS.size():
		var y := 99.0 + i * 32.0
		_label(Vector2(420, y), Vector2(130, 32), 20, Color("7a4a6a"), HORIZONTAL_ALIGNMENT_LEFT).text = ROWS[i]
		var value := _label(Vector2(540, y), Vector2(126, 32), 27, INK, HORIZONTAL_ALIGNMENT_RIGHT)
		value.add_theme_font_override("font", Art.BOLD_FONT)
		values.append(value)
	_stamp = _picture(Vector2(519, 123), Vector2(100, 45))


func _build_keys() -> void:
	var back := _key(Vector2(394, 216), Vector2(88, 88), Color("4a2f86"), Color("8a68c4"))
	back.pressed.connect(func(): step_pressed.emit(-1))
	back.draw.connect(_draw_step.bind(back, -1.0))
	back.tooltip_text = "Предыдущая кассета"
	play_button = _key(Vector2(484, 216), Vector2(104, 88), Art.PINK, Color("ff8ac0"))
	play_button.pressed.connect(func(): play_pressed.emit())
	play_button.draw.connect(_draw_play)
	play_button.tooltip_text = "Вставить кассету"
	var next := _key(Vector2(590, 216), Vector2(88, 88), Color("4a2f86"), Color("8a68c4"))
	next.pressed.connect(func(): step_pressed.emit(1))
	next.draw.connect(_draw_step.bind(next, 1.0))
	next.tooltip_text = "Следующая кассета"


## Клавиша магнитофона: верхняя грань светлее, снизу толщина; при нажатии она утапливается.
func _key(at: Vector2, area: Vector2, face: Color, edge: Color) -> Button:
	var key := Button.new()
	key.position = at
	key.size = area
	key.focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled"]:
		var style := StyleBoxFlat.new()
		style.bg_color = face
		style.border_color = edge
		style.border_width_top = 5
		style.border_width_bottom = 0
		style.set_corner_radius_all(10)
		style.shadow_color = face.darkened(0.55)
		style.shadow_size = 1
		style.shadow_offset = Vector2(0, 8)
		style.expand_margin_bottom = -8.0
		if state_name == "pressed":
			style.bg_color = face.darkened(0.15)
			style.shadow_offset = Vector2(0, 2)
			style.expand_margin_top = -6.0
			style.expand_margin_bottom = -2.0
		elif state_name == "disabled":
			style.bg_color = Color("3a2a5c")
			style.border_color = Color("5a4a80")
			style.shadow_color = Color("20143a")
		key.add_theme_stylebox_override(state_name, style)
	add_child(key)
	return key


func _draw_play() -> void:
	var down := Vector2(0, 5) if play_button.is_pressed() else Vector2.ZERO
	var tint := Color("6b5a8e") if play_button.disabled else Art.WHITE
	var points := PackedVector2Array()
	for p: Vector2 in [Vector2(38, 20), Vector2(38, 64), Vector2(74, 42)]:
		points.append(p + down)
	play_button.draw_colored_polygon(points, tint)


func _draw_step(key: Button, way: float) -> void:
	var middle := Vector2(44, 42) + (Vector2(0, 5) if key.is_pressed() else Vector2.ZERO)
	for shift: float in [-9.0, 9.0]:
		var tip := middle + Vector2(way * (shift + 9.0), 0)
		key.draw_colored_polygon(
			PackedVector2Array([tip, tip + Vector2(-way * 18.0, -15), tip + Vector2(-way * 18.0, 15)]), Art.WHITE
		)


func _picture(at: Vector2, area: Vector2) -> TextureRect:
	var rect := TextureRect.new()
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE  # до размера: иначе он упрётся в исходник
	rect.stretch_mode = TextureRect.STRETCH_SCALE
	rect.position = at
	rect.size = area
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(rect)
	return rect


func _label(
	at: Vector2, area: Vector2, font_size: int, color: Color, align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_CENTER
) -> Label:
	var label := Label.new()
	label.position = at
	label.size = area
	label.horizontal_alignment = align
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)
	return label
