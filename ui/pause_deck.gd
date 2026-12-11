extends Control
## Магнитофон экрана паузы: выезжает снизу, из горловины торчит кассета идущего фильма, на табло мигает PAUSE. Три
## клавиши: продолжить, настройки, в меню. Первое касание «В меню» выталкивает кассету наверх и переспрашивает —
## видно, что забег сейчас вынут; если передумал, кассета сама уходит обратно. Рисунок — tools/art/pause_props.py.

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const KEY_PLAY := preload("res://assets/menu/props/pause_key_play.webp")
const KEY := preload("res://assets/menu/props/pause_key.webp")
const KEY_HOT := preload("res://assets/menu/props/pause_key_hot.webp")
const DeckKey := preload("res://ui/deck_key.gd")
const DECK := "res://assets/menu/props/pause_deck.webp"
const TAPE := "res://assets/covers/tape_%s.webp"

const SIZE := Vector2(700, 566)
const REST := Vector2(10, 702)  # на рамке 720×1280: клавиши под большим пальцем, над аппаратом виден стоп-кадр
const LIP := 66.0  # край горловины: ниже кассету закрывает корпус
const TAPE_SIZE := Vector2(464, 256)
const HUB := 139.0 / 464.0  # втулки от середины, доля ширины кассеты
const TAPE_REST := 78.0  # на сколько кассета торчит
const TAPE_OUT := 238.0
const TAPE_IN := -8.0
const GLASS := Rect2(34, 108, 632, 88)
const INK := Color("120a26")
const GLOW := Color("6af4ff")
const BLINK_MS := 600  # значок паузы мигает, как экранное меню видеомагнитофона
const RISE := 0.42
const FALL := 0.20
const KEYS := [
	["ПРОДОЛЖИТЬ", Rect2(34, 230, 632, 112), 38, "play", 126.0],
	["НАСТРОЙКИ", Rect2(34, 376, 303, 100), 27, "cog", 50.0],
	["В МЕНЮ", Rect2(363, 376, 303, 100), 27, "eject", 50.0],
]

var keys: Array[DeckKey] = []
var is_armed := false  # кассета вытолкнута, ждём второго касания
var _is_up := false
var _shown := 0.0  # 0 — аппарат за нижним краем, 1 — на месте
var _tape_up := TAPE_REST
var _tape_speed := 0.0
var _spin := 0.0
var _tape: Texture2D
var _film := ""
var _body: TextureRect
var _behind: Control
var _screen: Control


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_STOP
	_behind = _layer(_draw_tape)
	_body = TextureRect.new()
	_body.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_body.stretch_mode = TextureRect.STRETCH_SCALE
	_body.size = SIZE
	_body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_body)
	_screen = _layer(_draw_screen)
	for def: Array in KEYS:
		var key := DeckKey.new(def[0], def[1], def[2], KEY_PLAY if keys.is_empty() else KEY, def[3], def[4])
		add_child(key)
		keys.append(key)


func _layer(painter: Callable) -> Control:
	var layer := Control.new()
	layer.size = SIZE
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.draw.connect(painter)
	add_child(layer)
	return layer


## film — название на табло, cover — чья кассета в аппарате.
func rise(film: String, cover: String) -> void:
	_film = film
	_body.texture = load(DECK)
	_tape = load(TAPE % cover)
	_is_up = true
	is_armed = false
	_shown = 0.0
	_tape_up = TAPE_IN  # пока аппарат едет, кассета сидит глубоко, потом её приподнимает
	_tape_speed = 0.0
	mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_ENABLED
	tick(0.0)


## Аппарат уезжает и касаний уже не ловит: бой под ним идёт.
func fall() -> void:
	_is_up = false
	is_armed = false
	mouse_behavior_recursive = Control.MOUSE_BEHAVIOR_DISABLED


## Убрать сразу.
func drop() -> void:
	fall()
	_shown = 0.0
	_body.texture = null
	_tape = null


func shown() -> float:
	return _shown


func tick(delta: float) -> void:
	_shown = clampf(_shown + (delta / RISE if _is_up else -delta / FALL), 0.0, 1.0)
	var k := _shown
	if _is_up:
		k = 1.0 + 2.2 * pow(_shown - 1.0, 3.0) + 1.2 * pow(_shown - 1.0, 2.0)
	position = REST + Vector2(0, (SIZE.y + 420.0) * (1.0 - k))
	var goal := TAPE_IN
	if _is_up and _shown > 0.55:
		goal = TAPE_OUT if is_armed else TAPE_REST
	# Кассету толкает пружина: выскакивает с перелётом.
	var step := minf(delta, 0.033)
	_tape_speed += (goal - _tape_up) * 420.0 * step
	_tape_speed *= exp(-step * 24.0)
	_tape_up += _tape_speed * step
	if not _is_up:
		_spin += delta * 14.0  # плёнка пошла
	_behind.queue_redraw()
	_screen.queue_redraw()
	keys[2].face = KEY_HOT if is_armed else KEY
	for key: DeckKey in keys:
		key.tick()


func _draw_tape() -> void:
	if _tape == null:
		return
	var at := Vector2(SIZE.x / 2.0, LIP - _tape_up + TAPE_SIZE.y / 2.0)
	var tilt := 0.03 * clampf((_tape_up - TAPE_REST) / (TAPE_OUT - TAPE_REST), 0.0, 1.0)
	_behind.draw_set_transform(at, tilt, Vector2.ONE)
	_behind.draw_texture_rect(_tape, Rect2(-TAPE_SIZE / 2.0, TAPE_SIZE), false)
	for side: float in [-1.0, 1.0]:
		var hub := Vector2(TAPE_SIZE.x * HUB * side, 0.0)
		_behind.draw_circle(hub, 29.0, Art.WHITE)
		_behind.draw_circle(hub, 18.0, INK)
		for i in 6:
			var way := Vector2.from_angle(_spin + i * TAU / 6.0)
			_behind.draw_line(hub + way * 20.0, hub + way * 11.0, Art.WHITE, 5.5)
	_behind.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_screen() -> void:
	var is_lit := (Time.get_ticks_msec() / BLINK_MS) % 2 == 0
	var middle := GLASS.get_center().y
	if is_armed:
		if is_lit:
			_text("ВЫНУТЬ КАССЕТУ?", GLASS.position.x, GLASS.size.x, middle + 15.0, 30, Color("ffd23a"))
		return
	if is_lit:
		for x: float in [64.0, 88.0]:
			FxKit.glow(_screen, Vector2(x + 7.0, middle), 44.0, Color(GLOW, 0.28))
			_screen.draw_rect(Rect2(x, middle - 21.0, 14, 42), GLOW)
	_text("PAUSE", 124.0, 220.0, middle + 21.0, 40, GLOW, HORIZONTAL_ALIGNMENT_LEFT)
	_text(_film, 370.0, 272.0, middle + 13.0, 24, Color(GLOW, 0.72), HORIZONTAL_ALIGNMENT_RIGHT)


## Светящиеся буквы табло: размытый ореол и сами буквы.
func _text(
	text: String,
	x: float,
	width: float,
	base: float,
	font_size: int,
	color: Color,
	align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_CENTER
) -> void:
	for halo: Array in [[16, 0.10], [8, 0.14]]:
		_screen.draw_string_outline(
			Art.OSD_FONT, Vector2(x, base), text, align, width, font_size, halo[0], Color(color, halo[1])
		)
	_screen.draw_string(Art.OSD_FONT, Vector2(x, base), text, align, width, font_size, color)
