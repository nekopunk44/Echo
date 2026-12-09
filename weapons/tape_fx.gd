extends Node2D
## Мелочи полёта кассеты: обрывки плёнки от удара, петля со значком перемотки на развороте, хлопок в руке при поимке.

enum Kind { HIT, TURN, CATCH }

const INK := Color("120a26")
const TAPE := Color("7a3a4c")
const SHINE := Color("ffb48a")
const LIFE := [0.38, 0.34, 0.2]

var kind := Kind.HIT
var way := Vector2.RIGHT  # куда летела кассета
var color := Color("fff44f")
var time := 0.0
var _bits: Array = []  # обрывки: [куда летит, поворот, длина, скорость вращения]


func _ready() -> void:
	add_to_group("fx")
	if kind == Kind.HIT:
		for i in 3:
			var out := way.rotated((i - 1.0) * 0.9 + randf_range(-0.2, 0.2)) * randf_range(46.0, 84.0)
			_bits.append([out, randf() * TAU, randf_range(12.0, 20.0), randf_range(-14.0, 14.0)])


func _process(delta: float) -> void:
	time += delta
	if time >= LIFE[kind]:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var k: float = time / LIFE[kind]
	match kind:
		Kind.HIT:
			_draw_bits(k)
		Kind.TURN:
			_draw_loop(k)
			_draw_sign(k)
		Kind.CATCH:
			_draw_clap(k)


func _draw_bits(k: float) -> void:
	var fade := 1.0 - smoothstep(0.6, 1.0, k)
	for bit: Array in _bits:
		var spot: Vector2 = bit[0] * (1.0 - pow(1.0 - k, 2.0)) + Vector2(0.0, 46.0 * k * k)
		var line := PackedVector2Array()
		for i in 6:
			var s := i / 5.0 - 0.5
			line.append(spot + Vector2(s * bit[2], sin(s * 7.0 + time * 9.0) * 4.0).rotated(bit[1] + bit[3] * time))
		draw_polyline(line, Color(INK, fade), 8.0)
		draw_polyline(line, Color(TAPE, fade), 4.0)
		draw_polyline(line, Color(SHINE, fade), 1.3)


## Плёнка по инерции улетает дальше кассеты и закручивается петлёй.
func _draw_loop(k: float) -> void:
	var fade := 1.0 - smoothstep(0.65, 1.0, k)
	var size := 25.0 * (1.0 - pow(1.0 - minf(k * 1.8, 1.0), 2.0)) * (1.0 - 0.35 * k)
	var line := PackedVector2Array()
	for i in 21:
		var a := (i / 20.0 - 0.5) * TAU * 1.15
		line.append(way * (size * 0.9 + cos(a) * size) + way.orthogonal() * sin(a) * size * 0.8)
	draw_polyline(line, Color(INK, fade), 9.0)
	draw_polyline(line, Color(TAPE, fade), 5.0)
	draw_polyline(line, Color(SHINE, fade), 1.5)


## Значок перемотки: два треугольника смотрят туда, куда кассета возвращается.
func _draw_sign(k: float) -> void:
	var pop := lerpf(1.5, 1.0, minf(k / 0.25, 1.0)) * (1.0 - smoothstep(0.75, 1.0, k))
	var side := -1.0 if way.x >= 0.0 else 1.0
	draw_set_transform(Vector2(0.0, -40.0 - 6.0 * k), 0.0, Vector2(side, 1.0) * pop)
	for layer in 2:
		for i in 2:
			var from := i * 13.0 - 13.0
			var grown := 3.5 if layer == 0 else 0.0
			var arrow := PackedVector2Array(
				[
					Vector2(from - grown, -9.0 - grown * 1.7),
					Vector2(from + 13.0 + grown * 1.6, 0.0),
					Vector2(from - grown, 9.0 + grown * 1.7)
				]
			)
			draw_colored_polygon(arrow, INK if layer == 0 else color)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_clap(k: float) -> void:
	for i in 7:
		var out := Vector2.from_angle(i * TAU / 7.0 + 0.3)
		var from := out * (13.0 + 17.0 * k)
		var to := out * (17.0 + 25.0 * minf(k * 1.7, 1.0))
		draw_line(from, to, Color(INK, 1.0 - k), 7.5)
		draw_line(from, to, Color(color, 1.0 - k), 3.6)
