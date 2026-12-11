extends Button
## Клавиша магнитофона паузы: картинка, надпись и значок; при нажатии проседает вместе с ними.

const Art := preload("res://core/art.gd")
const COG := preload("res://assets/menu/props/cog.webp")
const INK := Color("120a26")
const DOWN := 7.0
const LIP := 12.0  # нижняя грань клавиши: надпись стоит посередине верхней

var face: Texture2D
var icon_name := ""
var label: Label
var _icon_x := 0.0


## icon_at — середина значка слева; надпись занимает остаток клавиши правее него.
func _init(text_line: String, area: Rect2, font_size: int, picture: Texture2D, icon_id: String, icon_at: float) -> void:
	face = picture
	icon_name = icon_id
	_icon_x = icon_at
	position = area.position
	size = area.size
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	label = Label.new()
	label.text = text_line
	label.position = Vector2(icon_at + 26.0, 0)
	label.size = Vector2(area.size.x - icon_at - 38.0, area.size.y - LIP)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_override("font", Art.BOLD_FONT)
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", Art.WHITE)
	label.add_theme_color_override("font_outline_color", Color(INK, 0.55))
	label.add_theme_constant_override("outline_size", 6)
	add_child(label)


func tick() -> void:
	label.position.y = sunk()
	queue_redraw()


func sunk() -> float:
	return DOWN if is_pressed() else 0.0


func _draw() -> void:
	draw_texture_rect(face, Rect2(Vector2(0, sunk()), size), false)
	var middle := Vector2(_icon_x, (size.y - LIP) / 2.0 + 1.0 + sunk())
	match icon_name:
		"play":
			_shape(middle, [Vector2(-21, -28), Vector2(25, 0), Vector2(-21, 28)])
		"cog":
			draw_set_transform(middle, Time.get_ticks_msec() / 2500.0, Vector2.ONE)
			draw_texture_rect(COG, Rect2(-28, -28, 56, 56), false)
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		"eject":  # треугольник над чертой
			_shape(middle, [Vector2(0, -21), Vector2(23, 4), Vector2(-23, 4)])
			draw_rect(Rect2(middle + Vector2(-23, 11), Vector2(46, 9)), Art.WHITE)


func _shape(at: Vector2, points: Array) -> void:
	var place := PackedVector2Array()
	for point: Vector2 in points:
		place.append(at + point)
	draw_colored_polygon(place, Art.WHITE)
