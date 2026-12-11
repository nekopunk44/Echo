extends Button
## Движок громкости на пульте настроек: его тянут пальцем или касаются нужной отметки. Пять отметок, крайняя левая —
## выключено. Слева стрелочный прибор: стрелка ходит по-настоящему, от звука на своей шине.

signal moved(level: int)

const Art := preload("res://core/art.gd")
const CAP := preload("res://assets/menu/props/settings_fader.webp")

const SIZE := Vector2(612, 146)
const CAP_SIZE := Vector2(60, 76)
const FIRST := 200.0  # первая отметка
const STEP := 92.5
const SLOT_Y := 88.0
const PIVOT := Vector2(74, 117)  # ось стрелки
const INK := Color("120a26")
const QUIET_DB := -42.0

var level := 0
var steps := 4
var _bus := ""
var _cap_x := FIRST
var _needle := 0.0
var _is_held := false


func _init(bus: String, count: int) -> void:
	_bus = bus
	steps = count
	size = SIZE
	focus_mode = Control.FOCUS_NONE
	action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())


## Поставить движок сразу, без движения.
func snap(to: int) -> void:
	level = to
	_cap_x = _mark(to)
	_needle = 0.0


func tick(delta: float) -> void:
	if not _is_held:
		_cap_x = lerpf(_cap_x, _mark(level), 1.0 - exp(-delta * 22.0))
	var bus := AudioServer.get_bus_index(_bus)
	var loud := 0.0
	if bus != -1 and level > 0:
		loud = clampf(1.0 - AudioServer.get_bus_peak_volume_left_db(bus, 0) / QUIET_DB, 0.0, 1.0)
	# Стрелка подскакивает быстро, падает лениво, как у настоящего прибора.
	_needle = lerpf(_needle, loud, 1.0 - exp(-delta * (18.0 if loud > _needle else 4.0)))
	queue_redraw()


func _mark(number: int) -> float:
	return FIRST + STEP * number


func _gui_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click != null and click.button_index == MOUSE_BUTTON_LEFT:
		_is_held = click.pressed and click.position.x > FIRST - 60.0
		if _is_held:
			_slide(click.position.x)
	var drag := event as InputEventMouseMotion
	if drag != null and _is_held:
		_slide(drag.position.x)


func _slide(x: float) -> void:
	_cap_x = clampf(x, FIRST, _mark(steps))
	slide_to(roundi((_cap_x - FIRST) / STEP))


func slide_to(to: int) -> void:
	if to == level:
		return
	level = to
	moved.emit(level)


func _draw() -> void:
	var angle := deg_to_rad(lerpf(-136.0, -42.0, _needle))
	var way := Vector2.from_angle(angle)
	draw_line(PIVOT + way * 16.0, PIVOT + way * 68.0, INK, 4.5, true)
	draw_circle(PIVOT + Vector2(0, -8), 9.0, INK)
	# Пройденная часть прорези светится.
	if level > 0 or _cap_x > FIRST + 2.0:
		draw_line(Vector2(FIRST - 20.0, SLOT_Y), Vector2(_cap_x, SLOT_Y), Color(Art.CYAN, 0.25), 15.0)
		draw_line(Vector2(FIRST - 20.0, SLOT_Y), Vector2(_cap_x, SLOT_Y), Art.CYAN, 6.0)
	var grown := 1.06 if _is_held else 1.0
	var area := CAP_SIZE * grown
	draw_rect(Rect2(Vector2(_cap_x - area.x / 2.0 + 7.0, SLOT_Y - area.y / 2.0 + 9.0), area), Color(INK, 0.35))
	draw_texture_rect(CAP, Rect2(Vector2(_cap_x, SLOT_Y) - area / 2.0, area), false)
