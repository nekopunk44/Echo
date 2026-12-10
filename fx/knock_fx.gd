extends Node2D
## Врага сбило с ног: за ним тянутся штрихи отлёта, из-под ног клубится пыль. way — куда он летит.

const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const LIFE := 0.34
const INK := Color("120a26")
const CROWDED := 12

static var alive := 0

var way := Vector2.RIGHT
var far := 36.0
var tall := 60.0  # рост того, кого сбили
var _time := 0.0
var _floor: Node2D


func _ready() -> void:
	add_to_group("fx")
	alive += 1
	_floor = Ground.layer(self, _draw_dust)


func _exit_tree() -> void:
	alive -= 1


func _process(delta: float) -> void:
	_time += delta
	if _time >= LIFE:
		queue_free()
		return
	queue_redraw()
	_floor.queue_redraw()


func _draw() -> void:
	var k := _time / LIFE
	var flown := 1.0 - pow(1.0 - minf(k * 1.8, 1.0), 2.0)
	for i in 4:
		var spot := Vector2(0.0, (i - 1.5) * tall * 0.22) + way * far * flown * 0.9
		var long := (30.0 - 6.0 * absf(i - 1.5)) * (1.0 - k)
		draw_line(spot, spot - way * (long + 4.0), Color(INK, 1.0 - k), 6.0)
		draw_line(spot, spot - way * long, Color(1, 1, 1, 1.0 - k), 2.8)


func _draw_dust(ground: Node2D) -> void:
	var k := _time / LIFE
	for layer in 2:
		for i in 4:
			var size := (7.0 + 3.2 * i) * sin(PI * minf(k * 1.1 + 0.15, 1.0))
			if size < 1.0:
				continue
			var lift := Vector2(0.0, Ground.FEET - 9.0 * k * (1 + i % 2))
			var spot := way * Vector2(1.0, Ground.SQUASH) * (far * 0.28 * i) + lift
			var grown := size + (2.4 if layer == 0 else 0.0)
			var tint := INK if layer == 0 else Color("c9b8e8")
			ground.draw_texture_rect(
				FxKit.disc_texture(), Rect2(spot - Vector2.ONE * grown, Vector2.ONE * grown * 2.0), false, tint
			)
