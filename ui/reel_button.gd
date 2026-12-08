extends Button
## «Бесконечный режим» — бобина, которая крутится без остановки, со знаком бесконечности посередине.
## Пока кампания не пройдена, бобина стоит, заклеенная лентой с замком.

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const REEL := preload("res://assets/menu/props/reel.webp")
const SEAL := preload("res://assets/menu/props/seal.webp")

const SIZE := Vector2(212, 232)
const MIDDLE := Vector2(106, 96)
const RADIUS := 96.0
const SPIN := 0.7  # рад/с
const LILAC := Color("b69cff")
const INK := Color("120a26")
const STEPS := 48

var _tag: Label
var _plate: Panel
var _time := 0.0
var _angle := 0.0


func _init() -> void:
	size = SIZE
	pivot_offset = MIDDLE
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	button_down.connect(func(): scale = Vector2.ONE * 0.95)
	button_up.connect(func(): scale = Vector2.ONE)
	_plate = Panel.new()
	_plate.position = Vector2(0, 182)
	_plate.size = Vector2(212, 46)
	_plate.pivot_offset = Vector2(106, 23)
	_plate.rotation = -0.02
	_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_plate)
	_tag = Label.new()
	_tag.size = _plate.size
	_tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_tag.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_tag.add_theme_font_override("font", Art.BOLD_FONT)
	_tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_plate.add_child(_tag)


func set_open(is_open: bool) -> void:
	disabled = not is_open
	_tag.text = "БЕСКОНЕЧНЫЙ" if is_open else "после кампании"
	_tag.add_theme_font_size_override("font_size", 25 if is_open else 22)
	_tag.add_theme_color_override("font_color", Art.WHITE if is_open else Color("b8a6e0"))
	var style := StyleBoxFlat.new()
	style.bg_color = INK
	style.border_color = LILAC if is_open else Color("6b4fa8")
	style.set_border_width_all(4)
	style.set_corner_radius_all(6)
	_plate.add_theme_stylebox_override("panel", style)
	queue_redraw()


func _process(delta: float) -> void:
	if disabled or not is_visible_in_tree():
		return
	_time += delta
	_angle = fposmod(_angle + SPIN * delta, TAU)
	queue_redraw()


func _draw() -> void:
	var light := Color(0.42, 0.38, 0.56) if disabled else Color.WHITE
	if not disabled:
		FxKit.glow(self, MIDDLE, 150.0, Color(LILAC, 0.32 + 0.08 * sin(_time * 2.0)))
	draw_set_transform(MIDDLE, _angle, Vector2.ONE)
	draw_texture_rect(REEL, Rect2(-Vector2.ONE * RADIUS, Vector2.ONE * RADIUS * 2.0), false, light)
	draw_set_transform(MIDDLE, 0.0, Vector2.ONE)
	if disabled:
		draw_texture_rect(SEAL, Rect2(-112, -40, 224, 76), false)
	else:
		_draw_sign()
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Восьмёрка на втулке, по которой бежит огонёк.
func _draw_sign() -> void:
	draw_circle(Vector2.ZERO, 44.0, INK)
	draw_arc(Vector2.ZERO, 42.0, 0.0, TAU, 48, LILAC, 4.0, true)
	var line := PackedVector2Array()
	for i in STEPS + 1:
		line.append(_eight(float(i) / STEPS))
	draw_polyline(line, Color(Art.CYAN, 0.35), 13.0, true)
	draw_polyline(line, Art.WHITE, 6.0, true)
	for i in 7:
		var k := 1.0 - i / 7.0
		draw_circle(_eight(fposmod(_time * 0.45 - i * 0.014, 1.0)), 6.5 * k, Color(Art.PINK, k))


func _eight(k: float) -> Vector2:
	var a := k * TAU
	return Vector2(30.0 * sin(a), 27.0 * sin(a) * cos(a))
