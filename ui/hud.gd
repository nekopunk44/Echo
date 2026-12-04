extends CanvasLayer
## HUD записи: REC-таймер с номером дубля, кассета и этап, уровень с полоской опыта,
## жетоны перемотки, сборка внизу экрана, крупные сообщения по центру и итоговый экран EJECT.

signal focus_requested

const UpgradesScript := preload("res://weapons/upgrades.gd")
const Art := preload("res://core/art.gd")
const UpgradeIconAtlas := preload("res://assets/upgrade_icons.svg")
const TokenTexture := preload("res://assets/pickup_rewind_token.png")
const FireButtonScript := preload("res://ui/fire_button.gd")
const FocusButtonScript := preload("res://ui/focus_button.gd")
const HeaderScript := preload("res://ui/hud_header.gd")
const LoadoutScript := preload("res://ui/hud_loadout.gd")

const XP_WIDTH := 660.0
const TOKEN_SLOTS := preload("res://core/rewind.gd").REWIND_TOKENS_MAX  # слотов столько, сколько жетонов на руках
const TOKEN_SLOT_SIZE := 44.0
const TOKEN_FULL := Color(1, 1, 1, 1)
const TOKEN_EMPTY := Color(1, 1, 1, 0.22)
const FLASH_Y := 216.0  # «◀◀ REWIND» под строкой жетонов: на герое надпись закрывала бы его в самый нужный момент
const FIRE_CENTER := Vector2(604, 1048)  # огонь под большим пальцем правой руки
const FOCUS_CENTER := Vector2(446, 1108)  # «Фокус» левее и ниже: не нажать вместо огня

var header: Control  # hud_header.gd: REC, дубли, кассета, уровень и опыт
var bottom: Control  # низ экрана: кнопки боя и сборка прижаты к низу на любом телефоне
var middle: Control  # середина экрана: крупные надписи
var loadout_row: Control  # hud_loadout.gd: ячейки оружия и плёнок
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
	header = HeaderScript.new()
	add_child(header)
	bottom = Art.frame(self, 1.0)
	middle = Art.frame(self, 0.5)

	loadout_row = LoadoutScript.new()
	bottom.add_child(loadout_row)
	loadout_row.position = Vector2(30, 1180)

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
	middle.add_child(msg)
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
		slot.position = Vector2(30.0 + XP_WIDTH - (TOKEN_SLOTS - i) * (TOKEN_SLOT_SIZE + 8.0) + 8.0, 128)
		slot.texture = TokenTexture
		slot.modulate = TOKEN_EMPTY
		slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(slot)
		token_slots.append(slot)


func _build_focus_button() -> void:
	fire_button = FireButtonScript.new()
	fire_button.visible = false
	bottom.add_child(fire_button)
	fire_button.position = FIRE_CENTER - fire_button.size / 2.0
	focus_button = FocusButtonScript.new()
	focus_button.visible = false
	focus_button.pressed.connect(func(): focus_requested.emit())
	bottom.add_child(focus_button)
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
	header.take = take
	header.total = total_takes
	header.endless = endless
	header.recording = recording
	header.seconds = int(take_time)


func show_level(level: int, xp: int, need: int) -> void:
	header.level = level
	header.xp_ratio = clampf(float(xp) / float(need), 0.0, 1.0)


## Новый дубль: кассета жанра, этап, Цензор; правило этапа выезжает плашкой.
func show_cassette(cassette: String, color: Color, act: int, boss: bool, rule: String) -> void:
	header.show_cassette(cassette, color, act, boss, rule)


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
	loadout_row.set_loadout(loadout)
