extends "res://fx/ground_wave.gd"
## «Фокус»: на земле вокруг героя закрывается диафрагма, а сам он попадает в рамку видоискателя. Уголки слетаются к нему
## и держат, пока время идёт медленно. Идёт по настоящим часам, замедление его не касается.

const Art := preload("res://core/art.gd")

const FRAME := Vector2(46.0, 62.0)  # половина рамки, когда она навелась
const CORNER := 17.0


func _init() -> void:
	mode = Mode.FOCUS
	color = Art.CYAN
	radius = 128.0
	grow = 0.3
	hold = 0.9
	is_real = true


func _draw() -> void:
	var close := 1.0 - pow(1.0 - clampf(time / 0.26, 0.0, 1.0), 3.0)
	var fade := (1.0 - smoothstep(hold, 1.0, time / life)) * clampf(time / 0.06, 0.0, 1.0)
	var half := FRAME * lerpf(2.6, 1.0, close)
	if time > 0.26:  # навелась и чуть дышит
		half *= 1.0 + 0.03 * sin(time * 9.0)
	for layer in 2:
		var tint := Color(Art.DARK, fade) if layer == 0 else Color(Art.WHITE.lerp(color, 0.35), fade)
		var thick := 9.0 if layer == 0 else 4.0
		for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
			var spot := Vector2(0.0, -4.0) + half * corner
			var bend := PackedVector2Array(
				[spot - Vector2(CORNER * corner.x, 0.0), spot, spot - Vector2(0.0, CORNER * corner.y)]
			)
			draw_polyline(bend, tint, thick)
