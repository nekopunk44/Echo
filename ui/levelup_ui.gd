extends CanvasLayer
## Экран выбора плёнки: сверху киноотсчёт с новым уровнем (pick_header.gd), под ним три билета (ticket.gd), ниже рулон
## билетов — переброс — и всё, что уже собрано (kit_shelf.gd). При перебросе билеты рвутся по очереди, рулон
## раскручивается и выстреливает новыми. Пока билеты едут, они не нажимаются: экран открывается посреди боя, и палец,
## который жал на огонь, не должен выбрать за игрока. Выбранный билет пробивает компостер, и только потом бой идёт.
## Работает при get_tree().paused = true (process_mode = ALWAYS). Выбор: тап по билету или клавиши 1/2/3.
## Бесплатные перебросы кончились — та же клавиша предлагает переброс за рекламу, на ПК — R.

signal picked(id: String)
signal reroll_requested
signal ad_reroll_requested

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const TicketScript := preload("res://ui/ticket.gd")
const KitScript := preload("res://ui/kit_shelf.gd")
const HeaderScript := preload("res://ui/pick_header.gd")
const ROLL := preload("res://assets/menu/props/ticket_roll.webp")

const DIM_COLOR := Color(0.05, 0.02, 0.10, 0.90)
const TICKET_AT := Vector2(24, 178)
const TICKET_STEP := 260.0
const ROLL_AT := Vector2(174, 968)
const ROLL_SIZE := Vector2(372, 96)
const KIT_AT := Vector2(35, 1106)
# На вытянутом телефоне лишняя высота (сверх 1280) делится между частями экрана: доля до шапки, до билетов, между
# билетами, до рулона и до собранных вещей. Остаток — снизу, под большим пальцем.
const SPREAD := {"header": 0.20, "tickets": 0.32, "gap": 0.11, "roll": 0.66, "kit": 0.80}
const SPARE_MAX := 460.0
const LOCK_TIME := 0.50  # билеты на местах, палец успел отойти от кнопки огня
const RIP_STEP := 0.06  # билеты рвутся сверху вниз один за другим
const SWAP_TIME := 0.40  # старые улетели, из рулона пошли новые
const FEED_STEP := 0.09
const REROLL_LOCK := 1.0
const TICKET_DELAY := 0.07
const PUNCH_TIME := 0.26
const INK := Color("1c1030")
const HUB := Vector2(46, 46)  # ось рулона

var root: Control
var frame: Control  # ширина 720, отсчёт от верха экрана; по высоте всё расставляет _spread()
var cards: Array = []
var ids: Array = []
var reroll_btn: Button
var reroll_for_ad := false
var _dim: ColorRect
var _header
var _roll_label: Label
var _kit
var _free_count := 0
var _time := 0.0
var _lock := 0.0
var _chosen := -1
var _punch := 0.0
var _loadout
var _swap := -1.0  # сколько осталось до новых билетов; меньше нуля — переброса нет
var _spin := 0.0  # скорость рулона
var _turn := 0.0
var _roll_at := ROLL_AT


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 10
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	add_child(root)
	_dim = ColorRect.new()
	_dim.color = DIM_COLOR
	_dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(_dim)
	frame = Art.frame(root, 0.0)
	_kit = KitScript.new()
	_kit.position = KIT_AT
	frame.add_child(_kit)
	_build_roll()
	for i in 3:
		var ticket := TicketScript.new(i)
		ticket.rest = TICKET_AT + Vector2(0, TICKET_STEP * i)
		ticket.pressed.connect(_choose.bind(i))
		frame.add_child(ticket)
		cards.append(ticket)
	_header = HeaderScript.new()
	frame.add_child(_header)


## Расставить части экрана по его настоящей высоте.
func _spread() -> void:
	var spare := clampf(root.size.y - 1280.0, 0.0, SPARE_MAX)
	_header.position.y = spare * SPREAD["header"]
	for i in cards.size():
		cards[i].rest = TICKET_AT + Vector2(0, spare * SPREAD["tickets"] + (TICKET_STEP + spare * SPREAD["gap"]) * i)
	_roll_at = ROLL_AT + Vector2(0, spare * SPREAD["roll"])
	_kit.position.y = KIT_AT.y + spare * SPREAD["kit"]


func _build_roll() -> void:
	reroll_btn = Button.new()
	reroll_btn.position = ROLL_AT
	reroll_btn.size = ROLL_SIZE
	reroll_btn.pivot_offset = ROLL_SIZE / 2.0
	reroll_btn.focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		reroll_btn.add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	reroll_btn.draw.connect(_draw_roll)
	reroll_btn.pressed.connect(_on_reroll_pressed)
	frame.add_child(reroll_btn)
	_roll_label = _label(Vector2(92, 12), Vector2(268, 66), 32, Art.WHITE)
	_roll_label.add_theme_color_override("font_outline_color", Color(INK, 0.55))
	_roll_label.add_theme_constant_override("outline_size", 6)
	reroll_btn.add_child(_roll_label)


func _label(at: Vector2, area: Vector2, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.position = at
	label.size = area
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_override("font", Art.BOLD_FONT)
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	return label


func open(title: String, choice_ids: Array, loadout, rerolls_left: int) -> void:
	_header.start(int(title.get_slice(" ", 1)) if title.begins_with("УРОВЕНЬ") else 0)
	_time = 0.0
	root.visible = false
	set_choices(choice_ids, loadout)
	set_reroll_state(rerolls_left, false)
	_lock = LOCK_TIME
	root.visible = true
	_layout(0.0)


## Новая тройка. На открытом экране это переброс: сначала рвутся старые билеты.
func set_choices(choice_ids: Array, loadout) -> void:
	ids = choice_ids.duplicate()
	_loadout = loadout
	_chosen = -1
	if not root.visible:
		_swap = -1.0
		_spin = 0.0
		_deal(false)
		return
	_lock = REROLL_LOCK
	_swap = SWAP_TIME
	_spin = 26.0
	for i in cards.size():
		if cards[i].visible:
			cards[i].rip(i * RIP_STEP)


func _deal(is_from_roll: bool) -> void:
	for i in cards.size():
		cards[i].visible = i < ids.size()
		if i >= ids.size():
			continue
		cards[i].show_item(ids[i], _loadout)
		if is_from_roll:
			cards[i].feed(i * FEED_STEP, _roll_at + HUB)
		else:
			cards[i].enter(0.05 + i * TICKET_DELAY)
	_kit.show_kit(_loadout, ids)


## Бесплатные перебросы идут первыми; реклама предлагается, только когда их нет. Нет ни того, ни другого — клавиши нет.
func set_reroll_state(free_count: int, ad_available: bool) -> void:
	_free_count = free_count
	reroll_for_ad = free_count <= 0 and ad_available
	reroll_btn.visible = free_count > 0 or reroll_for_ad
	_roll_label.text = "ЗА РОЛИК" if reroll_for_ad else "ПЕРЕБРОС"
	reroll_btn.queue_redraw()


func close() -> void:
	root.visible = false


func is_locked() -> bool:
	return _lock > 0.0 or _chosen >= 0


func _process(delta: float) -> void:
	if not root.visible:
		return
	_time += delta
	_lock = maxf(0.0, _lock - delta)
	if _swap >= 0.0:
		_swap -= delta
		if _swap < 0.0:
			_deal(true)
	_layout(delta)
	if _chosen >= 0:
		_punch += delta
		if _punch >= PUNCH_TIME:
			var id: String = ids[_chosen]
			_chosen = -1
			picked.emit(id)


func _layout(delta: float) -> void:
	_spread()
	_dim.modulate.a = clampf(_time / 0.15, 0.0, 1.0)
	_header.tick(delta)
	for i in ids.size():
		cards[i].tick(delta)
	_kit.modulate.a = clampf((_time - 0.2) / 0.2, 0.0, 1.0)
	_kit.tick(delta)
	reroll_btn.modulate.a = _kit.modulate.a * (0.35 if _chosen >= 0 else 1.0)
	# Рулон раскручивается от нажатия и плавно встаёт; пока крутится — дрожит.
	_turn += _spin * delta
	_spin *= exp(-delta * 2.6)
	var rattle := clampf(_spin / 26.0, 0.0, 1.0)
	reroll_btn.position = _roll_at + Vector2(sin(_time * 90.0), cos(_time * 77.0)) * 3.0 * rattle
	reroll_btn.scale = Vector2.ONE * (0.96 if reroll_btn.is_pressed() else 1.0 + 0.05 * rattle)
	reroll_btn.queue_redraw()


func _choose(index: int) -> void:
	if is_locked() or index >= ids.size():
		return
	_chosen = index
	_punch = 0.0
	Sound.play("stamp")
	Settings.buzz(25)
	for i in cards.size():
		if i == index:
			cards[i].punch()
		else:
			cards[i].fly_away()


func _on_reroll_pressed() -> void:
	if not reroll_btn.visible or is_locked():
		return
	Sound.play("switch")
	if reroll_for_ad:
		ad_reroll_requested.emit()
	else:
		reroll_requested.emit()


## Число в середине рулона — сколько бесплатных перебросов осталось; вместо него ▶, когда переброс за ролик.
func _draw_roll() -> void:
	reroll_btn.draw_texture_rect(ROLL, Rect2(Vector2.ZERO, ROLL_SIZE), false)
	var hub := HUB
	for i in 3:  # насечки на рулоне: видно, как он крутится
		var way := Vector2.from_angle(_turn + i * TAU / 3.0)
		reroll_btn.draw_line(hub + way * 22.0, hub + way * 38.0, Color("a3123f"), 5.0, true)
	reroll_btn.draw_circle(hub, 21.0, Color("120a26"))
	reroll_btn.draw_circle(hub, 17.0, Color("fdf0d8"))
	if reroll_for_ad:
		reroll_btn.draw_colored_polygon(
			PackedVector2Array([hub + Vector2(-6, -10), hub + Vector2(11, 0), hub + Vector2(-6, 10)]), INK
		)
	else:
		reroll_btn.draw_string(
			Art.BOLD_FONT, hub + Vector2(-17, 9), str(_free_count), HORIZONTAL_ALIGNMENT_CENTER, 34, 26, INK
		)


func _input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if not root.visible or key == null or not key.pressed or key.echo:
		return
	match key.keycode:
		KEY_1:
			_choose(0)
		KEY_2:
			_choose(1)
		KEY_3:
			_choose(2)
		KEY_R:
			_on_reroll_pressed()
		_:
			return
	get_viewport().set_input_as_handled()
