extends Control
## Фон главного меню: ночное небо со звёздами, полосатое «закатное» солнце и бегущая сетка пола в перспективе.
## Рисуется целиком в _draw; анимация — только смещение фаз, без новых узлов и массивов в кадре.

const Art := preload("res://art.gd")

const HORIZON := 600.0  # линия горизонта: на ней стоит солнце, от неё уходит пол
const FLOOR_END := 760.0  # где сетка пола растворяется, чтобы не спорить с подписями героя
const SUN_CENTER := Vector2(360, HORIZON)
const SUN_RADIUS := 172.0
const SKY_TOP := Color("0b0416")
const SKY_LOW := Color("2a0d3f")  # у горизонта небо теплее: солнце подсвечивает дымку
const FLOOR_COLOR := Color("10051f")
const STAR_COUNT := 46
const GRID_ROWS := 9
const GRID_COLUMNS := 9  # по столько линий в каждую сторону от центра

var _time := 0.0
var _stars := PackedVector2Array()
var _star_phase := PackedFloat32Array()
var _sun_points := PackedVector2Array()
var _sun_colors := PackedColorArray()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	# Звёзды и форма солнца постоянны: считаем один раз, чтобы _draw только рисовал.
	var rng := RandomNumberGenerator.new()
	rng.seed = 1984
	for i in STAR_COUNT:
		_stars.append(Vector2(rng.randf_range(24, 696), rng.randf_range(130, HORIZON - 30)))
		_star_phase.append(rng.randf_range(0.0, TAU))
	var steps := 48
	for i in steps + 1:
		var angle := PI + PI * i / steps
		var point := SUN_CENTER + Vector2.from_angle(angle) * SUN_RADIUS
		_sun_points.append(point)
		var t := clampf((point.y - (HORIZON - SUN_RADIUS)) / SUN_RADIUS, 0.0, 1.0)
		_sun_colors.append(Art.YELLOW.lerp(Art.PINK, t))


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	queue_redraw()


func _draw() -> void:
	_draw_sky()
	_draw_sun()
	_draw_floor()
	# Медленная полоса «трекинга» проходит по экрану, как на зажёванной плёнке.
	var scan_y := fposmod(_time * 42.0, 1300.0) - 10.0
	draw_rect(Rect2(0, scan_y, 720, 3), Color(Art.CYAN, 0.05))
	draw_rect(Rect2(0, scan_y + 3, 720, 18), Color(Art.WHITE, 0.012))


func _draw_sky() -> void:
	var sky := PackedVector2Array([Vector2(0, 0), Vector2(720, 0), Vector2(720, HORIZON), Vector2(0, HORIZON)])
	draw_polygon(sky, PackedColorArray([SKY_TOP, SKY_TOP, SKY_LOW, SKY_LOW]))
	var ground := PackedVector2Array([Vector2(0, HORIZON), Vector2(720, HORIZON), Vector2(720, 1280), Vector2(0, 1280)])
	draw_polygon(ground, PackedColorArray([FLOOR_COLOR, FLOOR_COLOR, SKY_TOP, SKY_TOP]))
	for i in _stars.size():
		var twinkle := 0.5 + 0.5 * sin(_time * (1.3 + float(i % 5) * 0.4) + _star_phase[i])
		var size := 2.0 if i % 7 == 0 else 1.0
		draw_rect(Rect2(_stars[i], Vector2(size, size) * 2.0), Color(Art.WHITE, 0.15 + 0.55 * twinkle))


func _draw_sun() -> void:
	for ring in 5:
		var radius := SUN_RADIUS + 22.0 + ring * 26.0
		draw_circle(SUN_CENTER, radius, Color(Art.PINK, 0.035))
	draw_polygon(_sun_points, _sun_colors)
	# Прорези в нижней половине солнца: чем ближе к горизонту, тем шире. Цвет прорези — цвет неба на этой высоте.
	for band in 6:
		var thickness := 3.0 + band * 2.2
		var y := HORIZON - 8.0 - band * 19.0 - thickness
		var half := sqrt(maxf(SUN_RADIUS * SUN_RADIUS - pow(HORIZON - y, 2.0), 0.0))
		var sky := SKY_TOP.lerp(SKY_LOW, y / HORIZON)
		draw_rect(Rect2(SUN_CENTER.x - half, y, half * 2.0, thickness), sky)


func _draw_floor() -> void:
	var depth := FLOOR_END - HORIZON
	var line := Color(Art.PINK, 0.42)
	for k in range(-GRID_COLUMNS, GRID_COLUMNS + 1):
		draw_line(Vector2(360, HORIZON), Vector2(360 + k * 120.0, FLOOR_END + 40.0), line, 2.0)
	# Поперечные линии бегут к зрителю: квадрат шага даёт перспективу.
	var scroll := fposmod(_time * 0.22, 1.0)
	for row in GRID_ROWS:
		var t := fposmod(float(row) / GRID_ROWS + scroll, 1.0)
		var y := HORIZON + depth * t * t
		draw_line(Vector2(0, y), Vector2(720, y), Color(Art.PINK, 0.12 + 0.45 * t), 2.0)
	draw_line(Vector2(0, HORIZON), Vector2(720, HORIZON), Color(Art.CYAN, 0.18), 8.0)
	draw_line(Vector2(0, HORIZON), Vector2(720, HORIZON), Color(Art.CYAN, 0.85), 2.0)
	# Пол растворяется к подписям героя: сетку накрывает полоса цвета фона.
	var fade := PackedVector2Array(
		[
			Vector2(0, FLOOR_END - 90),
			Vector2(720, FLOOR_END - 90),
			Vector2(720, FLOOR_END + 50),
			Vector2(0, FLOOR_END + 50)
		]
	)
	var clear := Color(SKY_TOP, 0.0)
	draw_polygon(fade, PackedColorArray([clear, clear, SKY_TOP, SKY_TOP]))
