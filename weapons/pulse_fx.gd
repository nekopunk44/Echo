extends Node2D
## Взрыв и стоп-кадр пульта: вспышка в центре, светящийся диск ударной волны, толстое кольцо и разлёт искр.
## Цвета складываются с ареной (FxKit.additive): на тёмном полу это читается как свет, а не как краска.

const FxKit := preload("res://fx/fx_kit.gd")

var radius := 170.0
var color := Color("fff44f")
var t := 0.0
var life := 0.5
var bars := true  # две полоски паузы в центре (для пульта)
var _sparks: Array


func _ready() -> void:
	material = FxKit.additive()
	_sparks = FxKit.spray(12, radius * 0.7, radius * 1.25)


func _process(delta: float) -> void:
	t += delta
	if t >= life:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var k := t / life
	var e := 1.0 - pow(1.0 - minf(k * 2.0, 1.0), 3.0)
	var r := radius * e
	var flash := clampf(1.0 - k / 0.3, 0.0, 1.0)
	if flash > 0.0:
		FxKit.glow(self, Vector2.ZERO, radius * 0.45 + 24.0, Color(1, 1, 1, 0.9 * flash))
	FxKit.glow(self, Vector2.ZERO, r * 1.2, Color(color, 0.45 * (1.0 - k)))
	draw_arc(Vector2.ZERO, r, 0.0, TAU, 56, Color(color, 1.0 - k), 14.0 * (1.0 - k) + 3.0, true)
	draw_arc(Vector2.ZERO, r * 0.9, 0.0, TAU, 56, Color(1, 1, 1, 0.5 * (1.0 - k)), 3.0, true)
	FxKit.streaks(self, _sparks, minf(k * 1.4, 1.0), color, 4.0)
	if bars:
		draw_rect(Rect2(-15, -24, 10, 48), Color(1, 1, 1, 1.0 - k))
		draw_rect(Rect2(5, -24, 10, 48), Color(1, 1, 1, 1.0 - k))
