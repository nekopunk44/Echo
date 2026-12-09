extends Control
## Промежуток между кадрами плёнки: чёрная полоса с рядом перфорации и скруглёнными углами соседних кадров. Проезжает
## по экрану, когда меню перелистывает страницу (run_menu.gd).

const HEIGHT := 84.0
const ROUND := 46.0
const INK := Color("07030e")
const HOLE := Color("d9cfe8")


func _init() -> void:
	visible = false
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	anchor_right = 1.0
	offset_bottom = HEIGHT


func _draw() -> void:
	draw_rect(Rect2(0, 0, size.x, HEIGHT), INK)
	for edge: Array in [[0.0, 1.0], [size.x, -1.0]]:
		for side: Array in [[0.0, -1.0], [HEIGHT, 1.0]]:
			draw_colored_polygon(_corner(Vector2(edge[0], side[0]), Vector2(edge[1], side[1])), INK)
	var step := 60.0
	for i in ceili(size.x / step) + 1:
		draw_rect(Rect2(i * step - 18.0, HEIGHT / 2.0 - 13.0, 36.0, 26.0), HOLE)


## Уголок между прямым краем и дугой кадра.
func _corner(at: Vector2, way: Vector2) -> PackedVector2Array:
	var points := PackedVector2Array([at])
	for i in 9:
		var a := i / 8.0 * PI / 2.0
		points.append(at + way * (Vector2.ONE - Vector2(sin(a), cos(a))) * ROUND)
	return points
