extends Button
## «Начать смену» — табельные часы. Стрелки показывают настоящее время, из щели торчит карточка Лео. При нажатии она
## уходит в аппарат, тот щёлкает и пробивает отметку, карточка выскакивает — и смена началась (сигнал punched).
## После победы те же часы выдают итог: карточка «Смена окончена» с цифрами и печатью «СНЯТО!», а кнопка зовёт дальше.

signal punched

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const CLOCK := preload("res://assets/menu/props/punch_clock.webp")
const CARD := preload("res://assets/menu/props/time_card.webp")

const FINAL := preload("res://assets/menu/props/final_card.webp")

const SIZE := Vector2(620, 250)
const BODY := Rect2(0, 64, 620, 186)
const DIAL := Vector2(87.5, 163.5)
const SLOT_Y := 78.0  # край щели: ниже него карточку не видно
const CARD_SIZE := Vector2(330, 165)
const CARD_X := 219.0
const CARD_REST := 74.0  # на сколько карточка торчит в покое
const CARD_DEEP := 8.0
const CARD_HIGH := 124.0
const FINAL_SIZE := Vector2(344, 224)
const FINAL_X := 212.0
const FINAL_REST := 200.0
const FINAL_ROWS := [66.0, 95.5, 126.0]  # низ цифр в строках карточки
const INK := Color("120a26")
const RED := Color("e2204e")
# Итоги, с от появления экрана: карточка выезжает, цифры докручиваются, падает печать.
const RISE := Vector2(0.5, 1.1)
const COUNT := Vector2(1.0, 1.9)
const SLAM := 2.1
# Шаги нажатия, с: карточка вниз, удар, вверх, взгляд на отметку.
const DOWN := 0.14
const HIT := 0.22
const UP := 0.36
const END := 0.62

var _time := 0.0
var _act := -1.0  # меньше нуля — ждёт нажатия
var _is_stamped := false
var _stamp := ""
var _title: Label
var _hint: Label
var _results: Array = []  # цифры итоговой карточки; пусто — обычная смена
var _shown := 0.0  # сколько секунд видны итоги
var _is_slammed := false


func _init() -> void:
	size = SIZE
	pivot_offset = BODY.get_center()
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	pressed.connect(_start)
	visibility_changed.connect(_reset)
	_title = _line(Vector2(222, 126), Vector2(370, 84), 40)
	_hint = _line(Vector2(222, 178), Vector2(370, 30), 22)
	show_shift()


func _line(at: Vector2, area: Vector2, font_size: int) -> Label:
	var line := Label.new()
	line.position = at
	line.size = area
	line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	line.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	line.add_theme_font_override("font", Art.BOLD_FONT)
	line.add_theme_font_size_override("font_size", font_size)
	line.add_theme_color_override("font_color", Art.WHITE)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(line)
	return line


## Обычная смена: карточка Лео и «Начать смену».
func show_shift() -> void:
	_results = []
	_title.text = "НАЧАТЬ СМЕНУ"
	_title.position.y = 126.0
	_hint.text = ""
	_reset()


## Итоги после победы: сколько снято дублей, вырезано врагов и какой уровень.
func show_results(takes: int, kills: int, level: int) -> void:
	_results = [takes, kills, level]
	_title.text = "ПРОДОЛЖИТЬ"
	_title.position.y = 112.0
	_hint.text = "в бесконечном режиме"
	_shown = 0.0
	_is_slammed = false
	_reset()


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
	if not _results.is_empty():
		_shown += delta
		if not _is_slammed and _shown >= SLAM:
			_is_slammed = true
			Sound.play("stamp")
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
	var rest := CARD_REST
	var high := CARD_HIGH
	if not _results.is_empty():
		var out := clampf((_shown - RISE.x) / (RISE.y - RISE.x), 0.0, 1.0)
		rest = lerpf(CARD_DEEP, FINAL_REST, 1.0 - pow(1.0 - out, 3.0))
		high = FINAL_REST + 14.0
	if _act < 0.0:
		return rest + 2.0 * sin(_time * 1.7)
	if _act < DOWN:
		var k := _act / DOWN
		return lerpf(rest, CARD_DEEP, k * k)
	if _act < HIT:
		return CARD_DEEP
	var k := clampf((_act - HIT) / (UP - HIT), 0.0, 1.0)
	return lerpf(CARD_DEEP, high, 1.0 - pow(1.0 - k, 3.0))


func _draw() -> void:
	var tall := _card_height()
	if _results.is_empty():
		_draw_card(tall)
	else:
		_draw_results(tall)
	var glow := 0.5 + 0.5 * sin(_time * 2.6)
	draw_set_transform(BODY.get_center() + Vector2(100, 10), 0.0, Vector2(1.0, 0.42))
	FxKit.glow(self, Vector2.ZERO, 330.0, Color(Art.PINK, 0.20 + 0.14 * glow))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	draw_texture_rect(CLOCK, BODY, false)
	draw_colored_polygon(PackedVector2Array([Vector2(202, 148), Vector2(202, 188), Vector2(234, 168)]), Art.WHITE)
	_draw_hands()


## Карточка торчит верхним краем: видна только та её часть, что выше щели.
func _draw_card(tall: float) -> void:
	var part := Vector2(1.0, tall / CARD_SIZE.y)
	draw_texture_rect_region(
		CARD, Rect2(CARD_X, SLOT_Y - tall, CARD_SIZE.x, tall), Rect2(Vector2.ZERO, CARD.get_size() * part)
	)
	if _is_stamped and tall > 60.0:
		draw_set_transform(Vector2(CARD_X + 150.0, SLOT_Y - tall + 101.0), -0.06, Vector2.ONE)
		draw_rect(Rect2(-52, -21, 104, 38), RED, false, 4.0)
		draw_string(Art.OSD_FONT, Vector2(-42, 7), _stamp, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, RED)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_results(tall: float) -> void:
	var top := SLOT_Y - tall
	var part := Vector2(1.0, tall / FINAL_SIZE.y)
	draw_texture_rect_region(
		FINAL, Rect2(FINAL_X, top, FINAL_SIZE.x, tall), Rect2(Vector2.ZERO, FINAL.get_size() * part)
	)
	var grown := smoothstep(COUNT.x, COUNT.y, _shown)
	for i in _results.size():
		if FINAL_ROWS[i] < tall:
			var number := str(roundi(_results[i] * grown))
			var at := Vector2(FINAL_X + 172.0, top + FINAL_ROWS[i] + 6.0)
			draw_string(Art.BOLD_FONT, at, number, HORIZONTAL_ALIGNMENT_RIGHT, 134.0, 27, INK)
	if _is_slammed and tall > 190.0:
		var fall := clampf((_shown - SLAM) / 0.12, 0.0, 1.0)
		var grow := Vector2.ONE * lerpf(2.2, 1.0, fall)
		draw_set_transform(Vector2(FINAL_X + 172.0, top + 161.0), -0.10, grow)
		draw_rect(Rect2(-86, -23, 172, 44), RED, false, 5.0)
		draw_string(Art.BOLD_FONT, Vector2(-86, 12), "СНЯТО!", HORIZONTAL_ALIGNMENT_CENTER, 172.0, 34, RED)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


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
