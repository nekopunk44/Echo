extends CanvasLayer
## Смена декораций: акт кончился, Цензор ушёл, и съёмочная группа увозит старое место. Последний кадр прежнего места
## оказывается нарисованным на двух холщовых щитах; они трогаются и разъезжаются, а за ними уже новое.
## Слой 11: под плёнкой перемотки (take_fx.gd), над боем и HUD.

const WAIT := 0.42  # пока плёнка перемотки не освободит экран
const JERK := 0.22  # щиты вздрагивают, прежде чем поехать
const RIDE := 1.05
const WOOD := Color("7a4d5c")
const WOOD_DARK := Color("3a2236")
const CANVAS := Color(0.90, 0.86, 0.94)
const PLANK := 16.0

var root := Control.new()
var _picture: Texture2D
var _t := -1.0
var _is_rolling := false


func _ready() -> void:
	layer = 11
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.draw.connect(_draw)
	add_child(root)


## Запомнить прежнее место: зовётся в конце дубля, до хлопушки.
func remember() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var image := get_viewport().get_texture().get_image()
	if image == null or image.is_empty():
		return
	var high := image.get_height()
	# Без шапки и кнопок: на холсте нарисовано место, а не экран.
	var part := image.get_region(Rect2i(0, int(high * 0.13), image.get_width(), int(high * 0.62)))
	part.resize(450, int(450.0 * part.get_height() / part.get_width()), Image.INTERPOLATE_BILINEAR)
	_picture = ImageTexture.create_from_image(part)


func play() -> void:
	if _picture != null:
		_t = 0.0
		_is_rolling = false


func is_playing() -> bool:
	return _t >= 0.0


func stop() -> void:
	_t = -1.0
	_picture = null
	root.queue_redraw()


func _process(delta: float) -> void:
	if _t < 0.0:
		return
	_t += delta
	if not _is_rolling and _t >= WAIT:
		_is_rolling = true
		Sound.play("switch", 0.55, 4.0)
		Sound.play("dash", 0.5, 4.0)
	if _t >= WAIT + JERK + RIDE:
		stop()
	root.queue_redraw()


func _draw() -> void:
	if _t < 0.0 or _picture == null:
		return
	var size := root.size
	var jerk := clampf((_t - WAIT) / JERK, 0.0, 1.0)
	var k := clampf((_t - WAIT - JERK) / RIDE, 0.0, 1.0)
	var away := sin(jerk * PI) * 9.0 + (size.x / 2.0 + 90.0) * k * k * (3.0 - 2.0 * k)
	for side: int in [-1, 1]:
		_draw_flat(side, away, size, sin(_t * 31.0) * 0.004 * (1.0 if k > 0.0 and k < 1.0 else 0.0))


## Половина холста на деревянной раме с колёсами.
func _draw_flat(side: int, away: float, size: Vector2, wobble: float) -> void:
	var half := size.x / 2.0
	var left := (0.0 if side < 0 else half) + away * side
	root.draw_set_transform(Vector2(left + half / 2.0, size.y), wobble * side, Vector2.ONE)
	var box := Rect2(-half / 2.0, -size.y, half, size.y)
	root.draw_rect(box.grow_individual(14.0, 0.0, 14.0, 0.0), Color(0.02, 0.0, 0.05, 0.55))
	# Картинка на весь щит: по высоте, лишнее по бокам обрезано.
	var pic := _picture.get_size()
	var wide := pic.y * size.x / size.y
	var from := Vector2((pic.x - wide) / 2.0 + (0.0 if side < 0 else wide / 2.0), 0.0)
	root.draw_texture_rect_region(_picture, box, Rect2(from, Vector2(wide / 2.0, pic.y)), CANVAS)
	for i in range(1, 4):  # полотнища сшиты
		var x := box.position.x + half * i / 4.0
		root.draw_line(Vector2(x, -size.y), Vector2(x, 0.0), Color(0.05, 0.02, 0.10, 0.28), 3.0)
		root.draw_line(Vector2(x + 3.0, -size.y), Vector2(x + 3.0, 0.0), Color(1.0, 0.95, 1.0, 0.10), 2.0)
	var edge := box.end.x - PLANK if side < 0 else box.position.x  # брус у шва
	for plank: Rect2 in [
		Rect2(edge, -size.y, PLANK, size.y),
		Rect2(box.position.x, -size.y, half, PLANK),
		Rect2(box.position.x, -PLANK * 1.6, half, PLANK),
	]:
		root.draw_rect(plank.grow(3.0), WOOD_DARK)
		root.draw_rect(plank, WOOD)
	for y: float in [-size.y * 0.72, -size.y * 0.30]:  # гвозди
		root.draw_circle(Vector2(edge + PLANK / 2.0, y), 4.0, WOOD_DARK)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
