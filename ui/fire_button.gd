extends Control
## Кнопка стрельбы справа внизу: пока палец на ней, стартовое оружие героя бьёт по ближайшему врагу
## (остальное оружие стреляет само). Касания ловятся в _input по номеру пальца: левым пальцем ведут стик,
## правым держат огонь. Внутри — иконка стартового оружия, кольцо засечек крутится быстрее, пока идёт огонь.

const Art := preload("res://core/art.gd")
const IconAtlas := preload("res://assets/upgrade_icons.svg")

const RADIUS := 84.0
const HIT_SLACK := 14.0  # палец промахивается мимо круга: принимаем чуть шире рисунка
const TICKS := 14
const BG := Color("1f0f3a")

var held := false
var icon_region := Rect2()  # иконка стартового оружия в атласе
var _touch := -1
var _time := 0.0
var _press := 0.0  # 0 — отпущена, 1 — вдавлена
var _spin := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2.ONE * (RADIUS + HIT_SLACK) * 2.0


## Иконка стартового оружия: номер в атласе upgrade_icons.svg (6 в ряд по 128 px).
func set_icon(index: int) -> void:
	icon_region = Rect2((index % 6) * 128, int(index / 6) * 128, 128, 128)
	queue_redraw()


func hit(pos: Vector2) -> bool:
	return is_visible_in_tree() and pos.distance_to(global_position + size / 2.0) <= RADIUS + HIT_SLACK


## Палец мог оторваться, пока кнопка была скрыта (пауза, смерть): огонь не должен залипнуть.
func release() -> void:
	held = false
	_touch = -1


func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	var touch := event as InputEventScreenTouch
	if touch == null:
		return
	if touch.pressed and _touch == -1 and hit(touch.position):
		_touch = touch.index
		held = true
	elif not touch.pressed and touch.index == _touch:
		release()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	_press = move_toward(_press, 1.0 if held else 0.0, delta * 10.0)
	_spin += delta * (0.6 + 5.0 * _press)
	queue_redraw()


func _draw() -> void:
	var c := size / 2.0
	var r := RADIUS * (1.0 - 0.06 * _press)
	var glow := 0.5 + 0.5 * sin(_time * 3.0)
	for k in 4:  # мягкий неоновый ореол
		draw_circle(c, r + 18.0 - k * 5.0, Color(Art.PINK, (0.04 + 0.03 * k) * (0.6 + 0.4 * glow + _press)))
	draw_circle(c, r, BG.lerp(Color("5a1440"), _press))
	draw_circle(c, r * 0.72, Color(Art.PINK, 0.10 + 0.25 * _press))
	draw_arc(c, r - 3.0, 0.0, TAU, 72, Art.PINK, 6.0, true)
	# Засечки по кругу, как на кольце объектива: крутятся, а при огне раскручиваются.
	for i in TICKS:
		var a := _spin + i * TAU / TICKS
		var dir := Vector2.from_angle(a)
		draw_line(c + dir * (r - 20.0), c + dir * (r - 11.0), Color(Art.WHITE, 0.35 + 0.5 * _press), 3.0)
	if icon_region.size != Vector2.ZERO:
		var icon := 70.0 * (1.0 + 0.08 * _press)
		var tint := Art.WHITE if held else Color(Art.WHITE, 0.9)
		draw_texture_rect_region(IconAtlas, Rect2(c - Vector2.ONE * icon / 2.0, Vector2.ONE * icon), icon_region, tint)
	if _press > 0.01:  # отдача: короткие вспышки по кругу, пока палец держит огонь
		var flash := fposmod(_time * 8.0, 1.0)
		draw_arc(c, r + 6.0 + flash * 16.0, 0.0, TAU, 72, Color(Art.YELLOW, (1.0 - flash) * 0.7 * _press), 4.0, true)
