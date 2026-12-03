extends Node2D
## Пол под жанр кассеты. Карта бесконечная: пол собирается из квадратов CHUNK вокруг камеры, и каждый
## квадрат раскладывается по сиду из своих координат — вернёшься туда же, увидишь те же надгробия.
## Перерисовка — только когда камера перешла в другой квадрат. Цвета тёмные и неяркие, чтобы герой,
## копии и враги читались поверх; по плитке, разметке и сетке видно, что герой бежит.

const ARENA := Vector2(2160, 3840)  # стартовая область: герой появляется в её центре, за край можно уйти
const CHUNK := 720.0  # кратно плитке (80), полосам (240) и гребням дюн (90): узор стыкуется без швов
const MARGIN := 240.0  # квадраты рисуются с запасом за краем кадра: тряска и наезд не открывают пустоту
const TILE := 80.0
const BASE := [Color("150a24"), Color("140f1e"), Color("1c0e1c"), Color("0d0a20")]
const VIEW := Vector2(720, 1280)

var genre := -1
var cam: Camera2D  # main.cam: по нему видно, какие квадраты сейчас в кадре
var _drawn := Rect2i()


func _ready() -> void:
	z_index = -10


func set_genre(value: int) -> void:
	if value == genre:
		return
	genre = value
	queue_redraw()


func _process(_delta: float) -> void:
	if genre < 0:
		return
	var span := _chunk_span()
	if span != _drawn:
		queue_redraw()


## Квадраты, которые закрывают кадр камеры с запасом.
func _chunk_span() -> Rect2i:
	var center := cam.position if cam != null else ARENA / 2.0
	var view := cam.get_viewport_rect().size if cam != null else VIEW
	var half := view / 2.0 + Vector2.ONE * MARGIN
	var from := Vector2i(floori((center.x - half.x) / CHUNK), floori((center.y - half.y) / CHUNK))
	var to := Vector2i(floori((center.x + half.x) / CHUNK), floori((center.y + half.y) / CHUNK))
	return Rect2i(from, to - from + Vector2i.ONE)


func _draw() -> void:
	if genre < 0:
		return
	_drawn = _chunk_span()
	var area := Rect2(Vector2(_drawn.position) * CHUNK, Vector2(_drawn.size) * CHUNK)
	draw_rect(area, BASE[genre % BASE.size()])
	for cy in range(_drawn.position.y, _drawn.end.y):
		for cx in range(_drawn.position.x, _drawn.end.x):
			var origin := Vector2(cx, cy) * CHUNK
			var rng := RandomNumberGenerator.new()
			rng.seed = hash([genre, cx, cy])
			match genre % 4:
				0:
					_horror(origin, rng)
				1:
					_action(origin, rng)
				2:
					_western(origin, cy, rng)
				3:
					_cyber(origin, rng)


func _spot(origin: Vector2, rng: RandomNumberGenerator) -> Vector2:
	return origin + Vector2(rng.randf_range(40, CHUNK - 40), rng.randf_range(40, CHUNK - 40))


## Ужасы: шахматный кафель, туман и надгробия.
func _horror(origin: Vector2, rng: RandomNumberGenerator) -> void:
	var cells := int(CHUNK / TILE)
	var base_x := int(origin.x / TILE)
	var base_y := int(origin.y / TILE)
	for y in cells:
		for x in cells:
			if (base_x + x + base_y + y) % 2 == 0:
				draw_rect(Rect2(origin + Vector2(x, y) * TILE, Vector2.ONE * TILE), Color("1b0e2e"))
	for i in 4:
		_soft_circle(_spot(origin, rng), rng.randf_range(120, 220))
	for i in 5:
		_gravestone(_spot(origin, rng), rng.randf_range(0.8, 1.2), rng.randf() < 0.4)


func _soft_circle(center: Vector2, radius: float) -> void:
	for k in 4:
		draw_circle(center, radius * (1.0 - k * 0.22), Color(0.42, 0.31, 0.66, 0.025))


func _gravestone(pos: Vector2, s: float, cross: bool) -> void:
	var col := Color("24133a")
	if cross:
		draw_rect(Rect2(pos + Vector2(-5, -40) * s, Vector2(10, 46) * s), col)
		draw_rect(Rect2(pos + Vector2(-17, -30) * s, Vector2(34, 9) * s), col)
	else:
		draw_rect(Rect2(pos + Vector2(-16, -22) * s, Vector2(32, 28) * s), col)
		draw_circle(pos + Vector2(0, -22) * s, 16 * s, col)
	draw_rect(Rect2(pos + Vector2(-22, 4) * s, Vector2(44, 6) * s), Color("1e1030"))


## Боевик: асфальт, разметка, зебры и люки.
func _action(origin: Vector2, rng: RandomNumberGenerator) -> void:
	var line := Color(1.0, 0.96, 0.31, 0.10)
	for lane in 3:
		var x := origin.x + lane * 240.0 + 120.0
		var y := origin.y
		while y < origin.y + CHUNK:
			draw_rect(Rect2(x - 4, y + 20, 8, 50), line)
			y += 100.0
	if rng.randf() < 0.5:  # зебра в половине квадратов: улица не одинаковая на каждом шагу
		var zebra_y := origin.y + rng.randf_range(80, CHUNK - 200)
		for i in int(CHUNK / 70.0):
			draw_rect(Rect2(origin.x + 10 + i * 70, zebra_y, 40, 120), Color(0.96, 0.94, 1.0, 0.035))
	for i in 2:
		var c := _spot(origin, rng)
		draw_circle(c, 26, Color("1e1828"))
		draw_arc(c, 26, 0, TAU, 24, Color("261f33"), 3.0)
	for i in 3:
		var p := _spot(origin, rng)
		var pts := PackedVector2Array([p])
		for k in 4:
			p += Vector2(rng.randf_range(-30, 30), rng.randf_range(10, 40))
			pts.append(p)
		draw_polyline(pts, Color("0c0912"), 2.0)


## Вестерн: тёплый песок, гребни дюн, кактусы и камни. Фаза гребня зависит от номера строки на всей карте,
## поэтому дюна продолжается из квадрата в квадрат.
func _western(origin: Vector2, cy: int, rng: RandomNumberGenerator) -> void:
	var rows := int(CHUNK / 90.0)
	for i in rows:
		var row := cy * rows + i
		var y0 := origin.y + 45.0 + i * 90.0
		var phase := float(absi(hash(row)) % 1000) / 1000.0 * TAU
		var pts := PackedVector2Array()
		for k in int(CHUNK / 30.0) + 1:
			var x := origin.x + k * 30.0
			pts.append(Vector2(x, y0 + sin(x / 110.0 + phase) * 18.0))
		draw_polyline(pts, Color("2a1424"), 3.0)
	for i in 4:
		var pos := _spot(origin, rng)
		if rng.randf() < 0.6:
			_cactus(pos, rng.randf_range(0.8, 1.3))
		else:
			draw_circle(pos, rng.randf_range(10, 18), Color("2b1626"))


func _cactus(pos: Vector2, s: float) -> void:
	var col := Color("2f1630")
	draw_rect(Rect2(pos + Vector2(-7, -56) * s, Vector2(14, 60) * s), col)
	draw_circle(pos + Vector2(0, -56) * s, 7 * s, col)
	draw_rect(Rect2(pos + Vector2(-24, -38) * s, Vector2(17, 8) * s), col)
	draw_rect(Rect2(pos + Vector2(-24, -52) * s, Vector2(8, 22) * s), col)
	draw_rect(Rect2(pos + Vector2(7, -30) * s, Vector2(15, 8) * s), col)
	draw_rect(Rect2(pos + Vector2(15, -44) * s, Vector2(8, 22) * s), col)


## Киберпанк: неоновая сетка и дорожки схем.
func _cyber(origin: Vector2, rng: RandomNumberGenerator) -> void:
	var cells := int(CHUNK / TILE)
	for i in cells:
		var gx := int(origin.x / TILE) + i
		var x := origin.x + i * TILE
		draw_line(
			Vector2(x, origin.y), Vector2(x, origin.y + CHUNK), Color(0, 0.94, 1, 0.12 if gx % 3 == 0 else 0.05), 2.0
		)
		var gy := int(origin.y / TILE) + i
		var y := origin.y + i * TILE
		draw_line(
			Vector2(origin.x, y), Vector2(origin.x + CHUNK, y), Color(0, 0.94, 1, 0.12 if gy % 3 == 0 else 0.05), 2.0
		)
	var trace := Color(1.0, 0.18, 0.53, 0.16)
	for i in 6:
		var p := origin + Vector2(rng.randi_range(1, cells - 2), rng.randi_range(1, cells - 2)) * TILE
		var pts := PackedVector2Array([p])
		for k in 3:
			var step := Vector2(rng.randi_range(-2, 2), 0) if k % 2 == 0 else Vector2(0, rng.randi_range(-2, 2))
			p += step * TILE
			pts.append(p)
		draw_polyline(pts, trace, 3.0)
		draw_circle(pts[0], 6, trace)
		draw_circle(pts[pts.size() - 1], 6, trace)
