extends CanvasLayer
## Экран настроек (слой 26, над полкой кассет): открывается из главного меню и с паузы.
## Каждая строка — одна крупная кнопка под палец: название слева, значение справа, касание меняет значение.

signal closed

const Art := preload("res://art.gd")

const ROW_X := 60.0
const ROW_W := 600.0
const ROW_H := 112.0
const ROW_TOP := 330.0
const ROW_STEP := 170.0  # строка и пояснение под ней
const ON_COLOR := Art.CYAN
const OFF_COLOR := Color("8b7ba8")
const HINT_COLOR := Color("b69cff")

var root: Control
var rows := {}  # id → {"button", "value"}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS  # открывается и на паузе
	layer = 26
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	add_child(root)

	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.02, 0.10)  # непрозрачный: под ним может быть меню или арена
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)

	var corner := _label("SETUP", Vector2(40, 48), Vector2(300, 40), 24, Art.WHITE, Art.OSD_FONT)
	corner.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	root.add_child(corner)
	root.add_child(_label("НАСТРОЙКИ", Vector2(0, 150), Vector2(720, 100), 56, Art.YELLOW, Art.BOLD_FONT))

	_add_row("vhs", 0, "ПОМЕХИ VHS", "Сила ряби, сдвига цветов и полос", Settings.cycle_vhs)
	_add_row("shake", 1, "ТРЯСКА ЭКРАНА", "Камера дрожит на крупных событиях", Settings.toggle_shake)
	_add_row("vibration", 2, "ВИБРАЦИЯ", "Отдача в руку: удар, смерть, Цензор", Settings.toggle_vibration)
	_add_row("numbers", 3, "ЦИФРЫ УРОНА", "Числа над врагами при попадании", Settings.toggle_damage_numbers)

	var done := Button.new()
	done.text = "ГОТОВО"
	done.position = Vector2(160, 1050)
	done.size = Vector2(400, 100)
	done.focus_mode = Control.FOCUS_NONE
	done.add_theme_font_override("font", Art.BOLD_FONT)
	done.add_theme_font_size_override("font_size", 30)
	_style_button(done, Art.PINK)
	done.pressed.connect(close)
	root.add_child(done)
	rows["done"] = {"button": done}
	Settings.changed.connect(refresh)


func open() -> void:
	root.visible = true
	refresh()


func close() -> void:
	if not root.visible:
		return
	root.visible = false
	closed.emit()


func is_open() -> bool:
	return root != null and root.visible


## Подписать значения на кнопках по текущим настройкам.
func refresh() -> void:
	if rows.is_empty():
		return
	_set_value("vhs", Settings.VHS_LEVELS[Settings.vhs_level], ON_COLOR if Settings.vhs_level == 0 else Art.YELLOW)
	_set_toggle("shake", Settings.shake)
	_set_toggle("vibration", Settings.vibration)
	_set_toggle("numbers", Settings.damage_numbers)


func _set_toggle(id: String, on: bool) -> void:
	_set_value(id, "ВКЛ" if on else "ВЫКЛ", ON_COLOR if on else OFF_COLOR)


func _set_value(id: String, text: String, color: Color) -> void:
	var value: Label = rows[id]["value"]
	value.text = text
	value.add_theme_color_override("font_color", color)


func _add_row(id: String, index: int, title: String, hint: String, action: Callable) -> void:
	var y := ROW_TOP + index * ROW_STEP
	var button := Button.new()
	button.position = Vector2(ROW_X, y)
	button.size = Vector2(ROW_W, ROW_H)
	button.focus_mode = Control.FOCUS_NONE
	_style_button(button, Color("6b4fa8"))
	button.pressed.connect(action)
	root.add_child(button)

	var name_label := _label(title, Vector2(28, 0), Vector2(360, ROW_H), 28, Art.WHITE, Art.BOLD_FONT)
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.add_child(name_label)
	var value := _label("", Vector2(ROW_W - 228, 0), Vector2(200, ROW_H), 28, ON_COLOR, Art.BOLD_FONT)
	value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	button.add_child(value)
	root.add_child(_label(hint, Vector2(ROW_X, y + ROW_H + 4), Vector2(ROW_W, 40), 20, HINT_COLOR, null))
	rows[id] = {"button": button, "value": value}


func _label(text: String, pos: Vector2, sz: Vector2, font_size: int, color: Color, font: Font) -> Label:
	var label := Label.new()
	label.text = text
	label.position = pos
	label.size = sz
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if font != null:
		label.add_theme_font_override("font", font)
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	return label


func _style_button(button: Button, border: Color) -> void:
	var normal := StyleBoxFlat.new()
	normal.bg_color = Color("1f0f3a")
	normal.border_color = border
	normal.set_border_width_all(3)
	normal.set_corner_radius_all(14)
	var pressed := normal.duplicate()
	pressed.bg_color = Color("3d1d75")
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", pressed)
	button.add_theme_stylebox_override("pressed", pressed)


func _input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if is_open() and key != null and key.pressed and not key.echo and key.keycode == KEY_ESCAPE:
		close()
		get_viewport().set_input_as_handled()
