extends CanvasLayer
## HUD записи: REC-таймер с номером дубля, кассета и этап, уровень с полоской опыта,
## жетоны перемотки, сборка внизу экрана, крупные сообщения по центру и итоговый экран EJECT.

signal focus_requested

const UpgradesScript := preload("res://upgrades.gd")
const Art := preload("res://art.gd")
const UpgradeIconAtlas := preload("res://assets/upgrade_icons.svg")
const TokenTexture := preload("res://assets/pickup_rewind_token.png")
const FireButtonScript := preload("res://fire_button.gd")
const FocusButtonScript := preload("res://focus_button.gd")

const MAX_LOADOUT_ICONS := 11
const XP_WIDTH := 660.0
const TOKEN_SLOTS := preload("res://rewind.gd").REWIND_TOKENS_MAX  # слотов столько, сколько жетонов на руках
const TOKEN_SLOT_SIZE := 44.0
const TOKEN_FULL := Color(1, 1, 1, 1)
const TOKEN_EMPTY := Color(1, 1, 1, 0.22)
const FLASH_Y := 216.0  # «◀◀ REWIND» под строкой жетонов: на герое надпись закрывала бы его в самый нужный момент
const FIRE_CENTER := Vector2(604, 1048)  # огонь под большим пальцем правой руки
const FOCUS_CENTER := Vector2(446, 1108)  # «Фокус» левее и ниже: не нажать вместо огня

var rec_dot: ColorRect
var rec_label: Label
var genre_label: Label
var level_label: Label
var xp_fill: ColorRect
var loadout_row: HBoxContainer
var msg: Label
var token_slots: Array = []  # иконки жетонов перемотки под полоской опыта
var rewind_flash: Label  # «◀◀ REWIND» после отката; в шрифте OSD, потому что у Exo 2 нет стрелок ◀
var focus_button: Control  # focus_button.gd
var fire_button: Control  # fire_button.gd
var _loadout_signature := ""
var _flash_tween: Tween
var _slot_tween: Tween


func _ready() -> void:
	layer = 2  # над VHS-слоем: надписи плеера остаются чёткими
	rec_dot = ColorRect.new()
	rec_dot.color = Color("ff2e2e")
	rec_dot.position = Vector2(30, 40)
	rec_dot.size = Vector2(20, 20)
	add_child(rec_dot)

	rec_label = Label.new()
	rec_label.position = Vector2(62, 24)
	rec_label.size = Vector2(640, 46)
	rec_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	rec_label.add_theme_font_override("font", Art.OSD_FONT)
	rec_label.add_theme_font_size_override("font_size", 24)
	add_child(rec_label)

	genre_label = Label.new()
	genre_label.position = Vector2(30, 76)
	genre_label.size = Vector2(520, 64)
	genre_label.add_theme_font_size_override("font_size", 20)
	genre_label.add_theme_color_override("font_color", Color("ff2e88"))
	add_child(genre_label)

	level_label = Label.new()
	level_label.position = Vector2(560, 76)
	level_label.size = Vector2(130, 40)
	level_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	level_label.add_theme_font_override("font", Art.OSD_FONT)
	level_label.add_theme_font_size_override("font_size", 24)
	level_label.add_theme_color_override("font_color", Color("00f0ff"))
	add_child(level_label)

	var xp_bg := ColorRect.new()
	xp_bg.color = Color(1, 1, 1, 0.15)
	xp_bg.position = Vector2(30, 142)
	xp_bg.size = Vector2(XP_WIDTH, 14)
	add_child(xp_bg)
	xp_fill = ColorRect.new()
	xp_fill.color = Color("00f0ff")
	xp_fill.position = Vector2(30, 142)
	xp_fill.size = Vector2(0, 14)
	add_child(xp_fill)

	loadout_row = HBoxContainer.new()
	loadout_row.position = Vector2(30, 1170)
	loadout_row.size = Vector2(XP_WIDTH, 82)
	loadout_row.add_theme_constant_override("separation", 3)
	loadout_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(loadout_row)

	msg = Label.new()
	msg.position = Vector2(0, 460)
	msg.size = Vector2(720, 400)
	msg.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	msg.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	msg.add_theme_font_override("font", Art.BOLD_FONT)
	msg.add_theme_font_size_override("font_size", 48)
	msg.add_theme_color_override("font_outline_color", Art.DARK)
	msg.add_theme_constant_override("outline_size", 10)
	msg.add_theme_color_override("font_color", Color("00f0ff"))
	add_child(msg)
	_build_token_slots()
	_build_focus_button()
	_build_rewind_flash()


func _build_token_slots() -> void:
	for i in TOKEN_SLOTS:
		var slot := TextureRect.new()
		# Режим растяжения — до размера и текстуры, иначе размер упрётся в исходник (126x128).
		slot.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		slot.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		slot.size = Vector2(TOKEN_SLOT_SIZE, TOKEN_SLOT_SIZE)
		slot.pivot_offset = slot.size / 2.0
		slot.position = Vector2(30.0 + XP_WIDTH - (TOKEN_SLOTS - i) * (TOKEN_SLOT_SIZE + 8.0) + 8.0, 162)
		slot.texture = TokenTexture
		slot.modulate = TOKEN_EMPTY
		slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(slot)
		token_slots.append(slot)


func _build_focus_button() -> void:
	fire_button = FireButtonScript.new()
	fire_button.visible = false
	add_child(fire_button)
	fire_button.position = FIRE_CENTER - fire_button.size / 2.0
	focus_button = FocusButtonScript.new()
	focus_button.visible = false
	focus_button.pressed.connect(func(): focus_requested.emit())
	add_child(focus_button)
	focus_button.position = FOCUS_CENTER - focus_button.size / 2.0


## Кнопки боя видны только в бою; огонь отпускается, как только бой прервался (пауза, смерть, перемотка).
func show_focus(in_play: bool, active: bool, seconds_left: float, cooldown_left: float) -> void:
	focus_button.visible = in_play
	fire_button.visible = in_play
	if not in_play:
		fire_button.release()
		return
	focus_button.set_state(active, seconds_left, cooldown_left)


## Касание пришлось на кнопку боя: стик его не берёт.
func button_hit(pos: Vector2) -> bool:
	return focus_button.hit(pos) or fire_button.hit(pos)


func fire_held() -> bool:
	return fire_button.held


## Иконка стартового оружия героя на кнопке огня.
func set_fire_icon(icon_index: int) -> void:
	fire_button.set_icon(icon_index)


func _build_rewind_flash() -> void:
	rewind_flash = Label.new()
	rewind_flash.text = "◀◀ REWIND"
	rewind_flash.position = Vector2(0, FLASH_Y)
	rewind_flash.size = Vector2(720, 56)
	rewind_flash.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	rewind_flash.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	rewind_flash.add_theme_font_override("font", Art.OSD_FONT)
	rewind_flash.add_theme_font_size_override("font_size", 32)
	rewind_flash.add_theme_color_override("font_color", Art.CYAN)
	rewind_flash.add_theme_color_override("font_outline_color", Art.DARK)
	rewind_flash.add_theme_constant_override("outline_size", 10)
	rewind_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rewind_flash.visible = false
	add_child(rewind_flash)


## Верхняя строка: время дубля и его номер. Красная точка мигает, пока идёт запись.
func show_take(take: int, take_time: float, total_takes: int, endless: bool, recording: bool) -> void:
	var t := int(take_time)
	var take_text := "ДУБЛЬ %02d ∞" % take if endless else "ДУБЛЬ %02d/%d" % [take, total_takes]
	rec_label.text = "REC  %02d:%02d   %s" % [t / 60, t % 60, take_text]
	rec_dot.visible = recording and fmod(Time.get_ticks_msec() / 1000.0, 1.0) < 0.5


func show_level(level: int, xp: int, need: int) -> void:
	level_label.text = "УР. %d" % level
	xp_fill.size.x = XP_WIDTH * clampf(float(xp) / float(need), 0.0, 1.0)


## Слоты жетонов перемотки: полные — жетон на руках, тусклые — пусто. Видны всё время, а не только после смерти.
func show_tokens(count: int) -> void:
	for i in token_slots.size():
		token_slots[i].modulate = TOKEN_FULL if i < count else TOKEN_EMPTY


## Подобранный жетон: слот с номером index вспыхивает и «подпрыгивает».
func flash_token(index: int) -> void:
	if index < 0 or index >= token_slots.size():
		return
	var slot: TextureRect = token_slots[index]
	if _slot_tween != null:
		_slot_tween.kill()
	for other in token_slots:  # прерванная вспышка не должна оставить соседний слот раздутым
		other.scale = Vector2.ONE
		other.self_modulate = Color.WHITE
	slot.scale = Vector2(1.7, 1.7)
	slot.self_modulate = Color(2.5, 2.5, 2.5, 1.0)
	_slot_tween = create_tween()
	_slot_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)  # смерть с жетоном с земли: вспышка идёт и на паузе
	_slot_tween.tween_property(slot, "scale", Vector2.ONE, 0.35)
	_slot_tween.parallel().tween_property(slot, "self_modulate", Color.WHITE, 0.35)


## Крупная надпись «◀◀ REWIND» на seconds секунд после отката. Отдельный Label, а не msg:
## там живёт «ЦЕНЗОР НЕ ПОВЕРЖЕН», и откат не должен стирать чужой текст.
func show_rewind_flash(seconds: float) -> void:
	rewind_flash.visible = true
	if _flash_tween != null:
		_flash_tween.kill()
	_flash_tween = create_tween()
	_flash_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)  # сразу после отката может открыться выбор плёнки
	_flash_tween.tween_interval(seconds)
	_flash_tween.tween_callback(rewind_flash.hide)


func reset_loadout() -> void:
	_loadout_signature = ""


## Иконки оружия и плёнок с уровнями. Перестраиваются, только когда сборка изменилась.
func refresh_loadout(loadout, armor_charges: int) -> void:
	if loadout == null:
		return
	var ids: Array = loadout.levels.keys()
	ids.sort()
	var signature := "%d|" % armor_charges
	for id in ids:
		signature += "%s:%d;" % [id, loadout.levels[id]]
	if signature == _loadout_signature:
		return
	_loadout_signature = signature
	for child in loadout_row.get_children():
		child.queue_free()
	for i in mini(ids.size(), MAX_LOADOUT_ICONS):
		loadout_row.add_child(_loadout_card(ids[i], loadout.level(ids[i])))


func _loadout_card(id: String, level: int) -> Control:
	var def: Dictionary = UpgradesScript.CATALOG[id]
	var icon_index := int(def.get("icon", 21))
	var card := Control.new()
	card.custom_minimum_size = Vector2(56, 68)
	card.size = Vector2(56, 68)
	var back := ColorRect.new()
	back.position = Vector2(2, 2)
	back.size = Vector2(52, 58)
	back.color = Color(0.08, 0.04, 0.16, 0.82)
	card.add_child(back)
	# Режим растяжения задаётся до размера: иначе иконка растёт до исходных 128 px атласа.
	var icon := TextureRect.new()
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.position = Vector2(6, 5)
	icon.size = Vector2(44, 44)
	var atlas_tex := AtlasTexture.new()
	atlas_tex.atlas = UpgradeIconAtlas
	atlas_tex.region = Rect2((icon_index % 6) * 128, int(icon_index / 6) * 128, 128, 128)
	icon.texture = atlas_tex
	icon.tooltip_text = "%s · ур. %d" % [def["name"], level]
	card.add_child(icon)
	var level_badge := Label.new()
	level_badge.text = str(level)
	level_badge.position = Vector2(34, 42)
	level_badge.size = Vector2(20, 20)
	level_badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	level_badge.add_theme_font_override("font", Art.OSD_FONT)
	level_badge.add_theme_font_size_override("font_size", 16)
	level_badge.add_theme_color_override("font_color", Art.YELLOW)
	level_badge.add_theme_color_override("font_outline_color", Art.DARK)
	level_badge.add_theme_constant_override("outline_size", 6)
	card.add_child(level_badge)
	return card
