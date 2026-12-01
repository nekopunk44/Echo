extends CanvasLayer
## Главное меню и экран победы. Под логотипом с VHS-сдвигом — «сцена»: закатное солнце, бегущий пол и крупный
## выбранный герой; под ней лента героев и главная кнопка кампании. Поверх всего — строки развёртки.

signal campaign_requested(hero: String)
signal endless_requested(hero: String)
signal endless_continue_requested
signal menu_requested

const Upgrades := preload("res://upgrades.gd")
const Art := preload("res://art.gd")
const ShelfScript := preload("res://shelf_ui.gd")
const BackdropScript := preload("res://menu_backdrop.gd")
const HeroStageScript := preload("res://menu_hero.gd")
const ScanlinesScript := preload("res://scanlines.gd")

const THUMB_SIZE := Vector2(96, 104)
const THUMB_GAP := 12.0
const STRIP_TOP := 884.0
const STAGE_TOP := 300.0  # сцена героя: ступни на линии горизонта фона
const TITLE_TOP := 116.0
const TITLE_SPLIT := 6.0  # обычный разъезд цветных копий логотипа
const GLITCH_EVERY := 3.2  # раз в столько секунд логотип «рвёт»
const GLITCH_LENGTH := 0.16
const LILAC := Color("b69cff")
const PANEL := Color("1f0f3a")
const PANEL_BORDER := Color("6b4fa8")


## Треугольник ▶ на главной кнопке: в жирном шрифте такого глифа нет, поэтому он нарисован.
class PlayGlyph:
	extends Control

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		draw_colored_polygon(PackedVector2Array([Vector2(0, 0), Vector2(26, 15), Vector2(0, 30)]), Art.WHITE)


var cassettes  # cassettes.gd, задаёт main до add_child: меню строится в _ready
var shelf
var shelf_button: Button
var shelf_name: Label  # название выбранной кассеты на кнопке полки
var root: Control
var title_labels: Array = []  # голубой и розовый сдвиг под основным текстом
var tagline_label: Label
var detail_label: Label
var hero_stage: Control
var hero_name_label: Label
var weapon_row: HBoxContainer
var weapon_icon: TextureRect
var weapon_label: Label
var trait_label: Label
var hero_strip: Control
var hero_cards: Array = []
var controls_label: Label
var counter_label: Label
var campaign_button: Button
var endless_button: Button
var menu_button: Button
var selected_hero := "clerk"
var victory_visible := false
var _card_styles: Array = []  # [обычная, выбранная]
var _campaign_style: StyleBoxFlat
var _shelf_stripe: ColorRect
var _icon_atlas: Texture2D
var _time := 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 20
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(root)
	_icon_atlas = load("res://assets/upgrade_icons.svg")

	# Фон непрозрачный: HUD забега под меню не просвечивает.
	root.add_child(BackdropScript.new())
	hero_stage = HeroStageScript.new()
	hero_stage.position = Vector2(0, STAGE_TOP)
	hero_stage.size = Vector2(720, 420)
	root.add_child(hero_stage)

	root.add_child(_osd_corner("PLAY ▶", Vector2(40, 46), 24, Art.WHITE))
	counter_label = _osd_corner("SP 0:00:00", Vector2(40, 84), 16, Color(Art.WHITE, 0.55))
	root.add_child(counter_label)
	_build_title()
	_build_hero_info()
	_build_strip()
	_build_buttons()

	shelf = ShelfScript.new()
	shelf.cassettes = cassettes
	add_child(shelf)
	shelf.closed.connect(_refresh_shelf_button)
	_build_shelf_button()
	root.add_child(ScanlinesScript.new())

	show_menu("clerk")


func _process(delta: float) -> void:
	if not root.visible:
		return
	_time += delta
	_animate_title()
	# Мягкое «дыхание» свечения главной кнопки зовёт нажать её, не мигая.
	if _campaign_style != null:
		_campaign_style.shadow_size = int(14.0 + 8.0 * (0.5 + 0.5 * sin(_time * 2.6)))
	var seconds := int(_time)
	counter_label.text = "SP %d:%02d:%02d" % [seconds / 3600, (seconds / 60) % 60, seconds % 60]


## Открыть экран коллекции кассет.
func open_shelf() -> void:
	if shelf != null:
		shelf.open()


## Обновить кнопку полки в верхнем правом углу: название и цвет выбранной кассеты.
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
	shelf_name.text = tape_name
	shelf_name.add_theme_color_override("font_color", tape_color)
	_shelf_stripe.color = tape_color
	shelf_button.tooltip_text = "Полка кассет: %s" % tape_name


func show_menu(hero: String = "clerk", endless_available: bool = false) -> void:
	root.visible = true
	victory_visible = false
	_set_title("ECHO", 112)
	tagline_label.visible = true
	detail_label.visible = false
	_set_hero_info_visible(true)
	hero_strip.visible = true
	_select_hero(hero if Upgrades.HERO_INFO.has(hero) else "clerk", false)
	campaign_button.visible = true
	endless_button.visible = true
	endless_button.position = Vector2(100, 1120)
	endless_button.disabled = not endless_available
	endless_button.text = "БЕСКОНЕЧНЫЙ РЕЖИМ" if endless_available else "БЕСКОНЕЧНЫЙ — ПОСЛЕ КАМПАНИИ"
	menu_button.visible = false
	controls_label.visible = true
	if shelf_button != null:
		shelf_button.visible = true
		_refresh_shelf_button()


func show_victory(kills: int, level: int) -> void:
	root.visible = true
	victory_visible = true
	_set_title("THE END", 72)
	tagline_label.visible = false
	# Победивший герой остаётся на сцене на фоне заката; вместо выбора — итог забега.
	_set_hero_info_visible(false)
	hero_strip.visible = false
	detail_label.visible = true
	detail_label.text = "ФИНАЛЬНЫЙ КАДР, ЦЕНЗОР ПОВЕРЖЕН\nУБИЙСТВ: %d, УРОВЕНЬ: %d" % [kills, level]
	campaign_button.visible = false
	endless_button.visible = true
	endless_button.position = Vector2(100, 900)
	endless_button.disabled = false
	endless_button.text = "ПРОДОЛЖИТЬ В БЕСКОНЕЧНОМ"
	menu_button.visible = true
	controls_label.visible = false
	if shelf_button != null:
		shelf_button.visible = false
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


func _build_title() -> void:
	for layer_def in [
		[Vector2(-TITLE_SPLIT, 0), Art.CYAN], [Vector2(TITLE_SPLIT, 0), Art.PINK], [Vector2.ZERO, Art.WHITE]
	]:
		var l := _label("ECHO", Vector2(0, TITLE_TOP) + layer_def[0], Vector2(720, 130), 112, layer_def[1])
		l.add_theme_font_override("font", Art.OSD_FONT)
		root.add_child(l)
		title_labels.append(l)
	tagline_label = _label("ТВОИ ПРОШЛЫЕ ДУБЛИ СРАЖАЮТСЯ РЯДОМ", Vector2(40, 250), Vector2(640, 36), 22, Art.CYAN)
	tagline_label.add_theme_font_override("font", Art.BOLD_FONT)
	root.add_child(tagline_label)
	detail_label = _label("", Vector2(60, 742), Vector2(600, 110), 26, Art.WHITE)
	detail_label.add_theme_font_override("font", Art.BOLD_FONT)
	root.add_child(detail_label)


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


func _build_hero_info() -> void:
	hero_name_label = _label("", Vector2(40, 734), Vector2(640, 48), 36, Art.WHITE)
	hero_name_label.add_theme_font_override("font", Art.BOLD_FONT)
	root.add_child(hero_name_label)
	# Иконка и название стартового оружия стоят по центру одной строкой, какой бы длины ни было название.
	weapon_row = HBoxContainer.new()
	weapon_row.position = Vector2(40, 784)
	weapon_row.size = Vector2(640, 44)
	weapon_row.alignment = BoxContainer.ALIGNMENT_CENTER
	weapon_row.add_theme_constant_override("separation", 10)
	weapon_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(weapon_row)
	weapon_icon = TextureRect.new()
	weapon_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	weapon_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	weapon_icon.custom_minimum_size = Vector2(40, 40)
	weapon_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	weapon_row.add_child(weapon_icon)
	weapon_label = Label.new()
	weapon_label.add_theme_font_override("font", Art.BOLD_FONT)
	weapon_label.add_theme_font_size_override("font_size", 22)
	weapon_label.add_theme_color_override("font_color", Art.YELLOW)
	weapon_row.add_child(weapon_label)
	trait_label = _label("", Vector2(40, 830), Vector2(640, 36), 20, LILAC)
	root.add_child(trait_label)


func _set_hero_info_visible(on: bool) -> void:
	hero_name_label.visible = on
	weapon_row.visible = on
	trait_label.visible = on


func _build_strip() -> void:
	_card_styles = [_style(PANEL, PANEL_BORDER, 2), _style(Color("3d1d75"), Art.YELLOW, 4)]
	hero_strip = Control.new()
	var width := Upgrades.HEROES.size() * THUMB_SIZE.x + (Upgrades.HEROES.size() - 1) * THUMB_GAP
	hero_strip.position = Vector2((720.0 - width) / 2.0, STRIP_TOP)
	root.add_child(hero_strip)
	for i in Upgrades.HEROES.size():
		var card := _hero_card(Upgrades.HEROES[i])
		card.position = Vector2(i * (THUMB_SIZE.x + THUMB_GAP), 0)
		hero_strip.add_child(card)
		hero_cards.append(card)


func _build_buttons() -> void:
	campaign_button = Button.new()
	campaign_button.position = Vector2(100, 1008)
	campaign_button.size = Vector2(520, 96)
	campaign_button.focus_mode = Control.FOCUS_NONE
	_campaign_style = _style(Art.PINK, Color("ff7ab8"), 2)
	_campaign_style.shadow_color = Color(Art.PINK, 0.45)
	_campaign_style.shadow_size = 18
	var pressed := _style(Color("d61e6f"), Color("ff7ab8"), 2)
	campaign_button.add_theme_stylebox_override("normal", _campaign_style)
	campaign_button.add_theme_stylebox_override("hover", _campaign_style)
	campaign_button.add_theme_stylebox_override("pressed", pressed)
	campaign_button.pressed.connect(func(): campaign_requested.emit(selected_hero))
	var glyph := PlayGlyph.new()
	glyph.position = Vector2(58, 33)
	campaign_button.add_child(glyph)
	var title := _label("КАМПАНИЯ", Vector2(70, 12), Vector2(400, 44), 32, Art.WHITE)
	title.add_theme_font_override("font", Art.BOLD_FONT)
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	campaign_button.add_child(title)
	var sub := _label("12 ДУБЛЕЙ, 4 АКТА", Vector2(70, 54), Vector2(400, 28), 18, Color(Art.WHITE, 0.85))
	sub.mouse_filter = Control.MOUSE_FILTER_IGNORE
	campaign_button.add_child(sub)
	root.add_child(campaign_button)

	endless_button = _button("БЕСКОНЕЧНЫЙ РЕЖИМ", Vector2(100, 1120), Vector2(520, 76), LILAC)
	endless_button.pressed.connect(_on_endless_pressed)
	root.add_child(endless_button)

	menu_button = _button("В ГЛАВНОЕ МЕНЮ", Vector2(100, 996), Vector2(520, 76), Art.PINK)
	menu_button.pressed.connect(func(): menu_requested.emit())
	root.add_child(menu_button)

	controls_label = _label(
		"СТИК / WASD — ДВИЖЕНИЕ, АТАКИ АВТОМАТИЧЕСКИЕ", Vector2(40, 1212), Vector2(640, 36), 18, LILAC
	)
	root.add_child(controls_label)


## Кнопка полки: тёмная плашка с цветной полосой выбранной кассеты, как корешок на полке проката.
func _build_shelf_button() -> void:
	shelf_button = _button("", Vector2(446, 26), Vector2(244, 88), PANEL_BORDER)
	shelf_button.pressed.connect(open_shelf)
	_shelf_stripe = ColorRect.new()
	_shelf_stripe.position = Vector2(16, 18)
	_shelf_stripe.size = Vector2(8, 52)
	_shelf_stripe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shelf_button.add_child(_shelf_stripe)
	var caption := Label.new()
	caption.text = "ПОЛКА КАССЕТ"
	caption.position = Vector2(36, 12)
	caption.add_theme_font_size_override("font_size", 18)
	caption.add_theme_color_override("font_color", LILAC)
	caption.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shelf_button.add_child(caption)
	shelf_name = Label.new()
	shelf_name.position = Vector2(36, 40)
	shelf_name.add_theme_font_override("font", Art.BOLD_FONT)
	shelf_name.add_theme_font_size_override("font_size", 24)
	shelf_name.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shelf_button.add_child(shelf_name)
	root.add_child(shelf_button)
	_refresh_shelf_button()


func _set_title(text: String, font_size: int) -> void:
	for l in title_labels:
		l.text = text
		l.add_theme_font_size_override("font_size", font_size)


func _select_hero(hero: String, animate: bool = true) -> void:
	selected_hero = hero
	for i in hero_cards.size():
		var chosen: bool = Upgrades.HEROES[i] == hero
		var style: StyleBoxFlat = _card_styles[1 if chosen else 0]
		for state_name in ["normal", "hover", "pressed"]:
			hero_cards[i].add_theme_stylebox_override(state_name, style)
		# Выбранная карточка приподнята над лентой.
		hero_cards[i].position.y = -8.0 if chosen else 0.0
	hero_stage.show_hero(_hero_texture(hero), animate)
	var info: Dictionary = Upgrades.HERO_INFO[hero]
	hero_name_label.text = info["name"]
	var weapon_id: String = info["start_weapon"]
	var weapon: Dictionary = Upgrades.CATALOG[weapon_id]
	weapon_label.text = weapon["name"]
	var icon := AtlasTexture.new()
	icon.atlas = _icon_atlas
	var icon_index := int(weapon.get("icon", 0))
	icon.region = Rect2((icon_index % 6) * 128, int(icon_index / 6) * 128, 128, 128)
	weapon_icon.texture = icon
	trait_label.text = info["trait"]


func _hero_texture(hero: String) -> Texture2D:
	var path := "res://assets/hero_%s.png" % hero
	return load(path if ResourceLoader.exists(path) else "res://assets/player.png")


func _hero_card(hero: String) -> Button:
	var card := Button.new()
	card.size = THUMB_SIZE
	card.focus_mode = Control.FOCUS_NONE
	card.tooltip_text = Upgrades.HERO_INFO[hero]["name"]
	card.pressed.connect(_select_hero.bind(hero))
	# Режим растяжения — до размера: иначе размер упрётся в исходник спрайта и портрет вылезет из карточки.
	var portrait := TextureRect.new()
	portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	portrait.position = Vector2(8, 8)
	portrait.size = THUMB_SIZE - Vector2(16, 16)
	portrait.texture = _hero_texture(hero)
	card.add_child(portrait)
	return card


func _on_endless_pressed() -> void:
	if victory_visible:
		endless_continue_requested.emit()
	else:
		endless_requested.emit(selected_hero)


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
