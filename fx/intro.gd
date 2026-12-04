extends CanvasLayer
## Заставка при запуске (слой 40, над всем): видеомагнитофон включается. Сначала «снег» и PLAY ▶ в углу,
## снизу въезжает кассета ECHO и с щелчком уходит в приёмник, экран вспыхивает, логотип собирается из помех,
## и картинка раскрывается от центра, как включившийся кинескоп, — под ней уже меню. Тап или клавиша —
## сразу к раскрытию. Пока идёт заставка, музыка меню звучит глухо, как из-за стены.

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Logo := preload("res://fx/logo_art.gd")

const NOISE_END := 0.6
const INSERT_AT := 0.35
const INSERT_TIME := 0.9
const SWALLOW_AT := 1.3
const SWALLOW_TIME := 0.4
const LOGO_AT := 1.7
const OPEN_AT := 2.75
const OPEN_TIME := 0.55
const NIGHT := Color("0b0416")

var root: Control
var _t := 0.0
var _rng := RandomNumberGenerator.new()
var _cues := {}  # какие звуки уже прозвучали


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 40
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP  # меню под заставкой не нажимается
	root.draw.connect(_draw)
	add_child(root)
	Sound.muffled = true
	_rng.seed = 1985


func _process(delta: float) -> void:
	_t += minf(delta, 0.05)  # первый кадр после загрузки длинный: заставка не должна проскочить
	_cue(INSERT_AT + 0.05, "switch")
	_cue(SWALLOW_AT, "start")
	_cue(LOGO_AT, "intro")
	if _t >= OPEN_AT:
		Sound.muffled = false
	if _t >= OPEN_AT + OPEN_TIME:
		queue_free()
		return
	root.queue_redraw()


func _cue(at: float, sound_name: String) -> void:
	if _t >= at and not _cues.has(sound_name):
		_cues[sound_name] = true
		Sound.play(sound_name)


func _input(event: InputEvent) -> void:
	var pressed := (event is InputEventScreenTouch or event is InputEventKey) and event.is_pressed()
	if pressed and _t < OPEN_AT:
		_t = OPEN_AT  # пропустить к раскрытию
		get_viewport().set_input_as_handled()


func _draw() -> void:
	var s := root.size
	if _t < OPEN_AT:
		root.draw_rect(Rect2(Vector2.ZERO, s), NIGHT)
		_draw_noise(s)
		_draw_cassette(s)
		_draw_logo(s, 1.0)
		_draw_osd()
		_draw_scanlines(s)
		return
	# Раскрытие: верхняя и нижняя половины уезжают от центра, по шву бежит яркая линия.
	var k := clampf((_t - OPEN_AT) / OPEN_TIME, 0.0, 1.0)
	var e := k * k * (3.0 - 2.0 * k)
	var gap := s.y / 2.0 * e
	root.draw_rect(Rect2(0, 0, s.x, s.y / 2.0 - gap), NIGHT)
	root.draw_rect(Rect2(0, s.y / 2.0 + gap, s.x, s.y / 2.0 - gap), NIGHT)
	var line := Color(1, 1, 1, 1.0 - e)
	root.draw_rect(Rect2(0, s.y / 2.0 - gap - 3, s.x, 6), line)
	root.draw_rect(Rect2(0, s.y / 2.0 + gap - 3, s.x, 6), line)
	FxKit.glow(root, Vector2(s.x / 2.0, s.y / 2.0), s.x * (0.3 + e), Color(1, 1, 1, 0.5 * (1.0 - e)))
	_draw_logo(s, 1.0 - e)


## «Снег» выключенного канала: случайные серые штрихи, к концу шума редеют.
func _draw_noise(s: Vector2) -> void:
	var k := clampf(1.0 - _t / NOISE_END, 0.0, 1.0)
	if k <= 0.0:
		return
	for i in int(260 * k):
		var p := Vector2(_rng.randf() * s.x, _rng.randf() * s.y)
		var v := _rng.randf_range(0.25, 0.8)
		root.draw_rect(Rect2(p, Vector2(_rng.randf_range(4, 26), 3)), Color(v, v, v, 0.8 * k))
	var band := fposmod(_t * 0.9, 1.0) * s.y  # полоса трекинга
	root.draw_rect(Rect2(0, band, s.x, 60), Color(1, 1, 1, 0.08 * k))


## Кассета въезжает снизу, щёлкает и уходит в приёмник (вверх, уменьшаясь и гаснув).
func _draw_cassette(s: Vector2) -> void:
	if _t < INSERT_AT or _t > SWALLOW_AT + SWALLOW_TIME:
		return
	var center := Vector2(s.x / 2.0, s.y * 0.5)
	var ki := clampf((_t - INSERT_AT) / INSERT_TIME, 0.0, 1.0)
	var y := lerpf(s.y + 300.0, center.y, 1.0 - pow(1.0 - ki, 3.0))
	var size := 440.0
	var alpha := 1.0
	var ks := clampf((_t - SWALLOW_AT) / SWALLOW_TIME, 0.0, 1.0)
	if ks > 0.0:
		y = lerpf(center.y, s.y * 0.32, ks * ks)
		size *= 1.0 - 0.45 * ks
		alpha = 1.0 - ks
	if alpha <= 0.0:
		return
	var tilt := lerpf(-0.12, 0.0, ki)
	root.draw_set_transform(Vector2(center.x, y), tilt, Vector2.ONE)
	Logo.cassette(root, Vector2.ZERO, size)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if alpha < 1.0:  # кассета гаснет: поверх неё наплывает ночь
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(NIGHT, 1.0 - alpha))
	if _t >= SWALLOW_AT and _t < SWALLOW_AT + 0.12:  # щелчок приёмника: вспышка
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(1, 1, 1, 0.5 * (1.0 - (_t - SWALLOW_AT) / 0.12)))


## Логотип собирается из помех: цветные копии сходятся, кадр рвётся полосами, потом держится ровно.
func _draw_logo(s: Vector2, alpha: float) -> void:
	if _t < LOGO_AT or alpha <= 0.0:
		return
	var k := clampf((_t - LOGO_AT) / 0.6, 0.0, 1.0)
	var font: Font = Art.OSD_FONT
	var px := 132
	var w := font.get_string_size("ECHO", HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	var base := Vector2((s.x - w) / 2.0, s.y * 0.5 + px * 0.35)
	var spread := lerpf(70.0, 6.0, 1.0 - pow(1.0 - k, 2.0))
	var jitter := Vector2(_rng.randf_range(-12, 12), 0) * (1.0 - k)
	FxKit.glow(root, Vector2(s.x / 2.0, s.y * 0.5), 360.0, Color(Art.PINK, 0.25 * alpha * k))
	root.draw_string(
		font,
		base + Vector2(-spread, 0) + jitter,
		"ECHO",
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		px,
		Color(Art.CYAN, 0.85 * alpha)
	)
	root.draw_string(
		font,
		base + Vector2(spread, 0) - jitter,
		"ECHO",
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		px,
		Color(Art.PINK, 0.85 * alpha)
	)
	root.draw_string(font, base, "ECHO", HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(Art.WHITE, alpha * (0.4 + 0.6 * k)))
	if k < 1.0:  # разрывы: тёмные полосы режут логотип и бегут вниз
		for i in 4:
			var y := base.y - px + fposmod(_t * 900.0 + i * 61.0, px * 1.3)
			root.draw_rect(Rect2(0, y, s.x, _rng.randf_range(4, 12)), Color(NIGHT, 0.9 * (1.0 - k)))


func _draw_osd() -> void:
	if fposmod(_t, 0.8) < 0.55:
		var font: Font = Art.OSD_FONT
		root.draw_string(font, Vector2(40, 70), "PLAY ▶", HORIZONTAL_ALIGNMENT_LEFT, -1, 28, Art.WHITE)


func _draw_scanlines(s: Vector2) -> void:
	for y in range(0, int(s.y), 4):
		root.draw_line(Vector2(0, y), Vector2(s.x, y), Color(0, 0, 0, 0.18), 1.0)
