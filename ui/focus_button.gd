extends Control
## Кнопка «Фокуса» рядом с кнопкой огня: круглая, без подписей, состояние читается по рисунку.
## Готова — голубое кольцо дышит, от него расходятся волны, как от сонара. Работает — жёлтое кольцо тает
## по оставшемуся времени, засечки крутятся назад. Перезаряжается — сектор заполняется по часовой стрелке,
## в центре — секунды до готовности.

signal pressed

enum Mode { READY, ACTIVE, COOLDOWN }

const Art := preload("res://core/art.gd")
const FocusIcon := preload("res://assets/focus_icon.svg")
const FocusScript := preload("res://core/focus.gd")

const RADIUS := 56.0
const HIT_SLACK := 12.0
const BG := Color("1f0f3a")
const DIM := Color("6b4fa8")

var mode := Mode.READY
var fraction := 1.0  # ACTIVE — сколько осталось, COOLDOWN — сколько накопилось
var seconds := 0
var _time := 0.0
var _tap := 0.0  # вспышка нажатия


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2.ONE * (RADIUS + HIT_SLACK) * 2.0


func set_state(active: bool, seconds_left: float, cooldown_left: float) -> void:
	if active:
		mode = Mode.ACTIVE
		fraction = clampf(seconds_left / FocusScript.DURATION, 0.0, 1.0)
	elif cooldown_left > 0.0:
		mode = Mode.COOLDOWN
		fraction = 1.0 - clampf(cooldown_left / FocusScript.COOLDOWN, 0.0, 1.0)
		seconds = int(ceilf(cooldown_left))
	else:
		mode = Mode.READY
		fraction = 1.0


func hit(pos: Vector2) -> bool:
	return is_visible_in_tree() and pos.distance_to(global_position + size / 2.0) <= RADIUS + HIT_SLACK


func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	var touch := event as InputEventScreenTouch
	if touch != null and touch.pressed and hit(touch.position):
		_tap = 1.0
		pressed.emit()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	_tap = maxf(0.0, _tap - delta * 4.0)
	queue_redraw()


func _draw() -> void:
	var c := size / 2.0
	var r := RADIUS * (1.0 - 0.08 * _tap)
	match mode:
		Mode.READY:
			_draw_ready(c, r)
		Mode.ACTIVE:
			_draw_active(c, r)
		Mode.COOLDOWN:
			_draw_cooldown(c, r)


func _draw_ready(c: Vector2, r: float) -> void:
	var breath := 0.5 + 0.5 * sin(_time * 4.0)
	for k in 2:  # волны сонара: способность ждёт нажатия
		var wave := fposmod(_time * 0.7 + k * 0.5, 1.0)
		draw_arc(c, r + 4.0 + wave * 22.0, 0.0, TAU, 64, Color(Art.CYAN, (1.0 - wave) * 0.55), 3.0, true)
	draw_circle(c, r + 6.0, Color(Art.CYAN, 0.08 + 0.08 * breath))
	draw_circle(c, r, BG)
	draw_arc(c, r - 3.0, 0.0, TAU, 64, Art.CYAN, 5.0, true)
	_draw_ticks(c, r, _time * 0.8, Color(Art.CYAN, 0.6))
	_draw_icon(c, Art.CYAN)


func _draw_active(c: Vector2, r: float) -> void:
	draw_circle(c, r + 8.0, Color(Art.YELLOW, 0.16))
	draw_circle(c, r, Color("3d1d75"))
	draw_arc(c, r - 3.0, 0.0, TAU, 64, Color(Art.YELLOW, 0.25), 5.0, true)
	# Оставшееся время: дуга тает от верхней точки по часовой стрелке.
	draw_arc(c, r - 3.0, -PI / 2.0, -PI / 2.0 + TAU * fraction, 64, Art.YELLOW, 7.0, true)
	_draw_ticks(c, r, -_time * 3.0, Color(Art.YELLOW, 0.8))  # назад: время замедлено
	_draw_icon(c, Art.YELLOW)


func _draw_cooldown(c: Vector2, r: float) -> void:
	draw_circle(c, r, Color("140a26"))
	# Сектор накопления: заполняется по часовой стрелке от верхней точки.
	var points := PackedVector2Array([c])
	var steps := maxi(2, int(48 * fraction))
	for i in steps + 1:
		points.append(c + Vector2.from_angle(-PI / 2.0 + TAU * fraction * i / steps) * (r - 4.0))
	if fraction > 0.01:
		draw_colored_polygon(points, Color(Art.CYAN, 0.18))
	draw_arc(c, r - 3.0, 0.0, TAU, 64, DIM, 4.0, true)
	_draw_icon(c, Color(DIM, 0.3))
	var font: Font = Art.OSD_FONT
	var text := str(seconds)
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 26).x
	draw_string(font, c + Vector2(-w / 2.0, 13.0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Art.WHITE)


func _draw_ticks(c: Vector2, r: float, spin: float, color: Color) -> void:
	for i in 10:
		var dir := Vector2.from_angle(spin + i * TAU / 10.0)
		draw_line(c + dir * (r - 16.0), c + dir * (r - 9.0), color, 3.0)


func _draw_icon(c: Vector2, color: Color) -> void:
	var icon := 46.0
	draw_texture_rect(FocusIcon, Rect2(c - Vector2.ONE * icon / 2.0, Vector2.ONE * icon), false, color)
