extends Control
## Бейдж сотрудника на экране выбора: фото, имя, должность и черта героя. Висит на шнурке и покачивается,
## при смене героя подпрыгивает, будто его только что повесили.

const Art := preload("res://core/art.gd")
const CARD := preload("res://assets/menu/props/badge.webp")

const SIZE := Vector2(460, 196)
const HANG := Vector2(230, -170)  # за эту точку бейдж висит: выше края экрана
const PHOTO := Rect2(19, 69, 104, 109)
const INK := Color("120a26")
const SWAY := 0.011  # рад

var room_label: Label
var name_label: Label
var trait_label: Label
var _photo: Texture2D
var _time := 0.0
var _swing := 0.0  # размах после смены героя, гаснет
var _swing_time := 0.0


func _init() -> void:
	size = SIZE
	pivot_offset = HANG
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	name_label = _label(Vector2(140, 60), Vector2(210, 48), 38, INK)
	name_label.add_theme_font_override("font", Art.BOLD_FONT)
	room_label = _label(Vector2(140, 104), Vector2(300, 24), 20, Color("8a2a9a"))
	room_label.add_theme_font_override("font", Art.BOLD_FONT)
	trait_label = _label(Vector2(140, 128), Vector2(304, 54), 20, INK)
	trait_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	trait_label.add_theme_constant_override("line_spacing", -2)


## hero — чьё фото, info — строка героя из upgrades.gd, room — где он работает.
func show_hero(hero: String, info: Dictionary, room: String, animate: bool) -> void:
	var path := "res://assets/heroes/%s_photo.webp" % hero
	if ResourceLoader.exists(path):  # снимок для пропуска, со своей мимикой
		_photo = load(path)
	else:
		var picture := Art.hero_texture(hero)
		var side := picture.get_width() * 0.78
		var face := AtlasTexture.new()
		face.atlas = picture
		var left := (picture.get_width() - side) / 2.0
		face.region = Rect2(left, 0.0, side, side * PHOTO.size.y / PHOTO.size.x)
		_photo = face
	name_label.text = info["name"]
	# Имя длиннее «Охранника» не должно наехать на штрихкод.
	name_label.add_theme_font_size_override(
		"font_size", 38 if info["name"].length() <= 7 else 34 if info["name"].length() <= 9 else 29
	)
	room_label.text = room
	trait_label.text = info["trait"]
	if animate:
		_swing = 0.075
		_swing_time = 0.0
	queue_redraw()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	_swing_time += delta
	_swing *= exp(-2.6 * delta)
	rotation = -0.014 + SWAY * sin(_time * 1.3) + _swing * cos(_swing_time * 9.0)


func _draw() -> void:
	# Шнурок: две полосы ткани сходятся к карабину.
	var clip := Vector2(230, 30)
	for side: float in [-1.0, 1.0]:
		var top := Vector2(230 + side * 34.0, HANG.y)
		var band := PackedVector2Array(
			[top + Vector2(-11, 0), top + Vector2(11, 0), clip + Vector2(9, 0), clip + Vector2(-9, 0)]
		)
		draw_colored_polygon(band, Color("0f9fb0") if side < 0.0 else Color("00d8f0"))
		draw_polyline(band, INK, 4.0, true)
	draw_texture_rect(CARD, Rect2(Vector2.ZERO, SIZE), false)
	if _photo != null:
		draw_texture_rect(_photo, PHOTO, false)
	draw_rect(Rect2(clip - Vector2(13, 14), Vector2(26, 30)), INK)
	draw_rect(Rect2(clip - Vector2(9, 10), Vector2(18, 22)), Color("d9d2ea"))
	draw_circle(clip + Vector2(0, 2), 4.0, INK)


func _label(at: Vector2, area: Vector2, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.position = at
	label.size = area
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)
	return label
