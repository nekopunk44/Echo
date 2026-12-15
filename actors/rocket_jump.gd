extends RefCounted
## Прыжок Ракетчика (kind 20): присел, дёрнул рычаг и взлетел на двух огнетушителях. На полу круг — там он и упадёт:
## круг замер в миг взлёта, поэтому от него можно отбежать. В воздухе его не достать, зато после падения огнетушители
## пусты, он стоит и стучит по ним кулаком. Ослеплённый в полёте просто падает, убитый на замахе не взлетает.

const AttackScript := preload("res://actors/enemy_attack.gd")
const WaveScript := preload("res://fx/ground_wave.gd")

const CD := 3.4
const CROUCH := 0.62  # присел: из сопел уже идёт пена
const FLY := 1.0
const RISE := 165.0
const RADIUS := 56.0
const REST := 1.3
const REACH := Vector2(80.0, 400.0)
const LEAD := 0.3  # с: целит чуть вперёд по ходу героя
const DROP := 520.0  # px/с: ослеплённый падает
const LIMIT := 2  # столько взлетают разом: от пяти кругов на полу было бы не увернуться
const WAIT := 0.5
const FOAM := Color("dfe4ee")


## Прошло delta секунд. В воздухе никого не касается (true).
static func tick(e: Node2D, dist: float, delta: float) -> bool:
	e.rest_t = maxf(0.0, e.rest_t - delta)
	e.action_cd -= delta
	if e.dashing:
		_fly(e, delta)
		return true
	if e.aim_t > 0.0:
		e.aim_t = maxf(0.0, e.aim_t - delta)
		if e.aim_t <= 0.0:
			_take_off(e, dist)
		return false
	if e.rest_t > 0.0:
		return false
	e.position += e.way * e.speed * delta
	if e.action_cd <= 0.0 and dist > REACH.x and dist < REACH.y:
		if _flying(e) < LIMIT:
			e.aim_t = CROUCH
		else:
			e.action_cd = WAIT
	return false


## Ослеплён: мотор заглох. Упал — дальше бредёт, как все.
static func stall(e: Node2D, delta: float) -> void:
	if e.high <= 0.0:
		return
	e.high = maxf(0.0, e.high - DROP * delta)
	if e.high <= 0.0:
		e.dashing = false
		e.rest_t = REST


static func _flying(e: Node2D) -> int:
	var count := 0
	for other in e.get_tree().get_nodes_in_group("enemies"):
		if other.kind == e.kind and not other.dead and (other.dashing or other.aim_t > 0.0):
			count += 1
	return count


static func _take_off(e: Node2D, dist: float) -> void:
	var main = e.main
	var feet := Vector2(0.0, e.h / 2.0 - 6.0)
	var goal: Vector2 = e.target.position + e.target.velocity * LEAD
	goal = main.backdrop.arena_set.obstacles.outside(goal + feet, e.BODY) - feet  # не на крышу будки
	e.leap = [e.position, goal]
	e.dash_dir = (goal - e.position).normalized()
	e.dashing = true
	e.phase_t = FLY
	e.threw = true
	e.action_cd = CD
	var mark := AttackScript.new()
	mark.kind = AttackScript.Kind.ZONE
	mark.main = main
	mark.position = goal
	mark.radius = RADIUS
	mark.fuse = FLY
	mark.color = Color("ffb04a")
	mark.fighter = e
	mark.boom_sound = "stamp"
	main.add_child(mark)
	_puff(e)
	if e._is_audible(dist):
		Sound.play("jet")


static func _fly(e: Node2D, delta: float) -> void:
	e.phase_t = maxf(0.0, e.phase_t - delta)
	var k: float = 1.0 - e.phase_t / FLY
	var from: Vector2 = e.leap[0]
	e.position = from.lerp(e.leap[1], smoothstep(0.0, 0.92, k))
	e.high = RISE * (1.0 - pow(absf(2.0 * k - 1.0), 2.6))  # взмыл, повисел, рухнул
	if e.phase_t <= 0.0:
		e.high = 0.0
		e.dashing = false
		e.rest_t = REST
		_puff(e)


## Пена из сопел бьёт в пол.
static func _puff(e: Node2D) -> void:
	var wave := WaveScript.new()
	wave.position = e.position
	wave.radius = 74.0
	wave.color = FOAM
	wave.life = 0.35
	e.main.add_child(wave)
