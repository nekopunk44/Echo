extends CanvasLayer
## Экран настроек (слой 26, над полкой кассет) — пульт проекционной, который опускается сверху на проводах. Сквозь
## затемнение видно то, что под ним: проекционную или застывший бой. Громкость — движки со стрелочными приборами,
## помехи — ручка, остальное — рубильники с лампами. На телевизоре испытательная таблица: она сразу показывает, что
## изменилось. Рисунок пульта — tools/art/settings_props.py, места на нём — константы здесь.

signal closed

const Art := preload("res://core/art.gd")
const FaderScript := preload("res://ui/settings_fader.gd")
const LeverScript := preload("res://ui/settings_lever.gd")
const KnobScript := preload("res://ui/settings_knob.gd")
const TvScript := preload("res://ui/settings_tv.gd")
const DONE := preload("res://assets/menu/props/settings_done.webp")
const PANEL := "res://assets/menu/props/settings_panel.webp"

const PANEL_SIZE := Vector2(692, 1190)
const PANEL_AT := Vector2(14, 56)
const TV_AT := Vector2(40, 138)
const KNOB_AT := Vector2(484, 122)
const FADERS := [["music", "Music", Vector2(42, 456)], ["sfx", "Sfx", Vector2(42, 611)]]
const LEVERS := ["shake", "vibration", "numbers"]
const LEVER_AT := Vector2(24, 772)
const LEVER_STEP := 218.0
const DONE_AT := Vector2(126, 1050)
const DONE_SIZE := Vector2(440, 98)
const BG := Color(0.05, 0.02, 0.10, 0.78)
const INK := Color("120a26")
const CABLES := [[92.0, Color("00a8c0")], [600.0, Color("d3176c")]]
const DROP := 0.46
const RISE := 0.20
const RATTLE_TIME := 0.45

var root: Control
var frame: Control  # вёрстка 720×1280 посреди экрана
var rows := {}  # id → {"button"}
var done_button: Button
var _dim: ColorRect
var _panel: TextureRect
var _tv
var _is_open := false
var _shown := 0.0  # 0 — пульт за верхним краем, 1 — на месте
var _rattle := 0.0
var _last_usec := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS  # открывается и на паузе
	layer = 26
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	add_child(root)
	_dim = ColorRect.new()
	_dim.color = BG
	_dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(_dim)
	frame = Art.frame(root)
	_panel = TextureRect.new()
	_panel.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_panel.stretch_mode = TextureRect.STRETCH_SCALE
	_panel.size = PANEL_SIZE
	_panel.pivot_offset = Vector2(PANEL_SIZE.x / 2.0, 0)
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(_panel)
	var cables := Control.new()
	cables.show_behind_parent = true
	cables.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cables.draw.connect(_draw_cables.bind(cables))
	_panel.add_child(cables)
	_tv = TvScript.new()
	_tv.position = TV_AT
	_panel.add_child(_tv)
	for def: Array in FADERS:
		var fader := FaderScript.new(def[1], Settings.VOLUME_STEPS)
		fader.moved.connect(_on_fader.bind(def[0]))
		_place(def[0], fader, def[2])
	var knob := KnobScript.new()
	knob.pressed.connect(_on_press.bind("vhs", Settings.cycle_vhs))
	_place("vhs", knob, KNOB_AT)
	var actions := [Settings.toggle_shake, Settings.toggle_vibration, Settings.toggle_damage_numbers]
	for i in LEVERS.size():
		var lever := LeverScript.new()
		lever.pressed.connect(_on_press.bind(LEVERS[i], actions[i]))
		_place(LEVERS[i], lever, LEVER_AT + Vector2(LEVER_STEP * i, 0))
	done_button = Button.new()
	done_button.size = DONE_SIZE
	done_button.focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		done_button.add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	done_button.draw.connect(_draw_done)
	done_button.pressed.connect(close)
	_place("done", done_button, DONE_AT)
	Settings.changed.connect(refresh)


func _place(id: String, button: Button, at: Vector2) -> void:
	button.position = at
	_panel.add_child(button)
	rows[id] = {"button": button}


func open() -> void:
	if _is_open:
		return
	_is_open = true
	_panel.texture = load(PANEL)  # большая картинка: в памяти, только пока экран открыт
	root.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_ENABLED
	_shown = 0.0
	_rattle = 0.0
	_last_usec = Time.get_ticks_usec()
	refresh()
	rows["music"]["button"].snap(Settings.music_volume)
	rows["sfx"]["button"].snap(Settings.sfx_volume)
	rows["vhs"]["button"].snap(_knob_place())
	for id: String in LEVERS:
		rows[id]["button"].snap(_switch_on(id))
	_tv.turn_on()
	_layout()
	root.visible = true
	Sound.play("switch")


## Закрыт экран сразу, а пульт ещё мгновение уезжает вверх и касаний уже не ловит.
func close() -> void:
	if not _is_open:
		return
	Sound.play("click")
	_is_open = false
	root.mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_DISABLED
	closed.emit()


func is_open() -> bool:
	return _is_open


## Ручки встают туда, где настройки: их могли перечитать из файла.
func refresh() -> void:
	rows["music"]["button"].level = Settings.music_volume
	rows["sfx"]["button"].level = Settings.sfx_volume
	rows["vhs"]["button"].place = _knob_place()
	for id: String in LEVERS:
		rows[id]["button"].is_on = _switch_on(id)


func _process(_delta: float) -> void:
	if not root.visible:
		return
	# Настоящее время, а не delta: на паузе после хитстопа Engine.time_scale может остаться маленьким.
	var now := Time.get_ticks_usec()
	var delta := minf((now - _last_usec) / 1000000.0, 0.05)
	_last_usec = now
	_shown = clampf(_shown + (delta / DROP if _is_open else -delta / RISE), 0.0, 1.0)
	_rattle = maxf(0.0, _rattle - delta / RATTLE_TIME)
	if not _is_open and _shown <= 0.0:
		root.visible = false
		_panel.texture = null
		return
	for id: String in rows:
		if id != "done":
			rows[id]["button"].tick(delta)
	_tv.tick(delta)
	done_button.queue_redraw()
	_layout()


## Пульт падает сверху, чуть проседает на проводах и качается; от вибрации мелко дрожит.
func _layout() -> void:
	var k := _shown
	if _is_open:
		k = 1.0 + 2.2 * pow(_shown - 1.0, 3.0) + 1.2 * pow(_shown - 1.0, 2.0)
	var away := PANEL_SIZE.y + PANEL_AT.y + frame.global_position.y + 80.0
	var buzz := Vector2(sin(_last_usec / 5300.0), cos(_last_usec / 4100.0)) * 5.0 * _rattle
	_panel.position = PANEL_AT + Vector2(0, -away * (1.0 - k)) + buzz
	_panel.rotation = 0.020 * sin(_shown * 9.0) * (1.0 - _shown) if _is_open else 0.0
	_dim.modulate.a = clampf(_shown * 2.0, 0.0, 1.0)


func _on_fader(level: int, id: String) -> void:
	if id == "music":
		Settings.set_music(level)
		Sound.play("click")
	else:
		Settings.set_sfx(level)  # щелчок уже на новой громкости


func _on_press(id: String, action: Callable) -> void:
	action.call()
	Sound.play("switch")
	_tv.show_change(id)
	if id == "vibration" and Settings.vibration:
		_rattle = 1.0


## Вправо — сильнее: полные помехи у правой отметки.
func _knob_place() -> int:
	return Settings.VHS_STRENGTH.size() - 1 - Settings.vhs_level


func _switch_on(id: String) -> bool:
	match id:
		"shake":
			return Settings.shake
		"vibration":
			return Settings.vibration
	return Settings.damage_numbers


## Провода уходят вверх за край экрана, каким бы высоким он ни был.
func _draw_cables(cables: Control) -> void:
	for cable: Array in CABLES:
		for part: Array in [[26.0, INK], [16.0, cable[1]]]:
			cables.draw_line(Vector2(cable[0], 24), Vector2(cable[0], -1600), part[1], part[0])
		cables.draw_line(Vector2(cable[0] - 4, 24), Vector2(cable[0] - 4, -1600), Color(1, 1, 1, 0.35), 3.0)


func _draw_done() -> void:
	var down := 6.0 if done_button.is_pressed() else 0.0
	done_button.draw_texture_rect(DONE, Rect2(Vector2(0, down), DONE_SIZE), false)


func _input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if is_open() and key != null and key.pressed and not key.echo and key.keycode == KEY_ESCAPE:
		close()
		get_viewport().set_input_as_handled()
