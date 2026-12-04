extends CanvasLayer
## Экран выбора плёнки: три карточки-кадра на плёнке (оружие — голубые, плёнка — розовые, эхо — сиреневые,
## монтаж и награды — золотые) и переброс. У карточки объём: тень, толстая кромка снизу, перфорация слева,
## ореол за иконкой и блик, который пробегает по кадру. Уровень показан засечками: залитые — уже есть,
## мигающая — та, что добавит выбор. Карточки появляются переворотом, по очереди.
## Работает при get_tree().paused = true (process_mode = ALWAYS). Выбор: тап по карточке или клавиши 1/2/3.
## Бесплатные перебросы кончились — та же кнопка предлагает переброс за рекламу (жёлтая рамка, значок ▶), клавиша R.

signal picked(id: String)
signal reroll_requested
signal ad_reroll_requested

const Upgrades := preload("res://weapons/upgrades.gd")
const Art := preload("res://core/art.gd")

const CARD_SIZE := Vector2(620, 240)
const CARD_TOP := 330.0
const CARD_STEP := 270.0
const FRAME_W := 150.0  # левое окно кадра с иконкой
const EDGE := 9.0  # толщина кромки снизу: карточка стоит на столе, а не нарисована на экране
const BODY := Color("241040")
const LILAC := Color("b69cff")
const FLIP_TIME := 0.32
const FLIP_STEP := 0.09

var root: Control
var frame: Control  # вёрстка 720×1280 посреди экрана
var sub_lbl: Label
var title_labels: Array = []
var reroll_btn: Button
var reroll_free_style: StyleBoxFlat
var reroll_ad_style: StyleBoxFlat
var reroll_ad_icon: Control  # треугольник ▶ нарисован: в шрифте кнопки такого глифа нет
var reroll_for_ad := false
var cards: Array = []
var faces: Array = []
var icons: Array = []
var montage_views: Array = []
var names: Array = []
var lvls: Array = []
var descs: Array = []
var ids: Array = []
var icon_atlas: Texture2D
var _looks: Array = []  # на карточку: {"accent", "level", "max", "pips"}
var _hover: Array = [false, false, false]
var _flash: Array = [0.0, 0.0, 0.0]
var _time := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 10
	icon_atlas = load("res://assets/upgrade_icons.svg")
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	add_child(root)

	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.02, 0.10, 0.88)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)
	frame = Art.frame(root)

	# Заголовок («УРОВЕНЬ 11», «СВЕЖАЯ ПЛЁНКА») с цветными копиями, как логотип меню.
	for color in [Art.CYAN, Art.PINK, Art.WHITE]:
		var l := _label("", Vector2(0, 186), Vector2(720, 90), 60, color, HORIZONTAL_ALIGNMENT_CENTER)
		l.add_theme_font_override("font", Art.BOLD_FONT)
		frame.add_child(l)
		title_labels.append(l)
	sub_lbl = title_labels[2]

	for i in 3:
		_looks.append({"accent": Art.CYAN, "level": 0, "max": 1, "pips": true})
		_build_card(i)
	_build_reroll()


func _build_card(i: int) -> void:
	var b := Button.new()
	b.position = Vector2(50, CARD_TOP + i * CARD_STEP)
	b.size = CARD_SIZE
	b.pivot_offset = CARD_SIZE / 2.0
	b.focus_mode = Control.FOCUS_NONE
	for state_name in ["normal", "hover", "pressed", "disabled", "focus"]:
		b.add_theme_stylebox_override(state_name, StyleBoxEmpty.new())  # карточку рисует face
	b.pressed.connect(_choose.bind(i))
	b.mouse_entered.connect(func(): _hover[i] = true)
	b.mouse_exited.connect(func(): _hover[i] = false)
	frame.add_child(b)
	var face := Control.new()
	face.size = CARD_SIZE
	face.mouse_filter = Control.MOUSE_FILTER_IGNORE
	face.clip_contents = true  # блик не выходит за карточку
	face.draw.connect(_draw_card.bind(face, i))
	b.add_child(face)
	var shine := Control.new()
	shine.size = CARD_SIZE
	shine.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shine.draw.connect(_draw_shine.bind(shine, i))
	face.add_child(shine)
	faces.append(face)

	var icon := TextureRect.new()
	icon.position = Vector2(30, 64)
	icon.size = Vector2(112, 112)
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(icon)
	icons.append(icon)

	var montage_view := Control.new()
	montage_view.position = Vector2(28, 52)
	montage_view.size = Vector2(120, 136)
	montage_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	montage_view.visible = false
	var part_a := _icon_view(Vector2(0, 7), Vector2(42, 42))
	var part_b := _icon_view(Vector2(72, 7), Vector2(42, 42))
	var result_icon := _icon_view(Vector2(27, 70), Vector2(66, 66))
	var plus := _label("+", Vector2(45, 9), Vector2(26, 36), 28, Art.YELLOW, HORIZONTAL_ALIGNMENT_CENTER)
	var arrow := _label("↓", Vector2(45, 44), Vector2(26, 28), 24, Art.WHITE, HORIZONTAL_ALIGNMENT_CENTER)
	for node in [part_a, part_b, result_icon, plus, arrow]:
		montage_view.add_child(node)
	b.add_child(montage_view)
	montage_views.append([part_a, part_b, result_icon, montage_view])

	var nm := _label("", Vector2(172, 16), Vector2(420, 48), 34, Art.WHITE)
	nm.add_theme_font_override("font", Art.BOLD_FONT)
	var lv := _label("", Vector2(172, 64), Vector2(250, 30), 19, Art.CYAN)
	lv.add_theme_font_override("font", Art.BOLD_FONT)
	var ds := _label("", Vector2(172, 104), Vector2(420, 120), 21, Color(Art.WHITE, 0.85))
	ds.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	for l in [nm, lv, ds]:
		b.add_child(l)
	cards.append(b)
	names.append(nm)
	lvls.append(lv)
	descs.append(ds)


func _build_reroll() -> void:
	reroll_btn = Button.new()
	reroll_btn.text = "ПЕРЕБРОС"
	reroll_btn.position = Vector2(160, 1150)
	reroll_btn.size = Vector2(400, 70)
	reroll_btn.focus_mode = Control.FOCUS_NONE
	reroll_btn.add_theme_font_override("font", Art.BOLD_FONT)
	reroll_btn.add_theme_font_size_override("font_size", 28)
	reroll_free_style = _reroll_style(Art.CYAN)
	reroll_ad_style = _reroll_style(Art.YELLOW)
	reroll_ad_style.content_margin_left = 44  # текст сдвинут вправо, слева место под значок ▶
	reroll_btn.pressed.connect(_on_reroll_pressed)
	frame.add_child(reroll_btn)
	reroll_ad_icon = Control.new()
	reroll_ad_icon.position = Vector2(22, 23)
	reroll_ad_icon.size = Vector2(20, 24)
	reroll_ad_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	reroll_ad_icon.draw.connect(
		func() -> void:
			reroll_ad_icon.draw_colored_polygon(
				PackedVector2Array([Vector2.ZERO, Vector2(20, 12), Vector2(0, 24)]), Art.YELLOW
			)
	)
	reroll_btn.add_child(reroll_ad_icon)


func _reroll_style(border: Color) -> StyleBoxFlat:
	var rb := StyleBoxFlat.new()
	rb.bg_color = Color("1f0f3a")
	rb.border_color = border
	rb.set_border_width_all(3)
	rb.set_corner_radius_all(14)
	rb.shadow_color = Color(border, 0.3)
	rb.shadow_size = 10
	return rb


func _label(
	text: String,
	pos: Vector2,
	sz: Vector2,
	font_size: int,
	color: Color,
	align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_LEFT
) -> Label:
	var l := Label.new()
	l.text = text
	l.position = pos
	l.size = sz
	l.horizontal_alignment = align
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func open(title: String, choice_ids: Array, loadout, rerolls_left: int) -> void:
	for l in title_labels:
		l.text = title
	set_choices(choice_ids, loadout)
	set_reroll_state(rerolls_left, false)
	root.visible = true
	root.modulate.a = 0.0
	var tween := create_tween()
	tween.tween_property(root, "modulate:a", 1.0, 0.15)
	# Карточки переворачиваются лицом по очереди, с перелётом; в момент поворота лицо вспыхивает.
	for i in cards.size():
		var card: Button = cards[i]
		card.scale = Vector2(0.0, 1.0)
		card.rotation = -0.08 if i % 2 == 0 else 0.08
		var flip := create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		flip.tween_interval(0.08 + i * FLIP_STEP)
		flip.tween_callback(func(): _flip_sound(i))
		flip.tween_property(card, "scale", Vector2.ONE, FLIP_TIME)
		flip.parallel().tween_property(card, "rotation", 0.0, FLIP_TIME)


func _flip_sound(i: int) -> void:
	_flash[i] = 1.0
	Sound.play("card", 1.0 + 0.08 * i)


func set_choices(choice_ids: Array, loadout) -> void:
	ids = choice_ids
	for i in 3:
		var c: Button = cards[i]
		c.visible = i < ids.size()
		if i >= ids.size():
			continue
		var id: String = ids[i]
		var def: Dictionary = Upgrades.CATALOG[id]
		var kind: String = def["kind"]
		var lvl: int = loadout.level(id)
		var is_montage: bool = def.has("parts") and lvl == 0
		var is_endless: bool = def.get("endless", false)
		var atlas_tex := _atlas(int(def.get("icon", 20)))
		icons[i].texture = atlas_tex
		icons[i].tooltip_text = def["name"]
		icons[i].visible = not is_montage
		montage_views[i][3].visible = is_montage
		if is_montage:
			for part_index in 2:
				var part_id: String = def["parts"][part_index]
				montage_views[i][part_index].texture = _atlas(int(Upgrades.CATALOG[part_id].get("icon", 21)))
			montage_views[i][2].texture = atlas_tex
		var accent: Color = Art.PINK
		if is_montage or is_endless or kind == "special":
			accent = Art.YELLOW
		elif kind == "weapon":
			accent = Art.CYAN
		elif def.get("echo", false):
			accent = LILAC
		_looks[i] = {
			"accent": accent,
			"level": lvl,
			"max": int(def.get("max", 1)),
			"pips": not is_montage and kind != "special",
		}
		names[i].text = def["name"]
		lvls[i].text = _category(def, kind, lvl, is_montage, is_endless)
		lvls[i].add_theme_color_override("font_color", accent)
		c.tooltip_text = "%s\n%s" % [def["name"], Upgrades.card_description(id, lvl, loadout)]
		descs[i].text = Upgrades.card_description(id, lvl, loadout)
		faces[i].queue_redraw()


## Короткая метка над засечками уровня: что это за карточка.
func _category(def: Dictionary, kind: String, lvl: int, is_montage: bool, is_endless: bool) -> String:
	if is_endless:
		return "БЕСКОНЕЧНЫЙ"
	if kind == "special":
		return "НАГРАДА"
	if is_montage:
		return "МОНТАЖ"
	var category := "ОРУЖИЕ" if kind == "weapon" else ("ЭХО-ПЛЁНКА" if def.get("echo", false) else "ПЛЁНКА")
	if lvl == 0:
		return ("НОВОЕ " if kind == "weapon" else "НОВАЯ ") + category  # оружие — оно, плёнка — она
	return category


func _atlas(icon_index: int) -> AtlasTexture:
	var tex := AtlasTexture.new()
	tex.atlas = icon_atlas
	tex.region = Rect2((icon_index % 6) * 128, int(icon_index / 6) * 128, 128, 128)
	return tex


## Бесплатные перебросы идут первыми; реклама предлагается, только когда их нет. Нет ни того, ни другого — кнопки нет.
func set_reroll_state(free_count: int, ad_available: bool) -> void:
	reroll_for_ad = free_count <= 0 and ad_available
	reroll_btn.visible = free_count > 0 or reroll_for_ad
	reroll_btn.text = "ПЕРЕБРОС ЗА РЕКЛАМУ" if reroll_for_ad else "ПЕРЕБРОС (%d)" % free_count
	reroll_ad_icon.visible = reroll_for_ad
	var style := reroll_ad_style if reroll_for_ad else reroll_free_style
	for state in ["normal", "hover", "pressed"]:
		reroll_btn.add_theme_stylebox_override(state, style)


func _on_reroll_pressed() -> void:
	if not reroll_btn.visible:
		return
	Sound.play("switch")
	if reroll_for_ad:
		ad_reroll_requested.emit()
	else:
		reroll_requested.emit()


func _icon_view(pos: Vector2, size: Vector2) -> TextureRect:
	var view := TextureRect.new()
	view.position = pos
	view.size = size
	view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	view.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return view


func close() -> void:
	root.visible = false


func _process(delta: float) -> void:
	if not root.visible:
		return
	_time += delta
	# Заголовок слегка «плывёт» цветными копиями.
	var spread := 4.0 + 1.5 * sin(_time * 3.0)
	title_labels[0].position.x = -spread
	title_labels[1].position.x = spread
	for i in cards.size():
		_flash[i] = maxf(0.0, _flash[i] - delta * 3.0)
		faces[i].queue_redraw()
		faces[i].get_child(0).queue_redraw()


## Карточка-кадр: тень, кромка, тело, окно с перфорацией и ореолом за иконкой, рамка, засечки уровня.
func _draw_card(face: Control, i: int) -> void:
	var look: Dictionary = _looks[i]
	var accent: Color = look["accent"]
	var rect := Rect2(Vector2.ZERO, CARD_SIZE - Vector2(0, EDGE))
	face.draw_style_box(_box(Color(0, 0, 0, 0.45), Color.TRANSPARENT, 0), rect.grow(4.0).grow_side(SIDE_TOP, -16.0))
	face.draw_style_box(
		_box(accent.darkened(0.6), Color.TRANSPARENT, 0), Rect2(rect.position + Vector2(0, EDGE), rect.size)
	)
	face.draw_style_box(_box(BODY, Color.TRANSPARENT, 0), rect)
	var window := _box(Color("120822"), Color.TRANSPARENT, 0)
	window.corner_radius_top_right = 0
	window.corner_radius_bottom_right = 0
	face.draw_style_box(window, Rect2(rect.position, Vector2(FRAME_W, rect.size.y)))
	var y := 14.0
	while y < rect.size.y - 20.0:  # перфорация: карточка — кадр плёнки
		face.draw_rect(Rect2(10, y, 12, 16), Color(accent, 0.35))
		y += 30.0
	var center := Vector2(FRAME_W / 2.0 + 10.0, rect.size.y / 2.0)
	var breath := 0.5 + 0.5 * sin(_time * 2.4 + i)
	for k in 5:  # ореол за иконкой
		face.draw_circle(center, 66.0 - k * 10.0, Color(accent, 0.05 + 0.02 * breath))
	face.draw_arc(center, 64.0, 0.0, TAU, 48, Color(accent, 0.5), 2.0, true)
	var top := Color(1, 1, 1, 0.07)  # свет сверху: тело чуть светлее у верхней кромки
	face.draw_polygon(
		PackedVector2Array(
			[Vector2(FRAME_W, 4), Vector2(rect.size.x - 4, 4), Vector2(rect.size.x - 4, 70), Vector2(FRAME_W, 70)]
		),
		PackedColorArray([top, top, Color.TRANSPARENT, Color.TRANSPARENT])
	)
	var border := 5 if _hover[i] else 3
	face.draw_style_box(_box(Color.TRANSPARENT, accent.lightened(0.2 if _hover[i] else 0.0), border), rect)
	if look["pips"]:
		_draw_pips(face, look)
	if _flash[i] > 0.0:
		face.draw_style_box(_box(Color(1, 1, 1, 0.55 * _flash[i]), Color.TRANSPARENT, 0), rect)


## Засечки уровня: залитые — уже есть, мигающая — новая, пустые — ещё впереди.
func _draw_pips(face: Control, look: Dictionary) -> void:
	var accent: Color = look["accent"]
	var level: int = look["level"]
	var blink := 0.5 + 0.5 * sin(_time * 7.0)
	for k in int(look["max"]):
		var c := Vector2(436 + k * 30, 79)
		var pts := PackedVector2Array(
			[c + Vector2(0, -10), c + Vector2(10, 0), c + Vector2(0, 10), c + Vector2(-10, 0)]
		)
		if k < level:
			face.draw_colored_polygon(pts, accent)
		elif k == level:
			face.draw_colored_polygon(pts, Color(Art.WHITE, 0.4 + 0.6 * blink))
			face.draw_arc(c, 15.0, 0.0, TAU, 16, Color(accent, blink), 2.0, true)
		else:
			pts.append(pts[0])
			face.draw_polyline(pts, Color(accent, 0.4), 2.0)


## Блик: светлая полоса раз в пару секунд пробегает по кадру наискосок.
func _draw_shine(shine: Control, i: int) -> void:
	var x := fposmod(_time * 0.55 + i * 0.27, 1.8) * 1100.0 - 200.0
	var band := PackedVector2Array(
		[Vector2(x, 0), Vector2(x + 60, 0), Vector2(x - 40, CARD_SIZE.y), Vector2(x - 100, CARD_SIZE.y)]
	)
	shine.draw_colored_polygon(band, Color(1, 1, 1, 0.06))


func _box(bg: Color, border: Color, width: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(width)
	sb.set_corner_radius_all(18)
	sb.anti_aliasing = true
	return sb


func _choose(i: int) -> void:
	if i < ids.size():
		_flash[i] = 1.0
		picked.emit(ids[i])


func _input(event: InputEvent) -> void:
	if not root.visible:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var i := -1
		match event.keycode:
			KEY_1:
				i = 0
			KEY_2:
				i = 1
			KEY_3:
				i = 2
			KEY_R:
				get_viewport().set_input_as_handled()
				_on_reroll_pressed()
		if i >= 0 and i < ids.size():
			get_viewport().set_input_as_handled()
			_choose(i)
