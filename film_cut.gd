extends CanvasLayer
## «Заново» на экране смерти: герой сам отрезает неудачный дубль (слой 11, над экраном смерти).
## Поперёк экрана въезжает плёнка с номером дубля и меткой монтажёра, герой входит слева с большими ножницами,
## ножницы щёлкают по метке, половины плёнки обвисают и падают, экран гаснет — main под темнотой открывает
## выбор героя, и темнота расходится. Работает на паузе: мир за спиной застыл в момент смерти.

signal covered  # экран полностью тёмный: пора подменить картинку под ним

const Art := preload("res://art.gd")
const FxKit := preload("res://fx_kit.gd")

const SLIDE_IN := 0.3  # плёнка въезжает справа
const WALK := 0.55  # герой входит слева
const LIFT_AT := 0.45  # ножницы поднимаются к метке
const CUT_AT := 0.85  # лезвия смыкаются
const FALL := 0.8  # половины плёнки обвисают и падают
const FADE_AT := 1.5
const END := 1.9
const REVEAL := 0.45  # темнота расходится над выбором героя
const STRIP_H := 150.0
const FRAME_W := 150.0
const HOLE_STEP := 30.0
const HERO_H := 340.0
const CUT_X := 410.0
const BLADE := 170.0
const HANDLE := 150.0
const NIGHT := Color("0b0416")
const LILAC := Color("b69cff")
const STEEL := Color("d8d4ea")
const STEEL_DARK := Color("8a84a6")

var root: Control
var hero_tex: Texture2D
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
	root.mouse_filter = Control.MOUSE_FILTER_STOP  # пока режут плёнку, под ней ничего не нажимается
	root.visible = false
	root.draw.connect(_draw)
	add_child(root)


## texture — спрайт героя, take_no — номер отрезаемого дубля (он на кадрах плёнки).
func play(texture: Texture2D, take_no: int) -> void:
	hero_tex = texture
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
		var strip_y := s.y * 0.38
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(NIGHT, 0.82 * clampf(_t / 0.25, 0.0, 1.0)))
		_draw_film(s, strip_y)
		_draw_hero(strip_y)
		_draw_scissors(strip_y)
		_draw_snap(s, strip_y)
	else:
		dark = 1.0 - clampf((_t - END) / REVEAL, 0.0, 1.0)
	if dark > 0.0:
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(NIGHT, dark))


## Плёнка: до щелчка въезжает и ползёт, после — две половины обвисают на краях экрана и падают.
func _draw_film(s: Vector2, strip_y: float) -> void:
	var slide := s.x * pow(1.0 - clampf(_t / SLIDE_IN, 0.0, 1.0), 3.0)
	var scroll := 180.0 * (1.0 - pow(1.0 - clampf(_t / CUT_AT, 0.0, 1.0), 2.0))
	var fall := clampf((_t - CUT_AT) / FALL, 0.0, 1.0) if _snipped else 0.0
	var f2 := fall * fall
	for half in 2:
		var x0 := -40.0 if half == 0 else CUT_X
		var x1 := CUT_X if half == 0 else s.x + 40.0
		var pivot := Vector2(x0 if half == 0 else x1, strip_y)
		var angle := (0.85 if half == 0 else -0.85) * f2
		var apart := (-14.0 if half == 0 else 14.0) * minf(fall * 4.0, 1.0)
		root.draw_set_transform(pivot + Vector2(slide + apart, 640.0 * f2), angle, Vector2.ONE)
		_draw_strip(x0, x1, pivot.x, scroll)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if not _snipped and _t > SLIDE_IN and fposmod(_t, 0.24) < 0.16:
		_draw_mark(strip_y)


## Кусок ленты от x0 до x1 (координаты экрана), нарисованный вокруг своей точки подвеса pivot_x:
## тёмная основа, перфорация сверху и снизу, кадры с номером дубля.
func _draw_strip(x0: float, x1: float, pivot_x: float, scroll: float) -> void:
	var top := -STRIP_H / 2.0
	var band := Rect2(x0, top, x1 - x0, STRIP_H)
	var ofs := Vector2(-pivot_x, 0.0)
	root.draw_rect(Rect2(band.position + ofs, band.size), Color(0.05, 0.02, 0.09))
	var x := floorf((x0 + scroll) / FRAME_W) * FRAME_W - scroll
	while x < x1:
		var cell := Rect2(x + 12.0, top + 30.0, FRAME_W - 24.0, STRIP_H - 60.0)
		var seen := cell.intersection(band)
		if seen.size.x > 2.0:
			root.draw_rect(Rect2(seen.position + ofs, seen.size), Color(LILAC, 0.16))
			if seen.size.x >= cell.size.x - 0.5:
				var at := Vector2(cell.position.x - pivot_x, 17.0)
				var digits := "%02d" % take
				root.draw_string(
					Art.OSD_FONT, at, digits, HORIZONTAL_ALIGNMENT_CENTER, cell.size.x, 34, Color(Art.WHITE, 0.75)
				)
		x += FRAME_W
	var hx := floorf((x0 + scroll) / HOLE_STEP) * HOLE_STEP - scroll
	while hx < x1:
		if hx + 8.0 >= x0 and hx + 22.0 <= x1:
			root.draw_rect(Rect2(hx - pivot_x + 8.0, top + 8.0, 14.0, 12.0), Color(LILAC, 0.45))
			root.draw_rect(Rect2(hx - pivot_x + 8.0, -top - 20.0, 14.0, 12.0), Color(LILAC, 0.45))
		hx += HOLE_STEP


## Метка монтажёра «резать здесь»: мигающий пунктир поперёк ленты и засечки над и под ней.
func _draw_mark(strip_y: float) -> void:
	var top := strip_y - STRIP_H / 2.0
	var y := top - 6.0
	while y < top + STRIP_H + 6.0:
		root.draw_line(Vector2(CUT_X, y), Vector2(CUT_X, y + 12.0), Art.PINK, 4.0)
		y += 20.0
	for side in [-1.0, 1.0]:
		var tip_y: float = strip_y + side * (STRIP_H / 2.0 + 10.0)
		var base_y: float = tip_y + side * 18.0
		root.draw_colored_polygon(
			PackedVector2Array([Vector2(CUT_X, tip_y), Vector2(CUT_X - 12.0, base_y), Vector2(CUT_X + 12.0, base_y)]),
			Art.PINK
		)


## Где стоят ноги героя: он входит слева, покачиваясь на ходу, а в момент щелчка подпрыгивает.
func _hero_feet(strip_y: float) -> Vector2:
	var k := clampf(_t / WALK, 0.0, 1.0)
	var x := lerpf(-180.0, CUT_X - 200.0, 1.0 - pow(1.0 - k, 3.0))
	var bob := -absf(sin(_t * 16.0)) * 10.0 * (1.0 - k)
	if _snipped:
		bob -= 26.0 * sin(clampf((_t - CUT_AT) / 0.3, 0.0, 1.0) * PI)
	return Vector2(x, strip_y + 480.0 + bob)


func _draw_hero(strip_y: float) -> void:
	if hero_tex == null:
		return
	var feet := _hero_feet(strip_y)
	var w := HERO_H * hero_tex.get_width() / hero_tex.get_height()
	FxKit.glow(root, feet, 120.0, Color(Art.CYAN, 0.22))
	root.draw_texture_rect(hero_tex, Rect2(feet - Vector2(w / 2.0, HERO_H), Vector2(w, HERO_H)), false)


## Большие ножницы в руке героя: пока он идёт, они опущены и раскрыты, потом поднимаются к метке,
## в CUT_AT лезвия смыкаются на ленте, после щелчка ножницы чуть отдёргиваются.
func _draw_scissors(strip_y: float) -> void:
	var hand := _hero_feet(strip_y) + Vector2(60.0, -HERO_H * 0.48)
	var to_cut := Vector2(CUT_X, strip_y) - hand
	var lift := smoothstep(LIFT_AT, CUT_AT - 0.12, _t)
	var dir := to_cut.normalized().rotated(0.6 * (1.0 - lift))
	var reach := lerpf(HANDLE, to_cut.length() - BLADE * 0.55, lift)
	if _snipped:
		reach -= 24.0 * sin(clampf((_t - CUT_AT) / 0.25, 0.0, 1.0) * PI)
	var pivot := hand + dir * reach
	var open := 0.55 * (1.0 - smoothstep(CUT_AT - 0.1, CUT_AT, _t))
	for side in [-1.0, 1.0]:
		var d := dir.rotated(side * open / 2.0)
		var n: Vector2 = d.orthogonal() * side
		var ring: Vector2 = pivot - d * HANDLE + dir.orthogonal() * side * 22.0
		root.draw_line(pivot, ring, NIGHT, 17.0)
		root.draw_line(pivot, ring, STEEL_DARK, 12.0)
		root.draw_arc(ring, 25.0, 0.0, TAU, 28, NIGHT, 16.0, true)
		root.draw_arc(ring, 25.0, 0.0, TAU, 28, Art.PINK, 11.0, true)
		var tip := pivot + d * BLADE
		var blade := PackedVector2Array([pivot + n * 16.0, pivot + d * BLADE * 0.45 + n * 12.0, tip, pivot - n * 8.0])
		root.draw_colored_polygon(blade, STEEL)
		blade.append(blade[0])
		root.draw_polyline(blade, NIGHT, 3.0, true)  # тёмный контур: лезвие читается и на светлой плёнке
		root.draw_line(pivot - n * 8.0, tip, Color(1, 1, 1, 0.8), 2.0)  # заточенная кромка
	root.draw_circle(pivot, 11.0, NIGHT)
	root.draw_circle(pivot, 8.0, Art.YELLOW)
	root.draw_circle(pivot, 3.0, NIGHT)


## Щелчок: вспышка на весь экран, свет и искры из точки разреза.
func _draw_snap(s: Vector2, strip_y: float) -> void:
	if not _snipped or _t > CUT_AT + 0.4:
		return
	var k := (_t - CUT_AT) / 0.4
	var at := Vector2(CUT_X, strip_y)
	if k < 0.25:
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(1, 1, 1, 0.3 * (1.0 - k / 0.25)))
	FxKit.glow(root, at, 40.0 + 140.0 * (1.0 - k), Color(Art.YELLOW, 0.7 * (1.0 - k)))
	root.draw_set_transform(at, 0.0, Vector2.ONE)
	FxKit.streaks(root, _sparks, k, Art.YELLOW, 4.0)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
