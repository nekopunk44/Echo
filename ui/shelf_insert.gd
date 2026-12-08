extends Control
## Кассета вылетает из коробки и вставляется в магнитофон: коробка приседает, кассета выскакивает из неё вверх, делает
## кувырок с разъезжающимся следом, ложится ребром перед щелью и уходит внутрь; аппарат вздрагивает.
## Время идёт своё, по шагам BEATS; коробку и магнитофон двигает полка по box_scale(), box_tilt() и deck_shake().

signal seated  # кассета щёлкнула на место
signal loaded  # можно включать кино

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const SIZE := Vector2(330, 182)
# Конец каждого шага в секундах: присела, выскочила, перелетела, легла ребром, ушла в щель, на экране афиша.
const BEATS := {"squat": 0.13, "rise": 0.42, "fly": 0.90, "aim": 1.08, "push": 1.36, "settle": 1.82}
const SOUNDS := {"squat": "card", "rise": "dash", "aim": "switch", "push": "stamp"}
const EDGE := 0.21  # какой видна кассета с торца: доля полной высоты
const FIT := 0.80  # во столько раз кассета мельче, когда она у щели
const HUB := 99.0  # втулки катушек от середины кассеты
const TRAIL := 5

var _time := -1.0  # меньше нуля — показа нет
var _step := ""
var _tape: Texture2D
var _color := Color.WHITE
var _box_top := 0.0
var _slot := Vector2.ZERO
var _sparks: Array = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_process(false)


## box_top — верх коробки, slot — середина щели: оба в координатах родителя.
func play(tape: Texture2D, color: Color, box_top: float, slot: Vector2) -> void:
	_tape = tape
	_color = color
	_box_top = box_top
	_slot = slot
	_sparks = FxKit.spray(12, 40.0, 95.0)
	_time = 0.0
	_step = ""
	set_process(true)


func stop() -> void:
	_time = -1.0
	set_process(false)
	queue_redraw()


func _process(delta: float) -> void:
	_time += delta
	var step := _step_at(_time)
	if step != _step:
		var done := _step
		_step = step
		if SOUNDS.has(done):
			Sound.play(SOUNDS[done])
		if done == "push":
			seated.emit()
		elif step == "":
			stop()
			loaded.emit()
			return
	# До вершины прыжка кассета за коробкой, потом перед всем остальным.
	z_index = 7 if _time < BEATS["rise"] else 12
	queue_redraw()


func _step_at(time: float) -> String:
	for step: String in BEATS:
		if time < BEATS[step]:
			return step
	return ""


## Доля шага, 0..1.
func _part(step: String, time: float) -> float:
	var from := 0.0
	for id: String in BEATS:
		if id == step:
			break
		from = BEATS[id]
	return clampf((time - from) / (BEATS[step] - from), 0.0, 1.0)


func box_scale() -> Vector2:
	if _time < 0.0:
		return Vector2.ONE
	var squat := sin(_part("squat", _time) * PI * 0.5) * (1.0 - _part("rise", _time) * 2.0)
	var hop := sin(_part("rise", _time) * PI) * 0.05
	var press := maxf(squat, 0.0) * 0.06
	return Vector2(1.0 + press - hop * 0.5, 1.0 - press + hop)


func box_tilt() -> float:
	return sin(_part("fly", _time) * PI * 3.0) * 0.022 * (1.0 - _part("fly", _time)) if _time > 0.0 else 0.0


func deck_shake() -> Vector2:
	if _time < BEATS["push"]:
		return Vector2.ZERO
	var k := 1.0 - _part("settle", _time)
	return Vector2(sin(_time * 90.0) * 5.0, 7.0 * k) * k


## Где кассета в этот миг: середина, поворот, растяжение и сколько света на неё падает.
func _place(time: float) -> Array:
	var start := Vector2(360.0, _box_top + 120.0)
	var top := Vector2(360.0, _box_top - 66.0)
	var ahead := _slot + Vector2(0.0, -128.0)
	if time < BEATS["rise"]:
		var k := _part("rise", time)
		k = 1.0 - pow(1.0 - k, 3.0)
		return [start.lerp(top, k), -0.05 * k, Vector2.ONE, 1.0]
	if time < BEATS["fly"]:
		var k := _part("fly", time)
		k = k * k * (3.0 - 2.0 * k)
		var side := Vector2(690.0, 430.0)
		var at := top.lerp(side, k).lerp(side.lerp(ahead, k), k)
		return [at, -0.05 + (TAU + 0.05) * k, Vector2.ONE * (lerpf(1.0, FIT, k) + 0.24 * sin(k * PI)), 1.0]
	if time < BEATS["aim"]:
		var k := _part("aim", time)
		k = k * k
		return [ahead.lerp(_slot, k), 0.0, Vector2(FIT, lerpf(FIT, EDGE, k)), lerpf(1.0, 0.85, k)]
	var k := _part("push", time)
	k = k * k * (3.0 - 2.0 * k)
	return [_slot + Vector2(0.0, -5.0 * k), 0.0, Vector2(FIT - 0.10 * k, EDGE * (1.0 - 0.25 * k)), 0.85 * (1.0 - k)]


func _draw() -> void:
	if _time < BEATS["squat"] or _tape == null:
		return
	if _time > BEATS["fly"]:
		_draw_slot()
	if _time >= BEATS["push"]:
		return
	if _time > BEATS["rise"] and _time < BEATS["aim"]:  # след: краски отстают от кассеты
		for i in range(TRAIL, 0, -1):
			var tint := Color(Art.CYAN if i % 2 == 0 else Art.PINK, 0.34 * (1.0 - float(i) / (TRAIL + 1)))
			_draw_tape(maxf(_time - i * 0.022, BEATS["rise"]), tint, false)
	_draw_tape(_time, Color.WHITE, true)


func _draw_tape(time: float, tint: Color, is_whole: bool) -> void:
	var at := _place(time)
	var light: float = at[3]
	draw_set_transform(at[0], at[1], at[2])
	draw_texture_rect(
		_tape, Rect2(-SIZE / 2.0, SIZE), false, Color(tint.r * light, tint.g * light, tint.b * light, tint.a)
	)
	if is_whole and _time < BEATS["aim"]:
		for side: float in [-1.0, 1.0]:
			var hub := Vector2(HUB * side, 0.0)
			draw_circle(hub, 21.0, Art.WHITE)
			draw_circle(hub, 13.0, Color("120a26"))
			for i in 6:
				var way := Vector2.from_angle(time * 9.0 + i * TAU / 6.0)
				draw_line(hub + way * 14.0, hub + way * 8.0, Art.WHITE, 4.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Щель светится цветом жанра, а когда кассета встала — из неё сыплются искры.
func _draw_slot() -> void:
	var open := _part("aim", _time)
	var after := _part("settle", _time)
	var glow := open * (1.0 - after)
	draw_set_transform(_slot, 0.0, Vector2(1.0, 0.28))
	FxKit.glow(self, Vector2.ZERO, 200.0, Color(_color, 0.55 * glow))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var bar := Vector2(270.0, 5.0)
	draw_rect(Rect2(_slot - Vector2(bar.x / 2.0, 24.0), bar), Color(_color, glow))
	if _time >= BEATS["push"] and after < 1.0:
		draw_set_transform(_slot, 0.0, Vector2(1.7, 0.42))
		FxKit.streaks(self, _sparks, after, Color(_color.lightened(0.4), 1.0 - after), 5.0)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
