extends Button
## Кнопка-предмет: вместо рамки — рисунок. Может вращаться (шестерёнка настроек) или мигать, как световой короб.

const Art := preload("res://core/art.gd")

var spin := 0.0  # рад/с
var flicker := 0.0  # насколько проседает свет короба
var _picture: Texture2D
var _draw_size: Vector2
var _time := 0.0


## area — где ловится палец, draw_size — размер рисунка (он может быть больше: зубцы шестерёнки).
func _init(picture: Texture2D, area: Vector2, draw_size: Vector2) -> void:
	_picture = picture
	_draw_size = draw_size
	size = area
	pivot_offset = area / 2.0
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	button_down.connect(func(): scale = Vector2.ONE * 0.92)
	button_up.connect(func(): scale = Vector2.ONE)
	pressed.connect(Sound.play.bind("click"))


func _process(delta: float) -> void:
	if is_visible_in_tree():
		_time += delta * (6.0 if button_pressed or is_pressed() else 1.0)
		queue_redraw()


func _draw() -> void:
	var dip := 1.0 - flicker * (1.0 if sin(_time * 41.0) * sin(_time * 2.3) > 0.82 else 0.0)
	draw_set_transform(size / 2.0, _time * spin, Vector2.ONE)
	draw_texture_rect(_picture, Rect2(-_draw_size / 2.0, _draw_size), false, Color(dip, dip, dip))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
