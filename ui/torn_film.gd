extends Control
## Лента экрана смерти. Бой отъезжает и оказывается кадром на киноленте; лента застревает, кадр прожигает лампа, и она
## рвётся прямо на герое. В дыру бьёт свет проектора, нижний конец висит и качается. При возврате концы сходятся, на
## стык ложится липкая лента (splice_tape.gd), свет гаснет, и герой на кадре снова цел.

const FxKit := preload("res://fx/fx_kit.gd")
const FILM := "res://assets/menu/props/death_film.webp"

const FILM_W := 600.0
const PITCH := 660.0
const WINDOW := Rect2(-240, -314, 480, 628)  # чуть больше окна на плитке: край снимка прячется под рамкой
const REACH := 990.0
const PULL_TIME := 0.42  # бой съёживается до кадра
const START_SCALE := 1.6
const SNAP_AT := 0.52  # лента рвётся
const PASTE_AT := 0.22  # от начала склейки: шлепок
const SPLICE_TIME := 0.66
const SLOPE := -0.17  # разрыв идёт наискось: справа выше
const INK := Color("120a26")
const LIGHT := Color("fff3cf")
const HEAT := Color("ff8a2a")
const CHAR := Color("1c0a10")
const BLANK := Color("6b3a4c")

## Половины ленты: {"edge", "way", "pieces": [[многоугольник, место на текстуре, плитка или снимок, прямоугольник]]}.
## Ими же пользуется «Заново» (film_cut.gd): Цензор отрезает от верхней половины обгоревший край.
var halves: Array = []
var portrait: Texture2D  # бой в миг смерти, крупно; без экрана (дымовой прогон) его нет
var _film: Texture2D
var _time := 0.0
var _splice := -1.0
var _upper := PackedVector2Array()  # края дыры слева направо
var _lower := PackedVector2Array()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var rng := RandomNumberGenerator.new()
	rng.seed = 23
	var count := 46
	for i in count:
		var x := lerpf(-FILM_W / 2.0, FILM_W / 2.0, i / (count - 1.0))
		var rough := 9.0 * sin(x * 0.031 + 1.0) + 6.0 * sin(x * 0.083)
		# Дыру прожгла лампа: посередине она шире, края в мелких укусах.
		var bite := 3.0 + 11.0 * exp(-pow(x / 120.0, 2.0)) + 9.0 * exp(-pow((x + 190.0) / 46.0, 2.0))
		_upper.append(Vector2(x, x * SLOPE + rough - bite - rng.randf_range(0.0, 8.0)))
		_lower.append(Vector2(x, x * SLOPE + rough + bite + rng.randf_range(0.0, 8.0)))
	halves = [_cut_half(_upper, -1.0), _cut_half(_lower, 1.0)]


func _cut_half(edge: PackedVector2Array, way: float) -> Dictionary:
	var body := edge.duplicate()
	body.append(Vector2(FILM_W / 2.0, way * REACH))
	body.append(Vector2(-FILM_W / 2.0, way * REACH))
	var pieces: Array = []
	for i: int in [-1, 0, 1]:
		var middle := Vector2(0, i * PITCH)
		pieces.append_array(_pieces(body, Rect2(middle + WINDOW.position, WINDOW.size), "photo" if i < 1 else "blank"))
		pieces.append_array(_pieces(body, Rect2(middle - Vector2(FILM_W, PITCH) / 2.0, Vector2(FILM_W, PITCH)), "film"))
	return {"edge": edge, "way": way, "pieces": pieces}


## Куски прямоугольника, попавшие на половину ленты, с местами на текстуре.
func _pieces(body: PackedVector2Array, area: Rect2, kind: String) -> Array:
	var corners := PackedVector2Array(
		[area.position, Vector2(area.end.x, area.position.y), area.end, Vector2(area.position.x, area.end.y)]
	)
	var found: Array = []
	for piece: PackedVector2Array in Geometry2D.intersect_polygons(corners, body):
		var place := PackedVector2Array()
		for point: Vector2 in piece:
			place.append((point - area.position) / area.size)
		found.append([piece, place, kind, area])
	return found


func start(picture: Texture2D) -> void:
	portrait = picture
	_film = load(FILM)
	_time = 0.0
	_splice = -1.0


func turn_off() -> void:
	portrait = null
	_film = null


func splice() -> void:
	_splice = 0.0


## Склейка легла, герой цел: можно откатывать время.
func is_spliced() -> bool:
	return _splice >= SPLICE_TIME


func is_pasted() -> bool:
	return _splice >= PASTE_AT


func tick(delta: float) -> void:
	var was := _time
	_time += delta
	if was < SNAP_AT and _time >= SNAP_AT:
		Sound.play("glitch")
		Settings.buzz(50)
	if _splice >= 0.0:
		var before := _splice
		_splice += delta
		if before < PASTE_AT and _splice >= PASTE_AT:
			Sound.play("stamp")
			Settings.buzz(30)
	queue_redraw()


## Насколько концы разошлись; после рывка они пружинят.
func _apart() -> float:
	if _time < SNAP_AT:
		return 0.0
	var since := _time - SNAP_AT
	var open := 1.0 - exp(-since * 6.5) * cos(since * 17.0)
	if _splice >= 0.0:
		open *= 1.0 - smoothstep(0.0, PASTE_AT, _splice)
	return open


## Лента целиком: как бой отъехал и как её трясёт, когда она застряла.
func _hold() -> Transform2D:
	var k := clampf(_time / PULL_TIME, 0.0, 1.0)
	var grown := lerpf(START_SCALE, 1.0, 1.0 - pow(1.0 - k, 3.0))
	var stuck := clampf(1.0 - absf(_time - SNAP_AT) / 0.16, 0.0, 1.0)
	var jolt := Vector2(sin(_time * 83.0) * 3.0, sin(_time * 61.0) * 13.0) * stuck
	return Transform2D(-0.035 * k, Vector2.ONE * grown, 0.0, jolt)


func _draw() -> void:
	if _film == null:
		return
	var hold := _hold()
	if _time < SNAP_AT or is_pasted():
		_draw_whole(hold)
		return
	var apart := _apart()
	var flicker := 0.88 + 0.12 * sin(_time * 31.0) * sin(_time * 7.3)
	var heat := clampf(apart, 0.0, 1.0)
	var places: Array[Transform2D] = []
	for half: Dictionary in halves:
		var sway := 0.010 * sin(_time * 1.7) * heat if half["way"] > 0.0 else 0.0
		places.append(half_place(half["way"], hold, apart, sway))
	for i in 2:
		_draw_half(halves[i], places[i], heat)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	# Сначала зарево на самой ленте, поверх него раскалённая дыра: иначе она желтеет.
	draw_set_transform(Vector2.ZERO, atan(SLOPE), Vector2(1.0, 0.55))
	FxKit.glow(self, Vector2.ZERO, 360.0, Color(1.0, 0.66, 0.30, 0.40 * heat * flicker))
	FxKit.glow(self, Vector2.ZERO, 170.0, Color(1.0, 0.94, 0.78, 0.45 * heat * flicker))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	_draw_rays(heat, flicker)
	_draw_light(places, heat, flicker)
	for i in 2:
		_draw_fire(places[i] * (halves[i]["edge"] as PackedVector2Array), heat, flicker)
	_draw_embers(heat)


## Где половина ленты, когда концы разошлись на apart: верхняя держится сверху, нижняя висит и качается.
static func half_place(way: float, hold: Transform2D, apart: float, sway: float = 0.0) -> Transform2D:
	var pivot := Vector2(-way * 60.0, way * 640.0)
	var shift := Vector2(way * 9.0, way * 15.0) * apart
	return hold * Transform2D((0.040 * apart + sway) * way, pivot + shift) * Transform2D(0.0, -pivot)


func _draw_whole(place: Transform2D) -> void:
	draw_set_transform_matrix(place)
	for i in range(-1, 2):
		var middle := Vector2(0, i * PITCH)
		var area := Rect2(middle + WINDOW.position, WINDOW.size)
		if i < 1 and portrait != null:
			draw_texture_rect(portrait, area, false)
		else:
			draw_rect(area, BLANK)
		draw_texture_rect(_film, Rect2(middle - Vector2(FILM_W, PITCH) / 2.0, Vector2(FILM_W, PITCH)), false)
	if _time < SNAP_AT:  # лента застряла: лампа прожигает кадр
		var burn := clampf((_time - PULL_TIME + 0.10) / (SNAP_AT - PULL_TIME + 0.10), 0.0, 1.0)
		if burn > 0.0:
			for ring: Array in [[74.0, CHAR], [60.0, HEAT], [46.0, LIGHT]]:
				var blot := PackedVector2Array()
				for i in 22:
					var a := i * TAU / 22.0
					var far: float = ring[0] * burn * burn * (1.0 + 0.16 * sin(a * 3.0) + 0.10 * sin(a * 7.0 + 1.0))
					blot.append(Vector2.from_angle(a) * Vector2(1.25, 0.8) * far)
				if burn > 0.15:
					draw_colored_polygon(blot, ring[1])
	else:  # только что склеили: шов ещё виден
		draw_polyline(_middle_line(), Color(CHAR, 0.75), 5.0)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	if _splice >= PASTE_AT:
		var flash := clampf(1.0 - (_splice - PASTE_AT) / 0.24, 0.0, 1.0)
		FxKit.glow(self, Vector2.ZERO, 420.0, Color(1.0, 0.95, 0.7, 0.8 * flash))


func _middle_line() -> PackedVector2Array:
	var line := PackedVector2Array()
	for i in _upper.size():
		line.append((_upper[i] + _lower[i]) / 2.0)
	return line


## Свет лампы в дыре: посередине добела, к краям ленты желтеет и гаснет.
func _draw_light(places: Array[Transform2D], heat: float, flicker: float) -> void:
	var gap := places[0] * _upper
	var low := places[1] * _lower
	low.reverse()
	gap.append_array(low)
	if heat <= 0.0 or Geometry2D.triangulate_polygon(gap).is_empty():
		return
	var colors := PackedColorArray()
	for point: Vector2 in gap:
		var far := absf(point.x) / (FILM_W / 2.0)
		var color := Color.WHITE.lerp(Color("ffd467"), smoothstep(0.15, 0.6, far)).lerp(
			HEAT, smoothstep(0.5, 0.95, far)
		)
		color.a = flicker * (1.0 - smoothstep(0.86, 1.0, far))
		colors.append(color)
	draw_polygon(gap, colors)


## Лучи проектора бьют сквозь дыру веером вверх и вниз и чуть покачиваются.
func _draw_rays(heat: float, flicker: float) -> void:
	for i in 9:
		var side := -1.0 if i % 3 != 2 else 1.0  # вверх лучей больше: лампа внизу
		var spread := (i / 8.0 - 0.5) * 2.3 + 0.05 * sin(_time * 0.7 + i * 1.7)
		var way := Vector2(sin(spread), side * cos(spread))
		var root := Vector2(sin(spread) * 130.0, sin(spread) * 130.0 * SLOPE)
		var across := way.orthogonal()
		var far := 430.0 + 90.0 * sin(i * 2.1)
		var bright := Color(1.0, 0.86, 0.52, heat * flicker * (0.34 + 0.12 * sin(_time * 2.2 + i * 2.6)))
		var dark := Color(bright, 0.0)
		var wide := 62.0 + 26.0 * sin(i * 1.3)
		for half: float in [-1.0, 1.0]:  # ярко по оси, к бокам сходит на нет
			var rim := across * half
			draw_polygon(
				PackedVector2Array([root, root + way * far, root + way * far * 0.94 + rim * wide, root + rim * 16.0]),
				PackedColorArray([bright, dark, dark, dark])
			)


func _draw_half(half: Dictionary, place: Transform2D, heat: float) -> void:
	draw_set_transform_matrix(place)
	var way: float = half["way"]
	for piece: Array in half["pieces"]:
		match piece[2]:
			"film":
				draw_colored_polygon(piece[0], Color.WHITE, piece[1], _film)
			"photo" when portrait != null:
				draw_colored_polygon(piece[0], Color.WHITE, piece[1], portrait)
			_:
				draw_colored_polygon(piece[0], BLANK)
	# Плёнка у края побурела и обуглилась.
	var edge: PackedVector2Array = half["edge"]
	for scorch: Array in [[22.0, 50.0, 0.22], [13.0, 30.0, 0.36], [5.0, 14.0, 0.95]]:
		draw_polyline(_shifted(edge, way * scorch[0]), Color(CHAR, scorch[2] * heat), scorch[1])


## По самой кромке бежит огонь.
func _draw_fire(edge: PackedVector2Array, heat: float, flicker: float) -> void:
	draw_polyline(edge, Color(HEAT, heat), 7.0 + 3.0 * flicker)
	draw_polyline(edge, Color(1.0, 0.93, 0.62, heat), 3.5)


func _shifted(line: PackedVector2Array, down: float) -> PackedVector2Array:
	return Transform2D(0.0, Vector2(0, down)) * line


## Искры и хлопья сажи поднимаются от дыры и гаснут.
func _draw_embers(heat: float) -> void:
	for i in 26:
		var life := fposmod(_time * (0.34 + 0.05 * (i % 6)) + i * 0.381, 1.0)
		var x := 250.0 * sin(i * 2.39)
		var at := Vector2(x + 26.0 * sin(life * 5.0 + i), x * SLOPE - 24.0 - 290.0 * life)
		if i % 4 == 0:
			draw_circle(at, 5.0 * (1.0 - life) + 1.5, Color(CHAR, 0.8 * heat * (1.0 - life)))
		else:
			var spark := Color(1.0, 0.86 - 0.5 * life, 0.35, heat * (1.0 - life))
			FxKit.glow(self, at, 15.0 * (1.0 - life) + 3.0, Color(spark, spark.a * 0.5))
			draw_circle(at, 4.2 * (1.0 - life) + 1.0, spark)
