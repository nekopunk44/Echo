extends Control
## Телевизор на пульте настроек: испытательная таблица, на которой сразу видно, что меняет каждая ручка, — рябь помех,
## рывок тряски, вылетающие цифры урона.

const Art := preload("res://core/art.gd")
const Crt := preload("res://ui/crt.gdshader")
const CARD := preload("res://assets/menu/props/settings_card.webp")

const SIZE := Vector2(412, 274)
const SNOW := [0.15, 0.07, 0.0]  # по уровням Settings.vhs_level
const NUMBERS := ["17", "7", "34", "12"]
const NUMBER_TIME := 0.9
const NUMBER_EVERY := 0.55
const SHAKE_EVERY := 3.2
const INK := Color("120a26")

var _look := ShaderMaterial.new()
var _glass := ColorRect.new()
var _digits := Control.new()
var _time := 0.0
var _snow := 0.0
var _burst := 0.0
var _shake := 0.0
var _next_shake := 0.0
var _next_number := 0.0
var _flying: Array = []  # [текст, место, возраст]
var _count := 0


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_look.shader = Crt
	_look.set_shader_parameter("poster", CARD)
	_look.set_shader_parameter("still", 1.0)
	_look.set_shader_parameter("window", 1.0)
	_glass.size = SIZE
	_glass.material = _look
	_glass.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_glass)
	_digits.size = SIZE
	_digits.clip_contents = true
	_digits.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_digits.draw.connect(_draw_digits)
	add_child(_digits)


## Экран включили: вспышка и снег, потом картинка.
func turn_on() -> void:
	_time = 0.0
	_burst = 1.0
	_shake = 0.0
	_next_shake = 1.4
	_next_number = 0.7
	_flying.clear()
	tick(0.0)


## Что показать после нажатия: строка с этим id только что изменилась.
func show_change(id: String) -> void:
	match id:
		"vhs":
			_burst = 0.8 * Settings.vhs_strength()
		"shake":
			_next_shake = _time
			_shake = 0.0
		"numbers":
			_next_number = _time
			if not Settings.damage_numbers:
				_flying.clear()


func tick(delta: float) -> void:
	_time += delta
	_burst = maxf(0.0, _burst - delta * 2.4)
	_shake = maxf(0.0, _shake - delta * 1.9)
	if Settings.shake and _time >= _next_shake:
		_shake = 1.0
		_next_shake = _time + SHAKE_EVERY
	_snow = lerpf(_snow, SNOW[Settings.vhs_level], 1.0 - exp(-delta * 8.0))
	var jolt := Vector2(sin(_time * 71.0), cos(_time * 57.0)) * _shake * _shake * 0.045
	_look.set_shader_parameter("shift", jolt)
	_look.set_shader_parameter("snow", clampf(_snow * (0.85 + 0.15 * sin(_time * 3.1)) + _burst, 0.0, 1.0))
	_look.set_shader_parameter("flash", clampf(1.0 - _time * 4.0, 0.0, 1.0) * 0.6)
	_tick_digits(delta)


func _tick_digits(delta: float) -> void:
	for number: Array in _flying:
		number[2] += delta
	_flying = _flying.filter(func(number: Array) -> bool: return number[2] < NUMBER_TIME)
	if Settings.damage_numbers and _time >= _next_number:
		_next_number = _time + NUMBER_EVERY
		var side := -1.0 if _count % 2 == 0 else 1.0
		var place := Vector2(SIZE.x / 2.0 + side * (112.0 + 22.0 * (_count % 3)), 150.0 + 16.0 * (_count % 4))
		_flying.append([NUMBERS[_count % NUMBERS.size()], place, 0.0])
		_count += 1
	_digits.queue_redraw()


func _draw_digits() -> void:
	for number: Array in _flying:
		var k: float = number[2] / NUMBER_TIME
		var grown := 1.0 + 0.7 * maxf(0.0, 1.0 - k * 7.0)
		var at: Vector2 = number[1] + Vector2(0, -74.0 * (1.0 - pow(1.0 - k, 2.0)))
		var clear := clampf((1.0 - k) * 3.0, 0.0, 1.0)
		_digits.draw_set_transform(at, 0.0, Vector2.ONE * grown)
		_digits.draw_string_outline(
			Art.OSD_FONT, Vector2(-40, 14), number[0], HORIZONTAL_ALIGNMENT_CENTER, 80, 26, 10, Color(INK, clear)
		)
		_digits.draw_string(
			Art.OSD_FONT, Vector2(-40, 14), number[0], HORIZONTAL_ALIGNMENT_CENTER, 80, 26, Color(Art.WHITE, clear)
		)
	_digits.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
