extends Control
## Шапка экрана выбора: по кадру бежит лента, на ней круг киноотсчёта. Стрелка обегает круг, прежний уровень сменяется
## новым с ударом и искрами, рядом падает надпись. Между дублями вместо цифры крутится бобина — «свежая плёнка».

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const LEADER := preload("res://assets/menu/props/pick_leader.webp")
const REEL := preload("res://assets/menu/props/reel.webp")
const LEVEL := preload("res://assets/menu/props/pick_level.webp")
const FRESH := preload("res://assets/menu/props/pick_film.webp")

const SIZE := Vector2(720, 176)
const DISC := Vector2(112, 90)
const DISC_SIZE := 172.0
const FACE := 58.0  # радиус белого поля, по которому бежит стрелка
const WORDS := Rect2(200, 6, 500, 168)
const BAND_Y := 92.0
const BAND_H := 104.0
const HOLE_STEP := 30.0
const FILM_SPEED := 130.0
const SWEEP := Vector2(0.14, 0.50)  # стрелка обегает круг
const WORDS_AT := 0.26
const INK := Color("120a26")

var _level := 0  # 0 — не уровень, а свежая плёнка
var _time := 0.0
var _is_struck := false
var _sparks: Array = []


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func start(level: int) -> void:
	_level = level
	_time = 0.0
	_is_struck = false
	_sparks = FxKit.spray(18, 70.0, 150.0)


func tick(delta: float) -> void:
	_time += delta
	if not _is_struck and _time >= SWEEP.y:
		_is_struck = true
		Sound.play("switch")
	queue_redraw()


func _draw() -> void:
	_draw_band()
	var fall := _ease_back(clampf(_time / 0.26, 0.0, 1.0))
	var since := _time - SWEEP.y
	var jolt := clampf(1.0 - since / 0.22, 0.0, 1.0) if _is_struck else 0.0
	var at := DISC + Vector2(0, -230.0 * (1.0 - fall))
	_draw_words(jolt)
	if _is_struck:
		FxKit.glow(self, at, 150.0, Color(1.0, 0.80, 0.30, 0.25 + 0.6 * jolt))
	draw_set_transform(at, 0.05 * sin(_time * 1.4), Vector2.ONE * (1.0 + 0.13 * jolt))
	draw_texture_rect(LEADER, Rect2(-Vector2.ONE * DISC_SIZE / 2.0, Vector2.ONE * DISC_SIZE), false)
	_draw_face(jolt)
	_draw_bulbs()
	if _is_struck and since < 0.45:
		FxKit.streaks(self, _sparks, since / 0.45, Color("ffe27a"), 7.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_face(jolt: float) -> void:
	if _level <= 0:
		var side := FACE * 2.0 - 4.0
		draw_set_transform(DISC, _time * 1.6 + 5.0 * clampf(_time / 0.5, 0.0, 1.0), Vector2.ONE * (1.0 + 0.13 * jolt))
		draw_texture_rect(REEL, Rect2(-Vector2.ONE * side / 2.0, Vector2.ONE * side), false)
		draw_set_transform(DISC, 0.0, Vector2.ONE * (1.0 + 0.13 * jolt))
		return
	var k := clampf((_time - SWEEP.x) / (SWEEP.y - SWEEP.x), 0.0, 1.0)
	if k > 0.03 and k < 0.97:  # стрелка оставляет за собой тень, как на ракорде перед фильмом
		var wedge := PackedVector2Array([Vector2.ZERO])
		for i in 25:
			wedge.append(Vector2.from_angle(-PI / 2.0 + TAU * k * i / 24.0) * FACE)
		draw_colored_polygon(wedge, Color("e8a51e", 0.75))
		draw_line(Vector2.ZERO, Vector2.from_angle(-PI / 2.0 + TAU * k) * FACE, INK, 5.0, true)
	var number := _level if _is_struck else _level - 1
	var line := str(number)
	var font_size := 84 if line.length() == 1 else (66 if line.length() == 2 else 46)
	var grown := 1.0 + 0.75 * jolt * jolt
	var base := Vector2(-90.0, font_size * 0.36)
	draw_set_transform(DISC, 0.0, Vector2.ONE * grown)
	if _is_struck:
		for slip: Array in [[Vector2(-4, 2), Art.CYAN], [Vector2(4, 2), Art.PINK]]:
			draw_string(Art.BOLD_FONT, base + slip[0], line, HORIZONTAL_ALIGNMENT_CENTER, 180, font_size, slip[1])
	draw_string(Art.BOLD_FONT, base, line, HORIZONTAL_ALIGNMENT_CENTER, 180, font_size, INK)
	draw_set_transform(DISC, 0.0, Vector2.ONE * (1.0 + 0.13 * jolt))
	if jolt > 0.0:
		draw_circle(Vector2.ZERO, FACE, Color(1, 1, 1, 0.8 * jolt * jolt))


## Лампочки по раме: пока идёт отсчёт, загораются вслед за стрелкой, потом бегут по кругу.
func _draw_bulbs() -> void:
	var swept := clampf((_time - SWEEP.x) / (SWEEP.y - SWEEP.x), 0.0, 1.0) * 16.0
	for i in 16:
		var at := Vector2.from_angle(-PI / 2.0 + i * TAU / 16.0) * 70.5
		var is_lit := i < swept
		if _is_struck:
			is_lit = posmod(i - floori(_time * 9.0), 4) != 0
		if is_lit:
			FxKit.glow(self, at, 17.0, Color(1.0, 0.92, 0.55, 0.7))
		draw_circle(at, 4.6, Color("fffbe0") if is_lit else Color("8a4a12"))


func _draw_words(jolt: float) -> void:
	var k := clampf((_time - WORDS_AT) / 0.22, 0.0, 1.0)
	if k <= 0.0:
		return
	var grown := lerpf(1.5, 1.0, _ease_back(k)) + 0.03 * jolt
	var middle := WORDS.get_center() + Vector2(240.0 * (1.0 - _ease_back(k)), 0)
	draw_set_transform(middle, 0.05 * (1.0 - k), Vector2.ONE * grown)
	var picture: Texture2D = LEVEL if _level > 0 else FRESH
	draw_texture_rect(picture, Rect2(-WORDS.size / 2.0, WORDS.size), false, Color(1, 1, 1, clampf(k * 2.0, 0.0, 1.0)))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_band() -> void:
	var k := 1.0 - pow(1.0 - clampf(_time / 0.30, 0.0, 1.0), 3.0)
	draw_set_transform(Vector2(-760.0 * (1.0 - k), BAND_Y), -0.018, Vector2.ONE)
	var half := BAND_H / 2.0
	draw_rect(Rect2(-40, -half - 5, 800, BAND_H + 10), INK)
	draw_rect(Rect2(-40, -half, 800, BAND_H), Color("43203f"))
	draw_rect(Rect2(-40, -half, 800, 4), Color("8a4a68"))
	draw_rect(Rect2(-40, -half + 24, 800, BAND_H - 48), Color("2a1230"))
	# После удара лента тормозит, но не встаёт.
	var run := FILM_SPEED * _time + 420.0 * (1.0 - exp(-_time * 3.0))
	var x := -70.0 + fposmod(run, HOLE_STEP)
	while x < 770.0:
		for y: float in [-half + 14.0, half - 14.0]:
			draw_rect(Rect2(x - 9, y - 7, 18, 14), INK)
			draw_rect(Rect2(x - 6.5, y - 4.5, 13, 9), Color("ffe2ae"))
		x += HOLE_STEP
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func _ease_back(x: float) -> float:
	return 1.0 + 2.4 * pow(x - 1.0, 3.0) + 1.4 * pow(x - 1.0, 2.0)
