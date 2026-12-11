extends Button
## Ручка помех на пульте настроек: три положения, поворачивается касанием на следующее. Чем дальше вправо, тем
## сильнее рябь; значки у отметок показывают то же самое снегом.

const Art := preload("res://core/art.gd")
const KNOB := preload("res://assets/menu/props/settings_knob.webp")

const SIZE := Vector2(184, 306)
const AXIS := Vector2(92, 188)
const KNOB_SIZE := 140.0
const TURN := 0.95  # угол между положениями

var place := 0
var _angle := 0.0
var _speed := 0.0


func _init() -> void:
	size = SIZE
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())


func snap(to: int) -> void:
	place = to
	_angle = _target()
	_speed = 0.0


func tick(delta: float) -> void:
	var step := minf(delta, 0.033)
	_speed += (_target() - _angle) * 520.0 * step
	_speed *= exp(-step * 26.0)
	_angle += _speed * step
	queue_redraw()


func _target() -> float:
	return (place - 1) * TURN


func _draw() -> void:
	draw_circle(AXIS + Vector2(7, 11), KNOB_SIZE * 0.46, Color(0.05, 0.02, 0.1, 0.4))
	draw_set_transform(AXIS, _angle, Vector2.ONE * (0.96 if is_pressed() else 1.0))
	draw_texture_rect(KNOB, Rect2(-Vector2.ONE * KNOB_SIZE / 2.0, Vector2.ONE * KNOB_SIZE), false)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# Огонёк у выбранной отметки.
	var way := Vector2.from_angle((place - 1) * TURN - PI / 2.0)
	draw_line(AXIS + way * 76.0, AXIS + way * 90.0, Color("ffd0e4"), 8.0)
	draw_circle(AXIS + way * 83.0, 15.0, Color(Art.PINK, 0.35))
