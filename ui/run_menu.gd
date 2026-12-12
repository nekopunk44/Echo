extends CanvasLayer
## Главное меню и экран победы. Сначала — проекционная кинотеатра с крутящейся бобиной и кнопкой «Начать смену»;
## затем выбор героя: у каждого своё рабочее место, слева герой, справа его стартовое оружие в комнате.
## После забега меню открывается сразу на выборе героя. Поверх всего — строки развёртки.

signal campaign_requested(hero: String)
signal endless_requested(hero: String)
signal endless_continue_requested
signal menu_requested
signal landed  # портал проглотил экран, забег начат: пора показать прибытие на уровень
signal settings_requested  # шестерёнка на стартовой сцене: экран настроек живёт в pause_ui.gd, общий с паузой

const Upgrades := preload("res://weapons/upgrades.gd")
const Art := preload("res://core/art.gd")
const ShelfScript := preload("res://ui/shelf_ui.gd")
const BoothScript := preload("res://menu3d/booth_3d.gd")
const SmokeScript := preload("res://ui/projector_smoke.gd")
const BoothLeoScript := preload("res://ui/booth_leo.gd")
const RoomScript := preload("res://menu3d/room_3d.gd")
const HeroStageScript := preload("res://ui/menu_hero.gd")
const ScanlinesScript := preload("res://ui/scanlines.gd")
const BadgeScript := preload("res://ui/staff_badge.gd")
const RentalButtonScript := preload("res://ui/rental_button.gd")
const NeonScript := preload("res://ui/neon_sign.gd")
const PunchScript := preload("res://ui/punch_button.gd")
const PortalScript := preload("res://ui/portal_drag.gd")
const ClapperScript := preload("res://ui/clapper_button.gd")
const ReelScript := preload("res://ui/reel_button.gd")
const FilmStripScript := preload("res://ui/film_strip.gd")
const PropButton := preload("res://ui/prop_button.gd")
const FilmGapScript := preload("res://ui/film_gap.gd")
const COG := preload("res://assets/menu/props/cog.webp")
const EXIT_SIGN := preload("res://assets/menu/props/exit.webp")
const PRICE := preload("res://assets/menu/props/price.webp")

const STRIP_TOP := 884.0
const HERO_FEET := Vector2(214, 856)
const HERO_HEIGHT := 420.0
const PAGE_TURN := 0.46  # страницы сменяются, как кадры на плёнке: старый уезжает, новый въезжает
const TAKES := 12
const CONFETTI: Array[Color] = [Color("ff2e88"), Color("ffd23a"), Color("00d8e8"), Color("fff4e0"), Color("8a5ae0")]
const LILAC := Color("b69cff")
const PANEL := Color("1f0f3a")
const PANEL_BORDER := Color("6b4fa8")
const NIGHT := Color("0b0416")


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
var shelf_button: RentalButtonScript
var shelf_name: Label  # «КАССЕТЫ» на кнопке полки, цветом выбранной кассеты
var root: Control
var title_page: Control
var booth: BoothScript  # стартовая сцена: проекционная с окном в зал
var booth_leo: BoothLeoScript
var select_page: Control
var neon: NeonScript  # вывеска ECHO
var start_button: PunchScript  # табельные часы: начать смену, а после победы — итоги и «Продолжить»
var room: Control
var hero_stage: Control
var badge: BadgeScript  # имя, должность и черта героя
var weapon_label: Label
var hero_cards: Array = []
var counter_label: Label
var campaign_button: ClapperScript
var endless_button: ReelScript
var menu_button: Button  # экран победы: световой короб «В меню»
var settings_button: Button  # шестерёнка на стартовой сцене
var title_bottom: Control  # низ стартовой сцены прижат к низу экрана на любом телефоне
var select_bottom: Control  # низ выбора героя: лента, кнопки, табличка оружия
var selected_hero := "clerk"
var victory_visible := false
var portal: PortalScript  # под героем: начало любого забега
var _strip: FilmStripScript
var _run_signal: Signal  # какой забег начать, когда портал проглотит экран
var _shift_started := false  # после первой смены меню открывается сразу на выборе героя
var _corner: Label  # PLAY в углу
var _confetti: CPUParticles2D
var _gap: FilmGapScript
var _turning: Tween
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
	_gap = FilmGapScript.new()
	root.add_child(_gap)
	root.add_child(ScanlinesScript.new())

	portal = PortalScript.new()
	add_child(portal)
	portal.swallowed.connect(_on_swallowed)
	portal.started.connect(func(): hero_stage.visible = false)

	show_menu("clerk")


func _process(delta: float) -> void:
	Sound.ambience(root.visible and title_page.visible and not booth.is_jammed())  # проектор гудит
	if not root.visible:
		return
	_time += delta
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
	_turn_page(title_page, select_page, 1.0, animate)


## Смена страниц: лента протягивается на кадр, между кадрами проезжает чёрный промежуток с перфорацией.
func _turn_page(from: Control, to: Control, way: float, animate: bool) -> void:
	if _turning != null:
		_turning.kill()
	from.position = Vector2.ZERO
	to.position = Vector2.ZERO
	to.visible = true
	_gap.visible = false
	if not animate or not root.is_visible_in_tree():
		from.visible = false
		return
	Sound.play("card", 0.7)
	_gap.visible = true
	_place_pages(0.0, from, to, way)
	_turning = create_tween()
	_turning.set_trans(Tween.TRANS_QUART).set_ease(Tween.EASE_IN_OUT)
	_turning.tween_method(_place_pages.bind(from, to, way), 0.0, 1.0, PAGE_TURN)
	_turning.tween_callback(_turn_page.bind(from, to, way, false))


func _place_pages(k: float, from: Control, to: Control, way: float) -> void:
	var step := root.size.y + _gap.HEIGHT
	from.position.y = -way * step * k
	to.position.y = way * step * (1.0 - k)
	_gap.position.y = (from if way > 0.0 else to).position.y + root.size.y


## Забег начинается с портала: Цензор утаскивает героя в выбранный фильм.
func _dive(run_signal: Signal) -> void:
	if portal.is_playing:
		return
	_run_signal = run_signal
	portal.play(selected_hero, _films_ahead(), room.hero_feet(), HERO_HEIGHT)


func _on_swallowed() -> void:
	_run_signal.emit(selected_hero)
	portal.release()
	landed.emit()


## Во что утащит: выбранный фильм или, если кассета случайная, все сразу.
func _films_ahead() -> Array:
	if cassettes != null and cassettes.selected != cassettes.RANDOM:
		return [cassettes.COVERS[cassettes.selected]["cover"]]
	return portal.FILMS.keys()


## Афиши жанров, которые игрок уже видел: их и крутят в зале. Новичку — первый фильм полки.
func _seen_films() -> Array:
	var seen := []
	if cassettes != null:
		for i in cassettes.COVERS.size():
			if cassettes.is_seen(i):
				seen.append(cassettes.COVERS[i]["cover"])
	return seen if not seen.is_empty() else [cassettes.COVERS[0]["cover"] if cassettes != null else "horror"]


## Обновить кнопку полки: цвет выбранной кассеты на полоске и надписи, её название — во всплывающей подсказке.
func _refresh_shelf_button() -> void:
	if shelf_button == null:
		return
	var tape_name := "СЛУЧАЙНАЯ"
	var tape_color: Color = Art.YELLOW
	var tape_cover := "random"
	if cassettes != null and cassettes.selected != cassettes.RANDOM:
		var chosen_idx: int = cassettes.selected
		if chosen_idx >= 0 and chosen_idx < cassettes.COVERS.size():
			var cover: Dictionary = cassettes.COVERS[chosen_idx]
			tape_name = str(cover["name"])
			tape_color = cover["color"]
			tape_cover = cover["cover"]
	shelf_button.show_tape(tape_cover, tape_color)
	campaign_button.show_film(tape_name.capitalize())
	shelf_button.tooltip_text = "Полка кассет: %s" % tape_name


func show_menu(hero: String = "clerk", endless_available: bool = false) -> void:
	portal.cancel()
	hero_stage.visible = true
	Sound.music("menu")
	root.visible = true
	victory_visible = false
	_show_shift()
	endless_button.set_open(endless_available)
	_select_hero(hero if Upgrades.HERO_INFO.has(hero) else "clerk", false)
	_refresh_shelf_button()
	if _shift_started:
		open_select(false)
	else:
		booth.show_films(_seen_films())
		_turn_page(select_page, title_page, -1.0, false)


func show_victory(kills: int, level: int) -> void:
	Sound.music("menu")
	root.visible = true
	victory_visible = true
	# Фильм закончился: снова проекционная, на экране в зале «КОНЕЦ», а часы выдают карточку с итогами.
	_turn_page(select_page, title_page, -1.0, false)
	booth.show_end(true)
	booth_leo.cheer()
	start_button.show_results(TAKES, kills, level)
	menu_button.visible = true
	_corner.visible = false
	counter_label.visible = false
	_confetti.restart()
	get_tree().create_timer(2.6).timeout.connect(func(): _confetti.emitting = false)
	if shelf != null and shelf.is_open():
		shelf.close()


func restore_menu_buttons() -> void:
	victory_visible = false
	_show_shift()


## Стартовый экран как до победы.
func _show_shift() -> void:
	booth.show_end(false)
	start_button.show_shift()
	menu_button.visible = false
	_corner.visible = true
	counter_label.visible = true
	_confetti.emitting = false


## Кнопка на часах: начать смену или, после победы, продолжить без конца.
func _on_punched() -> void:
	if victory_visible:
		endless_continue_requested.emit()
	else:
		open_select()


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
	booth = BoothScript.new()
	booth.films = _seen_films()
	title_page.add_child(booth)
	var smoke := SmokeScript.new()
	smoke.booth = booth
	title_page.add_child(smoke)
	booth_leo = BoothLeoScript.new()
	booth_leo.booth = booth
	booth_leo.bumped.connect(_shake_title)
	title_page.add_child(booth_leo)
	_corner = _osd_corner("PLAY ▶", Vector2(40, 30), 24, Art.WHITE)
	title_page.add_child(_corner)
	counter_label = _osd_corner("SP 0:00:00", Vector2(40, 66), 16, Color(Art.WHITE, 0.55))
	title_page.add_child(counter_label)
	neon = NeonScript.new()
	neon.position = Vector2(135, 84)
	neon.scale = Vector2.ONE * 0.9
	title_page.add_child(neon)
	_confetti = _build_confetti()
	title_page.add_child(_confetti)

	title_bottom = Art.frame(title_page, 1.0)
	start_button = PunchScript.new()
	start_button.position = Vector2(50, 1014)
	start_button.punched.connect(_on_punched)
	title_bottom.add_child(start_button)
	menu_button = PropButton.new(EXIT_SIGN, Vector2(230, 95), Vector2(230, 95))
	menu_button.position = Vector2(14, 0)
	menu_button.flicker = 0.35
	menu_button.pressed.connect(func(): menu_requested.emit())
	title_page.add_child(menu_button)
	settings_button = PropButton.new(COG, Vector2(92, 92), Vector2(98, 98))
	settings_button.position = Vector2(612, 14)
	settings_button.spin = 0.22
	settings_button.tooltip_text = "Настройки"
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

	campaign_button = ClapperScript.new()
	campaign_button.position = Vector2(22, 1040)
	campaign_button.pressed.connect(func(): portal.prepare(selected_hero))
	campaign_button.clapped.connect(_dive.bind(campaign_requested))
	select_bottom.add_child(campaign_button)
	endless_button = ReelScript.new()
	endless_button.position = Vector2(492, 1040)
	endless_button.pressed.connect(_dive.bind(endless_requested))
	endless_button.pressed.connect(Sound.play.bind("start"))
	select_bottom.add_child(endless_button)


## Конфетти победы: обрезки цветной бумаги сыплются сверху.
func _build_confetti() -> CPUParticles2D:
	var rain := CPUParticles2D.new()
	rain.emitting = false
	rain.amount = 110
	rain.lifetime = 4.2
	rain.position = Vector2(360, -30)
	rain.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	rain.emission_rect_extents = Vector2(380, 10)
	rain.direction = Vector2.DOWN
	rain.spread = 30.0
	rain.gravity = Vector2(0, 90)
	rain.initial_velocity_min = 90.0
	rain.initial_velocity_max = 240.0
	rain.angular_velocity_min = -260.0
	rain.angular_velocity_max = 260.0
	rain.scale_amount_min = 7.0
	rain.scale_amount_max = 15.0
	var colours := Gradient.new()
	colours.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	colours.offsets = PackedFloat32Array([0.0, 0.2, 0.4, 0.6, 0.8])
	colours.colors = PackedColorArray(CONFETTI)
	rain.color_initial_ramp = colours
	return rain


## Лео стукнул по проектору: проекционная вздрагивает, от последнего удара гаснет и загорается вывеска.
func _shake_title(power: float) -> void:
	if _turning != null and _turning.is_running():
		return
	var tween := create_tween()
	for i in 6:
		var kick := Vector2(_rng.randf_range(-6, 6), _rng.randf_range(-10, 10)) * power * (1.0 - i / 6.0)
		tween.tween_property(title_page, "position", kick, 0.035)
	tween.tween_property(title_page, "position", Vector2.ZERO, 0.03)
	if power >= 1.0:
		neon.flinch()


## Со страницы выбора героя на стартовую сцену («Назад» на телефоне и стрелка в углу).
func back_to_title() -> void:
	if not portal.is_playing:
		_back_to_title()


func _back_to_title() -> void:
	_turn_page(select_page, title_page, -1.0, true)


## О герое рассказывает его бейдж, об оружии — ценник у прилавка.
func _build_hero_info() -> void:
	badge = BadgeScript.new()
	badge.position = Vector2(95, 146)  # между стрелкой «назад» и коробкой: не над самой головой героя
	badge.scale = Vector2.ONE * 0.9
	select_page.add_child(badge)
	var price := TextureRect.new()
	price.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	price.texture = PRICE
	price.position = Vector2(384, 778)
	price.size = Vector2(320, 95)
	price.rotation = -0.025
	price.mouse_filter = Control.MOUSE_FILTER_IGNORE
	select_bottom.add_child(price)
	price.add_child(_label("стартовое оружие", Vector2(46, 11), Vector2(258, 26), 19, Color("7a4a10")))
	weapon_label = _label("", Vector2(46, 40), Vector2(258, 42), 25, Color("120a26"))
	weapon_label.add_theme_font_override("font", Art.BOLD_FONT)
	price.add_child(weapon_label)


func _build_strip() -> void:
	var names := Upgrades.HEROES.map(func(hero: String): return Upgrades.HERO_INFO[hero]["name"])
	_strip = FilmStripScript.new(Upgrades.HEROES, names)
	_strip.position = Vector2(0, STRIP_TOP)
	_strip.picked.connect(_select_hero)
	_strip.picked.connect(func(_hero: String): Sound.play("switch"))
	select_bottom.add_child(_strip)
	hero_cards = _strip.cards


## Кнопка полки: коробка выбранной кассеты с ярлыком.
func _build_shelf_button() -> void:
	shelf_button = RentalButtonScript.new()
	shelf_button.position = Vector2(548, 16)
	shelf_button.pressed.connect(open_shelf)
	shelf_button.pressed.connect(Sound.play.bind("click"))
	shelf_name = shelf_button.tag
	select_page.add_child(shelf_button)


func _select_hero(hero: String, animate: bool = true) -> void:
	selected_hero = hero
	_strip.choose(hero, animate)
	room.show_room(hero, animate)
	hero_stage.show_hero(hero, animate)
	var info: Dictionary = Upgrades.HERO_INFO[hero]
	campaign_button.show_role(info["name"])
	badge.show_hero(hero, info, RoomScript.title_of(hero), animate)
	weapon_label.text = Upgrades.CATALOG[info["start_weapon"]]["name"]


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
