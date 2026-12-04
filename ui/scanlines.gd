extends Control
## Строки развёртки и виньетка поверх экранов интерфейса: VHS-шейдер стоит под HUD и меню их не задевает.
## Рисуется один раз, без перерисовки в кадре.

const LINE_STEP := 4
const LINE_ALPHA := 0.07
const VIGNETTE := Color(0.02, 0.0, 0.05, 0.55)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _draw() -> void:
	var w := size.x
	var h := size.y
	for y in range(0, int(h), LINE_STEP):
		draw_rect(Rect2(0, y, w, 1), Color(0, 0, 0, LINE_ALPHA))
	# Края темнее центра: взгляд собирается на середине кадра, как в видоискателе.
	var clear := Color(VIGNETTE, 0.0)
	var edge := 110.0
	draw_polygon(
		PackedVector2Array([Vector2(0, 0), Vector2(edge, 0), Vector2(edge, h), Vector2(0, h)]),
		PackedColorArray([VIGNETTE, clear, clear, VIGNETTE])
	)
	draw_polygon(
		PackedVector2Array([Vector2(w - edge, 0), Vector2(w, 0), Vector2(w, h), Vector2(w - edge, h)]),
		PackedColorArray([clear, VIGNETTE, VIGNETTE, clear])
	)
	draw_polygon(
		PackedVector2Array([Vector2(0, 0), Vector2(w, 0), Vector2(w, edge), Vector2(0, edge)]),
		PackedColorArray([VIGNETTE, VIGNETTE, clear, clear])
	)
	draw_polygon(
		PackedVector2Array([Vector2(0, h - edge), Vector2(w, h - edge), Vector2(w, h), Vector2(0, h)]),
		PackedColorArray([clear, clear, VIGNETTE, VIGNETTE])
	)
