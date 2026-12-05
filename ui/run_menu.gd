extends CanvasLayer
## Главное меню и экран победы. Сначала — проекционная кинотеатра с крутящейся бобиной и кнопкой «Начать смену»;
## затем выбор героя: у каждого своё рабочее место, слева герой, справа его стартовое оружие в комнате.
## После забега меню открывается сразу на выборе героя. Поверх всего — строки развёртки.

signal campaign_requested(hero: String)
signal endless_requested(hero: String)
signal endless_continue_requested
signal menu_requested
signal settings_requested  # шестерёнка на стартовой сцене: экран настроек живёт в pause_ui.gd, общий с паузой

const Upgrades := preload("res://weapons/upgrades.gd")
const Art := preload("res://core/art.gd")
const ShelfScript := preload("res://ui/shelf_ui.gd")
const BoothScript := preload("res://menu3d/booth_3d.gd")
const RoomScript := preload("res://menu3d/room_3d.gd")
const HeroStageScript := preload("res://ui/menu_hero.gd")
const ScanlinesScript := preload("res://ui/scanlines.gd")

const THUMB_SIZE := Vector2(96, 104)
const THUMB_GAP := 12.0
const STRIP_TOP := 904.0
const HERO_FEET := Vector2(214, 856)
const HERO_HEIGHT := 420.0
const TITLE_TOP := 92.0
const TITLE_SPLIT := 6.0  # обычный разъезд цветных копий логотипа
const GLITCH_EVERY := 3.2  # раз в столько секунд логотип «рвёт»
const GLITCH_LENGTH := 0.16
const PAGE_FADE := 0.22
const LILAC := Color("b69cff")
const PANEL := Color("1f0f3a")
const PANEL_BORDER := Color("6b4fa8")
const NIGHT := Color("0b0416")


## Треугольник ▶ на главной кнопке: в жирном шрифте такого глифа нет, поэтому он нарисован.
class PlayGlyph:
	extends Control

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		draw_colored_polygon(PackedVector2Array([Vector2(0, 0), Vector2(26, 15), Vector2(0, 30)]), Art.WHITE)


## Шеврон «назад» на круглой кнопке.
class BackGlyph:
	extends Control

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		draw_polyline(PackedVector2Array([Vector2(16, 0), Vector2(0, 16), Vector2(16, 32)]), Art.WHITE, 5.0)


## Нижняя часть экрана выбора темнеет к ленте героев и кнопкам, чтобы они не спорили с комнатой.
class BottomShade:
	extends Control

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	func _draw() -> void:
		var clear := Color(NIGHT, 0.0)
		var dark := Color(NIGHT, 0.92)
		var band := PackedVector2Array([Vector2(0, 846), Vector2(720, 846), Vector2(720, 916), Vector2(0, 916)])
		draw_polygon(band, PackedColorArray([clear, clear, dark, dark]))
		draw_rect(Rect2(0, 916, 720, 364), Color(NIGHT, 0.92))


var cassettes  # cassettes.gd, задаёт main до add_child: меню строится в _ready
var shelf
var shelf_button: Button
var shelf_name: Label  # «КАССЕТЫ» на кнопке полки, цветом выбранной кассеты
var root: Control
var title_page: Control
var select_page: Control
var title_labels: Array = []  # голубой и розовый сдвиг под основным текстом
var detail_label: Label
var detail_plate: Panel  # тёмная плашка под итогами на экране победы
var start_button: Button
var room: Control
var hero_stage: Control
var room_label: Label
var hero_name_label: Label
var trait_label: Label
var weapon_label: Label
var hero_cards: Array = []
var counter_label: Label
var campaign_button: Button
var endless_button: Button
var menu_button: Button
var settings_button: Button  # шестерёнка на стартовой сцене
var title_bottom: Control  # низ стартовой сцены прижат к низу экрана на любом телефоне
var select_bottom: Control  # низ выбора героя: лента, кнопки, табличка оружия
var selected_hero := "clerk"
var victory_visible := false
var _card_styles: Array = []  # [обычная, выбранная]
var _glow_styles: Array = []  # стили главных кнопок: их свечение «дышит»
var _shelf_stripe: ColorRect
var _shift_started := false  # после первой смены меню открывается сразу на выборе героя
var _time := 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 20
	# Комнаты героев грузятся в фоне, пока идёт заставка и игрок на стартовой сцене. Не сразу: в первые
	# секунды фоновые потоки отнимали бы время у запуска. Без экрана (дымовой прогон) комнаты не нужны.
	if DisplayServer.get_name() != "headless":
		get_tree().create_timer(1.5).timeout.connect(RoomScript.request.bind(Recorder.hero))
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(root)
	_build_title_page()
	_build_select_page()

	shelf = ShelfScript.new()
	shelf.cassettes = cassettes
	add_child(shelf)
	shelf.closed.connect(_refresh_shelf_button)
	_refresh_shelf_button()
	root.add_child(ScanlinesScript.new())

	show_menu("clerk")


func _process(delta: float) -> void:
	Sound.ambience(root.visible and title_page.visible)  # проектор гудит, пока видна проекционная
	if not root.visible:
		return
	_time += delta
	_animate_title()
	# Мягкое «дыхание» свечения главной кнопки зовёт нажать её, не мигая.
	for style in _glow_styles:
		style.shadow_size = int(14.0 + 8.0 * (0.5 + 0.5 * sin(_time * 2.6)))
	var seconds := int(_time)
	counter_label.text = "SP %d:%02d:%02d" % [seconds / 3600, (seconds / 60) % 60, seconds % 60]
	# Камера комнаты покачивается: спрайт героя стоит там, где на экране его точка на полу.
	if select_page.visible:
		hero_stage.feet = room.hero_feet()


## Открыть экран коллекции кассет.
func open_shelf() -> void:
	if shelf != null:
		shelf.open()


## Перейти со стартовой сцены к выбору героя.
func open_select(animate: bool = true) -> void:
	_shift_started = true
	title_page.visible = false
	select_page.visible = true
	if animate:
		select_page.modulate.a = 0.0
		create_tween().tween_property(select_page, "modulate:a", 1.0, PAGE_FADE)
	else:
		select_page.modulate.a = 1.0


## Обновить кнопку полки: цвет выбранной кассеты на полоске и надписи, её название — во всплывающей подсказке.
func _refresh_shelf_button() -> void:
	if shelf_button == null:
		return
	var tape_name := "СЛУЧАЙНАЯ"
	var tape_color: Color = Art.CYAN
	if cassettes != null and cassettes.selected != cassettes.RANDOM:
		var chosen_idx: int = cassettes.selected
		if chosen_idx >= 0 and chosen_idx < cassettes.COVERS.size():
			var cover: Dictionary = cassettes.COVERS[chosen_idx]
			tape_name = str(cover["name"])
			tape_color = cover["color"]
	shelf_name.add_theme_color_override("font_color", tape_color)
	_shelf_stripe.color = tape_color
	shelf_button.tooltip_text = "Полка кассет: %s" % tape_name


func show_menu(hero: String = "clerk", endless_available: bool = false) -> void:
	Sound.music("menu")
	root.visible = true
	victory_visible = false
	_set_title("ECHO", 112)
	detail_label.visible = false
	detail_plate.visible = false
	start_button.visible = true
	menu_button.visible = false
	endless_button.reparent(select_bottom)
	endless_button.position = Vector2(100, 1136)
	endless_button.disabled = not endless_available
	endless_button.text = "БЕСКОНЕЧНЫЙ РЕЖИМ" if endless_available else "БЕСКОНЕЧНЫЙ — ПОСЛЕ КАМПАНИИ"
	_select_hero(hero if Upgrades.HERO_INFO.has(hero) else "clerk", false)
	_refresh_shelf_button()
	if _shift_started:
		open_select(false)
	else:
		title_page.visible = true
		select_page.visible = false


func show_victory(kills: int, level: int) -> void:
	Sound.music("menu")
	root.visible = true
	victory_visible = true
	# Фильм закончился: снова проекционная, а на стене вместо логотипа — титры.
	title_page.visible = true
	title_page.modulate.a = 1.0
	select_page.visible = false
	_set_title("THE END", 72)
	detail_label.visible = true
	detail_plate.visible = true
	detail_label.text = "ФИНАЛЬНЫЙ КАДР, ЦЕНЗОР ПОВЕРЖЕН\nУБИЙСТВ: %d, УРОВЕНЬ: %d" % [kills, level]
	start_button.visible = false
	endless_button.reparent(title_bottom)
	endless_button.position = Vector2(100, 1040)
	endless_button.disabled = false
	endless_button.text = "ПРОДОЛЖИТЬ В БЕСКОНЕЧНОМ"
	menu_button.visible = true
	if shelf != null and shelf.is_open():
		shelf.close()


func restore_menu_buttons() -> void:
	victory_visible = false
	endless_button.text = "БЕСКОНЕЧНЫЙ РЕЖИМ"


func hide_panel() -> void:
	root.visible = false
	restore_menu_buttons()
	if shelf != null and shelf.is_open():
		shelf.close()


func _build_title_page() -> void:
	title_page = Control.new()
	title_page.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	title_page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(title_page)
	title_page.add_child(BoothScript.new())
	title_page.add_child(_osd_corner("PLAY ▶", Vector2(40, 30), 24, Art.WHITE))
	counter_label = _osd_corner("SP 0:00:00", Vector2(40, 66), 16, Color(Art.WHITE, 0.55))
	title_page.add_child(counter_label)
	for layer_def in [
		[Vector2(-TITLE_SPLIT, 0), Art.CYAN], [Vector2(TITLE_SPLIT, 0), Art.PINK], [Vector2.ZERO, Art.WHITE]
	]:
		var l := _label("ECHO", Vector2(0, TITLE_TOP) + layer_def[0], Vector2(720, 130), 112, layer_def[1])
		l.add_theme_font_override("font", Art.OSD_FONT)
		title_page.add_child(l)
		title_labels.append(l)
	# Итоги победы ложатся поверх афиши и бобины, поэтому под ними плашка.
	detail_plate = Panel.new()
	detail_plate.position = Vector2(40, 226)
	detail_plate.size = Vector2(640, 96)
	detail_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	detail_plate.add_theme_stylebox_override("panel", _style(Color(NIGHT, 0.85), Color(Art.YELLOW, 0.6), 2))
	title_page.add_child(detail_plate)
	detail_label = _label("", Vector2(40, 229), Vector2(640, 90), 26, Art.WHITE)
	detail_label.add_theme_font_override("font", Art.BOLD_FONT)
	title_page.add_child(detail_label)

	title_bottom = Art.frame(title_page, 1.0)
	start_button = _glow_button("НАЧАТЬ СМЕНУ", "", Vector2(100, 1110))
	start_button.pressed.connect(open_select)
	title_bottom.add_child(start_button)
	menu_button = _button("В ГЛАВНОЕ МЕНЮ", Vector2(100, 1136), Vector2(520, 76), Art.PINK)
	menu_button.pressed.connect(func(): menu_requested.emit())
	title_bottom.add_child(menu_button)
	settings_button = _button("", Vector2(608, 24), Vector2(88, 88), PANEL_BORDER)
	settings_button.tooltip_text = "Настройки"
	var gear := Control.new()
	gear.position = Vector2(16, 16)
	gear.size = Vector2(56, 56)
	gear.mouse_filter = Control.MOUSE_FILTER_IGNORE
	gear.draw.connect(_draw_gear.bind(gear))
	settings_button.add_child(gear)
	settings_button.pressed.connect(func(): settings_requested.emit())
	title_page.add_child(settings_button)


func _build_select_page() -> void:
	select_page = Control.new()
	select_page.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	select_page.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(select_page)
	room = RoomScript.new()
	select_page.add_child(room)
	hero_stage = HeroStageScript.new()
	hero_stage.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hero_stage.feet = HERO_FEET
	hero_stage.hero_height = HERO_HEIGHT
	hero_stage.show_ring = false
	select_page.add_child(hero_stage)
	select_bottom = Art.frame(select_page, 1.0)
	select_bottom.add_child(BottomShade.new())

	var back := _button("", Vector2(24, 26), Vector2(88, 88), PANEL_BORDER)
	back.tooltip_text = "Назад"
	var glyph := BackGlyph.new()
	glyph.position = Vector2(34, 28)
	back.add_child(glyph)
	back.pressed.connect(_back_to_title)
	select_page.add_child(back)
	_build_shelf_button()
	_build_hero_info()
	_build_strip()

	campaign_button = _glow_button("КАМПАНИЯ", "", Vector2(100, 1028))
	campaign_button.pressed.connect(func(): campaign_requested.emit(selected_hero))
	select_bottom.add_child(campaign_button)
	endless_button = _button("БЕСКОНЕЧНЫЙ РЕЖИМ", Vector2(100, 1136), Vector2(520, 72), LILAC)
	endless_button.pressed.connect(_on_endless_pressed)
	select_bottom.add_child(endless_button)


## Шестерёнка: зубцы по кругу и отверстие; в шрифтах игры такого значка нет.
func _draw_gear(gear: Control) -> void:
	var c := gear.size / 2.0
	for i in 8:
		gear.draw_set_transform(c, i * TAU / 8.0, Vector2.ONE)
		gear.draw_rect(Rect2(-5, -25, 10, 12), Art.WHITE)
	gear.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	gear.draw_circle(c, 16.0, Art.WHITE)
	gear.draw_circle(c, 7.0, PANEL)


## Со страницы выбора героя на стартовую сцену («Назад» на телефоне и стрелка в углу).
func back_to_title() -> void:
	_back_to_title()


func _back_to_title() -> void:
	select_page.visible = false
	title_page.visible = true
	title_page.modulate.a = 0.0
	create_tween().tween_property(title_page, "modulate:a", 1.0, PAGE_FADE)


## Табличка с именем: тёмная полупрозрачная плашка держит текст читаемым на любой комнате.
func _build_hero_info() -> void:
	var plate := Panel.new()
	plate.position = Vector2(24, 130)
	plate.size = Vector2(424, 152)
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	plate.add_theme_stylebox_override("panel", _style(Color(NIGHT, 0.78), Color(PANEL_BORDER, 0.8), 2))
	select_page.add_child(plate)
	room_label = _info_label(Vector2(22, 12), 18, LILAC)
	plate.add_child(room_label)
	hero_name_label = _info_label(Vector2(22, 36), 40, Art.WHITE)
	hero_name_label.add_theme_font_override("font", Art.BOLD_FONT)
	plate.add_child(hero_name_label)
	trait_label = _info_label(Vector2(22, 90), 20, Color(Art.WHITE, 0.8))
	trait_label.size = Vector2(384, 54)
	trait_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	plate.add_child(trait_label)

	var tag := Panel.new()
	tag.position = Vector2(402, 792)
	tag.size = Vector2(294, 76)
	tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tag.add_theme_stylebox_override("panel", _style(Color(NIGHT, 0.82), Color(Art.YELLOW, 0.7), 2))
	select_bottom.add_child(tag)
	var caption := _label("СТАРТОВОЕ ОРУЖИЕ", Vector2(0, 6), Vector2(294, 28), 18, LILAC)
	tag.add_child(caption)
	weapon_label = _label("", Vector2(0, 34), Vector2(294, 34), 24, Art.YELLOW)
	weapon_label.add_theme_font_override("font", Art.BOLD_FONT)
	tag.add_child(weapon_label)


func _info_label(pos: Vector2, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.position = pos
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label


func _build_strip() -> void:
	_card_styles = [_style(PANEL, PANEL_BORDER, 2), _style(Color("3d1d75"), Art.YELLOW, 4)]
	var strip := Control.new()
	var width := Upgrades.HEROES.size() * THUMB_SIZE.x + (Upgrades.HEROES.size() - 1) * THUMB_GAP
	strip.position = Vector2((720.0 - width) / 2.0, STRIP_TOP)
	select_bottom.add_child(strip)
	for i in Upgrades.HEROES.size():
		var card := _hero_card(Upgrades.HEROES[i])
		card.position = Vector2(i * (THUMB_SIZE.x + THUMB_GAP), 0)
		strip.add_child(card)
		hero_cards.append(card)


## Кнопка полки: тёмная плашка с цветной полосой выбранной кассеты, как корешок на полке проката.
func _build_shelf_button() -> void:
	shelf_button = _button("", Vector2(446, 26), Vector2(250, 88), PANEL_BORDER)
	shelf_button.pressed.connect(open_shelf)
	_shelf_stripe = ColorRect.new()
	_shelf_stripe.position = Vector2(16, 18)
	_shelf_stripe.size = Vector2(8, 52)
	_shelf_stripe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shelf_button.add_child(_shelf_stripe)
	shelf_name = _info_label(Vector2(36, 26), 26, Art.CYAN)
	shelf_name.text = "КАССЕТЫ"
	shelf_name.add_theme_font_override("font", Art.BOLD_FONT)
	shelf_button.add_child(shelf_name)
	select_page.add_child(shelf_button)


func _set_title(text: String, font_size: int) -> void:
	for l in title_labels:
		l.text = text
		l.add_theme_font_size_override("font_size", font_size)


## Логотип подрагивает цветными копиями, а раз в несколько секунд коротко «рвётся», как плёнка на паузе.
func _animate_title() -> void:
	var glitching := fposmod(_time, GLITCH_EVERY) < GLITCH_LENGTH
	var spread := TITLE_SPLIT + 1.5 * sin(_time * 3.0)
	var jitter := Vector2.ZERO
	if glitching:
		spread = _rng.randf_range(10.0, 18.0)
		jitter = Vector2(_rng.randf_range(-6.0, 6.0), _rng.randf_range(-3.0, 3.0))
	title_labels[0].position = Vector2(-spread, TITLE_TOP) + jitter
	title_labels[1].position = Vector2(spread, TITLE_TOP) - jitter
	title_labels[2].position = Vector2(0, TITLE_TOP) + jitter * 0.4


func _select_hero(hero: String, animate: bool = true) -> void:
	selected_hero = hero
	for i in hero_cards.size():
		var chosen: bool = Upgrades.HEROES[i] == hero
		var style: StyleBoxFlat = _card_styles[1 if chosen else 0]
		for state_name in ["normal", "hover", "pressed"]:
			hero_cards[i].add_theme_stylebox_override(state_name, style)
		# Выбранная карточка приподнята над лентой.
		hero_cards[i].position.y = -8.0 if chosen else 0.0
	room.show_room(hero, animate)
	hero_stage.show_hero(Art.hero_texture(hero), animate)
	var info: Dictionary = Upgrades.HERO_INFO[hero]
	room_label.text = RoomScript.title_of(hero)
	hero_name_label.text = info["name"]
	# Длинное имя («Продавец попкорна») не должно вылезать за табличку.
	hero_name_label.add_theme_font_size_override("font_size", 40 if info["name"].length() <= 12 else 34)
	trait_label.text = info["trait"]
	weapon_label.text = Upgrades.CATALOG[info["start_weapon"]]["name"]


func _hero_card(hero: String) -> Button:
	var card := Button.new()
	card.size = THUMB_SIZE
	card.focus_mode = Control.FOCUS_NONE
	card.tooltip_text = Upgrades.HERO_INFO[hero]["name"]
	card.pressed.connect(_select_hero.bind(hero))
	card.pressed.connect(Sound.play.bind("switch"))
	# Режим растяжения — до размера: иначе размер упрётся в исходник спрайта и портрет вылезет из карточки.
	var portrait := TextureRect.new()
	portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	portrait.position = Vector2(8, 8)
	portrait.size = THUMB_SIZE - Vector2(16, 16)
	portrait.texture = Art.hero_texture(hero)
	card.add_child(portrait)
	return card


func _on_endless_pressed() -> void:
	if victory_visible:
		endless_continue_requested.emit()
	else:
		endless_requested.emit(selected_hero)


## Главная розовая кнопка со свечением, нарисованным ▶ и подписью под названием.
func _glow_button(title_text: String, sub_text: String, pos: Vector2) -> Button:
	var button := Button.new()
	button.position = pos
	button.size = Vector2(520, 92)
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(Sound.play.bind("start"))
	var style := _style(Art.PINK, Color("ff7ab8"), 2)
	style.shadow_color = Color(Art.PINK, 0.45)
	style.shadow_size = 18
	_glow_styles.append(style)
	button.add_theme_stylebox_override("normal", style)
	button.add_theme_stylebox_override("hover", style)
	button.add_theme_stylebox_override("pressed", _style(Color("d61e6f"), Color("ff7ab8"), 2))
	var glyph := PlayGlyph.new()
	glyph.position = Vector2(56, 31)
	button.add_child(glyph)
	# Без подписи название стоит посередине кнопки.
	var title_y := 10.0 if sub_text != "" else 24.0
	var title := _label(title_text, Vector2(70, title_y), Vector2(400, 44), 32, Art.WHITE)
	title.add_theme_font_override("font", Art.BOLD_FONT)
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	button.add_child(title)
	if sub_text != "":
		var sub := _label(sub_text, Vector2(70, 52), Vector2(400, 28), 18, Color(Art.WHITE, 0.85))
		sub.mouse_filter = Control.MOUSE_FILTER_IGNORE
		button.add_child(sub)
	return button


## Надпись экранного меню видеоплеера в углу: моноширинный пиксельный шрифт.
func _osd_corner(text: String, pos: Vector2, font_size: int, color: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.position = pos
	l.add_theme_font_override("font", Art.OSD_FONT)
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	return l


func _label(text: String, pos: Vector2, size: Vector2, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.position = pos
	label.size = size
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	return label


func _style(bg: Color, border: Color, width: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(width)
	sb.set_corner_radius_all(14)
	return sb


func _button(text: String, pos: Vector2, size: Vector2, border: Color) -> Button:
	var button := Button.new()
	button.text = text
	button.position = pos
	button.size = size
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(Sound.play.bind("click"))
	button.add_theme_font_override("font", Art.BOLD_FONT)
	button.add_theme_font_size_override("font_size", 24)
	button.add_theme_color_override("font_disabled_color", Color("6b5a8e"))
	var normal := _style(Color(PANEL, 0.92), border, 3)
	var hover := _style(Color("3d1d75"), border, 3)
	var disabled := _style(Color("140a26", 0.92), Color("3a2a5c"), 2)
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", hover)
	button.add_theme_stylebox_override("pressed", hover)
	button.add_theme_stylebox_override("disabled", disabled)
	return button
