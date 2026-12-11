extends CanvasLayer
## Экран смерти «ОБРЫВ ПЛЁНКИ»: три выбора — вернуться (за жетон или за рекламу), начать заново, в меню.
## Бой отъезжает и оказывается кадром на киноленте, лента рвётся прямо на герое (torn_film.gd). Кнопки — вещи:
## липкая лента «Вернуться» (splice_tape.gd), хлопушка «Заново» (retake_slate.gd), световой короб «В меню».
## Возврат за жетон — склейка: лента прыгает на разрыв, концы сходятся, и только потом время откатывается.
## Пока идёт показ, кнопки не нажимаются: палец, жавший на стик в момент смерти, не выберет за игрока.
## Работает при get_tree().paused = true (process_mode = ALWAYS). Все часы идут по delta, а не по настенному
## времени: дымовой прогон на --fixed-fps быстрее настоящего.
## Ввод: тап по кнопке; на ПК ещё Space/R — вернуться, Enter — заново, Esc — в меню.

signal rewind_requested
signal restart_requested
signal menu_requested

const Art := preload("res://core/art.gd")
const FilmScript := preload("res://ui/torn_film.gd")
const TapeScript := preload("res://ui/splice_tape.gd")
const SlateScript := preload("res://ui/retake_slate.gd")
const EXIT_SIGN := preload("res://assets/menu/props/exit.webp")
const TITLE := "res://assets/menu/props/death_title.webp"

const NIGHT := Color("0b0416")
const FILM_AT := Vector2(360, 556)
const TITLE_SIZE := Vector2(560, 275)
const TITLE_REST := Vector2(80, 26)
const TITLE_AT := 0.56  # заголовок падает, когда лента уже лопнула
const TITLE_TIME := 0.26
const TAPE_AT := Vector2(360, 914)
const SLATE_AT := Vector2(28, 1034)
const EXIT_AT := Vector2(392, 1098)
const EXIT_SIZE := Vector2(300, 108)
const EXIT_PART := Rect2(0, 24, 460, 166)  # короб без подвесов: он прислонён, а не висит
const THINGS_AT := 0.62  # лента, хлопушка и короб влетают по очереди
const THINGS_STEP := 0.07
const THINGS_TIME := 0.28
const SHOW_TIME := 1.05  # к этому моменту всё на местах и кнопки принимают нажатия
const WAIT_ALPHA := 0.5

var root: Control
var frame: Control  # вёрстка 720×1280 у низа экрана: кнопки под большим пальцем
var rewind_button: Button
var restart_button: Button
var menu_button: Button
var _film
var _title: TextureRect
var _shade: TextureRect
var _flash: ColorRect
var _t := 0.0
var _via_ad := false
var _revive_ok := true
var _ad_waiting := false
var _is_splicing := false
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 10  # как у выбора плёнки, ниже меню (20)
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	add_child(root)
	var night := ColorRect.new()
	night.color = NIGHT
	night.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(night)  # съедает тапы мимо кнопок
	frame = Art.frame(root, 1.0)
	_film = FilmScript.new()
	frame.add_child(_film)
	_shade = _dusk()
	frame.add_child(_shade)
	_title = TextureRect.new()
	_title.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_title.stretch_mode = TextureRect.STRETCH_SCALE
	_title.size = TITLE_SIZE
	_title.pivot_offset = TITLE_SIZE / 2.0
	_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(_title)
	restart_button = SlateScript.new()
	frame.add_child(restart_button)
	menu_button = _exit_sign()
	frame.add_child(menu_button)
	rewind_button = TapeScript.new()
	frame.add_child(rewind_button)
	rewind_button.pressed.connect(_on_rewind)
	restart_button.pressed.connect(_on_choice.bind(restart_requested))
	menu_button.pressed.connect(_on_choice.bind(menu_requested))
	_flash = ColorRect.new()
	_flash.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_flash)


## Книзу темнее: лента уходит в тень, а кнопки читаются.
func _dusk() -> TextureRect:
	var gradient := Gradient.new()
	gradient.set_color(0, Color(NIGHT, 0.0))
	gradient.set_color(1, Color(NIGHT, 0.94))
	var picture := GradientTexture2D.new()
	picture.gradient = gradient
	picture.width = 4
	picture.height = 128
	picture.fill_to = Vector2(0, 0.62)
	var rect := TextureRect.new()
	rect.texture = picture
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.position = Vector2(-40, 800)
	rect.size = Vector2(800, 520)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return rect


func _exit_sign() -> Button:
	var sign_button := Button.new()
	sign_button.size = EXIT_SIZE
	sign_button.pivot_offset = EXIT_SIZE / 2.0
	sign_button.rotation = 0.03
	sign_button.focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		sign_button.add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	sign_button.draw.connect(
		func(): sign_button.draw_texture_rect_region(EXIT_SIGN, Rect2(Vector2.ZERO, EXIT_SIZE), EXIT_PART)
	)
	return sign_button


## Показать экран. tokens — жетонов на руках; revive_ok — вернуться можно (жетон или ролик);
## via_ad — вернуться только через ролик; portrait — снимок боя в миг смерти, он станет кадром на ленте.
func open(tokens: int, revive_ok: bool, via_ad: bool, portrait: Texture2D) -> void:
	rewind_button.tokens = tokens
	_revive_ok = revive_ok
	_via_ad = via_ad and revive_ok
	_ad_waiting = false
	_is_splicing = false
	_t = 0.0
	_rng.seed = 7
	root.visible = true
	_title.texture = load(TITLE)
	_film.start(portrait)
	rewind_button.reset()
	_layout(0.0)


## Жетонов нет: «вернуться» стоит просмотра ролика, на кнопке знак ролика вместо жетона.
func is_ad_mode() -> bool:
	return _via_ad


## Пока идёт ролик, экран ничего не принимает: иначе «В меню» во время ролика закончило бы забег за спиной.
func set_ad_waiting(on: bool) -> void:
	_ad_waiting = on
	_layout(0.0)


## Ролик закрыт без награды. Можно ещё раз — кнопка остаётся; нельзя — гаснет.
func show_ad_declined(can_retry: bool) -> void:
	_revive_ok = can_retry
	_layout(0.0)


## Большие картинки в памяти, только пока экран открыт.
func close() -> void:
	root.visible = false
	_ad_waiting = false
	_is_splicing = false
	_title.texture = null
	_film.turn_off()


func is_open() -> bool:
	return root.visible


## Пока идёт показ или ролик, экран ничего не принимает.
func is_locked() -> bool:
	return root.visible and (_t < SHOW_TIME or _ad_waiting)


func _process(delta: float) -> void:
	if not root.visible:
		return
	_t += delta
	_film.tick(delta)
	_layout(delta)
	if _is_splicing and _film.is_spliced():
		_is_splicing = false
		rewind_requested.emit()


func _layout(delta: float) -> void:
	# На вытянутом экране сверху есть место: лента и заголовок поднимаются, кнопки остаются у пальца.
	var spare := frame.global_position.y
	_film.position = FILM_AT - Vector2(0, spare * 0.32)
	_flash.color = Color(1.0, 0.95, 0.85, 0.85 * pow(clampf(1.0 - _t / 0.16, 0.0, 1.0), 2.0))
	_flash.visible = _t < 0.16
	var k := clampf((_t - TITLE_AT) / TITLE_TIME, 0.0, 1.0)
	var jitter := Vector2.ZERO
	if k >= 1.0 and fposmod(_t, 2.6) < 0.12:  # изредка дёргается, как рваная плёнка в рамке
		jitter = Vector2(_rng.randf_range(-6.0, 6.0), _rng.randf_range(-3.0, 3.0))
	_title.position = TITLE_REST - Vector2(0, spare * 0.62) + Vector2(0, -260.0 * (1.0 - _ease_back(k))) + jitter
	_title.scale = Vector2.ONE * lerpf(1.7, 1.0, _ease_back(k))
	_title.rotation = lerpf(-0.12, 0.0, k)
	_title.modulate.a = clampf(k * 2.5, 0.0, 1.0)
	_shade.modulate.a = clampf((_t - TITLE_AT) / 0.3, 0.0, 1.0)
	rewind_button.can_revive = _revive_ok
	rewind_button.is_for_ad = _via_ad
	rewind_button.is_ad_running = _ad_waiting
	var rest := TAPE_AT + Vector2(820.0 * (1.0 - _arrival(0)), 0)
	rewind_button.tick(delta, rest, _film.position, atan(FilmScript.SLOPE))
	restart_button.position = SLATE_AT + Vector2(-460.0 * (1.0 - _arrival(1)), 0)
	restart_button.tick(delta)
	menu_button.position = EXIT_AT + Vector2(460.0 * (1.0 - _arrival(2)), 0)
	menu_button.scale = Vector2.ONE * (0.95 if menu_button.is_pressed() else 1.0)
	var is_busy := _t < SHOW_TIME or _ad_waiting or _is_splicing
	for button: Button in [rewind_button, restart_button, menu_button]:
		button.disabled = is_busy or (button == rewind_button and not _revive_ok)
	for button: Button in [restart_button, menu_button]:
		button.modulate.a = WAIT_ALPHA if _ad_waiting or _is_splicing else 1.0


## Вещь номер index влетает с перелётом: 0 — ещё за краем, 1 — на месте.
func _arrival(index: int) -> float:
	return _ease_back(clampf((_t - THINGS_AT - index * THINGS_STEP) / THINGS_TIME, 0.0, 1.0))


## За жетон сначала клеят ленту, за рекламу сразу идёт ролик.
func _on_rewind() -> void:
	if is_locked() or _is_splicing or not _revive_ok:
		return
	if _via_ad:
		_on_choice(rewind_requested)
		return
	_is_splicing = true
	Sound.play("token")
	rewind_button.fly()
	_film.splice()


func _on_choice(sig: Signal) -> void:
	if not is_locked() and not _is_splicing:
		Sound.play("click")
		sig.emit()


func _input(event: InputEvent) -> void:
	if not root.visible:
		return
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	match key.keycode:
		KEY_SPACE, KEY_R:
			_on_rewind()
		KEY_ENTER, KEY_KP_ENTER:
			_on_choice(restart_requested)
		KEY_ESCAPE:
			_on_choice(menu_requested)
		_:
			return  # клавиши движения экран не трогают
	# Без этого Esc дошёл бы до main._input.
	get_viewport().set_input_as_handled()


static func _ease_back(x: float) -> float:
	var c1 := 1.70158
	return 1.0 + (c1 + 1.0) * pow(x - 1.0, 3.0) + c1 * pow(x - 1.0, 2.0)
