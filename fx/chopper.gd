extends Node2D
## Вертолёт: прилетает на верёвках и ищет героя прожектором. Пятно света ползёт за героем медленнее, чем он бежит; кто
## простоял в нём секунду, того разглядели — пятно замирает, краснеет, и по нему бьёт очередь. Под очередь попадают и
## враги. Сам вертолёт — предмет листа крыши, его рисует толпа (movers в arena_set.gd), винт из лопастей люстры —
## здесь. Место узла — середина пятна на полу.

const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Art := preload("res://core/art.gd")

const COME := 1.1  # прилетает
const SEARCH := 7.0  # столько ищет, потом улетает
const LEAVE := 1.0
const SEEN := 1.0  # с: столько надо простоять в свету
const FORGET := 0.7  # во столько раз быстрее забывает
const LOCK := 0.55  # пятно замерло: пора выбегать
const BURST := 0.75
const SHOTS := 9
const CHASE := 200.0  # px/с: бегущего не догонит
const RADIUS := 78.0  # пятно, в единицах земли (fx/ground.gd)
const DAMAGE := 7.0  # каждая пробка
const SIDE := Vector2(150.0, -64.0)  # висит сбоку и позади пятна
const HIGH := 205.0
const AWAY := 620.0
const HUB := Vector2(0.0, -78.0)  # ось винта над точкой опоры
const LAMP := Vector2(37.0, 20.0)  # лампа под носом
const GUN := Vector2(30.0, -6.0)
const ROPES := [Vector2(-52.0, -84.0), Vector2(20.0, -66.0)]  # за что подвешен
const BLADE := Vector2(18.0, 92.0)  # лопасть: от и до, по земле
const ROTOR_LOOP := 0.79  # с: длина записи винта, она играет встык
const LIGHT := Color(1.0, 0.93, 0.74)
const AMBER := Color("ffb52e")
const RED := Color("ff4a38")

var main
var t := 0.0
var seen := 0.0  # насколько разглядели, 0–1
var fire_t := -1.0  # идёт прицел и очередь; меньше нуля — ищет
var _side := 1.0  # 1 — висит слева и смотрит вправо
var _at := Vector2.ZERO  # точка на полу под вертолётом
var _high := HIGH
var _shots := 0
var _marks: Array = []  # следы пробок: [место, когда]
var _floor: Node2D


func _ready() -> void:
	add_to_group("fx")
	add_to_group("lamps")
	z_index = 3
	_side = 1.0 if randf() < 0.5 else -1.0
	_at = position + _from_spot() - Vector2(_side * AWAY, 0.0)
	_floor = Node2D.new()
	_floor.z_index = -6  # под ногами
	_floor.draw.connect(_draw_floor)
	add_child(_floor)
	main.backdrop.arena_set.movers[self] = ["chopper", _at, _side < 0.0, _high, false]


func _exit_tree() -> void:
	if is_instance_valid(main.backdrop):  # иначе игра закрывается
		main.backdrop.arena_set.movers.erase(self)


func lamp() -> Vector3:
	return Vector3(position.x, position.y, RADIUS * 2.0)


func is_lit(foot: Vector2) -> bool:
	return Ground.far(foot - position) <= RADIUS


func _from_spot() -> Vector2:
	return Vector2(-SIDE.x * _side, SIDE.y)


func _is_leaving() -> bool:
	return t > COME + SEARCH and fire_t < 0.0


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	if t == 0.0 or int(t / ROTOR_LOOP) != int((t + delta) / ROTOR_LOOP):
		Sound.play("rotor", 1.0, -3.0 if fire_t < 0.0 else -6.0)
	t += delta
	if fire_t >= 0.0:
		_shoot(delta)
	elif _is_leaving():
		if t > COME + SEARCH + 10.0 or absf(_at.x - position.x) > AWAY:
			queue_free()
			return
	elif t > COME * 0.5:
		_search(delta)
	_fly(delta)
	queue_redraw()
	_floor.queue_redraw()


func _fly(delta: float) -> void:
	if _is_leaving():
		_at.x += _side * AWAY / LEAVE * 1.3 * delta
	else:
		_at = _at.lerp(position + _from_spot(), 1.0 - exp(-4.5 * delta))
	_high = HIGH + 7.0 * sin(t * 2.6) + (3.0 * sin(t * 70.0) if fire_t > LOCK else 0.0)
	var mover: Array = main.backdrop.arena_set.movers.get(self, [])
	if not mover.is_empty():  # место сменилось — декорации уже другие
		mover[1] = _at
		mover[3] = _high


func _search(delta: float) -> void:
	var foot: Vector2 = main.player.position + Vector2(0.0, 36.0)
	position = position.move_toward(foot, CHASE * delta)
	if not is_lit(foot):
		seen = maxf(0.0, seen - delta * FORGET / SEEN)
		return
	if seen == 0.0:
		Sound.play("scan_mark", 0.8)
	seen = minf(1.0, seen + delta / SEEN)
	if seen >= 1.0:
		fire_t = 0.0
		_shots = 0
		Sound.play("gun_aim", 0.8, 4.0)


## Пятно замерло и мигает, потом очередь: бьёт каждого, кто в нём остался.
func _shoot(delta: float) -> void:
	fire_t += delta
	while _shots < SHOTS and fire_t > LOCK + BURST * _shots / SHOTS:
		_shots += 1
		if _shots % 4 == 1:
			Sound.play("burst")
			main.cam.shake(0.18)
		var away := Vector2.from_angle(_shots * 2.4) * RADIUS * sqrt(randf()) * 0.9
		_marks.append([position + Vector2(away.x, away.y * Ground.SQUASH) * Ground.WIDE, t])
		if is_lit(main.player.position + Vector2(0.0, 36.0)):
			main.player_died()
		for e in get_tree().get_nodes_in_group("enemies"):
			if not e.dead and is_lit(e.position + Vector2(0.0, e.h / 2.0)):
				e.hit(DAMAGE, "ghost")
	if fire_t > LOCK + BURST + 0.25:
		fire_t = -1.0
		seen = 0.0


## Сила света: разгорается на подлёте, гаснет, когда улетает.
func _power() -> float:
	if _is_leaving():
		return maxf(0.0, 1.0 - (t - COME - SEARCH) * 2.5)
	return smoothstep(COME * 0.5, COME, t)


func _paint() -> Color:
	if fire_t < 0.0:
		return LIGHT.lerp(AMBER, minf(1.0, seen * 1.6))
	return AMBER.lerp(RED, 0.5 + 0.5 * sin(t * 46.0)) if fire_t < LOCK else RED


func _draw_floor() -> void:
	var under := _at - position  # тень вертолёта
	_floor.draw_set_transform(under, 0.0, Vector2(1.0, 0.5))
	_floor.draw_circle(Vector2.ZERO, 66.0, Color(0.02, 0.0, 0.07, 0.34))
	var power := _power()
	if power > 0.0:
		var paint := _paint()
		Ground.lay(_floor, 0.0)
		FxKit.glow(_floor, Vector2.ZERO, RADIUS * 1.5, Color(paint, 0.55 * power))
		_floor.draw_circle(Vector2.ZERO, RADIUS, Color(paint, 0.30 * power))
		_floor.draw_circle(Vector2.ZERO, RADIUS * 0.72, Color(paint, 0.16 * power))
		_floor.draw_arc(Vector2.ZERO, RADIUS, 0.0, TAU, 48, Color(Art.DARK, power), 7.0)
		_floor.draw_arc(Vector2.ZERO, RADIUS, 0.0, TAU, 48, Color(paint, 0.55 * power), 2.6)
		if seen > 0.0:  # насколько уже разглядели: дуга замыкается
			_floor.draw_arc(
				Vector2.ZERO, RADIUS, -PI / 2.0, -PI / 2.0 + TAU * seen, 48, RED.lerp(AMBER, 1.0 - seen), 6.0
			)
		if fire_t >= 0.0:
			var gap := RADIUS * lerpf(0.9, 0.34, clampf(fire_t / LOCK, 0.0, 1.0))
			for i in 4:
				var way := Vector2.from_angle(i * PI / 2.0 + PI / 4.0)
				_floor.draw_line(way * gap, way * (gap + 24.0), Art.DARK, 10.0)
				_floor.draw_line(way * gap, way * (gap + 24.0), paint, 5.0)
	_floor.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw() -> void:
	var body := _at - position - Vector2(0.0, _high)
	var turn := Vector2(_side, 1.0)
	for rope: Vector2 in ROPES:  # верёвки видно: кино дешёвое
		var knot := body + rope * turn
		draw_line(knot, knot - Vector2(0.0, 900.0), Art.DARK, 5.0)
		draw_line(knot, knot - Vector2(0.0, 900.0), Color("b0926a"), 2.2)
	_draw_beam(body + LAMP * turn)
	_draw_rotor(body + HUB * turn)
	if fire_t > LOCK:
		_draw_shots(body + GUN * turn)
	for mark: Array in _marks:  # пробка ударила в рубероид
		var k: float = (t - mark[1]) / 0.35
		if k < 1.0:
			var spot: Vector2 = mark[0] - position
			FxKit.glow(self, spot - Vector2(0.0, 10.0 * k), 12.0 + 20.0 * k, Color(1.0, 0.9, 0.7, 0.8 * (1.0 - k)))
			var size := 15.0 * (1.0 - k)
			draw_texture_rect(
				FxKit.star_texture(), Rect2(spot - Vector2.ONE * size, Vector2.ONE * size * 2.0), false, AMBER
			)


func _draw_beam(from: Vector2) -> void:
	var power := _power()
	if power <= 0.0:
		return
	var wide := RADIUS * Ground.WIDE
	var paint := _paint()
	FxKit.glow(self, from, 34.0, Color(paint, 0.9 * power))
	for share: float in [1.0, 0.6]:
		var edge := PackedVector2Array([from - Vector2(5.0, 0.0), from + Vector2(5.0, 0.0)])
		var tints := PackedColorArray([Color(paint, 0.20 * power), Color(paint, 0.20 * power)])
		for i in 9:  # ближний край пятна
			edge.append(Vector2.from_angle(PI * i / 8.0) * Vector2(wide, wide * Ground.SQUASH) * share)
			tints.append(Color(paint, 0.05 * power))
		draw_polygon(edge, tints)


## Пять лопастей от люстры и мутный круг: крутятся так, что каждую видно.
func _draw_rotor(hub: Vector2) -> void:
	draw_set_transform(hub, 0.0, Vector2(1.0, Ground.SQUASH))
	draw_circle(Vector2.ZERO, BLADE.y, Color(0.86, 0.80, 0.92, 0.10))
	var spin := t * 17.0
	for i in 5:
		var way := Vector2.from_angle(spin + i * TAU / 5.0)
		var side := way.orthogonal()
		var blade := PackedVector2Array(
			[
				way * BLADE.x - side * 5.0,
				way * BLADE.y * 0.94 - side * 11.0,
				way * BLADE.y,
				way * BLADE.y * 0.94 + side * 11.0,
				way * BLADE.x + side * 5.0
			]
		)
		draw_colored_polygon(blade, Color("8a6650"))
		blade.append(blade[0])
		draw_polyline(blade, Art.DARK, 4.0)
		draw_line(Vector2.ZERO, way * BLADE.x, Art.DARK, 7.0)
	draw_circle(Vector2.ZERO, 11.0, Art.DARK)
	draw_circle(Vector2.ZERO, 7.5, Color("b07c48"))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_shots(from: Vector2) -> void:
	if _marks.is_empty():
		return
	var last: Array = _marks[-1]
	var k: float = (t - last[1]) / 0.07
	if k > 1.0:
		return
	var to: Vector2 = last[0] - position
	FxKit.glow(self, from, 30.0, Color(AMBER, 0.9))
	draw_line(from.lerp(to, k * 0.6), from.lerp(to, minf(1.0, k + 0.4)), Art.DARK, 7.0)
	draw_line(from.lerp(to, k * 0.6), from.lerp(to, minf(1.0, k + 0.4)), Color("ffe9b0"), 3.4)
