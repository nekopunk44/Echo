extends Node2D
## «Хоум-ран»: бита выбивает мяч за край кадра — он крутится, уменьшается, тянет дымный хвост и мигает звездой вдали.
## Вокруг места удара вразнобой щёлкают фотовспышки, на землю ложится их свет, сверху падают конфетти и серпантин.
## Ослепление и урон считает weapon_fire.gd.

const Ground := preload("res://fx/ground.gd")
const GroundWave := preload("res://fx/ground_wave.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const INK := Color("120a26")
const FLIGHT := 0.62  # с: столько мяч летит до звёздочки
const TWINKLE := 0.34
const REST := 1.9  # с: столько падают конфетти
const TRAIL := 26  # клубов дыма в хвосте
const FLASHES := 8
const SHY := 80.0  # ближе к герою вспышка не щёлкает
const FLASH_LIFE := 0.13
const TONES := [Color("ffc81e"), Color("ff2e88"), Color("18d4e8"), Color("fff6e2")]

var radius := 110.0
var way := Vector2.LEFT  # куда ударили
var batter := Vector2.ZERO  # где стоит бьющий: вспышки его не закрывают
var delay := 0.0
var time := 0.0
var _goal := Vector2.ZERO  # где мяч превратится в звёздочку
var _bulbs: Array = []  # [место, когда щёлкнет, размер, поворот]
var _paper: Array = []  # [место, когда вылетит, скорость падения, поворот, краска]
var _ribbons: Array = []  # [место, длина, краска, фаза]
var _is_lit := false


func _ready() -> void:
	add_to_group("fx")
	_goal = Vector2(way.x * 190.0 + randf_range(-30.0, 30.0), -430.0)
	for i in FLASHES:
		var spot := Vector2.from_angle((i + randf() * 0.7) * TAU / FLASHES) * radius * randf_range(0.55, 1.05)
		spot = spot * Vector2(1.2, 0.72) - Vector2(0, 14)
		var off := spot - (batter - Vector2(0, 20))
		if off.length() < SHY:
			spot += off.normalized() * (SHY - off.length())
		_bulbs.append([spot, 0.035 * i * randf_range(0.7, 1.4), randf_range(34.0, 58.0), randf() * 0.6])
	for i in 30:
		var spot := Vector2(randf_range(-1.25, 1.25) * radius, randf_range(-190.0, -70.0))
		_paper.append([spot, randf_range(0.05, 0.4), randf_range(70.0, 130.0), randf() * TAU, TONES[i % 4]])
	for i in 4:
		_ribbons.append(
			[
				Vector2((i - 1.5) * radius * 0.62, randf_range(-170.0, -110.0)),
				randf_range(60.0, 92.0),
				TONES[i],
				randf() * TAU
			]
		)


func _process(delta: float) -> void:
	time += delta
	var age := time - delay
	if age >= REST:
		queue_free()
		return
	if age >= 0.0 and not _is_lit:
		_is_lit = true
		_light_ground()
	queue_redraw()


## Свет вспышек на полу и золотая волна: докуда ослепило.
func _light_ground() -> void:
	var light := GroundWave.new()
	light.mode = GroundWave.Mode.LIGHT
	light.radius = radius
	light.color = Color("fff6c8")
	light.strength = 1.4
	light.life = 0.42
	light.grow = 0.08
	light.hold = 0.35
	add_child(light)
	var ring := GroundWave.new()
	ring.radius = radius
	ring.color = Color("ffc81e")
	ring.life = 0.5
	ring.grow = 0.14
	add_child(ring)


func _draw() -> void:
	var age := time - delay
	if age < 0.0:
		return
	_draw_party(age)
	_draw_ball(age)
	for bulb: Array in _bulbs:
		var k: float = (age - bulb[1]) / FLASH_LIFE
		if k >= 0.0 and k < 1.0:
			_draw_bulb(bulb[0], bulb[2] * (1.0 - k * k), bulb[3], 1.0 - k)


## Фотовспышка: четыре длинных луча и четыре коротких, в туши.
func _draw_bulb(spot: Vector2, size: float, turn: float, glow: float) -> void:
	if size < 2.0:
		return  # звезду в точку не сложить
	FxKit.glow(self, spot, size * 1.3, Color(1.0, 0.98, 0.85, 0.7 * glow))
	for layer in 2:
		var star := PackedVector2Array()
		for i in 16:
			var far: float = [1.0, 0.15, 0.42, 0.15][i % 4] * size + (3.5 if layer == 0 else 0.0)
			star.append(spot + Vector2.from_angle(turn + i * TAU / 16.0) * far)
		draw_colored_polygon(star, INK if layer == 0 else Color.WHITE)


## Мяч: уходит вверх и вдаль, поэтому мельчает; за ним клубы дыма. В конце — звёздочка.
func _draw_ball(age: float) -> void:
	for layer in 2:  # хвост: места, где мяч был; сначала тушь всего хвоста, потом краска — контур общий
		for i in range(TRAIL, 0, -1):
			var then := age - i * 0.013
			if then < 0.0 or then > FLIGHT:
				continue
			var old := float(i) / TRAIL
			var size := 14.0 * _scale_at(then) * (1.0 - old * old) + 1.0
			var spot := _ball_at(then) + Vector2(sin(i * 0.9 + age * 6.0) * 4.0 * old, 10.0 * old)
			_disc(
				spot,
				size + 3.0 if layer == 0 else size,
				INK if layer == 0 else Color("fff6e2").lerp(Color("a98af0"), old)
			)
	if age < FLIGHT:
		var spot := _ball_at(age)
		var size := 15.0 * _scale_at(age)
		_disc(spot, size + 3.0, INK)
		_disc(spot, size, Color.WHITE)
		for side: float in [-1.0, 1.0]:  # швы
			var middle := spot + Vector2.from_angle(age * 24.0) * size * 1.15 * side
			draw_arc(
				middle,
				size * 0.85,
				age * 24.0 + (PI if side > 0.0 else 0.0) - 0.75,
				age * 24.0 + (PI if side > 0.0 else 0.0) + 0.75,
				8,
				Color("ff2f4e"),
				1.0 + size * 0.12
			)
	elif age < FLIGHT + TWINKLE:
		var k := (age - FLIGHT) / TWINKLE
		_draw_bulb(_goal, 40.0 * sin(PI * k), k * 1.2, 1.0 - k)


func _ball_at(age: float) -> Vector2:
	var k := clampf(age / FLIGHT, 0.0, 1.0)
	return Vector2(_goal.x * k, _goal.y * (1.0 - pow(1.0 - k, 1.7)))


func _scale_at(age: float) -> float:
	return lerpf(1.35, 0.22, clampf(age / FLIGHT, 0.0, 1.0))


func _disc(spot: Vector2, size: float, tint: Color) -> void:
	draw_texture_rect(FxKit.disc_texture(), Rect2(spot - Vector2.ONE * size, Vector2.ONE * size * 2.0), false, tint)


## Конфетти порхают, серпантин опускается, извиваясь.
func _draw_party(age: float) -> void:
	var fade := 1.0 - smoothstep(0.7, 1.0, age / REST)
	for ribbon: Array in _ribbons:
		var line := PackedVector2Array()
		var top: Vector2 = ribbon[0] + Vector2(0.0, 112.0 * age)
		for i in 15:
			var k := i / 14.0
			line.append(
				(
					top
					+ Vector2(
						sin(k * 9.0 + age * 5.0 + ribbon[3]) * (5.0 + 7.0 * k), ribbon[1] * k * minf(age / 0.3, 1.0)
					)
				)
			)
		if age > 0.05:
			draw_polyline(line, Color(INK, fade), 8.0)
			draw_polyline(line, Color(ribbon[2], fade), 4.0)
	for bit: Array in _paper:
		var flown: float = age - bit[1]
		if flown < 0.0:
			continue
		var spot: Vector2 = bit[0] + Vector2(sin(flown * 5.0 + bit[3]) * 12.0, bit[2] * flown)
		draw_set_transform(spot, bit[3] + flown * 4.0, Vector2(1.0, cos(flown * 9.0 + bit[3])))
		draw_rect(Rect2(-6.0, -4.0, 12.0, 8.0), Color(INK, fade))
		draw_rect(Rect2(-4.2, -2.4, 8.4, 4.8), Color(bit[4], fade))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
