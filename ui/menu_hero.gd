extends Control
## Выбранный герой на экране выбора: крупный спрайт стоит на полу своей комнаты, дышит и при смене
## появляется с VHS-помехой — цветные копии разъезжаются и сходятся, кадр рвётся на полосы.

const Art := preload("res://core/art.gd")

const SWAP_TIME := 0.38  # сколько длится помеха при смене героя
const SLICES := 10  # на столько полос рвётся кадр в начале помехи

var feet := Vector2(360, 400)  # точка между ступнями в координатах узла
var hero_height := 300.0
var show_ring := true  # в 3D-комнате круг лежит на полу сцены, плоский не нужен
var _texture: Texture2D
var _time := 0.0
var _swap := 1.0  # 0 — помеха только началась, 1 — кадр чистый
var _slice_shift := PackedFloat32Array()
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_slice_shift.resize(SLICES)


## Показать героя; animate = false — без помехи (первое открытие меню).
func show_hero(texture: Texture2D, animate: bool = true) -> void:
	if texture == _texture:
		return
	_texture = texture
	_swap = 0.0 if animate else 1.0
	for i in SLICES:
		_slice_shift[i] = _rng.randf_range(-26.0, 26.0)
	queue_redraw()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	_swap = minf(_swap + delta / SWAP_TIME, 1.0)
	queue_redraw()


func _draw() -> void:
	if _texture == null:
		return
	if show_ring:
		_draw_ring()
	var height := hero_height
	var width := height * _texture.get_width() / _texture.get_height()
	# Дыхание: лёгкое вытягивание вверх от ступней, ступни остаются на месте.
	var breathe := 1.0 + 0.012 * sin(_time * 2.4)
	var rect := Rect2(-width / 2.0, -height, width, height)
	var split := 3.0 + 22.0 * pow(1.0 - _swap, 2.0)
	draw_set_transform(feet, 0.0, Vector2(1.0, breathe))
	# Цветные края, как у сведённой плёнки: в покое едва заметны, при смене разъезжаются.
	draw_texture_rect(_texture, Rect2(rect.position + Vector2(-split, 0), rect.size), false, Color(Art.CYAN, 0.55))
	draw_texture_rect(_texture, Rect2(rect.position + Vector2(split, 0), rect.size), false, Color(Art.PINK, 0.55))
	if _swap < 0.45:
		_draw_torn(rect)
	else:
		draw_texture_rect(_texture, rect, false)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Круг под ногами, как у героя на арене, и мягкая тень.
func _draw_ring() -> void:
	draw_set_transform(feet, 0.0, Vector2(1.0, 0.3))
	var radius := hero_height * 0.34
	draw_circle(Vector2.ZERO, radius * 1.15, Color(0, 0, 0, 0.45))
	draw_circle(Vector2.ZERO, radius, Color(Art.CYAN, 0.10))
	var pulse := 0.6 + 0.25 * sin(_time * 3.0)
	draw_arc(Vector2.ZERO, radius, 0.0, TAU, 64, Color(Art.CYAN, pulse), 5.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Кадр, порванный на горизонтальные полосы: каждая сдвинута по-своему, сдвиг гаснет к концу помехи.
func _draw_torn(rect: Rect2) -> void:
	var fade := 1.0 - _swap / 0.45
	var tex_size := _texture.get_size()
	for i in SLICES:
		var y0 := float(i) / SLICES
		var src := Rect2(0, tex_size.y * y0, tex_size.x, tex_size.y / SLICES)
		var dst := Rect2(
			rect.position + Vector2(_slice_shift[i] * fade, rect.size.y * y0),
			Vector2(rect.size.x, rect.size.y / SLICES)
		)
		draw_texture_rect_region(_texture, dst, src)
