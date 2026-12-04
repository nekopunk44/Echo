extends CanvasLayer
## Пауза забега (слой 15): круглая кнопка ❚❚ в правом верхнем углу боя и экран паузы с продолжением,
## настройками и выходом в меню. Телефон первым делом: игра сама встаёт на паузу, когда приложение свернули
## или пришёл звонок, а системная «Назад» ведёт по экранам назад, а не закрывает игру посреди забега.
## Пауза не меняет State: забег остаётся в PLAY, останавливается дерево, поэтому «Фокус» и таймеры замирают
## и продолжают с того же места.

const Art := preload("res://core/art.gd")
const SettingsUiScript := preload("res://ui/settings_ui.gd")

const BUTTON_CENTER := Vector2(666, 54)  # правый верхний угол: левый нижний — место большого пальца на стике
const BUTTON_HIT := 88.0
const BUTTON_R := 30.0
const EXIT_CONFIRM_MS := 3000  # столько ждёт второе касание «В МЕНЮ»: забег не должен пропасть от случайного тапа
const BLINK_MS := 600  # значок паузы мигает, как экранное меню видеомагнитофона
const SHOW_TIME := 0.35
const DIM := Color(0.05, 0.02, 0.10, 0.82)
const LILAC := Color("b69cff")
const EXIT_TEXT := "В МЕНЮ"
const EXIT_CONFIRM_TEXT := "ТОЧНО ВЫЙТИ?"
const BUTTONS := [["ПРОДОЛЖИТЬ", 560.0, Art.CYAN], ["НАСТРОЙКИ", 700.0, Art.YELLOW], [EXIT_TEXT, 840.0, LILAC]]

var main
var autopause := true  # пауза при сворачивании; дымовой прогон и снимки выключают: окно на ПК теряет фокус само
var settings_ui
var pause_button: Control
var root: Control
var frame: Control  # вёрстка 720×1280 посреди экрана
var title: Label
var bars: Control
var resume_button: Button
var settings_button: Button
var exit_button: Button
var _exit_label: Label
var _exit_armed_at := -1  # время первого касания «В МЕНЮ», мс; -1 — не взведено
var _opened_at := 0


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
	Sound.play("click")
	root.visible = true
	pause_button.visible = false
	_opened_at = Time.get_ticks_msec()
	_disarm_exit()
	main.player.reset_input()  # отпускание пальца придёт на паузе, и стик залип бы
	main.hud.fire_button.release()
	get_tree().paused = true
	main.vhs.pulse(0.35)
	return true


func resume() -> void:
	if not is_open():
		return
	Sound.play("click")
	settings_ui.close()
	root.visible = false
	get_tree().paused = false
	main.player.reset_input()


## Системная «Назад» Android: закрыть верхний экран, в бою — пауза, в главном меню — шаг назад или выход.
func go_back() -> void:
	if settings_ui.is_open():
		settings_ui.close()
	elif is_open():
		resume()
	elif main.state == main.State.PLAY:
		open()
	elif main.state == main.State.VICTORY:
		if main.finale.is_playing():
			main.finale.skip()
		else:
			main.go_to_menu()
	elif main.state == main.State.MENU:
		_menu_back()


func _menu_back() -> void:
	var menu = main.run_menu
	if menu.shelf != null and menu.shelf.is_open():
		menu.shelf.close()
	elif menu.select_page.visible:
		menu.back_to_title()
	else:
		get_tree().quit()


## Касание кнопки паузы не должно хватать виртуальный стик (player._input).
func button_hit(pos: Vector2) -> bool:
	return pause_button.visible and pos.distance_to(BUTTON_CENTER) <= BUTTON_HIT / 2.0


func _notification(what: int) -> void:
	match what:
		NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT:
			if main != null and autopause:
				open()
		NOTIFICATION_WM_GO_BACK_REQUEST:
			if main != null:
				go_back()


func _input(event: InputEvent) -> void:
	var touch := event as InputEventScreenTouch
	if touch != null and touch.pressed and button_hit(touch.position):
		open()
		get_viewport().set_input_as_handled()
		return
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo or key.keycode != KEY_ESCAPE or settings_ui.is_open():
		return
	if is_open():
		resume()
		get_viewport().set_input_as_handled()
	elif open():
		get_viewport().set_input_as_handled()


## Кнопка паузы видна только в бою; main зовёт это и сам, когда уходит в меню, чтобы не ждать кадра.
func sync_button() -> void:
	pause_button.visible = main.state == main.State.PLAY and not is_open()


func _process(_delta: float) -> void:
	sync_button()
	pause_button.queue_redraw()
	if is_open() and main.state != main.State.PLAY:
		root.visible = false  # забег закрыли в обход паузы (отладочные клавиши): экран не должен остаться висеть
	if not is_open():
		return
	# Реальное время, а не delta: на паузе после хитстопа Engine.time_scale может остаться маленьким.
	var now := Time.get_ticks_msec()
	bars.visible = (now / BLINK_MS) % 2 == 0
	if _exit_armed_at >= 0 and now - _exit_armed_at > EXIT_CONFIRM_MS:
		_disarm_exit()
	# Кнопки выезжают по очереди, как на экране смерти, только быстрее.
	var shown := (now - _opened_at) / 1000.0
	for i in 3:
		var b: Button = [resume_button, settings_button, exit_button][i]
		var k := clampf((shown - i * 0.06) / SHOW_TIME, 0.0, 1.0)
		b.position.x = lerpf(110.0 + (-720.0 if i % 2 == 0 else 720.0), 110.0, 1.0 - pow(1.0 - k, 3.0))


func _on_exit_pressed() -> void:
	if _exit_armed_at < 0:
		_exit_armed_at = Time.get_ticks_msec()
		_exit_label.text = EXIT_CONFIRM_TEXT
		_exit_label.add_theme_color_override("font_color", Art.PINK)
		return
	_disarm_exit()
	settings_ui.close()
	root.visible = false
	main.cassettes.sync_kills(main.genre, main.kills)  # убийства брошенного забега тоже идут в статистику кассеты
	main.go_to_menu()


func _disarm_exit() -> void:
	_exit_armed_at = -1
	_exit_label.text = EXIT_TEXT
	_exit_label.add_theme_color_override("font_color", Art.WHITE)


func _build_pause_button() -> void:
	pause_button = Control.new()
	pause_button.mouse_filter = Control.MOUSE_FILTER_IGNORE  # касание ловит _input: работает и вторым пальцем
	pause_button.position = BUTTON_CENTER - Vector2.ONE * BUTTON_HIT / 2.0
	pause_button.size = Vector2.ONE * BUTTON_HIT
	pause_button.visible = false
	pause_button.draw.connect(_draw_pause_button)
	add_child(pause_button)


func _draw_pause_button() -> void:
	var c := pause_button.size / 2.0
	pause_button.draw_circle(c, BUTTON_R + 6.0, Color(LILAC, 0.12))
	pause_button.draw_circle(c, BUTTON_R, Color(0.06, 0.03, 0.12, 0.9))
	pause_button.draw_arc(c, BUTTON_R - 2.0, 0.0, TAU, 40, LILAC, 3.0, true)
	for dx in [-8.0, 8.0]:
		pause_button.draw_rect(Rect2(c + Vector2(dx - 4.0, -11.0), Vector2(8, 22)), Art.WHITE)


func _build_screen() -> void:
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	add_child(root)
	var dim := ColorRect.new()
	dim.color = DIM  # полупрозрачный: замершая арена видна, как стоп-кадр на кассете
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)  # перехватывает касания: под паузой ничего не нажимается
	frame = Art.frame(root)

	bars = Control.new()
	bars.position = Vector2(150, 322)
	bars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for i in 2:
		var rect := ColorRect.new()
		rect.position = Vector2(i * 42.0, 0)
		rect.size = Vector2(22, 64)
		rect.color = Art.YELLOW
		rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bars.add_child(rect)
	frame.add_child(bars)
	title = Label.new()
	title.text = "PAUSE"
	title.position = Vector2(254, 300)
	title.size = Vector2(400, 110)
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	title.add_theme_font_override("font", Art.OSD_FONT)
	title.add_theme_font_size_override("font_size", 64)
	title.add_theme_color_override("font_color", Art.WHITE)
	frame.add_child(title)

	resume_button = _big_button(0)
	resume_button.pressed.connect(resume)
	settings_button = _big_button(1)
	settings_button.pressed.connect(
		func():
			Sound.play("click")
			settings_ui.open()
	)
	exit_button = _big_button(2)
	exit_button.pressed.connect(_on_exit_pressed)
	_exit_label = exit_button.get_child(1)


func _big_button(index: int) -> Button:
	var def: Array = BUTTONS[index]
	var color: Color = def[2]
	var button := Button.new()
	button.position = Vector2(110, def[1])
	button.size = Vector2(500, 108)
	button.focus_mode = Control.FOCUS_NONE
	for state_name in ["normal", "hover", "pressed"]:
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color("1f0f3a") if state_name == "normal" else Color("2c1650")
		sb.border_color = color
		sb.set_border_width_all(4)
		sb.set_corner_radius_all(20)
		sb.shadow_color = Color(color, 0.35)
		sb.shadow_size = 14
		button.add_theme_stylebox_override(state_name, sb)
	var icon := Control.new()
	icon.position = Vector2(34, 26)
	icon.size = Vector2(56, 56)
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	icon.draw.connect(_draw_icon.bind(icon, index, color))
	button.add_child(icon)
	var label := Label.new()
	label.text = def[0]
	label.position = Vector2(100, 0)
	label.size = Vector2(300, 108)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_override("font", Art.BOLD_FONT)
	label.add_theme_font_size_override("font_size", 34)
	label.add_theme_color_override("font_color", Art.WHITE)
	button.add_child(label)
	frame.add_child(button)
	return button


## Значки рисуются линиями: ▶ — продолжить, шестерёнка — настройки, домик — в меню.
func _draw_icon(icon: Control, index: int, color: Color) -> void:
	var c := icon.size / 2.0
	match index:
		0:
			icon.draw_colored_polygon(PackedVector2Array([Vector2(12, 4), Vector2(50, 28), Vector2(12, 52)]), color)
		1:
			for i in 8:
				var a := i * TAU / 8.0
				icon.draw_set_transform(c, a, Vector2.ONE)
				icon.draw_rect(Rect2(-6, -26, 12, 12), color)
			icon.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			icon.draw_circle(c, 17.0, color)
			icon.draw_circle(c, 7.0, Color("1f0f3a"))
		_:
			icon.draw_colored_polygon(PackedVector2Array([Vector2(28, 6), Vector2(54, 28), Vector2(2, 28)]), color)
			icon.draw_rect(Rect2(10, 28, 36, 24), color)
			icon.draw_rect(Rect2(23, 36, 10, 16), Color("1f0f3a"))
