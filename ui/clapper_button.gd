extends Button
## «Кампания» — хлопушка. Мелом на доске написано, какой фильм снимают и кто в роли. Планка приоткрыта и подрагивает,
## при нажатии хлопает, и только потом начинается съёмка (сигнал clapped).

signal clapped

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const BOARD := preload("res://assets/menu/props/clapper.webp")
const STICK := preload("res://assets/menu/props/clapper_stick.webp")

const SIZE := Vector2(452, 228)
const BOARD_AT := Rect2(0, 48, 452, 178)
const STICK_SIZE := Vector2(452, 46)
const HINGE := Vector2(23, 50)
const OPEN := -0.12  # рад: на столько приоткрыта планка
const LIFT := -0.21  # замах перед хлопком
const CLAP_AT := 0.16  # с: планка легла на доску
const CLAP_END := 0.42

var _film: Label
var _role: Label
var _time := 0.0
var _clap := -1.0  # меньше нуля — не хлопает
var _is_shut := false
var _sparks: Array = []


func _init() -> void:
	size = SIZE
	pivot_offset = SIZE / 2.0
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	pressed.connect(_start)
	visibility_changed.connect(func(): _clap = -1.0)
	var title := _label(Vector2(98, 60), Vector2(340, 78), 50, Art.WHITE)
	title.text = "КАМПАНИЯ"
	title.add_theme_font_override("font", Art.BOLD_FONT)
	for i in 2:
		var x := 24.0 + i * 216.0
		_label(Vector2(x, 148), Vector2(190, 24), 19, Color("ffd6e8")).text = ["фильм", "в роли"][i]
		var value := _label(Vector2(x, 172), Vector2(196, 36), 27, Art.WHITE)
		value.add_theme_font_override("font", Art.BOLD_FONT)
		if i == 0:
			_film = value
		else:
			_role = value


func show_film(film: String) -> void:
	_film.text = film


func show_role(role: String) -> void:
	_role.text = role


func _start() -> void:
	if _clap >= 0.0:
		return
	_clap = 0.0
	_is_shut = false
	_sparks = FxKit.spray(10, 45.0, 95.0)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	if _clap >= 0.0:
		_clap += delta
		if not _is_shut and _clap >= CLAP_AT:
			_is_shut = true
			Sound.play("clap")
		if _clap >= CLAP_END:
			_clap = -1.0
			clapped.emit()
	var jolt := clampf(1.0 - (_clap - CLAP_AT) / 0.14, 0.0, 1.0) if _is_shut and _clap >= 0.0 else 0.0
	scale = Vector2(1.0 + 0.02 * jolt, 1.0 - 0.045 * jolt)
	queue_redraw()


func _stick_angle() -> float:
	if _clap < 0.0:
		return OPEN + 0.012 * sin(_time * 2.6) + 0.02 * maxf(0.0, sin(_time * 1.1) - 0.93) * sin(_time * 40.0) * 8.0
	if _clap < CLAP_AT * 0.6:  # замах
		return lerpf(OPEN, LIFT, sin(_clap / (CLAP_AT * 0.6) * PI / 2.0))
	if _clap < CLAP_AT:
		var k := (_clap - CLAP_AT * 0.6) / (CLAP_AT * 0.4)
		return lerpf(LIFT, 0.0, k * k)
	return 0.0


func _draw() -> void:
	var breath := 0.5 + 0.5 * sin(_time * 2.6)
	draw_set_transform(BOARD_AT.get_center(), 0.0, Vector2(1.0, 0.52))
	FxKit.glow(self, Vector2.ZERO, 280.0, Color(Art.PINK, 0.20 + 0.14 * breath))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	draw_texture_rect(BOARD, BOARD_AT, false)
	draw_colored_polygon(PackedVector2Array([Vector2(48, 78), Vector2(48, 120), Vector2(84, 99)]), Art.WHITE)
	draw_set_transform(HINGE, _stick_angle(), Vector2.ONE)
	draw_texture_rect(STICK, Rect2(-Vector2(23, 23), STICK_SIZE), false)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if _is_shut and _clap >= 0.0:
		var k := clampf((_clap - CLAP_AT) / 0.24, 0.0, 1.0)
		draw_set_transform(Vector2(330, 52), 0.0, Vector2(1.6, 0.7))
		FxKit.streaks(self, _sparks, k, Art.YELLOW, 6.0)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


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
