extends Node2D
## Мелочи полёта кассеты: обрывки плёнки от удара, петля со значком перемотки на развороте, хлопок в руке при поимке.

enum Kind { HIT, TURN, CATCH }

const FxKit := preload("res://fx/fx_kit.gd")

const INK := Color("120a26")
const TAPE := Color("7a3a4c")
const SHINE := Color("ffb48a")
const LIFE := [0.38, 0.34, 0.2]
const CROWDED := 14  # больше стольких разом глаз не различит

static var alive := 0

var kind := Kind.HIT
var way := Vector2.RIGHT  # куда летела кассета
var color := Color("fff44f")
var time := 0.0
var _bits: Array = []  # обрывки: [куда летит, поворот, длина, скорость вращения]


func _ready() -> void:
	add_to_group("fx")
	alive += 1
	if kind == Kind.HIT:
		for i in 3:
			var out := way.rotated((i - 1.0) * 0.9 + randf_range(-0.2, 0.2)) * randf_range(46.0, 84.0)
			_bits.append([out, randf() * TAU, randf_range(12.0, 20.0), randf_range(-14.0, 14.0)])


func _exit_tree() -> void:
	alive -= 1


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


## Обрывок: волнистый кусок плёнки одной сеткой, в полёте только крутится.
func _draw_bits(k: float) -> void:
	var tint := Color(1, 1, 1, 1.0 - smoothstep(0.6, 1.0, k))
	var scrap := FxKit.shape("scrap", _scrap_parts)
	for bit: Array in _bits:
		var spot: Vector2 = bit[0] * (1.0 - pow(1.0 - k, 2.0)) + Vector2(0.0, 46.0 * k * k)
		var size := Vector2(bit[2] / 16.0, 1.0)
		draw_mesh(scrap, null, Transform2D(bit[1] + bit[3] * time, size, 0.0, spot), tint)


func _scrap_parts() -> Array:
	var line := PackedVector2Array()
	for i in 9:
		var s := i / 8.0 - 0.5
		line.append(Vector2(s * 16.0, sin(s * 7.0) * 4.0))
	return _ribbon(line, [4.0, 2.0, 0.65])


## Лента в туши: тёмный край, плёнка и блик посередине. halves — половины толщины.
func _ribbon(line: PackedVector2Array, halves: Array) -> Array:
	var parts: Array = []
	for layer in 3:
		for i in line.size() - 1:
			var aside: Vector2 = (line[i + 1] - line[i]).normalized().orthogonal() * halves[layer]
			var along: Vector2 = (line[i + 1] - line[i]).normalized() * 0.8  # куски внахлёст: на сгибах нет щелей
			var from := line[i] - along
			var to := line[i + 1] + along
			parts.append(
				[PackedVector2Array([from + aside, to + aside, to - aside, from - aside]), [INK, TAPE, SHINE][layer]]
			)
	return parts


## Плёнка по инерции улетает дальше кассеты и закручивается петлёй.
func _draw_loop(k: float) -> void:
	var size := (1.0 - pow(1.0 - minf(k * 1.8, 1.0), 2.0)) * (1.0 - 0.35 * k)
	var tint := Color(1, 1, 1, 1.0 - smoothstep(0.65, 1.0, k))
	draw_mesh(
		FxKit.shape("loop", _loop_parts), null, Transform2D(way.angle(), Vector2.ONE * size, 0.0, Vector2.ZERO), tint
	)


func _loop_parts() -> Array:
	var line := PackedVector2Array()
	for i in 21:
		var a := (i / 20.0 - 0.5) * TAU * 1.15
		line.append(Vector2(22.5 + cos(a) * 25.0, sin(a) * 20.0))
	return _ribbon(line, [4.5, 2.5, 0.75])


## Значок перемотки: два треугольника смотрят туда, куда кассета возвращается.
func _draw_sign(k: float) -> void:
	var pop := lerpf(1.5, 1.0, minf(k / 0.25, 1.0)) * (1.0 - smoothstep(0.75, 1.0, k))
	var side := -1.0 if way.x >= 0.0 else 1.0
	var arrows := FxKit.shape("back" + color.to_html(), _sign_parts)
	draw_mesh(arrows, null, Transform2D(0.0, Vector2(side, 1.0) * pop, 0.0, Vector2(0.0, -40.0 - 6.0 * k)))


func _sign_parts() -> Array:
	var parts: Array = []
	for layer in 2:
		for i in 2:
			var from := i * 13.0 - 13.0
			var wide := 3.5 if layer == 0 else 0.0
			var arrow := PackedVector2Array(
				[
					Vector2(from - wide, -9.0 - wide * 1.7),
					Vector2(from + 13.0 + wide * 1.6, 0.0),
					Vector2(from - wide, 9.0 + wide * 1.7)
				]
			)
			parts.append([arrow, INK if layer == 0 else color])
	return parts


func _draw_clap(k: float) -> void:
	var size := (13.0 + 17.0 * k) / 13.0
	var rays := FxKit.shape("clap" + color.to_html(), _clap_parts)
	draw_mesh(rays, null, Transform2D(0.0, Vector2.ONE * size, 0.0, Vector2.ZERO), Color(1, 1, 1, 1.0 - k))


func _clap_parts() -> Array:
	var parts: Array = []
	for layer in 2:
		for i in 7:
			var out := Vector2.from_angle(i * TAU / 7.0 + 0.3)
			var aside := out.orthogonal() * (3.7 if layer == 0 else 1.8)
			var ray := PackedVector2Array(
				[out * 13.0 + aside, out * 24.0 + aside, out * 24.0 - aside, out * 13.0 - aside]
			)
			parts.append([ray, INK if layer == 0 else color])
	return parts
