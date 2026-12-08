extends Control
## Кино включается: афиша с экрана телевизора разворачивается на весь экран, рвётся строками, как кассета на первых
## секундах, и расходится, открывая меню под собой. Живёт поверх полки и её закрытия не замечает.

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
	# Растут и сама картинка, и видимая часть афиши: у телевизора, афиши и телефона разные пропорции.
	var full := size
	var image := _picture.get_size()
	var grow := clampf(_time / GROW, 0.0, 1.0)
	grow = grow * grow * (3.0 - 2.0 * grow)
	var place := Rect2(_from.position.lerp(Vector2.ZERO, grow), _from.size.lerp(full, grow))
	var first := _window(image, _from.size, 0.3)
	var last := _window(image, full, 0.5)
	var shown := Rect2(first.position.lerp(last.position, grow), first.size.lerp(last.size, grow))
	var leave := clampf((_time - GROW - HOLD) / LEAVE, 0.0, 1.0)
	leave = leave * leave
	var tear := sin(minf(_time / GROW, 1.0) * PI) * 26.0
	for i in STRIPS:
		var part := float(i) / STRIPS
		var source := Rect2(
			shown.position + Vector2(0.0, shown.size.y * part), Vector2(shown.size.x, shown.size.y / STRIPS)
		)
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


## Часть картинки под рамку такой формы; share — от верха (0) или от низа (1) её отсчитывать.
func _window(image: Vector2, frame: Vector2, share: float) -> Rect2:
	var k := minf(image.x / frame.x, image.y / frame.y)
	return Rect2((image - frame * k) * Vector2(0.5, share), frame * k)
