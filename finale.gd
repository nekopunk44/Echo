extends CanvasLayer
## Финал кампании «СНЯТО!»: последний Цензор повержен. Мир уходит в замедление, камера наезжает на его взрыв,
## массовка исчезает вспышками. Потом стоп-кадр: хлопушка щёлкает, сверху падает красный штамп «СНЯТО!».
## Дальше идут титры фильма, снятого за 12 дублей: герой в главной роли, Цензор, враги в эпизодах, цифры забега.
## После титров main открывает экран победы. Палец на экране прокручивает титры быстрее, Enter/Esc — сразу к концу.
## Работает при get_tree().paused = true (process_mode = ALWAYS); замедление считается в реальном времени.

signal finished

const Art := preload("res://art.gd")
const UpgradesScript := preload("res://upgrades.gd")

const SLOWMO := 0.3
const ZOOM := 1.45
const STAMP_AT := 1.7  # реальные секунды: столько длятся взрывы в замедлении
const CLAP_AT := 0.25  # от стоп-кадра: хлопушка щёлкает
const SLAM_AT := 0.55  # от стоп-кадра: падает штамп
const CREDITS_AT := 3.4
const CREDITS_SPEED := 110.0  # px/с: титры успевают прочитать
const FAST := 6.0  # во столько раз быстрее, пока палец на экране
const END_HOLD := 1.6  # «КОНЕЦ» стоит посреди экрана
const BLAST_EVERY := 0.16
const LILAC := Color("b69cff")
const RED := Color("ff3b4f")
const NIGHT := Color("07030e")
# Враги в эпизодах: спрайт и имя в титрах.
const CAST := [
	["maniac", "МАНЬЯК"],
	["phantom", "ПРИЗРАК"],
	["drone", "ДРОН"],
	["bandit", "БАНДИТ"],
	["mercenary", "НАЁМНИК"],
	["robot", "РОБОТ"],
]

var main
var root: Control
var credits: Control  # колонка титров, едет вверх
var _playing := false
var _t := 0.0  # реальные секунды с начала финала
var _blast_clock := 0.0
var _boss_pos := Vector2.ZERO
var _focus: Node2D  # точка, на которую наезжает камера
var _credits_h := 0.0
var _scroll := 0.0
var _end_left := END_HOLD
var _hold := false
var _scale := 1.0  # шкала времени, с которой движок посчитает delta следующего кадра
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 15  # над HUD и экраном выбора, под меню
	root = Control.new()
	root.size = Vector2(720, 1280)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.visible = false
	root.draw.connect(_draw_overlay)
	add_child(root)
	credits = Control.new()
	credits.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(credits)


func is_playing() -> bool:
	return _playing


## Начать финал. boss_pos — где погиб Цензор; stats — {"kills", "level", "rewinds", "takes"}.
func play(boss_pos: Vector2, hero: String, stats: Dictionary) -> void:
	_playing = true
	_t = 0.0
	_blast_clock = 0.0
	_scroll = 0.0
	_end_left = END_HOLD
	_hold = false
	_boss_pos = boss_pos
	_scale = maxf(Engine.time_scale, 0.01)
	_rng.seed = 12
	_focus = Node2D.new()
	_focus.position = boss_pos
	main.add_child(_focus)
	main.cam.target = _focus
	main.cam.zoom_to(ZOOM)
	main.cam.focus_scale = SLOWMO
	main.vhs.pulse(1.0)
	Sound.play("explosion", 0.6)
	_build_credits(hero, stats)
	credits.visible = false
	root.visible = true


## Прервать финал (продолжение в бесконечном, выход в меню): пауза снимается, камера снова за героем.
func stop() -> void:
	if not _playing:
		return
	_playing = false
	root.visible = false
	main.get_tree().paused = false
	main.cam.reset()
	main.cam.zoom_to(1.0)
	if is_instance_valid(_focus):
		_focus.queue_free()


func _process(delta: float) -> void:
	if not _playing:
		return
	# Шкалу времени камера меняет посреди кадра (хитстоп), а delta этого кадра посчитан ещё по старой:
	# делим на ту, что стояла в конце прошлого кадра, иначе на хитстопе финал проскочил бы вперёд.
	var real := delta if main.get_tree().paused else delta / _scale
	_scale = maxf(Engine.time_scale, 0.01)
	var before := _t
	_t += real
	if _t < STAMP_AT:
		_blasts(real)
	elif before < STAMP_AT:
		_freeze()
	for cue in [[STAMP_AT + CLAP_AT, "clap"], [STAMP_AT + SLAM_AT, "stamp"]]:
		if before < cue[0] and _t >= cue[0]:
			Sound.play(cue[1])
	if before < CREDITS_AT and _t >= CREDITS_AT:
		Sound.music("menu")
	if _t >= CREDITS_AT:
		credits.visible = true
		_roll(real)
	root.queue_redraw()


## Взрывы на месте Цензора и вспышки, в которых пропадает массовка.
func _blasts(real: float) -> void:
	_blast_clock -= real
	if _blast_clock > 0.0:
		return
	_blast_clock = BLAST_EVERY
	var offset := Vector2(_rng.randf_range(-90, 90), _rng.randf_range(-120, 60))
	main.spawn_burst(_boss_pos + offset, [Art.PINK, Art.YELLOW, Art.WHITE][_rng.randi() % 3])
	Sound.play("explosion", _rng.randf_range(0.7, 1.1), -4.0)
	main.cam.shake(0.35)
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if not e.dead and _rng.randf() < 0.35:
			e.dead = true
			e.remove_from_group("enemies")
			main.spawn_burst(e.position, Color(Art.WHITE, 0.8))
			e.queue_free()


## Стоп-кадр: мир замирает, время возвращается к обычному ходу для титров.
func _freeze() -> void:
	main.get_tree().paused = true
	main.cam.reset()
	main.vhs.pulse(0.6)


func _roll(real: float) -> void:
	var stop_at := _credits_h - 640.0 - 60.0  # «КОНЕЦ» встаёт посреди экрана
	if _scroll < stop_at:
		_scroll = minf(stop_at, _scroll + real * CREDITS_SPEED * (FAST if _hold else 1.0))
	else:
		_end_left -= real * (FAST if _hold else 1.0)
		if _end_left <= 0.0:
			_finish()
	credits.position.y = 1280.0 - _scroll


## Пропустить финал сразу к экрану победы («Назад» на телефоне).
func skip() -> void:
	if _playing:
		_finish()


func _finish() -> void:
	stop()
	finished.emit()


func _input(event: InputEvent) -> void:
	if not _playing or _t < CREDITS_AT:
		return
	var touch := event as InputEventScreenTouch
	if touch != null:
		_hold = touch.pressed
		get_viewport().set_input_as_handled()
		return
	var key := event as InputEventKey
	if key != null and key.pressed and not key.echo and key.keycode in [KEY_ENTER, KEY_KP_ENTER, KEY_ESCAPE]:
		get_viewport().set_input_as_handled()
		_finish()


# ---------- титры ----------


func _build_credits(hero: String, stats: Dictionary) -> void:
	for child in credits.get_children():
		child.queue_free()
	var y := 0.0
	y = _text("ECHO", y, 96, Art.WHITE, Art.OSD_FONT, true) + 20.0
	y = _text("КИНОТЕАТР «ЭХО» ПРЕДСТАВЛЯЕТ", y, 22, LILAC) + 120.0
	y = _text("В ГЛАВНОЙ РОЛИ", y, 24, Art.CYAN) + 16.0
	y = _sprite(_hero_texture(hero), Vector2(360, y), 230.0) + 12.0
	y = _text(UpgradesScript.HERO_INFO[hero]["name"], y, 48, Art.WHITE) + 110.0
	y = _text("ЗЛОДЕЙ", y, 24, Art.PINK) + 16.0
	y = _sprite(load("res://assets/enemy_censor.png"), Vector2(360, y), 230.0) + 12.0
	y = _text("ЦЕНЗОР", y, 48, Art.WHITE) + 4.0
	y = _text("СНЯТ С ПОКАЗА", y, 22, RED) + 110.0
	y = _text("В ЭПИЗОДАХ", y, 24, Art.YELLOW) + 24.0
	for row in 2:
		var bottom := y
		for col in 3:
			var cast: Array = CAST[row * 3 + col]
			var x := 160.0 + col * 200.0
			var foot := _sprite(load("res://assets/enemy_%s.png" % cast[0]), Vector2(x, y), 110.0)
			bottom = maxf(bottom, _text(cast[1], foot + 6.0, 20, Art.WHITE, null, false, x))
		y = bottom + 36.0
	y += 80.0
	y = _text("СНЯТО ЗА", y, 24, Art.CYAN) + 4.0
	y = _text("%d ДУБЛЕЙ" % int(stats.get("takes", 12)), y, 56, Art.WHITE) + 60.0
	for pair in [["УБИТО", stats.get("kills", 0)], ["УРОВЕНЬ", stats.get("level", 1)]]:
		y = _text(pair[0], y, 22, LILAC) + 2.0
		y = _text(str(pair[1]), y, 44, Art.YELLOW, Art.OSD_FONT) + 34.0
	y = _text("ПЕРЕМОТОК", y, 22, LILAC) + 2.0
	y = _text(str(stats.get("rewinds", 0)), y, 44, Art.YELLOW, Art.OSD_FONT) + 300.0
	y = _text("КОНЕЦ", y, 96, Art.PINK, null, true)
	_credits_h = y


## Строка титров по центру (или по center_x); возвращает нижний край.
func _text(
	text: String,
	y: float,
	font_size: int,
	color: Color,
	font: Font = null,
	glitch: bool = false,
	center_x: float = 360.0
) -> float:
	var l := Label.new()
	l.text = text
	l.size = Vector2(700, font_size * 1.5)
	l.position = Vector2(center_x - 350.0, y)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_override("font", font if font != null else Art.BOLD_FONT)
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	if glitch:  # цветные копии, как у логотипа меню
		l.add_theme_color_override("font_shadow_color", Color(Art.CYAN, 0.8))
		l.add_theme_constant_override("shadow_offset_x", -6)
		l.add_theme_constant_override("shadow_offset_y", 0)
		l.add_theme_color_override("font_outline_color", Color(Art.PINK, 0.7))
		l.add_theme_constant_override("outline_size", 6)
	credits.add_child(l)
	return y + font_size * 1.5


## Спрайт высотой height, верх в точке top; возвращает нижний край.
func _sprite(tex: Texture2D, top: Vector2, height: float) -> float:
	if tex == null:
		return top.y
	var view := TextureRect.new()
	view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	view.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	var width := height * tex.get_width() / tex.get_height()
	view.size = Vector2(width, height)
	view.position = Vector2(top.x - width / 2.0, top.y)
	view.texture = tex
	credits.add_child(view)
	return top.y + height


func _hero_texture(hero: String) -> Texture2D:
	var path := "res://assets/hero_%s.png" % hero
	return load(path if ResourceLoader.exists(path) else "res://assets/player.png")


# ---------- стоп-кадр, хлопушка, штамп ----------


func _draw_overlay() -> void:
	if _t < STAMP_AT:
		return
	var k := _t - STAMP_AT
	# Стоп-кадр: белая вспышка, потом тёплая плёнка поверх застывшего кадра.
	root.draw_rect(Rect2(Vector2.ZERO, root.size), Color(1.0, 0.75, 0.45, 0.16))
	if k < 0.35:
		root.draw_rect(Rect2(Vector2.ZERO, root.size), Color(1, 1, 1, 1.0 - k / 0.35))
	var dark := clampf((_t - CREDITS_AT) / 0.6, 0.0, 1.0)
	if dark > 0.0:
		root.draw_rect(Rect2(Vector2.ZERO, root.size), Color(NIGHT, 0.94 * dark))
		_draw_film_edges(dark)
	if dark < 1.0:
		var fade := 1.0 - dark
		_draw_board(k, fade)
		_draw_stamp(k, fade)


func _draw_film_edges(alpha: float) -> void:
	var scroll := fposmod(_scroll, 56.0)
	for x in [0.0, 676.0]:
		root.draw_rect(Rect2(x, 0, 44, 1280), Color(0.02, 0.01, 0.04, alpha))
		var y := -56.0 - scroll
		while y < 1336.0:
			root.draw_rect(Rect2(x + 12, y, 20, 30), Color(LILAC, 0.35 * alpha))
			y += 56.0


## Хлопушка падает сверху и щёлкает: верхняя планка закрывается в CLAP_AT.
func _draw_board(k: float, fade: float) -> void:
	var drop := clampf(k / 0.2, 0.0, 1.0)
	var center := Vector2(360, lerpf(-200.0, 470.0, 1.0 - pow(1.0 - drop, 3.0)))
	var body := Rect2(center - Vector2(190, 0), Vector2(380, 230))
	root.draw_rect(body.grow(6.0), Color(Art.WHITE, 0.9 * fade))
	root.draw_rect(body, Color(0.08, 0.06, 0.1, fade))
	var font: Font = Art.OSD_FONT
	for i in 3:
		var line: String = ["ECHO", "ДУБЛЬ 12", "СЦЕНА: ФИНАЛ"][i]
		root.draw_line(
			body.position + Vector2(16, 70 + i * 62),
			body.position + Vector2(364, 70 + i * 62),
			Color(1, 1, 1, 0.3 * fade),
			2.0
		)
		var bold: Font = Art.BOLD_FONT
		root.draw_string(
			bold if i > 0 else font,
			body.position + Vector2(24, 54 + i * 62),
			line,
			HORIZONTAL_ALIGNMENT_LEFT,
			330,
			30,
			Color(Art.WHITE, fade)
		)
	var open := 0.0 if k >= CLAP_AT else lerpf(-0.55, -0.35, k / CLAP_AT)
	var hinge := body.position + Vector2(0, -6)
	root.draw_set_transform(hinge, open, Vector2.ONE)
	root.draw_rect(Rect2(0, -44, 380, 44), Color(0.08, 0.06, 0.1, fade))
	for i in 6:  # косые полосы планки
		var x := 14.0 + i * 62.0
		root.draw_colored_polygon(
			PackedVector2Array([Vector2(x, -44), Vector2(x + 30, -44), Vector2(x + 8, 0), Vector2(x - 22, 0)]),
			Color(Art.WHITE, fade)
		)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if k >= CLAP_AT and k < CLAP_AT + 0.12:  # щелчок: вспышка у шарнира
		root.draw_circle(hinge, 60.0 * (1.0 - (k - CLAP_AT) / 0.12), Color(Art.YELLOW, 0.8 * fade))


## Красный штамп «СНЯТО!» падает с размаху, чуть поворачивается и остаётся.
func _draw_stamp(k: float, fade: float) -> void:
	if k < SLAM_AT:
		return
	var s := clampf((k - SLAM_AT) / 0.18, 0.0, 1.0)
	var size_k := lerpf(2.6, 1.0, s * s)
	var center := Vector2(360, 820)
	root.draw_set_transform(center, -0.18, Vector2.ONE * size_k)
	var alpha := s * fade
	var box := Rect2(-230, -70, 460, 140)
	root.draw_rect(box, Color(RED, 0.15 * alpha))
	root.draw_rect(box, Color(RED, alpha), false, 10.0)
	root.draw_rect(box.grow(-16.0), Color(RED, 0.8 * alpha), false, 3.0)
	var font: Font = Art.BOLD_FONT
	var w := font.get_string_size("СНЯТО!", HORIZONTAL_ALIGNMENT_LEFT, -1, 92).x
	root.draw_string(font, Vector2(-w / 2.0, 34), "СНЯТО!", HORIZONTAL_ALIGNMENT_LEFT, -1, 92, Color(RED, alpha))
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if s >= 1.0 and k < SLAM_AT + 0.4:  # удар: кольцо пыли от штампа
		var ring := (k - SLAM_AT - 0.18) / 0.22
		root.draw_arc(center, 260.0 + 120.0 * ring, 0.0, TAU, 64, Color(RED, (1.0 - ring) * 0.6 * fade), 6.0, true)
