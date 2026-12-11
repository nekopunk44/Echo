extends Button
## «Заново» на экране смерти — маленькая хлопушка: мелом написано, что дубль снимают с начала. Планка подрагивает,
## под пальцем захлопывается.

const Art := preload("res://core/art.gd")
const SLATE := preload("res://assets/menu/props/death_slate.webp")
const STICK := preload("res://assets/menu/props/death_stick.webp")

const SIZE := Vector2(320, 196)
const BOARD := Rect2(0, 42, 320, 150)
const HINGE := Vector2(21, 44)
const CHALK := Color("f2ecff")

var _time := 0.0


func _init() -> void:
	size = SIZE
	pivot_offset = SIZE / 2.0
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	var label := Label.new()
	label.text = "ЗАНОВО"
	label.position = Vector2(88, 60)
	label.size = Vector2(212, 114)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_override("font", Art.BOLD_FONT)
	label.add_theme_font_size_override("font_size", 42)
	label.add_theme_color_override("font_color", CHALK)
	add_child(label)


func tick(delta: float) -> void:
	_time += delta
	scale = Vector2.ONE * (0.96 if is_pressed() else 1.0)
	queue_redraw()


func _draw() -> void:
	draw_texture_rect(SLATE, BOARD, false)
	var middle := Vector2(62, 117)  # стрелка по кругу, мелом
	draw_arc(middle, 20.0, -PI * 0.15, PI * 1.45, 32, CHALK, 7.0, true)
	var tip := middle + Vector2.from_angle(-PI * 0.15) * 20.0
	draw_colored_polygon(
		PackedVector2Array([tip + Vector2(-14, -9), tip + Vector2(10, -8), tip + Vector2(2, 13)]), CHALK
	)
	var open := 0.0 if is_pressed() else -0.13 + 0.012 * sin(_time * 2.6)
	draw_set_transform(HINGE, open, Vector2.ONE)
	draw_texture_rect(STICK, Rect2(-21, -22, 320, 44), false)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
