extends CanvasLayer
## «Заново»: рука Цензора режет вертикальную плёнку.

signal covered  # экран полностью тёмный: пора подменить картинку под ним

const Art := preload("res://art.gd")
const FxKit := preload("res://fx_kit.gd")
const CUT_AT := 0.85
const FALL := 0.8
const FADE_AT := 1.5
const END := 1.9
const REVEAL := 0.45
const FILM_W := 224.0
const FRAME_H := 128.0
const HOLE_STEP := 30.0
const NIGHT := Color("0b0416")
const LILAC := Color("b69cff")
const OUTLINE := Color("28143e")
const SUIT := Color("fff9f5")
const SUIT_SHADE := Color("d9d0e8")
const GLOVE := Color("fffdf8")
const SCISSORS := Color("f278bb")
const SCISSORS_SHADE := Color("9e397e")

var root: Control
var take := 1
var _t := -1.0
var _snipped := false
var _covered := false
var _sparks: Array = []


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
	if fall < 0.01:
		_draw_film_section(cx, s, -s.y, s.y, -slide, 0.0, scroll)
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
	root.draw_rect(Rect2(left, y0, FILM_W, y1 - y0), Color(0.045, 0.018, 0.075))
	var frame_y := floorf((y0 - scroll) / FRAME_H) * FRAME_H + scroll
	while frame_y < y1:
		var top := maxf(frame_y + 10.0, y0)
		var bottom := minf(frame_y + FRAME_H - 10.0, y1)
		if bottom > top:
			var cell := Rect2(left + 27.0, top, FILM_W - 54.0, bottom - top)
			root.draw_rect(cell, Color(LILAC, 0.16))
			root.draw_rect(cell, Color(LILAC, 0.34), false, 1.5)
			if bottom - top > FRAME_H - 22.0:
				root.draw_string(
					Art.OSD_FONT,
					Vector2(-(FILM_W - 36.0) * 0.5, frame_y + 48.0),
					"%02d" % take,
					HORIZONTAL_ALIGNMENT_CENTER,
					FILM_W - 36.0,
					30,
					Color(Art.WHITE, 0.82)
				)
		frame_y += FRAME_H
	var hole_y := floorf((y0 - scroll) / HOLE_STEP) * HOLE_STEP + scroll
	while hole_y < y1:
		if hole_y >= y0 and hole_y + 12.0 <= y1:
			root.draw_rect(Rect2(left + 7.0, hole_y, 14.0, 12.0), Color(LILAC, 0.48))
			root.draw_rect(Rect2(right - 21.0, hole_y, 14.0, 12.0), Color(LILAC, 0.48))
		hole_y += HOLE_STEP
	root.draw_line(Vector2(left, y0), Vector2(right, y0), OUTLINE, 4.0)
	root.draw_line(Vector2(left + 22.0, y0), Vector2(left + 22.0, y1), Color(LILAC, 0.28), 2.0)
	root.draw_line(Vector2(right - 22.0, y0), Vector2(right - 22.0, y1), Color(LILAC, 0.28), 2.0)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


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
	var approach := smoothstep(0.08, 0.68, _t)
	var retract := smoothstep(CUT_AT + 0.04, CUT_AT + 0.34, _t)
	var eased := approach * (1.0 - retract)
	var swing := sin(clampf((_t - 0.24) / 0.58, 0.0, 1.0) * PI)
	var wrist := Vector2(
		lerpf(s.x + 130.0, s.x * 0.5 + 112.0, eased), cut_y - 12.0 + swing * 16.0 - smoothstep(0.65, 0.85, _t) * 12.0
	)
	var elbow := Vector2(s.x + 150.0, cut_y + 118.0)
	var cuff := wrist + Vector2(38.0, 14.0)
	root.draw_line(elbow, cuff, OUTLINE, 94.0, true)
	root.draw_line(elbow, cuff, SUIT_SHADE, 82.0, true)
	root.draw_line(elbow + Vector2(4.0, -5.0), cuff + Vector2(-3.0, -6.0), SUIT, 62.0, true)
	root.draw_line(elbow + Vector2(20.0, -19.0), cuff + Vector2(-8.0, -14.0), SUIT_SHADE, 3.0, true)
	root.draw_line(elbow + Vector2(14.0, 24.0), cuff + Vector2(-2.0, 16.0), Color(OUTLINE, 0.65), 3.0, true)
	root.draw_circle(elbow + Vector2(-4.0, -8.0), 5.0, Color(OUTLINE, 0.75))
	root.draw_circle(elbow + Vector2(-4.0, -8.0), 2.0, Art.YELLOW)
	root.draw_line(cuff + Vector2(-18.0, -25.0), cuff + Vector2(18.0, 23.0), OUTLINE, 12.0, true)
	root.draw_line(cuff + Vector2(-16.0, -22.0), cuff + Vector2(16.0, 20.0), SUIT_SHADE, 7.0, true)
	root.draw_line(cuff + Vector2(-12.0, -18.0), cuff + Vector2(12.0, 15.0), SUIT, 3.0, true)

	_draw_scissors(wrist, cut_y, approach, retract)
	_draw_glove(wrist)


func _draw_glove(wrist: Vector2) -> void:
	var squeeze := smoothstep(CUT_AT - 0.15, CUT_AT, _t)
	var finger_spread := lerpf(8.0, 2.5, squeeze)
	var palm := PackedVector2Array(
		[
			wrist + Vector2(12.0, -29.0),
			wrist + Vector2(30.0, -20.0),
			wrist + Vector2(32.0, 4.0),
			wrist + Vector2(20.0, 23.0),
			wrist + Vector2(2.0, 29.0),
			wrist + Vector2(-14.0, 20.0),
			wrist + Vector2(-48.0, 10.0),
			wrist + Vector2(-58.0, 2.0),
			wrist + Vector2(-55.0, -5.0),
			wrist + Vector2(-34.0, -5.0),
			wrist + Vector2(-58.0, -16.0),
			wrist + Vector2(-53.0, -24.0),
			wrist + Vector2(-30.0, -14.0),
			wrist + Vector2(-43.0, -27.0),
			wrist + Vector2(-35.0, -34.0),
			wrist + Vector2(-13.0, -20.0),
			wrist + Vector2(-2.0, -31.0),
		]
	)
	root.draw_colored_polygon(palm, OUTLINE)
	var inset := PackedVector2Array()
	for point in palm:
		inset.append(wrist + (point - wrist) * 0.91)
	root.draw_colored_polygon(inset, GLOVE)
	var contour := palm.duplicate()
	contour.append(contour[0])
	root.draw_polyline(contour, OUTLINE, 3.0, true)

	for finger in 3:
		var y := -15.0 + finger * finger_spread
		root.draw_line(wrist + Vector2(-13.0, y), wrist + Vector2(-42.0, y + 3.0), SUIT_SHADE, 2.0, true)
	root.draw_line(wrist + Vector2(5.0, -18.0), wrist + Vector2(-9.0, -8.0), SUIT_SHADE, 2.0, true)
	root.draw_line(wrist + Vector2(3.0, 19.0), wrist + Vector2(18.0, 7.0), SUIT_SHADE, 2.0, true)


func _draw_scissors(wrist: Vector2, cut_y: float, approach: float, retract: float) -> void:
	var pivot := Vector2(lerpf(wrist.x - 22.0, root.size.x * 0.5, approach), cut_y + 2.0)
	pivot.x = lerpf(pivot.x, root.size.x + 80.0, retract)
	var close := smoothstep(CUT_AT - 0.11, CUT_AT, _t)
	var open_angle := lerpf(0.34, 0.018, close)
	if _snipped:
		open_angle += 0.16 * (1.0 - smoothstep(CUT_AT, CUT_AT + 0.16, _t))
	for side in [-1.0, 1.0]:
		var blade_dir := Vector2.LEFT.rotated(side * open_angle)
		var tip := pivot + blade_dir * 132.0
		var edge: Vector2 = Vector2(-blade_dir.y, blade_dir.x) * side
		var blade := PackedVector2Array(
			[
				pivot + edge * 8.0,
				pivot + blade_dir * 42.0 + edge * 6.0,
				tip,
				pivot + blade_dir * 32.0 - edge * 4.0,
				pivot - edge * 5.0,
			]
		)
		root.draw_colored_polygon(blade, SCISSORS)
		var blade_outline := blade.duplicate()
		blade_outline.append(blade_outline[0])
		root.draw_polyline(blade_outline, OUTLINE, 4.0, true)
		root.draw_line(pivot + edge * 4.0, tip, Color(1.0, 0.84, 0.95, 0.9), 2.0, true)
		root.draw_line(tip, tip + blade_dir.rotated(side * 0.12) * 15.0, OUTLINE, 4.0, true)

		var ring := pivot - blade_dir * 76.0 + Vector2(0.0, side * 21.0)
		root.draw_line(pivot + edge * 5.0, ring, OUTLINE, 18.0, true)
		root.draw_line(pivot + edge * 5.0, ring, SCISSORS_SHADE, 11.0, true)
		root.draw_line(pivot + edge * 5.0, ring, SCISSORS, 6.0, true)
		root.draw_arc(ring, 19.0, 0.0, TAU, 32, OUTLINE, 16.0, true)
		root.draw_arc(ring, 19.0, 0.0, TAU, 32, SCISSORS, 10.0, true)
		root.draw_arc(ring, 13.0, 0.0, TAU, 24, Color(1.0, 0.78, 0.92), 2.0, true)
	root.draw_circle(pivot, 12.0, OUTLINE)
	root.draw_circle(pivot, 8.0, Art.YELLOW)
	root.draw_circle(pivot, 4.0, SCISSORS_SHADE)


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
