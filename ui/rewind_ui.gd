extends CanvasLayer
## Экран смерти «ОБРЫВ ПЛЁНКИ»: три выбора — вернуться (за жетон или за рекламу), начать заново, в меню.
## Появляется как прожжённая плёнка: от героя по кадру расходится горящая дыра, сверху падает заголовок,
## по краям въезжает перфорация, кнопки вылетают по очереди. Пока идёт показ, кнопки не нажимаются:
## палец, жавший на стик в момент смерти, не выберет за игрока.
## Работает при get_tree().paused = true (process_mode = ALWAYS). Все часы идут по delta, а не по настенному
## времени: дымовой прогон на --fixed-fps быстрее настоящего.
## Ввод: тап по кнопке; на ПК ещё Space/R — вернуться, Enter — заново, Esc — в меню.

signal rewind_requested
signal restart_requested
signal menu_requested

const Art := preload("res://core/art.gd")
const TokenTexture := preload("res://assets/pickup_rewind_token.png")

const DIM_COLOR := Color(0.05, 0.02, 0.10, 0.9)
const LILAC := Color("b69cff")
const BURN_TIME := 0.55  # дыра от героя закрывает весь кадр
const BURN_REACH := 1600.0  # больше диагонали экрана: дальний угол тоже прогорает
const TITLE_AT := 0.3
const TITLE_TIME := 0.35
const STRIP_AT := 0.3
const BUTTON_AT := 0.55  # первая кнопка вылетает, следующие — с шагом BUTTON_STEP
const BUTTON_STEP := 0.1
const BUTTON_TIME := 0.38
const SHOW_TIME := 1.05  # к этому моменту всё на местах и кнопки принимают нажатия
const LOCKED_ALPHA := 0.4
const FILM_SPEED := 90.0  # px/с: перфорация по краям ползёт, как плёнка в проекторе
const HOLE_STEP := 56.0
const STRIP_W := 44.0
const BUTTONS := [
	["ВЕРНУТЬСЯ", Vector2(90, 560), Vector2(540, 128), Art.CYAN, 44],
	["ЗАНОВО", Vector2(90, 720), Vector2(540, 112), Art.PINK, 38],
	["В МЕНЮ", Vector2(90, 864), Vector2(540, 100), LILAC, 34],
]

var root: Control
var frame: Control  # вёрстка 720×1280 посреди экрана
var rewind_button: Button
var restart_button: Button
var menu_button: Button
var title_labels: Array = []
var _burn: Control
var _strips: Control
var _badge: Control  # жетон или знак ролика на кнопке «вернуться»
var _buttons: Array = []
var _origin := Vector2(360, 640)  # откуда прогорает кадр: место героя на экране
var _t := 0.0
var _tokens := 0
var _via_ad := false
var _revive_ok := true
var _ad_waiting := false
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 10  # как у выбора плёнки, ниже меню (20)
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	add_child(root)
	_burn = Control.new()
	_burn.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_burn.mouse_filter = Control.MOUSE_FILTER_STOP  # съедает тапы мимо кнопок
	_burn.draw.connect(_draw_burn)
	root.add_child(_burn)
	_strips = Control.new()
	_strips.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_strips.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_strips.draw.connect(_draw_strips)
	root.add_child(_strips)
	frame = Art.frame(root)
	for color in [Art.CYAN, Art.PINK, Art.WHITE]:
		var l := Label.new()
		l.text = "ОБРЫВ ПЛЁНКИ"
		l.size = Vector2(720, 110)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		l.pivot_offset = l.size / 2.0
		l.add_theme_font_override("font", Art.BOLD_FONT)
		l.add_theme_font_size_override("font_size", 76)
		l.add_theme_color_override("font_color", color)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		frame.add_child(l)
		title_labels.append(l)
	for i in BUTTONS.size():
		_buttons.append(_button(i))
	rewind_button = _buttons[0]
	restart_button = _buttons[1]
	menu_button = _buttons[2]
	rewind_button.pressed.connect(_on_choice.bind(rewind_requested))
	restart_button.pressed.connect(_on_choice.bind(restart_requested))
	menu_button.pressed.connect(_on_choice.bind(menu_requested))
	_badge = Control.new()
	_badge.position = Vector2(440, 24)
	_badge.size = Vector2(80, 80)
	_badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_badge.draw.connect(_draw_badge)
	rewind_button.add_child(_badge)


## Показать экран. tokens — жетонов на руках; revive_ok — вернуться можно (жетон или ролик);
## via_ad — вернуться только через ролик; origin — где на экране погиб герой.
func open(tokens: int, revive_ok: bool, via_ad: bool, origin: Vector2) -> void:
	_tokens = tokens
	_revive_ok = revive_ok
	_via_ad = via_ad and revive_ok
	_ad_waiting = false
	_origin = origin
	_t = 0.0
	_rng.seed = 7
	root.visible = true
	_layout()


## Жетонов нет: «вернуться» стоит просмотра ролика, на кнопке знак ролика вместо жетона.
func is_ad_mode() -> bool:
	return _via_ad


## Пока идёт ролик, экран ничего не принимает: иначе «В меню» во время ролика закончило бы забег за спиной.
func set_ad_waiting(on: bool) -> void:
	_ad_waiting = on
	_layout()


## Ролик закрыт без награды. Можно ещё раз — кнопка остаётся; нельзя — гаснет.
func show_ad_declined(can_retry: bool) -> void:
	_revive_ok = can_retry
	_layout()


func close() -> void:
	root.visible = false
	_ad_waiting = false


func is_open() -> bool:
	return root.visible


## Пока идёт показ или ролик, экран ничего не принимает.
func is_locked() -> bool:
	return root.visible and (_t < SHOW_TIME or _ad_waiting)


func _process(delta: float) -> void:
	if not root.visible:
		return
	var was_locked := _t < SHOW_TIME
	_t += delta
	_layout()
	if was_locked != (_t < SHOW_TIME):
		_apply_lock()


func _layout() -> void:
	_burn.queue_redraw()
	_strips.queue_redraw()
	_badge.queue_redraw()
	# Заголовок падает сверху с перелётом и сводит цветные копии; дальше изредка «рвётся», как плёнка.
	var k := clampf((_t - TITLE_AT) / TITLE_TIME, 0.0, 1.0)
	var drop := _ease_back(k)
	var spread := lerpf(40.0, 5.0, k) + 2.0 * sin(_t * 3.0)
	var jitter := Vector2.ZERO
	if k >= 1.0 and fposmod(_t, 2.6) < 0.12:
		spread = _rng.randf_range(10.0, 18.0)
		jitter = Vector2(_rng.randf_range(-6.0, 6.0), _rng.randf_range(-3.0, 3.0))
	for i in title_labels.size():
		var l: Label = title_labels[i]
		var side: float = [-1.0, 1.0, 0.0][i]
		l.position = Vector2(side * spread, lerpf(-160.0, 270.0, drop)) + jitter * (1.0 - absf(side) * 0.6)
		l.scale = Vector2.ONE * lerpf(1.6, 1.0, drop)
		l.modulate.a = k * (0.8 if side != 0.0 else 1.0)
	for i in _buttons.size():
		var b: Button = _buttons[i]
		var bk := clampf((_t - BUTTON_AT - i * BUTTON_STEP) / BUTTON_TIME, 0.0, 1.0)
		var from_x := -720.0 if i % 2 == 0 else 720.0  # слева, справа, слева: кнопки «въезжают» навстречу
		b.position.x = lerpf(BUTTONS[i][1].x + from_x, BUTTONS[i][1].x, _ease_back(bk))
		b.rotation = lerpf(0.12 if i % 2 == 0 else -0.12, 0.0, bk)
	_apply_lock()


func _apply_lock() -> void:
	var locked := _t < SHOW_TIME or _ad_waiting
	for b in _buttons:
		var off: bool = locked or (b == rewind_button and not _revive_ok)
		b.disabled = off
		var dim: bool = b == rewind_button and not _revive_ok
		b.modulate.a = LOCKED_ALPHA if dim or (_ad_waiting and b != rewind_button) else 1.0


func _on_choice(sig: Signal) -> void:
	if not is_locked():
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
			if _revive_ok:
				_on_choice(rewind_requested)
		KEY_ENTER, KEY_KP_ENTER:
			_on_choice(restart_requested)
		KEY_ESCAPE:
			_on_choice(menu_requested)
		_:
			return  # клавиши движения экран не трогают
	# Без этого Esc дошёл бы до main._input.
	get_viewport().set_input_as_handled()


func _button(index: int) -> Button:
	var def: Array = BUTTONS[index]
	var b := Button.new()
	b.position = def[1]
	b.size = def[2]
	b.pivot_offset = b.size / 2.0
	b.focus_mode = Control.FOCUS_NONE
	var color: Color = def[3]
	b.add_theme_stylebox_override("normal", _style(Color("1f0f3a"), color))
	b.add_theme_stylebox_override("hover", _style(Color("2c1650"), color))
	b.add_theme_stylebox_override("pressed", _style(color.darkened(0.55), Art.WHITE))
	b.add_theme_stylebox_override("disabled", _style(Color("1f0f3a"), color))  # та же рамка: погашена, а не мертва
	var icon := Control.new()
	icon.position = Vector2(34, (b.size.y - 56.0) / 2.0)
	icon.size = Vector2(56, 56)
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	icon.draw.connect(_draw_icon.bind(icon, index, color))
	b.add_child(icon)
	var l := Label.new()
	l.text = def[0]
	l.position = Vector2(100, 0)
	l.size = Vector2(b.size.x - 200.0, b.size.y)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_font_override("font", Art.BOLD_FONT)
	l.add_theme_font_size_override("font_size", def[4])
	l.add_theme_color_override("font_color", Art.WHITE)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(l)
	frame.add_child(b)
	return b


func _style(bg: Color, border: Color) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(4)
	sb.set_corner_radius_all(20)
	sb.shadow_color = Color(border, 0.35)
	sb.shadow_size = 14
	return sb


## Значки кнопок рисуются линиями: у шрифтов нет ни ◀◀, ни стрелки по кругу, ни домика.
func _draw_icon(icon: Control, index: int, color: Color) -> void:
	var s := icon.size
	match index:
		0:  # ◀◀ — перемотка назад
			for k in 2:
				var x := k * s.x / 2.0
				icon.draw_colored_polygon(
					PackedVector2Array(
						[Vector2(x + s.x / 2.0, 6), Vector2(x + s.x / 2.0, s.y - 6), Vector2(x, s.y / 2.0)]
					),
					color
				)
		1:  # стрелка по кругу — с начала
			icon.draw_arc(s / 2.0, 21.0, -PI * 0.15, PI * 1.45, 32, color, 7.0, true)
			var tip := s / 2.0 + Vector2.from_angle(-PI * 0.15) * 21.0
			icon.draw_colored_polygon(
				PackedVector2Array([tip + Vector2(-12, -10), tip + Vector2(10, -6), tip + Vector2(2, 12)]), color
			)
		_:  # домик — в меню
			icon.draw_colored_polygon(PackedVector2Array([Vector2(28, 6), Vector2(54, 28), Vector2(2, 28)]), color)
			icon.draw_rect(Rect2(10, 28, 36, 24), color)
			icon.draw_rect(Rect2(23, 36, 10, 16), Color("1f0f3a"))


## На кнопке «вернуться»: жетон (сколько их на руках) или знак ролика; пока ролик идёт — крутилка.
func _draw_badge() -> void:
	var c := _badge.size / 2.0
	if _ad_waiting:
		var spin := _t * 6.0
		_badge.draw_arc(c, 24.0, spin, spin + PI * 1.4, 24, Art.YELLOW, 6.0, true)
		return
	if not _revive_ok:
		return
	if _via_ad:
		_badge.draw_rect(Rect2(c - Vector2(30, 21), Vector2(60, 42)), Art.YELLOW)
		_badge.draw_colored_polygon(
			PackedVector2Array([c + Vector2(-8, -11), c + Vector2(-8, 11), c + Vector2(12, 0)]), Art.DARK
		)
		return
	_badge.draw_texture_rect(TokenTexture, Rect2(c - Vector2(30, 30), Vector2(60, 60)), false)
	if _tokens > 1:
		var font: Font = Art.OSD_FONT
		_badge.draw_string(font, c + Vector2(18, 34), "x%d" % _tokens, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Art.WHITE)


## Кадр прогорает от героя: тёмная дыра с неровным горящим краем растёт, пока не займёт весь экран.
func _draw_burn() -> void:
	var k := clampf(_t / BURN_TIME, 0.0, 1.0)
	if k >= 1.0:
		_burn.draw_rect(Rect2(Vector2.ZERO, _burn.size), DIM_COLOR)
		return
	var r := BURN_REACH * k * k * k + 40.0 * k  # медленно занимается, потом выгорает разом
	var hole := PackedVector2Array()
	for i in 64:
		var a := i * TAU / 64.0
		var wobble := 1.0 + 0.12 * sin(a * 5.0 + 1.3) + 0.07 * sin(a * 11.0 + _t * 9.0)
		hole.append(_origin + Vector2.from_angle(a) * r * wobble)
	_burn.draw_colored_polygon(hole, DIM_COLOR)
	var rim := hole.duplicate()
	rim.append(hole[0])
	_burn.draw_polyline(rim, Color(0.2, 0.05, 0.02, 0.8), 26.0)  # обугленная кайма
	_burn.draw_polyline(rim, Color(1.0, 0.45, 0.1, 0.95), 12.0)
	_burn.draw_polyline(rim, Color(1.0, 0.92, 0.5), 4.0)
	for i in 18:  # искры с горящего края
		var a := _rng.randf() * TAU
		var p: Vector2 = _origin + Vector2.from_angle(a) * r * _rng.randf_range(0.95, 1.12)
		_burn.draw_circle(p, _rng.randf_range(2.0, 5.0), Color(1.0, 0.85, 0.4, 0.9))


## Перфорация по краям кадра: левая полоса въезжает сверху, правая снизу, дальше обе ползут.
func _draw_strips() -> void:
	var k := _ease_back(clampf((_t - STRIP_AT) / 0.4, 0.0, 1.0))
	var scroll := fposmod(_t * FILM_SPEED, HOLE_STEP)
	for side in 2:
		var x := 0.0 if side == 0 else 720.0 - STRIP_W
		var h := _strips.size.y
		var shift := lerpf(-h if side == 0 else h, 0.0, k)
		_strips.draw_rect(Rect2(x, shift, STRIP_W, h), Color(0.02, 0.01, 0.04, 0.95))
		var y := -HOLE_STEP + (scroll if side == 0 else -scroll)
		while y < h + HOLE_STEP:
			_strips.draw_rect(Rect2(x + 12, y + shift, STRIP_W - 24, 30), Color(LILAC, 0.35))
			y += HOLE_STEP


static func _ease_back(x: float) -> float:
	var c1 := 1.70158
	return 1.0 + (c1 + 1.0) * pow(x - 1.0, 3.0) + c1 * pow(x - 1.0, 2.0)
