extends CanvasLayer
## Пауза забега (слой 15): кнопка ❚❚ в бою, экран «PAUSE» с продолжением, настройками и выходом в меню.
## Телефон первым делом: игра сама встаёт на паузу, когда приложение свернули или пришёл звонок,
## а системная «Назад» ведёт по экранам назад, а не закрывает игру посреди забега.

const Art := preload("res://art.gd")
const SettingsUiScript := preload("res://settings_ui.gd")

const BUTTON_POS := Vector2(30, 1066)  # левый нижний угол, напротив «Фокуса»: верх занят REC, уровнем и жетонами
const BUTTON_SIZE := Vector2(88, 88)
const EXIT_CONFIRM_MS := 3000  # столько ждёт второе касание «В МЕНЮ»: забег не должен пропасть от случайного тапа
const BLINK_MS := 600  # «PAUSE» мигает, как экранное меню видеомагнитофона
const DIM := Color(0.05, 0.02, 0.10, 0.82)
const EXIT_TEXT := "В МЕНЮ"
const EXIT_CONFIRM_TEXT := "ВЫЙТИ? ЗАБЕГ ПРОПАДЁТ"

var main
var settings_ui
var pause_button: Button
var root: Control
var title: Label
var bars: Control
var timecode: Label
var resume_button: Button
var settings_button: Button
var exit_button: Button
var _exit_armed_at := -1  # время первого касания «В МЕНЮ», мс; -1 — не взведено


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 15  # над HUD и выбором плёнки, под главным меню (20)
	get_tree().quit_on_go_back = false  # «Назад» обрабатывает go_back(), выход из игры — только из главного меню
	settings_ui = SettingsUiScript.new()
	add_child(settings_ui)
	main.run_menu.settings_requested.connect(settings_ui.open)
	_build_pause_button()
	_build_screen()


func is_open() -> bool:
	return root.visible


## Поставить забег на паузу. Работает только в самом бою: на выборе плёнки и экранах смерти мир и так стоит.
func open() -> bool:
	if main.state != main.State.PLAY or is_open():
		return false
	root.visible = true
	pause_button.visible = false
	_disarm_exit()
	main.player.reset_input()  # отпускание пальца придёт на паузе, и стик залип бы
	get_tree().paused = true
	main.vhs.pulse(0.35)
	timecode.text = "ДУБЛЬ %02d · %s" % [main.take, _clock(main.take_time)]
	return true


func resume() -> void:
	if not is_open():
		return
	settings_ui.close()
	root.visible = false
	get_tree().paused = false
	main.player.reset_input()


## Системная «Назад» Android: закрыть верхний экран, в бою — пауза, в главном меню — выход из игры.
func go_back() -> void:
	if settings_ui.is_open():
		settings_ui.close()
	elif is_open():
		resume()
	elif main.state == main.State.PLAY:
		open()
	elif main.state == main.State.MENU:
		if main.run_menu.shelf.is_open():
			main.run_menu.shelf.close()
		else:
			get_tree().quit()
	elif main.state == main.State.DEAD and not main.rewind.beat and main.hud.eject_root.visible:
		main._on_menu_requested()


## Касание кнопки паузы не должно хватать виртуальный стик (player._input).
func button_hit(pos: Vector2) -> bool:
	return pause_button.visible and pause_button.get_global_rect().has_point(pos)


func _notification(what: int) -> void:
	match what:
		NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT:
			if main != null:
				open()
		NOTIFICATION_WM_GO_BACK_REQUEST:
			if main != null:
				go_back()


func _input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo or key.keycode != KEY_ESCAPE or settings_ui.is_open():
		return
	if is_open():
		resume()
		get_viewport().set_input_as_handled()
	elif open():
		get_viewport().set_input_as_handled()


func _process(_delta: float) -> void:
	pause_button.visible = main.state == main.State.PLAY and not is_open()
	if is_open() and main.state != main.State.PLAY:
		root.visible = false  # забег закрыли в обход паузы (отладочные клавиши): экран не должен остаться висеть
	if not is_open():
		return
	# Реальное время, а не delta: на паузе после хитстопа Engine.time_scale может остаться маленьким.
	var now := Time.get_ticks_msec()
	bars.visible = (now / BLINK_MS) % 2 == 0
	if _exit_armed_at >= 0 and now - _exit_armed_at > EXIT_CONFIRM_MS:
		_disarm_exit()


func _on_exit_pressed() -> void:
	if _exit_armed_at < 0:
		_exit_armed_at = Time.get_ticks_msec()
		exit_button.text = EXIT_CONFIRM_TEXT
		exit_button.add_theme_color_override("font_color", Art.PINK)
		return
	_disarm_exit()
	settings_ui.close()
	root.visible = false
	main.cassettes.sync_kills(main.genre, main.kills)  # убийства брошенного забега тоже идут в статистику кассеты
	main._on_menu_requested()


func _disarm_exit() -> void:
	_exit_armed_at = -1
	exit_button.text = EXIT_TEXT
	exit_button.remove_theme_color_override("font_color")


func _clock(seconds: float) -> String:
	var s := int(seconds)
	return "%02d:%02d" % [s / 60, s % 60]


func _build_pause_button() -> void:
	pause_button = Button.new()
	pause_button.position = BUTTON_POS
	pause_button.size = BUTTON_SIZE
	pause_button.focus_mode = Control.FOCUS_NONE
	pause_button.visible = false
	_style_button(pause_button, Art.CYAN, 2)
	pause_button.add_child(_pause_bars(Vector2(26, 24), Vector2(12, 40), 12.0, Art.WHITE))
	pause_button.pressed.connect(open)
	add_child(pause_button)


func _build_screen() -> void:
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	add_child(root)
	var dim := ColorRect.new()
	dim.color = DIM  # полупрозрачный: замершая арена видна, как стоп-кадр на кассете
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)  # перехватывает касания: под паузой ничего не нажимается

	bars = _pause_bars(Vector2(140, 322), Vector2(22, 64), 20.0, Art.WHITE)
	root.add_child(bars)
	title = _label("PAUSE", Vector2(254, 300), Vector2(400, 110), 64, Art.WHITE, Art.OSD_FONT)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	root.add_child(title)
	timecode = _label("", Vector2(0, 420), Vector2(720, 50), 24, Art.CYAN, Art.OSD_FONT)
	root.add_child(timecode)

	resume_button = _big_button("ПРОДОЛЖИТЬ", 560, Art.CYAN)
	resume_button.pressed.connect(resume)
	settings_button = _big_button("НАСТРОЙКИ", 700, Art.YELLOW)
	settings_button.pressed.connect(settings_ui.open)
	exit_button = _big_button(EXIT_TEXT, 840, Art.PINK)
	exit_button.pressed.connect(_on_exit_pressed)


func _big_button(text: String, y: float, border: Color) -> Button:
	var button := Button.new()
	button.text = text
	button.position = Vector2(110, y)
	button.size = Vector2(500, 104)
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_override("font", Art.BOLD_FONT)
	button.add_theme_font_size_override("font_size", 28)
	_style_button(button, border, 3)
	root.add_child(button)
	return button


## Значок «❚❚» из двух полос: в пиксельном шрифте плеера такого символа нет.
func _pause_bars(pos: Vector2, bar: Vector2, gap: float, color: Color) -> Control:
	var holder := Control.new()
	holder.position = pos
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for i in 2:
		var rect := ColorRect.new()
		rect.position = Vector2(i * (bar.x + gap), 0)
		rect.size = bar
		rect.color = color
		rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		holder.add_child(rect)
	return holder


func _label(text: String, pos: Vector2, sz: Vector2, font_size: int, color: Color, font: Font) -> Label:
	var label := Label.new()
	label.text = text
	label.position = pos
	label.size = sz
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_override("font", font)
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	return label


func _style_button(button: Button, border: Color, width: int) -> void:
	var normal := StyleBoxFlat.new()
	normal.bg_color = Color("1f0f3a")
	normal.border_color = border
	normal.set_border_width_all(width)
	normal.set_corner_radius_all(14)
	var pressed := normal.duplicate()
	pressed.bg_color = Color("3d1d75")
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", pressed)
	button.add_theme_stylebox_override("pressed", pressed)
