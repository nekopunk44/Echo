extends Control
## Неоновая вывеска ECHO над проекционной. При открытии трубки разгораются по одной, потом ровно гудят; время от времени
## буква моргает, а изредка гаснет и с третьей попытки загорается снова.

const BOARD := preload("res://assets/menu/props/neon.webp")
const LIGHTS := preload("res://assets/menu/props/neon_lights.webp")

const SIZE := Vector2(500, 169)
const CELL := Vector2(1240, 420)
const PARTS := 5  # четыре буквы и рамка
const START := [0.25, 0.55, 0.95, 1.35, 0.05]  # когда загорается каждая трубка, с
const CATCH := 0.42  # столько трубка моргает, прежде чем загореться
const FAIL_EVERY := Vector2(5.0, 11.0)  # раз в сколько секунд какая-нибудь буква сбоит
const FAIL_LENGTH := 0.9

var _time := 0.0
var _broken := -1
var _fail_left := 0.0
var _next_fail := 6.0
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	size = SIZE
	pivot_offset = Vector2(SIZE.x / 2.0, 0.0)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visibility_changed.connect(_light_up)


func _light_up() -> void:
	_time = 0.0
	_broken = -1
	_next_fail = _rng.randf_range(FAIL_EVERY.x, FAIL_EVERY.y)


## От удара рядом трубки гаснут и загораются заново, буква за буквой.
func flinch() -> void:
	_time = 0.0


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	rotation = 0.006 * sin(_time * 0.9)  # висит на двух тягах и чуть качается
	if _broken < 0:
		_next_fail -= delta
		if _next_fail <= 0.0:
			_broken = _rng.randi_range(0, PARTS - 2)
			_fail_left = FAIL_LENGTH
	else:
		_fail_left -= delta
		if _fail_left <= 0.0:
			_broken = -1
			_next_fail = _rng.randf_range(FAIL_EVERY.x, FAIL_EVERY.y)
	queue_redraw()


## Яркость трубки: разгорается рывками, в ровном свете едва дрожит.
func _power(part: int) -> float:
	var since: float = _time - START[part]
	if since < 0.0:
		return 0.0
	if since < CATCH:
		return 1.0 if sin(since * 61.0) * sin(since * 23.0 + part) > 0.15 else 0.12
	if part == _broken:
		var k := 1.0 - _fail_left / FAIL_LENGTH
		return 0.10 if k < 0.45 or (k > 0.55 and k < 0.72) or (k > 0.80 and k < 0.86) else 0.9
	return 0.93 + 0.07 * sin(_time * 37.0 + part * 2.0) * sin(_time * 5.0 + part)


func _draw() -> void:
	var place := Rect2(Vector2.ZERO, SIZE)
	draw_texture_rect(BOARD, place, false)
	for part in PARTS:
		var power := _power(part)
		if power > 0.02:
			var cell := Rect2(Vector2(0.0, part * CELL.y), CELL)
			draw_texture_rect_region(LIGHTS, place, cell, Color(1, 1, 1, power))
