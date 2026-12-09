extends Node2D
## Вспышка камеры. Фотоаппарат держит сам герой (hero_sprite.gd), а если рука занята, аппарат возникает рядом. Из лампы
## бьёт звезда, на землю ложится белый сектор (или весь круг) с тушевой кромкой и сразу гаснет растром. За каждым
## задетым врагом лежит его чёрная тень. Игроку камера ещё и печатает карточку (weapons/photo_card.gd). Кого задело,
## решает weapon_fire.gd.

const Ground := preload("res://fx/ground.gd")
const GroundWave := preload("res://fx/ground_wave.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Crowd := preload("res://actors/crowd.gd")

const INK := Color("120a26")
const LIFE := 0.6  # с: столько видна камера
const BURN := [0.96, 0.96, 0.7, 0.36, 0.14]  # плотность белого по кадрам, как в мультфильме
const FRAME := 0.034  # с: длина такого кадра
const STAR_LIFE := 0.2
const DARK_LIFE := 0.3  # с: столько лежат тени
const REACH := 54.0  # на столько камера вынесена от середины героя
const MAX_DARK := 24  # теней за выстрел: в толпе больше не разобрать

var dir_angle := 0.0  # направление на экране
var arc_deg := 70.0
var radius := 220.0
var color := Color("fff44f")
var burn := 1.0  # плотность белого: у копий слабее, иначе несколько камер разом слепят игрока
var bearer: Node2D  # чья камера: за ним она и движется
var caught: Array = []  # задетые враги
var time := 0.0
var _floor: Node2D
var _is_held := false  # аппарат в руках у героя: рисовать второй не нужно
var _lamp := Vector2.ZERO  # где его лампа
var _sector := PackedVector2Array()
var _dark: Array = []  # [превращение картинки в тень, прямоугольник, ячейка листа]


func _ready() -> void:
	add_to_group("fx")
	var light := GroundWave.new()
	light.mode = GroundWave.Mode.LIGHT
	light.radius = radius
	light.color = color.lerp(Color.WHITE, 0.35)
	light.aim = Ground.angle(Vector2.from_angle(dir_angle))
	light.half_angle = deg_to_rad(arc_deg) / 2.0
	light.strength = 1.5
	light.life = 0.4
	light.grow = 0.03
	light.hold = 0.3
	add_child(light)
	_cut_sector(light.aim, light.half_angle)
	for e: Node2D in caught.slice(0, MAX_DARK):
		_cast(e)
	_floor = Ground.layer(self, _draw_floor)


func _process(delta: float) -> void:
	time += delta
	if time >= LIFE:
		queue_free()
		return
	queue_redraw()
	_floor.queue_redraw()


func _cut_sector(aim: float, half: float) -> void:
	if arc_deg < 359.0:
		_sector.append(Vector2(0.0, Ground.FEET))
	for i in 33:
		var way := Vector2.from_angle(aim + half * (i / 16.0 - 1.0)) * radius * 0.98 * Ground.WIDE
		_sector.append(way * Vector2(1.0, Ground.SQUASH) + Vector2(0.0, Ground.FEET))
	if arc_deg >= 359.0:
		_sector.remove_at(_sector.size() - 1)  # последняя точка круга совпала с первой


## Тень — сама фигурка врага, положенная на землю прочь от камеры.
func _cast(e: Node2D) -> void:
	var cell: Rect2 = Crowd.picture(e.kind)
	var tall: float = e.h
	var wide := tall * cell.size.x / cell.size.y
	var foot := e.position - position + Vector2(0.0, tall * 0.46)
	var ground := Ground.angle(foot - Vector2(0.0, Ground.FEET))
	var along := Vector2(cos(ground), sin(ground) * Ground.SQUASH) * 1.75
	var across := Vector2(-sin(ground), cos(ground) * Ground.SQUASH) * (-1.0 if e.flip else 1.0)
	_dark.append([Transform2D(across, -along, foot), Rect2(-wide / 2.0, -tall, wide, tall), cell])


func _draw_floor(ground: Node2D) -> void:
	var step := int(time / FRAME)
	if step < BURN.size():
		ground.draw_colored_polygon(_sector, Color(color.lerp(Color.WHITE, 0.8), BURN[step] * burn))
		var rim := _sector.duplicate()
		rim.append(rim[0])
		ground.draw_polyline(rim, Color(INK, minf(BURN[step] * 1.6, 1.0) * burn), 5.0)
	if time < DARK_LIFE:
		var tint := Color(INK, 0.92 * (1.0 - smoothstep(0.5, 1.0, time / DARK_LIFE)))
		for item: Array in _dark:
			ground.draw_set_transform_matrix(item[0])
			ground.draw_texture_rect_region(Crowd.Sheet, item[1], item[2], tint)
		ground.draw_set_transform_matrix(Transform2D.IDENTITY)


## Камера: выскакивает чуть больше настоящей, отдаёт назад от щелчка и схлопывается.
func _draw() -> void:
	var lamp: Vector2 = bearer.sprite.left_spot("camera") if is_instance_valid(bearer) else Vector2.ZERO
	if lamp != Vector2.ZERO:
		_is_held = true
		_lamp = lamp + bearer.position - position
	if _is_held:
		if time < STAR_LIFE:
			_draw_star(_lamp, 0.8 * (1.0 - time / STAR_LIFE))  # за большой не видно рук с аппаратом
		return
	var way := Vector2.from_angle(dir_angle)
	var spot := way * Vector2(REACH, REACH * 0.8) + Vector2(0.0, -6.0)
	if is_instance_valid(bearer):
		spot += bearer.position - position
	spot -= way * 9.0 * exp(-time * 14.0) * minf(time / 0.03, 1.0)
	var grown := lerpf(1.6, 1.15, minf(time / 0.09, 1.0)) * (1.0 - smoothstep(0.8, 1.0, time / LIFE))
	var side := -1.0 if way.x < 0.0 else 1.0
	var tilt := clampf(asin(way.y) * 0.6, -0.45, 0.45) * side
	draw_set_transform(spot, tilt, Vector2(side, 1.0) * grown)
	_draw_camera()
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if time < STAR_LIFE:
		_draw_star(spot + Vector2(11.0 * side, -21.0).rotated(tilt) * grown, 1.0 - time / STAR_LIFE)


## Смотрит вправо: корпус с цветной полосой, объектив сбоку, сверху лампа с отражателем, снизу щель для карточки.
func _draw_camera() -> void:
	_block(Rect2(6, -29, 12, 13), Color("fff6e2"))
	_block(Rect2(-17, -17, 32, 28), Color("7a3df0") if color.r > 0.5 else Color("1aa0c8"))
	draw_rect(Rect2(-17, -4, 32, 3), Color("ffc81e"))
	draw_rect(Rect2(-17, -1, 32, 3), Color("ff2e88"))
	_block(Rect2(13, -11, 9, 17), Color("3a2a5c"))
	draw_rect(Rect2(18, -8, 3, 11), Color("18d4e8"))
	draw_rect(Rect2(-13, -13, 8, 5), INK)
	draw_rect(Rect2(-13, 6, 22, 3), INK)


func _block(box: Rect2, tint: Color) -> void:
	draw_rect(box.grow(3.0), INK)
	draw_rect(box, tint)


func _draw_star(spot: Vector2, k: float) -> void:
	if k < 0.05:
		return  # звезду в точку не сложить
	FxKit.glow(self, spot, 90.0 * k + 16.0, Color(color.lerp(Color.WHITE, 0.5), 0.8 * k))
	for layer in 2:  # четыре длинных луча и четыре коротких, в туши
		var star := PackedVector2Array()
		for i in 16:
			var far: float = [1.0, 0.16, 0.45, 0.16][i % 4] * 60.0 * k + (4.0 if layer == 0 else 0.0)
			star.append(spot + Vector2.from_angle(i * TAU / 16.0 + 0.2) * far)
		draw_colored_polygon(star, INK if layer == 0 else Color.WHITE)
