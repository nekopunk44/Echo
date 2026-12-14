extends Node2D
## Атаки врагов: опасное место на полу и пуля стрелка. Место размечено (fx/zone.gdshader): граната прилетает к нему
## по дуге, скачет и мигает, а сканер наводит сетку и бьёт столбом света (fx/scan_strike.gd).

enum Kind { ZONE, BULLET, ROLL }

const Ground := preload("res://fx/ground.gd")
const BoomScript := preload("res://fx/boom.gd")
const StrikeScript := preload("res://fx/scan_strike.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const WaveScript := preload("res://fx/ground_wave.gd")
const PoolScript := preload("res://fx/acid_pool.gd")
const Pineapple := preload("res://assets/pineapple.webp")
const ZoneShader := preload("res://fx/zone.gdshader")

const INK := Color("120a26")
const FLIGHT := 0.42  # какую долю срока граната летит, остальное лежит и мигает
const FRUIT_H := 34.0  # рост ананаса в полёте, как в руке у Гренадёра
const HOP := 0.16  # и сколько ещё подскакивает
const BULLET_SPEED := 600.0
const BULLET_HIT_R := 18.0
const BULLET_LIFE := 2.5
const ROLL_SPEED := 430.0  # у самой руки; к концу пути рулон замирает
const ROLL_OUT := 1.25  # с: катится от мумии
const ROLL_BACK := 340.0  # и возвращается по своей же бумаге
const ROLL_FADE := 0.6
const ROLL_HIT := 21.0
const ROLL_R := 15.0
const PAPER := Color("dccfa8")
const PAPER_LOW := Color("b3a47e")

var kind := Kind.ZONE
var main
var color := Color("ff2e88")
var radius := 70.0
var fuse := 1.0
var dir := Vector2.RIGHT
var elapsed := 0.0
var boom_sound := "grenade_boom"
var from := Vector2.INF  # откуда бросили; не сказано — граната уже на месте
var is_scan := false
var is_potion := false  # летит коктейль Лаборанта, на его месте останется лужа
var fighter = null  # кто бьёт сам, с места (рыцарь): убит или ослеплён — удара не будет, на паузе удар ждёт
var thrower = null  # мумия, которая держит конец бумаги: её нет — рулон остаётся лежать
var _is_back := false
var _lost := -1.0  # с: сколько рулон уже лежит брошенный
var _turn := 0.0
var _look: ShaderMaterial
var _trail := PackedVector2Array()  # бумага за рулоном, в мире
var _body: Node2D  # сама граната: лежит на земле, но выше разметки


func _ready() -> void:
	add_to_group("fx")
	add_to_group("lamps")
	z_index = 1 if kind == Kind.BULLET else -1
	if kind == Kind.ZONE:
		_build_zone()


## Предупреждение об ударе видно и в темноте.
func lamp() -> Vector3:
	return Vector3(position.x, position.y + Ground.FEET, radius * 2.2 if kind == Kind.ZONE else 90.0)


func _build_zone() -> void:
	_look = ShaderMaterial.new()
	_look.shader = ZoneShader
	_look.set_shader_parameter("mode", 1 if is_scan else 0)
	_look.set_shader_parameter("tint", Vector3(color.r, color.g, color.b))
	_look.set_shader_parameter("radius", radius)
	var half := Vector2(radius, radius * Ground.SQUASH) * Ground.WIDE
	var mark := ColorRect.new()
	mark.position = Vector2(0.0, Ground.FEET) - half
	mark.size = half * 2.0
	mark.material = _look
	mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(mark)
	if not is_scan and fighter == null:
		_body = Node2D.new()
		_body.z_index = 2
		_body.draw.connect(_draw_grenade)
		add_child(_body)


func _physics_process(delta: float) -> void:
	if _is_over():
		queue_free()
		return
	if fighter != null and fighter.freeze_t > 0.0:
		return
	elapsed += delta
	if kind == Kind.ZONE:
		if elapsed >= fuse:
			if Ground.far(main.player.position - position) <= radius:
				main.player_died()
			if fighter != null:
				_crack()
			elif is_potion:
				_splash()
			else:
				_boom()
			if boom_sound != "":
				Sound.play(boom_sound)
			queue_free()
			return
		_look.set_shader_parameter("t", clampf(elapsed / maxf(fuse, 0.01), 0.0, 1.0))
		if _body != null:
			_body.queue_redraw()
		return
	if kind == Kind.ROLL:
		_roll(delta)
	else:
		_fly(delta)


func _fly(delta: float) -> void:
	position += dir * BULLET_SPEED * delta
	if position.distance_to(main.player.position) < BULLET_HIT_R:
		main.player_died()
		main.spawn_burst(position, color)
		queue_free()
		return
	if elapsed >= BULLET_LIFE:
		queue_free()
		return
	queue_redraw()


## Боя больше нет, или того, кто замахнулся, убили либо ослепили.
func _is_over() -> bool:
	if not is_instance_valid(main) or not main.is_playing() or not is_instance_valid(main.player):
		return true
	return fighter != null and (not is_instance_valid(fighter) or fighter.dead or fighter.blind_t > 0.0)


func _boom() -> void:
	var boom: Node2D = StrikeScript.new() if is_scan else BoomScript.new()
	boom.position = position
	boom.radius = radius
	if is_scan:
		boom.color = color
	main.add_child(boom)


## Бокал разбился: брызги, зелёная волна и лужа.
func _splash() -> void:
	var pool := PoolScript.new()
	pool.main = main
	pool.position = position + Vector2(0.0, Ground.FEET)
	pool.radius = radius
	main.add_child(pool)
	var wave := WaveScript.new()
	wave.position = position
	wave.radius = radius * 1.4
	wave.color = PoolScript.SHINE
	wave.life = 0.4
	main.add_child(wave)
	main.spawn_burst(position + Vector2(0.0, Ground.FEET), PoolScript.SHINE)


## Меч ушёл в пол: волна по плитам и каменная крошка.
func _crack() -> void:
	var wave := WaveScript.new()
	wave.position = position
	wave.radius = radius * 1.25
	wave.color = color
	wave.life = 0.45
	main.add_child(wave)
	main.spawn_burst(position + Vector2(0.0, Ground.FEET), Color("8a82a6"))
	main.cam.shake(0.14)


## Рулон мумии: укатился, размотав дорожку, замер и прикатился назад по ней же. Бьёт в обе стороны.
func _roll(delta: float) -> void:
	queue_redraw()
	if _lost >= 0.0:
		_lost += delta
		if _lost > ROLL_FADE:
			queue_free()
		return
	if not is_instance_valid(thrower) or thrower.dead or thrower.blind_t > 0.0:
		_lost = 0.0
		if is_instance_valid(thrower) and not thrower.dead:
			thrower.catch_roll()
		return
	if thrower.freeze_t > 0.0:
		elapsed -= delta
		return
	if _is_back:
		_roll_back(delta)
	else:
		_roll_out(delta)
	if Ground.far(main.player.position - position) < ROLL_HIT:
		main.player_died()


func _roll_out(delta: float) -> void:
	var k := elapsed / ROLL_OUT
	var step := ROLL_SPEED * (1.0 - k * k) * delta
	_trail.append(position)
	position += Vector2(dir.x, dir.y * 0.9) * step
	_turn += step / ROLL_R
	var feet := Vector2(0.0, 36.0)
	var is_blocked: bool = main.backdrop.arena_set.obstacles.outside(position + feet, 8.0) != position + feet
	if k >= 1.0 or is_blocked:
		_is_back = true
		Sound.play("card", 0.8, 2.0)


func _roll_back(delta: float) -> void:
	var left := ROLL_BACK * minf(1.0, (elapsed - ROLL_OUT) * 3.0 + 0.25) * delta
	_turn -= left / ROLL_R
	while left > 0.0 and not _trail.is_empty():
		var next := _trail[_trail.size() - 1]
		var far := position.distance_to(next)
		if far > left:
			position = position.move_toward(next, left)
			return
		left -= far
		position = next
		_trail.remove_at(_trail.size() - 1)
	if _trail.is_empty():
		thrower.catch_roll()
		Sound.play("card", 1.2, 2.0)
		queue_free()


func _draw_roll() -> void:
	var fade := 1.0 - maxf(_lost, 0.0) / ROLL_FADE
	var feet := Vector2(0.0, 36.0)
	if _trail.size() > 2:
		var line := PackedVector2Array()
		var inks := PackedColorArray()
		var papers := PackedColorArray()
		for i in _trail.size():
			line.append(_trail[i] - position + feet + dir.orthogonal() * sin(i * 0.33) * 2.5)
			inks.append(Color(INK, fade))
			papers.append(Color(PAPER_LOW, fade))
		draw_polyline_colors(line, inks, 18.0)
		draw_polyline_colors(line, papers, 13.0)
		for i in range(4, line.size() - 1, 7):  # перфорация
			var across := (line[i + 1] - line[i - 1]).normalized().orthogonal() * 5.5
			draw_line(line[i] - across, line[i] + across, Color(Color("6b5d42"), fade), 1.6)
	var at := Vector2(0.0, 36.0 - ROLL_R)
	var wide := 9.0 * (0.45 + absf(dir.y))  # катится на зрителя — видна ширина, вбок — торец
	draw_set_transform(Vector2(0.0, 36.0), 0.0, Vector2(1.0, 0.45))
	draw_circle(Vector2.ZERO, ROLL_R + 5.0, Color(INK, 0.4 * fade))
	draw_set_transform(Vector2.ZERO)
	for x: float in [-wide, wide]:
		draw_circle(at + Vector2(x, 0.0), ROLL_R + 3.0, Color(INK, fade))
	draw_circle(at - Vector2(wide, 0.0), ROLL_R, Color(PAPER_LOW, fade))
	draw_rect(Rect2(at - Vector2(wide, ROLL_R), Vector2(wide * 2.0, ROLL_R * 2.0)), Color(PAPER_LOW, fade))
	draw_circle(at + Vector2(wide, 0.0), ROLL_R, Color(PAPER, fade))
	for i in 3:
		draw_arc(at + Vector2(wide, 0.0), 11.0, _turn + i * 2.1, _turn + i * 2.1 + 1.2, 6, Color(PAPER_LOW, fade), 2.0)
	draw_circle(at + Vector2(wide, 0.0), 6.0, Color(Color("86694a"), fade))
	draw_circle(at + Vector2(wide, 0.0), 4.0, Color(INK, fade))


func _draw() -> void:
	if kind == Kind.ROLL:
		_draw_roll()
		return
	if kind == Kind.ZONE:
		return
	draw_line(-dir * 12.0, dir * 6.0, color, 5.0)
	draw_circle(Vector2.ZERO, 4.5, Color.WHITE)


## Коктейль кувыркается в полёте: бокал, зонтик, зелёный отсвет.
func _draw_glass(at: Vector2, turn: float) -> void:
	_body.draw_set_transform(at, turn, Vector2.ONE)
	_body.draw_colored_polygon(
		PackedVector2Array([Vector2(-11, -11), Vector2(11, -11), Vector2(7, 5), Vector2(-7, 5)]), INK
	)
	_body.draw_colored_polygon(
		PackedVector2Array([Vector2(-8, -8.5), Vector2(8, -8.5), Vector2(5, 3), Vector2(-5, 3)]), PoolScript.SHINE
	)
	_body.draw_line(Vector2(0, 3), Vector2(0, 11), INK, 5.0)
	_body.draw_line(Vector2(0, 3), Vector2(0, 11), Color("8a94a8"), 2.0)
	_body.draw_line(Vector2(-6, 12), Vector2(6, 12), INK, 4.5)
	_body.draw_colored_polygon(PackedVector2Array([Vector2(-7, -16), Vector2(13, -19), Vector2(5, -27)]), INK)
	_body.draw_colored_polygon(
		PackedVector2Array([Vector2(-3, -17.5), Vector2(10, -19.5), Vector2(4.5, -24.5)]), Color("b84a68")
	)
	_body.draw_set_transform(Vector2.ZERO)
	FxKit.glow(_body, at, 26.0, Color(PoolScript.SHINE, 0.35))


## Граната Гренадёра — ананас с чекой: летит по дуге и кувыркается, подскакивает, катится и мигает всё чаще.
func _draw_grenade() -> void:
	var t := clampf(elapsed / maxf(fuse, 0.01), 0.0, 1.0)
	var start := from - position if from != Vector2.INF else Vector2.ZERO
	var spot := Vector2.ZERO
	var high := 0.0
	var turn := 0.0
	if t < FLIGHT and from != Vector2.INF:
		var k := t / FLIGHT
		spot = start * (1.0 - k)
		high = 4.0 * k * (1.0 - k) * (70.0 + start.length() * 0.22) + 24.0 * (1.0 - k)
		turn = k * 13.0
	else:
		var k := clampf((t - FLIGHT) / HOP, 0.0, 1.0)
		high = 4.0 * k * (1.0 - k) * 26.0
		var roll := clampf((t - FLIGHT) / (1.0 - FLIGHT), 0.0, 1.0)
		var way := -start.normalized() if from != Vector2.INF else Vector2.RIGHT
		spot = way * 13.0 * (1.0 - pow(1.0 - roll, 2.0))
		turn = 13.0 + 2.2 * (1.0 - pow(1.0 - roll, 2.0))
	var ground := spot + Vector2(0.0, Ground.FEET)
	var small := 1.0 - clampf(high / 260.0, 0.0, 0.5)
	_body.draw_texture_rect(
		FxKit.disc_texture(), Rect2(ground - Vector2(13, 6) * small, Vector2(26, 12) * small), false, Color(INK, 0.45)
	)
	if is_potion:
		_draw_glass(ground - Vector2(0.0, high + 9.0), turn)
		return
	var lamp := 0.5 + 0.5 * sin(t * t * 60.0)
	_body.draw_set_transform(ground - Vector2(0.0, high + 9.0), turn, Vector2.ONE)
	var fruit := Vector2(FRUIT_H * Pineapple.get_width() / Pineapple.get_height(), FRUIT_H)
	_body.draw_texture_rect(Pineapple, Rect2(Vector2(-0.5, -0.62) * fruit, fruit), false)
	_body.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if t > FLIGHT:  # огонёк
		FxKit.glow(_body, ground - Vector2(0.0, high + 9.0), 12.0 + 16.0 * lamp * t, Color(1.0, 0.25, 0.2, 0.75 * lamp))
