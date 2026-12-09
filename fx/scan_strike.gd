extends Node2D
## Удар сканера: сверху падает столб света, набранный растром, по полу идёт волна, вверх сыплются пиксели.

const Ground := preload("res://fx/ground.gd")
const GroundWave := preload("res://fx/ground_wave.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const BeamShader := preload("res://weapons/beam.gdshader")

const LIFE := 0.5
const TALL := 760.0  # столб уходит за верх экрана

var radius := 60.0
var color := Color("18d4e8")
var time := 0.0
var _pixels: Array = []  # [место на полу, скорость вверх, размер]


func _ready() -> void:
	add_to_group("fx")
	material = ShaderMaterial.new()
	material.shader = BeamShader
	var wave := GroundWave.new()
	wave.radius = radius
	wave.color = color
	wave.life = 0.5
	wave.grow = 0.12
	add_child(wave)
	for i in 18:
		var spot := Vector2.from_angle(randf() * TAU) * randf_range(0.1, 0.95) * radius
		_pixels.append(
			[
				spot * Vector2(Ground.WIDE, Ground.WIDE * Ground.SQUASH),
				randf_range(130.0, 420.0),
				snappedf(randf_range(4.0, 10.0), 2.0)
			]
		)


func _process(delta: float) -> void:
	time += delta
	if time >= LIFE:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var k := time / LIFE
	var fall := clampf(time / 0.06, 0.0, 1.0)
	var fade := 1.0 - smoothstep(0.35, 1.0, k)
	var wide := radius * Ground.WIDE * (0.92 - 0.55 * smoothstep(0.2, 1.0, k))
	var foot := Vector2(0.0, Ground.FEET - TALL * (1.0 - fall))
	var top := foot - Vector2(0.0, TALL)
	for layer in 2:  # широкий цветной столб и белая сердцевина
		var half := wide if layer == 0 else wide * 0.34
		var tint := Color(color, fade) if layer == 0 else Color(1, 1, 1, fade)
		for side: float in [-1.0, 1.0]:
			var edge := Vector2(half * side, 0.0)
			draw_polygon(
				PackedVector2Array([foot, foot + edge, top + edge * 0.8, top]),
				PackedColorArray([tint, tint, tint, tint]),
				PackedVector2Array([Vector2.ZERO, Vector2(0, 1), Vector2.ONE, Vector2(1, 0)])
			)
		for i in 12:  # низ столба — полукруг: он стоит на полу, а пол под углом
			var from := Vector2.from_angle(PI * i / 12.0)
			var to := Vector2.from_angle(PI * (i + 1) / 12.0)
			var flat := Vector2(half, half * Ground.SQUASH)
			draw_polygon(
				PackedVector2Array([foot, foot + from * flat, foot + to * flat]),
				PackedColorArray([tint, tint, tint]),
				PackedVector2Array([Vector2.ZERO, Vector2(0, absf(from.x)), Vector2(0, absf(to.x))])
			)
	if fall < 1.0:
		return
	for bit: Array in _pixels:
		var size: float = bit[2] * (1.0 - k)
		if size < 0.3:
			continue  # квадрат в точку не сложить
		var spot: Vector2 = bit[0] + Vector2(0.0, Ground.FEET - bit[1] * time)
		var square := Rect2(spot.snapped(Vector2(2, 2)), Vector2.ONE * size)
		draw_polygon(
			PackedVector2Array(
				[square.position, square.position + Vector2(size, 0), square.end, square.position + Vector2(0, size)]
			),
			PackedColorArray([color.lerp(Color.WHITE, 0.5), color, color, color]),
			PackedVector2Array([Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO])
		)
