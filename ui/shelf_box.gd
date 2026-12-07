extends Button
## Коробка кассеты на полке: афиша спереди, торец цвета жанра, блик на пластике и тень на доске.

const Art := preload("res://core/art.gd")
const SIZE := Vector2(372, 643)
const DEPTH := 30.0  # ширина видимого торца
const INK := Color("120a26")
const PAPER := Color("3a2358")

var picture: Texture2D:
	set(value):
		picture = value
		queue_redraw()
var color := Color.WHITE
var is_locked := false
var turned := 0.0:  # место в ряду: 0 — в середине, минус — слева; торец виден со стороны середины
	set(value):
		turned = value
		queue_redraw()


func _ready() -> void:
	size = SIZE
	pivot_offset = Vector2(SIZE.x / 2.0, SIZE.y)
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())


func _draw() -> void:
	var side := -1.0 if turned > 0.25 else 1.0
	var edge := SIZE.x if side > 0.0 else 0.0
	draw_set_transform(Vector2(SIZE.x / 2.0, SIZE.y + 2.0), 0.0, Vector2(1.0, 0.07))
	draw_circle(Vector2(side * 14.0, 0.0), SIZE.x * 0.60, Color(0, 0, 0, 0.5))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var spine := PackedVector2Array(
		[
			Vector2(edge, 0),
			Vector2(edge + side * DEPTH, 16),
			Vector2(edge + side * DEPTH, SIZE.y - 9.0),
			Vector2(edge, SIZE.y)
		]
	)
	var tone := PAPER if is_locked else color
	draw_colored_polygon(spine, tone.darkened(0.45))
	draw_polyline(spine, INK, 5.0, true)
	var front := Rect2(Vector2.ZERO, SIZE)
	if is_locked or picture == null:
		_draw_wrapped(front)
	else:
		draw_texture_rect(picture, front, false)
	# Блик на пластике съезжает, когда коробку двигают.
	var shine := SIZE.x * (0.62 - turned * 0.5)
	for band: Array in [[0.0, 58.0, 0.10], [76.0, 20.0, 0.07]]:
		var x: float = shine + band[0]
		var points := PackedVector2Array()
		for corner: Vector2 in [
			Vector2(x + 120.0, 0),
			Vector2(x + 120.0 + band[1], 0),
			Vector2(x + band[1] - 90.0, SIZE.y),
			Vector2(x - 90.0, SIZE.y)
		]:
			points.append(Vector2(clampf(corner.x, 0.0, SIZE.x), corner.y))
		if points[1].x - points[0].x > 1.0 and points[2].x - points[3].x > 1.0:
			draw_colored_polygon(points, Color(1, 1, 1, band[2]))
	draw_rect(front, INK, false, 6.0)
	draw_rect(front.grow(-5.0), Color(1, 1, 1, 0.16), false, 2.0)


## Неизвестная кассета завёрнута в бумагу и перевязана.
func _draw_wrapped(front: Rect2) -> void:
	draw_rect(front, PAPER)
	for i in 9:
		draw_line(Vector2(0, 40 + i * 76), Vector2(SIZE.x, 12 + i * 76), Color(1, 1, 1, 0.035), 22.0)
	draw_rect(Rect2(SIZE.x * 0.5 - 9.0, 0, 18, SIZE.y), Color("7a5aa8"))
	draw_rect(Rect2(0, SIZE.y * 0.66, SIZE.x, 18), Color("7a5aa8"))
	draw_circle(Vector2(SIZE.x / 2.0, SIZE.y * 0.36), 92.0, INK)
	var font: Font = Art.OSD_FONT
	draw_string(font, Vector2(0, SIZE.y * 0.36 + 52.0), "?", HORIZONTAL_ALIGNMENT_CENTER, SIZE.x, 104, Color("8a74b4"))
