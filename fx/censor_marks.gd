extends Node2D
## Что Цензор чертит на полу: линия отреза, полоса хлыста, круг удара и вырезанные кадры. Всё рисуется и бьёт в одних и
## тех же координатах земли (fx/ground.gd): что закрашено, то и опасно. Вырезанный кадр — дыра: сначала пунктир,
## потом кусок пола выпадает, и на его месте несколько секунд пусто; враги проваливаются туда так же, как герой.

const Ground := preload("res://fx/ground.gd")
const Art := preload("res://core/art.gd")

const HOLE_HALF := Vector2(92.0, 78.0)  # половина вырезанного кадра, по земле
const HOLE_WARN := 1.25
const HOLE_LIFE := 5.0
const HOLE_DROP := 0.28  # кусок пола падает
const HOLE_CLOSE := 0.3
const EDGE := 7.0  # край дыры прощает: нога на самой кромке ещё держит
const DASH := 15.0
const VOID := Color("07020f")
const CHECK := Color("150a26")
const CUT_SHOWN := 0.35  # разрез ещё виден после рывка

var main
var _line := {}  # kind, from, way, long, wide, k, locked, cut
var _rings: Array = []  # [место, радиус, прошло, срок]
var _holes: Array = []  # [место, поворот, прошло]
var _clock := 0.0
var _check_t := 0.0


func _ready() -> void:
	add_to_group("fx")
	z_index = -1


static func to_ground(spot: Vector2) -> Vector2:
	return Vector2(spot.x, spot.y / Ground.SQUASH) / Ground.WIDE


func show_line(kind: String, from: Vector2, way: Vector2, long: float, wide: float) -> void:
	_line = {"kind": kind, "from": from, "way": way, "long": long, "wide": wide, "k": 0.0, "locked": false, "cut": -1.0}


func move_line(from: Vector2, way: Vector2, k: float) -> void:
	if _line.is_empty():
		return
	_line["from"] = from
	_line["way"] = way
	_line["k"] = k


func lock_line() -> void:
	if not _line.is_empty():
		_line["locked"] = true


## Рывок кончился: на месте линии остаётся разрез.
func cut_line() -> void:
	if not _line.is_empty():
		_line["cut"] = 0.0


func drop_line() -> void:
	_line = {}


func show_ring(at: Vector2, radius: float, time: float) -> void:
	_rings.append([at, radius, 0.0, time])


func add_hole(at: Vector2) -> void:
	_holes.append([at, randf_range(-0.18, 0.18), 0.0])


func holes() -> int:
	return _holes.size()


## Убрать всё: Цензор повержен или дубль отмотан.
func stop() -> void:
	_line = {}
	_rings.clear()
	for hole: Array in _holes:
		hole[2] = maxf(hole[2], HOLE_WARN + HOLE_LIFE - HOLE_CLOSE)


func is_open(hole: Array) -> bool:
	return hole[2] > HOLE_WARN + 0.06 and hole[2] < HOLE_WARN + HOLE_LIFE - HOLE_CLOSE


## Стоит ли нога в вырезанном месте.
func swallows(foot: Vector2) -> bool:
	for hole: Array in _holes:
		if is_open(hole):
			var spot: Vector2 = (to_ground(foot) - to_ground(hole[0])).rotated(-hole[1]).abs()
			if spot.x < HOLE_HALF.x - EDGE and spot.y < HOLE_HALF.y - EDGE:
				return true
	return false


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	_clock += delta
	if not _line.is_empty() and _line["cut"] >= 0.0:
		_line["cut"] += delta
		if _line["cut"] > CUT_SHOWN:
			_line = {}
	for ring: Array in _rings:
		ring[2] += delta
	_rings = _rings.filter(func(ring: Array) -> bool: return ring[2] < ring[3])
	for hole: Array in _holes:
		var before: float = hole[2]
		hole[2] += delta
		if before < HOLE_WARN and hole[2] >= HOLE_WARN:
			Sound.play("snip", 0.75, 4.0)
			Sound.play("stamp", 0.7)
			main.cam.shake(0.22)
	_holes = _holes.filter(func(hole: Array) -> bool: return hole[2] < HOLE_WARN + HOLE_LIFE)
	if not _holes.is_empty():
		if swallows(main.player.position + Vector2(0.0, 36.0)):
			main.player_died()
		_check_t -= delta
		if _check_t <= 0.0:
			_check_t = 0.12
			_swallow_crowd()
	queue_redraw()


func _swallow_crowd() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.kind != 6 and not e.dead and not e.kind in e.GHOSTLY and swallows(e.position + Vector2(0.0, e.h / 2.0)):
			e.hit(1e6, "ghost")


func _draw() -> void:
	for hole: Array in _holes:
		_lay(hole[0], hole[1])
		_draw_hole(hole[2])
	if not _line.is_empty():
		_lay(_line["from"], _line["way"].angle())
		_draw_line()
	for ring: Array in _rings:
		_lay(ring[0], 0.0)
		_draw_ring(ring[1], ring[2] / ring[3])
	draw_set_transform_matrix(Transform2D.IDENTITY)


## Дальше рисовать на земле вокруг места at, повернув по ней на angle.
func _lay(at: Vector2, angle: float) -> void:
	var flat := Transform2D(Vector2(Ground.WIDE, 0.0), Vector2(0.0, Ground.WIDE * Ground.SQUASH), at)
	draw_set_transform_matrix(flat * Transform2D(angle, Vector2.ZERO))


func _dashes(from: Vector2, to: Vector2, shift: float, paint: Color, wide: float) -> void:
	var way := to - from
	var long := way.length()
	way /= maxf(long, 0.01)
	var at := fmod(shift, DASH * 1.7) - DASH * 1.7
	while at < long:
		var a := clampf(at, 0.0, long)
		var b := clampf(at + DASH, 0.0, long)
		if b > a:
			draw_line(from + way * a, from + way * b, Art.DARK, wide + 3.5)
			draw_line(from + way * a, from + way * b, paint, wide)
		at += DASH * 1.7


func _draw_line() -> void:
	var long: float = _line["long"]
	var wide: float = _line["wide"]
	var k: float = _line["k"]
	if _line["cut"] >= 0.0:  # разрез: светлая щель, которая гаснет
		var fade: float = 1.0 - _line["cut"] / CUT_SHOWN
		draw_line(Vector2.ZERO, Vector2(long, 0.0), Color(1.0, 0.95, 1.0, fade), 7.0 * fade + 1.0)
		return
	var is_cut: bool = _line["kind"] == "cut"
	var paint := Art.PINK if is_cut else Color("ffb42e")
	var hot: float = 0.5 + 0.5 * sin(_clock * 40.0) if _line["locked"] else 0.0
	var reach := long * smoothstep(0.0, 0.35, k)
	draw_rect(Rect2(0.0, -wide, reach, wide * 2.0), Color(paint, 0.13 + 0.17 * k + 0.18 * hot))
	for side: float in [-wide, wide]:
		draw_line(Vector2(0.0, side), Vector2(reach, side), Color(paint, 0.55), 2.0)
	if is_cut:
		_dashes(Vector2.ZERO, Vector2(reach, 0.0), _clock * 90.0, Color.WHITE if _line["locked"] else paint, 5.0)
	else:
		for i in int(reach / 34.0):  # стрелки к Цензору: притянет
			var x := (i + 1) * 34.0 - fmod(_clock * 60.0, 34.0)
			draw_polyline([Vector2(x, -9.0), Vector2(x - 10.0, 0.0), Vector2(x, 9.0)], Color(paint, 0.85), 3.5)


func _draw_ring(radius: float, k: float) -> void:
	draw_circle(Vector2.ZERO, radius, Color(Art.PINK, 0.14 + 0.14 * k))
	draw_circle(Vector2.ZERO, radius * k, Color(Art.PINK, 0.24))
	draw_arc(Vector2.ZERO, radius, 0.0, TAU, 48, Art.DARK, 8.0)
	for i in 14:
		var from := i * TAU / 14.0 + _clock * 1.4
		draw_arc(Vector2.ZERO, radius, from, from + TAU / 23.0, 5, Color.WHITE if k > 0.6 else Art.PINK, 4.5)


func _draw_hole(age: float) -> void:
	var half := HOLE_HALF
	var box := Rect2(-half, half * 2.0)
	if age < HOLE_WARN:
		var k := age / HOLE_WARN
		var blink := 0.5 + 0.5 * sin(k * k * 46.0)
		draw_rect(box, Color(VOID, 0.20 + 0.25 * k + 0.12 * blink))
		_frame(half, k, Color.WHITE.lerp(Art.PINK, blink * k))
		return
	var open := age - HOLE_WARN
	var closing := clampf((open - HOLE_LIFE + HOLE_CLOSE) / HOLE_CLOSE, 0.0, 1.0)
	half *= 1.0 - closing
	box = Rect2(-half, half * 2.0)
	if half.x < 2.0:
		return
	draw_rect(box, VOID)
	var cell := 23.0  # клетка пустоты, как в монтажной программе на месте вырезанного
	var y := -half.y
	var row := 0
	while y < half.y:
		var x := -half.x + (cell if row % 2 == 1 else 0.0)
		while x < half.x:
			draw_rect(Rect2(x, y, minf(cell, half.x - x), minf(cell, half.y - y)), CHECK)
			x += cell * 2.0
		y += cell
		row += 1
	draw_line(Vector2(-half.x, -half.y + 5.0), Vector2(half.x, -half.y + 5.0), Color("6a4a92"), 10.0)  # толща пола
	if open < HOLE_DROP:  # вырезанный кусок уходит вниз
		var fall := 1.0 - open / HOLE_DROP
		draw_rect(Rect2(-half * fall, half * 2.0 * fall), Color(0.45, 0.36, 0.62, fall))
	var left := HOLE_LIFE - open
	_frame(half, 1.0, Color(Color.WHITE, 0.55 + 0.45 * sin(_clock * 22.0)) if left < 1.0 else Color.WHITE)


## Пунктир по краю; k — какую долю контура уже обвели ножницы.
func _frame(half: Vector2, k: float, paint: Color) -> void:
	var corners := [-half, Vector2(half.x, -half.y), half, Vector2(-half.x, half.y), -half]
	var around := (half.x + half.y) * 4.0
	var done := around * minf(k * 1.6, 1.0)
	for i in 4:
		var from: Vector2 = corners[i]
		var to: Vector2 = corners[i + 1]
		var long := from.distance_to(to)
		if done <= 0.0:
			return
		_dashes(from, from.lerp(to, minf(done / long, 1.0)), 0.0, paint, 4.5)
		done -= long
