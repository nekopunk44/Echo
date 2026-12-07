extends Control
## Кино включается: афиша из коробки разворачивается на весь экран, рвётся строками, как кассета на первых секундах,
## и расходится, открывая меню под собой. Живёт поверх полки и её закрытия не замечает.

signal covered  # экран закрыт афишей целиком: полку пора убирать

const Art := preload("res://core/art.gd")
const GROW := 0.30
const HOLD := 0.10
const LEAVE := 0.42
const STRIPS := 22

var _time := -1.0
var _picture: Texture2D
var _from := Rect2()
var _is_covered := false
var _shifts := PackedFloat32Array()


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	z_index = 20  # выше коробок и кассеты: у них свой порядок
	_shifts.resize(STRIPS)
	visible = false
	set_process(false)


func play(picture: Texture2D, from: Rect2) -> void:
	_picture = picture
	_from = from
	_time = 0.0
	_is_covered = false
	for i in STRIPS:
		_shifts[i] = randf_range(0.25, 1.0) * (1.0 if randf() < 0.5 else -1.0)
	visible = true
	set_process(true)
	Sound.play("glitch")


func stop() -> void:
	_time = -1.0
	_picture = null
	visible = false
	set_process(false)


func _process(delta: float) -> void:
	_time += delta
	if not _is_covered and _time >= GROW:
		_is_covered = true
		covered.emit()
	if _time >= GROW + HOLD + LEAVE:
		stop()
	queue_redraw()


func _draw() -> void:
	if _picture == null:
		return
	# Афиша закрывает экран по большей стороне, лишнее уходит за края.
	var full := size
	var image := _picture.get_size()
	var k := maxf(full.x / image.x, full.y / image.y)
	var goal := Rect2((full - image * k) / 2.0, image * k)
	var grow := clampf(_time / GROW, 0.0, 1.0)
	grow = grow * grow * (3.0 - 2.0 * grow)
	var place := Rect2(_from.position.lerp(goal.position, grow), _from.size.lerp(goal.size, grow))
	var leave := clampf((_time - GROW - HOLD) / LEAVE, 0.0, 1.0)
	leave = leave * leave
	var tear := sin(minf(_time / GROW, 1.0) * PI) * 26.0
	for i in STRIPS:
		var part := float(i) / STRIPS
		var source := Rect2(0.0, image.y * part, image.x, image.y / STRIPS)
		var shift := _shifts[i] * (tear + leave * full.x * 1.9)
		var strip := Rect2(
			place.position + Vector2(shift, place.size.y * part), Vector2(place.size.x, place.size.y / STRIPS + 1.0)
		)
		var apart := 6.0 + 22.0 * grow + 60.0 * leave
		if tear > 1.0 or leave > 0.0:
			var ghost := Color(1, 1, 1, 0.5)
			draw_texture_rect_region(
				_picture, Rect2(strip.position - Vector2(apart, 0), strip.size), source, Art.CYAN * ghost
			)
			draw_texture_rect_region(
				_picture, Rect2(strip.position + Vector2(apart, 0), strip.size), source, Art.PINK * ghost
			)
		draw_texture_rect_region(_picture, strip, source)
	# Вспышка кинескопа в миг, когда афиша заняла весь экран.
	var flash := clampf(1.0 - absf(_time - GROW) / 0.11, 0.0, 1.0)
	draw_rect(Rect2(Vector2.ZERO, full), Color(1.0, 0.96, 1.0, 0.55 * flash))
