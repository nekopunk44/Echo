extends Node2D
## Дуга удара биты: светящийся след с ореолом и штрихами скорости, быстро гаснет.

const FxKit := preload("res://fx/fx_kit.gd")

var dir_angle := 0.0
var radius := 100.0
var arc_deg := 110.0
var color := Color("fff44f")
var t := 0.0
var life := 0.22


func _ready() -> void:
	material = FxKit.additive()


func _process(delta: float) -> void:
	t += delta
	if t >= life:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var k := t / life
	var half := deg_to_rad(arc_deg) / 2.0
	var a0 := dir_angle - half
	var a1 := dir_angle + half
	var r := radius * (0.7 + 0.3 * k)
	draw_arc(Vector2.ZERO, r, a0, a1, 40, Color(color, 0.25 * (1.0 - k)), 44.0 * (1.0 - k) + 8.0, true)
	draw_arc(Vector2.ZERO, r, a0, a1, 40, Color(color, 1.0 - k), 16.0 * (1.0 - k) + 4.0, true)
	draw_arc(Vector2.ZERO, r * 0.8, a0, a1, 40, Color(1, 1, 1, 0.7 * (1.0 - k)), 5.0, true)
	for i in 5:  # штрихи скорости по внешнему краю
		var a := lerpf(a0, a1, (i + 0.5) / 5.0)
		var dir := Vector2.from_angle(a)
		draw_line(dir * r * 1.05, dir * r * (1.2 + 0.2 * k), Color(1, 1, 1, 0.6 * (1.0 - k)), 3.0)
	FxKit.glow(self, Vector2.from_angle(dir_angle) * r, 40.0, Color(color, 0.6 * (1.0 - k)))
