extends CanvasLayer
## «Заново»: рука Цензора режет вертикальную плёнку.

signal covered  # экран полностью тёмный: пора подменить картинку под ним

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const CUT_AT := 0.85
const FALL := 0.8
const FADE_AT := 1.5
const END := 1.9
const REVEAL := 0.45
const ARRIVE := 0.5  # рука подъезжает справа
const OPEN_AT := 0.32  # ножницы раскрываются на подлёте
const CLOSE_AT := 0.79  # лезвия начинают смыкаться
const LEAVE_AT := 1.15  # рука уходит с ускорением
const ARM_SCALE := 1.6
const STILL_W := 340  # отпечаток мира на кадрах плёнки, px по ширине (кадр на экране ~170 px — запас на чёткость)
const STILL_ASPECT := 170.0 / 108.0  # как у окна кадра: FILM_W - 54 на FRAME_H - 20
const FILM_BASE := Color(0.09, 0.05, 0.05)  # плёнка тёмно-янтарная, а не чёрная — так она выглядит на просвет
const PRINT_TINT := Color(1.0, 0.86, 0.72, 0.92)  # тёплый отпечаток, как позитив под лампой проектора
const HEAT := Color(1.0, 0.55, 0.2)
const ARM_PIVOT := Vector2(130.0, 72.0)  # винт ножниц в кадрах руки (px исходника)
const ARM_FRAMES := [
	preload("res://assets/cut/censor_arm_0.png"),
	preload("res://assets/cut/censor_arm_1.png"),
	preload("res://assets/cut/censor_arm_2.png"),
]
const FILM_W := 224.0
const FRAME_H := 128.0
const HOLE_STEP := 30.0
const NIGHT := Color("0b0416")
const LILAC := Color("b69cff")
const OUTLINE := Color("28143e")

var root: Control
var take := 1
var _t := -1.0
var _snipped := false
var _covered := false
var _sparks: Array = []
var _still: Texture2D  # мир в момент смерти: он отпечатан на кадрах плёнки, которую режут
var _dust := RandomNumberGenerator.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 11
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	root.visible = false
	root.draw.connect(_draw)
	add_child(root)


## Номер дубля остаётся на кадрах плёнки.
func play(_texture: Texture2D, take_no: int) -> void:
	take = take_no
	_t = 0.0
	_snipped = false
	_covered = false
	_sparks = FxKit.spray(16, 70.0, 200.0)
	root.visible = true
	root.queue_redraw()
	Sound.play("switch")


## Запомнить мир в момент смерти (main зовёт из player_died): этот кадр и отпечатается на плёнке.
## Без экрана (дымовой прогон) снимать нечего — кадры плёнки останутся пустыми.
func snapshot() -> void:
	_still = null
	if DisplayServer.get_name() == "headless":
		return
	var img := get_viewport().get_texture().get_image()
	if img == null or img.is_empty():
		return
	var w := img.get_width()
	var h := img.get_height()
	var cw := int(w * 0.45)  # крупно, вокруг героя: на кадре плёнки ~170 px его должно быть видно
	var ch := int(cw / STILL_ASPECT)
	var crop := img.get_region(Rect2i(int((w - cw) * 0.5), int((h - ch) * 0.5), cw, ch))
	crop.resize(STILL_W, int(STILL_W / STILL_ASPECT), Image.INTERPOLATE_BILINEAR)
	_still = ImageTexture.create_from_image(crop)


func is_playing() -> bool:
	return _t >= 0.0


func stop() -> void:
	_t = -1.0
	root.visible = false


func _process(delta: float) -> void:
	if _t < 0.0:
		return
	_t += minf(delta, 0.05)
	if not _snipped and _t >= CUT_AT:
		_snipped = true
		Sound.play("snip")
		Settings.buzz(40)
	if not _covered and _t >= END:
		_covered = true
		covered.emit()
	if _t >= END + REVEAL:
		stop()
		return
	root.queue_redraw()


func _draw() -> void:
	var s := root.size
	var dark := clampf((_t - FADE_AT) / (END - FADE_AT), 0.0, 1.0)
	if _t < END:
		var entrance := clampf(_t / 0.24, 0.0, 1.0)
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(NIGHT, 0.82 * entrance))
		var cut_y := s.y * 0.51
		_draw_film(s, entrance)
		_draw_cut_mark(s, cut_y)
		_draw_arm(s, cut_y)
		_draw_snap(s, cut_y)
	else:
		dark = 1.0 - clampf((_t - END) / REVEAL, 0.0, 1.0)
	if dark > 0.0:
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(NIGHT, dark))


## Плёнка движется вниз, а после щелчка части падают в стороны.
func _draw_film(s: Vector2, entrance: float) -> void:
	var cx := s.x * 0.5
	var slide := s.y * pow(1.0 - entrance, 3.0)
	var scroll := 210.0 * (1.0 - pow(1.0 - clampf(_t / CUT_AT, 0.0, 1.0), 2.0))
	var fall := clampf((_t - CUT_AT) / FALL, 0.0, 1.0) if _snipped else 0.0
	var f2 := fall * fall
	FxKit.glow(root, Vector2(cx, s.y * 0.5), s.y * 0.55, Color(1.0, 0.8, 0.6, 0.12 * entrance))
	if fall < 0.01:
		_draw_film_section(cx, s, -s.y, s.y, -slide, 0.0, scroll)
		_draw_scratches(cx, s)
		return
	_draw_film_section(cx, s, -s.y, 0.0, -slide - 300.0 * f2, -0.16 * f2, scroll)
	_draw_film_section(cx, s, 0.0, s.y, -slide + 380.0 * f2, 0.19 * f2, scroll)


## Рисует одну часть ленты вокруг линии разреза.
func _draw_film_section(
	cx: float, s: Vector2, y0: float, y1: float, shift_y: float, angle: float, scroll: float
) -> void:
	var pivot := Vector2(cx, s.y * 0.51 + shift_y)
	root.draw_set_transform(pivot, angle, Vector2.ONE)
	var left := -FILM_W * 0.5
	var right := FILM_W * 0.5
	root.draw_rect(Rect2(left + 10.0, y0 + 12.0, FILM_W, y1 - y0), Color(0, 0, 0, 0.35))  # тень под лентой
	root.draw_rect(Rect2(left, y0, FILM_W, y1 - y0), FILM_BASE)
	var frame_y := floorf((y0 - scroll) / FRAME_H) * FRAME_H + scroll
	while frame_y < y1:
		var top := maxf(frame_y + 10.0, y0)
		var bottom := minf(frame_y + FRAME_H - 10.0, y1)
		if bottom > top:
			var cell := Rect2(left + 27.0, top, FILM_W - 54.0, bottom - top)
			_draw_cell(cell, frame_y, int(roundf((frame_y - scroll) / FRAME_H)))
		frame_y += FRAME_H
	var hole_y := floorf((y0 - scroll) / HOLE_STEP) * HOLE_STEP + scroll
	while hole_y < y1:
		if hole_y >= y0 and hole_y + 12.0 <= y1:
			for hx in [left + 7.0, right - 21.0]:  # перфорация: насквозь тёмная, по краю светлый обод
				root.draw_rect(Rect2(hx, hole_y, 14.0, 12.0), Color(0, 0, 0, 0.8))
				root.draw_rect(Rect2(hx, hole_y, 14.0, 12.0), Color(1.0, 0.85, 0.7, 0.22), false, 1.5)
		hole_y += HOLE_STEP
	root.draw_line(Vector2(left, y0), Vector2(right, y0), OUTLINE, 4.0)
	root.draw_line(Vector2(left + 3.0, y0), Vector2(left + 3.0, y1), Color(1, 1, 1, 0.12), 2.0)  # блик глянца
	if _snipped and _t < CUT_AT + 0.6:  # край разреза ещё горячий: рваная тлеющая кромка
		var heat := 1.0 - (_t - CUT_AT) / 0.6
		var side := 1.0 if y0 >= 0.0 else -1.0
		var pts := PackedVector2Array()
		for i in 9:
			pts.append(Vector2(left + FILM_W * i / 8.0, side * (5.0 if i % 2 == 0 else 1.0)))
		root.draw_polyline(pts, Color(HEAT, heat), 3.0, true)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Кадр плёнки: отпечаток мира в момент смерти. У каждого кадра свой небольшой сдвиг — будто снято на ходу.
## Без отпечатка — пустой лиловый кадр. cell — видимая часть кадра (у краёв ленты кадр обрезан).
func _draw_cell(cell: Rect2, frame_y: float, n: int) -> void:
	if _still == null:
		root.draw_rect(cell, Color(LILAC, 0.16))
		root.draw_rect(cell, Color(LILAC, 0.34), false, 1.5)
		return
	var full_y := frame_y + 10.0
	var full_h := FRAME_H - 20.0
	var ts := _still.get_size()
	var src := Rect2(12.0 + float(posmod(n, 5)) * 5.0, 0.0, ts.x - 36.0, ts.y)
	src.position.y += ts.y * (cell.position.y - full_y) / full_h
	src.size.y = ts.y * cell.size.y / full_h
	root.draw_texture_rect_region(_still, cell, src, PRINT_TINT)
	root.draw_rect(cell, Color(0, 0, 0, 0.4), false, 3.0)


## Царапины и пыль на ленте: мигают с частотой кадров проектора (24 в секунду).
func _draw_scratches(cx: float, s: Vector2) -> void:
	_dust.seed = int(_t * 24.0)
	for i in 3:
		if _dust.randf() < 0.6:
			var x := cx + _dust.randf_range(-FILM_W * 0.35, FILM_W * 0.35)
			var y := _dust.randf_range(0.0, s.y)
			var to := Vector2(x + _dust.randf_range(-3.0, 3.0), y + _dust.randf_range(60.0, 260.0))
			root.draw_line(Vector2(x, y), to, Color(1, 0.95, 0.85, 0.18), 1.5)
	for i in 6:
		var p := Vector2(cx + _dust.randf_range(-FILM_W * 0.45, FILM_W * 0.45), _dust.randf_range(0.0, s.y))
		root.draw_circle(p, _dust.randf_range(1.0, 2.5), Color(0.05, 0.03, 0.03, 0.5))


## Рука в белом рукаве сжимает ножницы и отдёргивается вправо.
## Метка мигает на плёнке, пока ножницы наводятся на линию разреза.
func _draw_cut_mark(s: Vector2, cut_y: float) -> void:
	if _snipped or _t < 0.24 or fposmod(_t, 0.28) > 0.2:
		return
	var cx := s.x * 0.5
	var left := cx - FILM_W * 0.5 + 4.0
	var right := cx + FILM_W * 0.5 - 4.0
	var x := left
	while x < right:
		root.draw_line(Vector2(x, cut_y), Vector2(minf(x + 12.0, right), cut_y), Art.PINK, 4.0, true)
		x += 20.0
	(
		root
		. draw_colored_polygon(
			PackedVector2Array(
				[
					Vector2(left, cut_y),
					Vector2(left + 12.0, cut_y - 10.0),
					Vector2(left + 12.0, cut_y + 10.0),
				]
			),
			Art.PINK
		)
	)
	(
		root
		. draw_colored_polygon(
			PackedVector2Array(
				[
					Vector2(right, cut_y),
					Vector2(right - 12.0, cut_y - 10.0),
					Vector2(right - 12.0, cut_y + 10.0),
				]
			),
			Art.PINK
		)
	)


func _draw_arm(s: Vector2, cut_y: float) -> void:
	var frame := 2  # ножницы сомкнуты: рука въезжает остриём вперёд
	if _t >= CUT_AT:
		frame = 2
	elif _t >= CLOSE_AT:
		frame = 1  # смыкаются за два кадра: щелчок быстрый, но читается
	elif _t >= OPEN_AT + 0.08:
		frame = 0
	elif _t >= OPEN_AT:
		frame = 1
	var tex: Texture2D = ARM_FRAMES[frame]
	var pivot := Vector2(s.x * 0.5 + 62.0, cut_y)  # винт ножниц: лезвия накрывают плёнку целиком
	var come := 1.0 - _back_out(clampf(_t / ARRIVE, 0.0, 1.0))
	var leave := clampf((_t - LEAVE_AT) / (END - 0.3 - LEAVE_AT), 0.0, 1.0)
	var ofs := Vector2((s.x * 0.5 + 120.0) * come + (s.x * 0.6) * leave * leave, 0.0)
	var tilt := 0.0
	# Замах перед щелчком: рука чуть отходит и приподнимает ножницы, потом рывком подаётся вперёд.
	var wind := smoothstep(OPEN_AT + 0.1, CLOSE_AT, _t) * (1.0 - smoothstep(CLOSE_AT, CUT_AT, _t))
	ofs.x += 14.0 * wind
	tilt -= 0.05 * wind
	if _snipped:  # отдача от щелчка: короткий рывок и дрожь, которая быстро гаснет
		var k := clampf((_t - CUT_AT) / 0.25, 0.0, 1.0)
		ofs.x -= 16.0 * sin(k * PI)
		tilt += 0.06 * sin(k * PI) + 0.02 * sin(_t * 70.0) * (1.0 - k)
	root.draw_set_transform(pivot + ofs, tilt, Vector2.ONE * ARM_SCALE)
	root.draw_texture(tex, -ARM_PIVOT)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Выход с перелётом: 0 → чуть больше 1 → 1, как у руки, которая подъезжает с разгону и тормозит.
static func _back_out(x: float) -> float:
	var c := 1.6
	return 1.0 + (c + 1.0) * pow(x - 1.0, 3.0) + c * pow(x - 1.0, 2.0)


func _draw_snap(s: Vector2, cut_y: float) -> void:
	if not _snipped or _t > CUT_AT + 0.4:
		return
	var k := clampf((_t - CUT_AT) / 0.4, 0.0, 1.0)
	var at := Vector2(s.x * 0.5, cut_y)
	if k < 0.25:
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(1, 1, 1, 0.3 * (1.0 - k / 0.25)))
	FxKit.glow(root, at, 40.0 + 140.0 * (1.0 - k), Color(Art.YELLOW, 0.7 * (1.0 - k)))
	root.draw_set_transform(at, 0.0, Vector2.ONE)
	FxKit.streaks(root, _sparks, k, Art.YELLOW, 4.0)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
