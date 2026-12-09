extends Node2D
## Карточка из камеры: вылетает, кувыркаясь, падает на пол и проявляется — на ней тот, кого сняли. Ни на что не влияет.

const Ground := preload("res://fx/ground.gd")
const Crowd := preload("res://actors/crowd.gd")

const INK := Color("120a26")
const FLIGHT := 0.55
const WAIT := 0.16  # с: после щелчка камера думает, потом выплёвывает карточку
const REST := 1.8  # с: когда карточки уже нет
const HOP := 74.0  # высота дуги
const HALF := Vector2(21.0, 24.0)
const SIZE := 0.78
const TURNS := 1.5  # оборотов вокруг длинной стороны за полёт

var goal := Vector2.ZERO  # куда упадёт, от места выстрела
var start := Vector2.ZERO  # откуда вылетела
var kind := 0  # кто на снимке
var time := -WAIT
var _lean := randf_range(-0.5, 0.5)


func _ready() -> void:
	add_to_group("fx")


func _process(delta: float) -> void:
	time += delta
	if time >= REST:
		queue_free()
		return
	if time >= FLIGHT:
		z_index = -1  # легла: герой и враги ходят поверх
	queue_redraw()


func _draw() -> void:
	if time < 0.0:
		return
	var k := minf(time / FLIGHT, 1.0)
	var spot := start.lerp(goal, k) - Vector2(0.0, HOP * 4.0 * k * (1.0 - k))
	var flip := cos(TAU * TURNS * (1.0 - k))  # в конце полёта — лицом вверх
	var flat := lerpf(1.0, 0.72, smoothstep(0.8, 1.0, k))
	var fade := 1.0 - smoothstep(0.8, 1.0, time / REST)
	if absf(flip) < 0.08:
		flip = 0.08
	draw_set_transform(spot, _lean * k + (1.0 - k) * 2.0, Vector2(flip, flat) * SIZE)
	draw_rect(Rect2(-HALF, HALF * 2.0).grow(2.8), Color(INK, fade))
	draw_rect(Rect2(-HALF, HALF * 2.0), Color(Color("fff6e2") if flip > 0.0 else Color("b8a4e8"), fade))
	if flip > 0.0:
		var shot := Rect2(-HALF.x + 3.0, -HALF.y + 3.0, HALF.x * 2.0 - 6.0, 33.0)
		var ready := smoothstep(0.35, 0.95, time)  # проявляется уже на полу
		draw_rect(shot, Color(INK.lerp(Color("ffc81e"), ready), fade))
		var cell: Rect2 = Crowd.picture(kind)
		var part := Rect2(
			cell.position, Vector2(cell.size.x, minf(cell.size.y, cell.size.x * shot.size.y / shot.size.x))
		)
		draw_texture_rect_region(Crowd.Sheet, shot, part, Color(INK.lerp(Color.WHITE, ready), fade))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
