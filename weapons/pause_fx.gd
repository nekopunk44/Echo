extends "res://fx/ground_wave.gd"
## Волна паузы от пульта: по земле расходится светящийся циферблат, стрелки пробегают круг и замирают вместе с врагами.
## Над головой того, кто нажал, — знак паузы. Урон и заморозку считает weapon_fire.gd.

const INK := Color("120a26")
const SIGN := Vector2(0.0, -82.0)  # знак паузы над героем
const BAR := Vector2(9.0, 27.0)

var held := "remote"  # чем нажали: пультом или «Стоп-кадром»
var bearer: Node2D  # кто нажал: знак едет за ним, а волна остаётся там, где время встало


func _init() -> void:
	mode = Mode.DIAL


## Красная кнопка на пульте в левой руке вспыхивает (у Кронида пульт в правой, на нём вспышки нет).
func _draw_click() -> void:
	if time > 0.18 or not is_instance_valid(bearer):
		return
	var tip: Vector2 = bearer.sprite.left_spot(held)
	if tip == Vector2.ZERO:
		return
	tip += bearer.position - position
	var k := 1.0 - time / 0.18
	for i in 6:
		var out := Vector2.from_angle(i * TAU / 6.0 + 0.3)
		draw_line(tip + out * 8.0, tip + out * (11.0 + 13.0 * k), INK, 6.5)
		draw_line(tip + out * 8.0, tip + out * (10.0 + 12.0 * k), Color("ff2f4e"), 3.0)
	draw_circle(tip, 6.0 * k + 2.0, Color.WHITE)


func _draw() -> void:
	_draw_click()
	var pop := clampf(time / 0.07, 0.0, 1.0)
	var fade := 1.0 - smoothstep(0.6, 1.0, time / life)
	var size := BAR * (0.6 + 0.4 * pop) * (0.75 + 0.25 * strength)
	var head := bearer.position - position if is_instance_valid(bearer) else Vector2.ZERO
	for side: float in [-1.0, 1.0]:
		var middle := head + SIGN + Vector2(side * size.x * 0.95, 0.0)
		draw_rect(Rect2(middle - size / 2.0, size).grow(3.0), Color(INK, fade))
		draw_rect(Rect2(middle - size / 2.0, size), Color(color.lerp(Color.WHITE, 0.6), fade))
