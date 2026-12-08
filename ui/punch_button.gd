extends Button
## «Начать смену» — табельные часы. Стрелки показывают настоящее время, из щели торчит карточка Лео. При нажатии она
## уходит в аппарат, тот щёлкает и пробивает отметку, карточка выскакивает — и смена началась (сигнал punched).

signal punched

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const CLOCK := preload("res://assets/menu/props/punch_clock.webp")
const CARD := preload("res://assets/menu/props/time_card.webp")

const SIZE := Vector2(620, 250)
const BODY := Rect2(0, 64, 620, 186)
const DIAL := Vector2(87.5, 163.5)
const SLOT_Y := 78.0  # край щели: ниже него карточку не видно
const CARD_SIZE := Vector2(330, 165)
const CARD_X := 219.0
const CARD_REST := 74.0  # на сколько карточка торчит в покое
const CARD_DEEP := 8.0
const CARD_HIGH := 124.0
const INK := Color("120a26")
# Шаги нажатия, с: карточка вниз, удар, вверх, взгляд на отметку.
const DOWN := 0.14
const HIT := 0.22
const UP := 0.36
const END := 0.62

var _time := 0.0
var _act := -1.0  # меньше нуля — ждёт нажатия
var _is_stamped := false
var _stamp := ""


func _init() -> void:
	size = SIZE
	pivot_offset = BODY.get_center()
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	pressed.connect(_start)
	visibility_changed.connect(_reset)
	var title := Label.new()
	title.text = "НАЧАТЬ СМЕНУ"
	title.position = Vector2(222, 126)
	title.size = Vector2(370, 84)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.add_theme_font_override("font", Art.BOLD_FONT)
	title.add_theme_font_size_override("font_size", 40)
	title.add_theme_color_override("font_color", Art.WHITE)
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(title)


func _reset() -> void:
	_act = -1.0
	_is_stamped = false
	scale = Vector2.ONE


func _start() -> void:
	if _act >= 0.0:
		return
	_act = 0.0
	_is_stamped = false
	Sound.play("switch")


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	if _act >= 0.0:
		_act += delta
		if not _is_stamped and _act >= HIT:
			_is_stamped = true
			var now := Time.get_time_dict_from_system()
			_stamp = "%02d:%02d" % [now["hour"], now["minute"]]
			Sound.play("stamp")
		var jolt := clampf(1.0 - absf(_act - HIT) / 0.10, 0.0, 1.0)
		scale = Vector2(1.0 + 0.018 * jolt, 1.0 - 0.05 * jolt)
		if _act >= END:
			_act = -1.0
			punched.emit()
	queue_redraw()


## На сколько карточка торчит из щели.
func _card_height() -> float:
	if _act < 0.0:
		return CARD_REST + 2.0 * sin(_time * 1.7)
	if _act < DOWN:
		var k := _act / DOWN
		return lerpf(CARD_REST, CARD_DEEP, k * k)
	if _act < HIT:
		return CARD_DEEP
	var k := clampf((_act - HIT) / (UP - HIT), 0.0, 1.0)
	return lerpf(CARD_DEEP, CARD_HIGH, 1.0 - pow(1.0 - k, 3.0))


func _draw() -> void:
	var tall := _card_height()
	var part := tall / CARD_SIZE.y
	# Карточка торчит верхним краем: видна только та её часть, что выше щели.
	var place := Rect2(CARD_X, SLOT_Y - tall, CARD_SIZE.x, tall)
	draw_texture_rect_region(CARD, place, Rect2(Vector2.ZERO, CARD.get_size() * Vector2(1.0, part)))
	if _is_stamped and tall > 60.0:
		draw_set_transform(Vector2(CARD_X + 150.0, SLOT_Y - tall + 101.0), -0.06, Vector2.ONE)
		var red := Color("e2204e")
		draw_rect(Rect2(-52, -21, 104, 38), red, false, 4.0)
		draw_string(Art.OSD_FONT, Vector2(-42, 7), _stamp, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, red)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var glow := 0.5 + 0.5 * sin(_time * 2.6)
	draw_set_transform(BODY.get_center() + Vector2(100, 10), 0.0, Vector2(1.0, 0.42))
	FxKit.glow(self, Vector2.ZERO, 330.0, Color(Art.PINK, 0.20 + 0.14 * glow))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	draw_texture_rect(CLOCK, BODY, false)
	draw_colored_polygon(PackedVector2Array([Vector2(202, 148), Vector2(202, 188), Vector2(234, 168)]), Art.WHITE)
	_draw_hands()


func _draw_hands() -> void:
	var now := Time.get_time_dict_from_system()
	var minutes: float = now["minute"] + now["second"] / 60.0
	var hours: float = now["hour"] % 12 + minutes / 60.0
	for hand: Array in [
		[hours / 12.0, 27.0, 8.0, INK], [minutes / 60.0, 40.0, 6.0, INK], [now["second"] / 60.0, 42.0, 2.5, Art.PINK]
	]:
		var way := Vector2.from_angle(hand[0] * TAU - PI / 2.0)
		draw_line(DIAL - way * 8.0, DIAL + way * hand[1], hand[3], hand[2], true)
	draw_circle(DIAL, 6.0, Art.PINK)
	draw_circle(DIAL, 2.5, INK)
