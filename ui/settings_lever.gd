extends Button
## Рубильник на пульте настроек: рычаг с шариком перекидывается вверх (включено) и вниз, лампа над ним горит или нет.

const FxKit := preload("res://fx/fx_kit.gd")
const BALL := preload("res://assets/menu/props/settings_ball.webp")

const SIZE := Vector2(208, 254)
const LAMP := Vector2(104, 38)
const AXIS := Vector2(104, 134)
const REACH := 35.0
const BALL_SIZE := 60.0
const INK := Color("120a26")
const STEEL := Color("b9b2d6")
const LIT := Color("ffe95a")

var is_on := true
var _turn := 1.0  # 1 — вверх, -1 — вниз
var _speed := 0.0


func _init() -> void:
	size = SIZE
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())


func snap(to: bool) -> void:
	is_on = to
	_turn = 1.0 if to else -1.0
	_speed = 0.0


func tick(delta: float) -> void:
	# Пружина: рычаг щёлкает в новое положение и чуть отскакивает.
	var step := minf(delta, 0.033)
	_speed += ((1.0 if is_on else -1.0) - _turn) * 900.0 * step
	_speed *= exp(-step * 34.0)
	_turn = clampf(_turn + _speed * step, -1.12, 1.12)
	queue_redraw()


func _draw() -> void:
	var light := clampf(_turn, 0.0, 1.0)
	if light > 0.05:
		FxKit.glow(self, LAMP, 62.0, Color(LIT, 0.55 * light))
	draw_circle(LAMP, 18.0, Color("4a3a78").lerp(LIT, light))
	draw_circle(LAMP + Vector2(-6, -6), 5.0, Color(1, 1, 1, 0.25 + 0.65 * light))
	var tip := AXIS + Vector2(0, -REACH * _turn)
	draw_line(AXIS, tip, INK, 27.0)
	draw_line(AXIS, tip, STEEL, 16.0)
	draw_line(AXIS + Vector2(-4, 0), tip + Vector2(-4, 0), Color("f4f0ff"), 4.0)
	# Шарик ближе к глазу, когда рычаг проходит середину.
	var wide := BALL_SIZE * (1.0 + 0.16 * (1.0 - minf(absf(_turn), 1.0)))
	draw_circle(tip + Vector2(5, 9), wide * 0.48, Color(INK, 0.35))
	draw_texture_rect(BALL, Rect2(tip - Vector2.ONE * wide / 2.0, Vector2.ONE * wide), false)
