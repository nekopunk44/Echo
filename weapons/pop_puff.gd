extends Node2D
## Выстрел попкорн-пушки: из раструба вырывается облачко пара, а с ним пара лишних зёрен. Раструб — у пушки в руке героя
## (hero_sprite.gd), а если рука занята — сбоку от него.

const FxKit := preload("res://fx/fx_kit.gd")

const INK := Color("120a26")
const LIFE := 0.42
const NEAR := 34.0  # на столько вынесен выстрел, если пушки в руке нет

var bearer: Node2D
var way := Vector2.RIGHT
var color := Color("fff3cf")
var time := 0.0
var _from := Vector2.ZERO
var _clouds: Array = []  # [сдвиг, размер]
var _stray: Array = []  # лишние зёрна: [скорость, поворот]


func _ready() -> void:
	add_to_group("fx")
	_from = way * NEAR
	for i in 5:
		_clouds.append([way.rotated(randf_range(-0.7, 0.7)) * randf_range(8.0, 30.0), randf_range(8.0, 14.0)])
	for i in 3:
		_stray.append([way.rotated(randf_range(-0.9, 0.9)) * randf_range(50.0, 110.0) + Vector2(0, -90), randf() * TAU])


func _process(delta: float) -> void:
	time += delta
	if time >= LIFE:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	if time < 0.05 and is_instance_valid(bearer):
		var muzzle: Vector2 = bearer.sprite.left_spot("popcorn")
		if muzzle != Vector2.ZERO:
			_from = muzzle + bearer.position - position
	var k := time / LIFE
	for layer in 2:  # сначала тушь всего облака, потом пар: контур общий
		for cloud: Array in _clouds:
			var size: float = cloud[1] * sin(PI * minf(k * 0.9 + 0.22, 1.0))
			if size < 1.0:
				continue
			var spot: Vector2 = _from + cloud[0] * (1.0 - pow(1.0 - k, 3.0)) - Vector2(0.0, 14.0 * k)
			_disc(spot, size + 2.8 if layer == 0 else size, INK if layer == 0 else Color.WHITE)
	for bit: Array in _stray:
		var spot: Vector2 = _from + bit[0] * time + Vector2(0.0, 420.0 * time * time)
		draw_set_transform(spot, bit[1] + time * 12.0, Vector2.ONE * (1.0 - smoothstep(0.75, 1.0, k)))
		draw_texture_rect(FxKit.corn_texture(), Rect2(-9, -9, 18, 18), false, color)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _disc(spot: Vector2, size: float, tint: Color) -> void:
	draw_texture_rect(FxKit.disc_texture(), Rect2(spot - Vector2.ONE * size, Vector2.ONE * size * 2.0), false, tint)
