extends Button
## Вход в видеопрокат с экрана выбора: коробка той кассеты, что пойдёт в забег, и ярлык под ней.
## Раз в несколько секунд коробка шевелится, чтобы было видно, что её можно взять.

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const BOX := "res://assets/menu/props/box_%s.webp"
const SIZE := Vector2(156, 246)
const BOX_SIZE := Vector2(124, 195)
const TILT := 0.07
const LIGHT := Color(1.35, 1.35, 1.35)  # виньетка меню гасит угол, где стоит коробка
const NUDGE_EVERY := 4.6
const NUDGE_LENGTH := 0.7

var tag: Label
var _tag_plate: Panel
var _picture: Texture2D
var _color := Color.WHITE
var _time := 0.0


func _init() -> void:
	size = SIZE
	pivot_offset = SIZE / 2.0
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	button_down.connect(func(): scale = Vector2.ONE * 0.94)
	button_up.connect(func(): scale = Vector2.ONE)
	_tag_plate = Panel.new()
	_tag_plate.position = Vector2(2, 198)
	_tag_plate.size = Vector2(152, 44)
	_tag_plate.pivot_offset = Vector2(76, 22)
	_tag_plate.rotation = -0.05
	_tag_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_tag_plate)
	tag = Label.new()
	tag.text = "КАССЕТЫ"
	tag.size = _tag_plate.size
	tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tag.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	tag.add_theme_font_override("font", Art.BOLD_FONT)
	tag.add_theme_font_size_override("font_size", 25)
	tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tag_plate.add_child(tag)


## cover — имя афиши из assets/covers, color — цвет её жанра.
func show_tape(cover: String, color: Color) -> void:
	_picture = load(BOX % cover)
	_color = color
	tag.add_theme_color_override("font_color", color)
	var plate := StyleBoxFlat.new()
	plate.bg_color = Color("120a26")
	plate.border_color = color
	plate.set_border_width_all(4)
	plate.set_corner_radius_all(6)
	_tag_plate.add_theme_stylebox_override("panel", plate)
	queue_redraw()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	if fposmod(_time, NUDGE_EVERY) < NUDGE_LENGTH + 0.1:
		queue_redraw()


func _draw() -> void:
	if _picture == null:
		return
	var k := clampf(fposmod(_time, NUDGE_EVERY) / NUDGE_LENGTH, 0.0, 1.0)
	var nudge := sin(k * TAU * 2.0) * (1.0 - k)
	var foot := Vector2(SIZE.x / 2.0, BOX_SIZE.y + 8.0)
	FxKit.glow(self, foot - Vector2(0, BOX_SIZE.y * 0.5), 150.0, Color(_color, 0.55))
	draw_set_transform(foot + Vector2(6, -4), TILT + nudge * 0.05, Vector2.ONE)
	draw_rect(Rect2(Vector2(-BOX_SIZE.x / 2.0 + 8.0, -BOX_SIZE.y + 10.0), BOX_SIZE), Color(0, 0, 0, 0.45))
	draw_set_transform(foot - Vector2(0, 5.0 * absf(nudge)), TILT + nudge * 0.05, Vector2.ONE)
	draw_texture_rect(_picture, Rect2(Vector2(-BOX_SIZE.x / 2.0, -BOX_SIZE.y), BOX_SIZE), false, LIGHT)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
