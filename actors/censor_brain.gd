extends RefCounted
## Бой с Цензором: что он делает и когда бьёт. Встреч за забег четыре, с каждой он умеет больше (MOVES). Каждый удар
## заранее виден на полу (fx/censor_marks.gd), после промаха он открыт: застрял ножницами — урон по нему больше.
## На половине здоровья приходит в ярость: паузы короче, удары сдвоенные. Рисует его censor_body.gd.
## Все расстояния — по земле и от ступней: на экране земля сжата (fx/ground.gd).

const Ground := preload("res://fx/ground.gd")
const BodyScript := preload("res://actors/censor_body.gd")
const MarksScript := preload("res://fx/censor_marks.gd")
const StolenScript := preload("res://actors/stolen_take.gd")
const PortalScript := preload("res://fx/floor_portal.gd")

const MOVES := {1: ["cut"], 2: ["cut", "hole", "whip"], 3: ["cut", "hole", "whip", "dive"]}
const LAST_MOVES := ["cut", "hole", "whip", "dive", "steal"]
const HERO_FEET := 36.0
const TOUCH := 30.0  # ближе этого он хватает героя сам
const STROLL := Vector2(1.3, 2.0)  # с: сколько крадётся между ударами
const HASTE := 0.62  # во столько раз короче паузы в ярости
const FAR := 330.0  # герой дальше — Цензор прибавляет шаг
const LOST := 620.0  # ещё дальше — догоняет через портал
const NEAR_RISE := 190.0  # и выходит не под ногами, а на таком расстоянии

const AIM_TIME := 1.0
const AIM_LOCK := 0.42  # за столько до рывка линия замирает: пора уходить с неё
const CUT_LONG := 400.0
const CUT_WIDE := 30.0
const CUT_SPEED := 1000.0
const STUCK_TIME := 2.3
const STUCK_DMG := 1.5
const HOLE_TIME := 0.95
const HOLE_AT := 0.34
const HOLES_MAX := 3
const WHIP_WIND := 0.80
const WHIP_LOCK := 0.26
const WHIP_LONG := 330.0
const WHIP_WIDE := 22.0
const WHIP_SPEED := 1500.0
const PULL_TIME := 0.42
const PULL_TO := 74.0
const SNIP_TIME := 0.85
const SNIP_R := 92.0
const DIVE_TIME := 0.62
const CHASE_TIME := 1.0  # столько портал ползёт за героем
const CHASE_LOCK := 0.62  # и столько стоит перед ударом
const CHASE_SPEED := 300.0
const RISE_R := 58.0
const RISE_HIT := 0.24
const RISE_TIME := 0.85
const DAZED := 0.8  # после выхода из-под пола он ещё приходит в себя
const STEAL_TIME := 0.9
const STEAL_AT := 0.62
const STEAL_EVERY := 14.0
const RAGE_TIME := 1.0
const ENTER_TIME := 0.75

var foe  # enemy.gd: здоровье, место, заморозка
var main
var move := "enter"
var t := 0.0
var aim := Vector2.RIGHT  # куда бьёт, по земле
var rage := false
var gait := 0.0
var whip_at := -1.0  # сколько плёнка уже пролетела; меньше нуля — её нет
var portal: PortalScript
var marks: MarksScript
var body: BodyScript

var _moves: Array = []
var _last := ""
var _wait := 1.0
var _full := 0.0
var _again := 0  # сколько ещё раз повторить удар
var _from := Vector2.ZERO
var _gone := 0.0
var _caught := false
var _is_done := false
var _steal_t := 4.0
var _target := Vector2.ZERO
var _is_hunting := true
var _moved := Vector2.INF


func _init(enemy) -> void:
	foe = enemy
	main = enemy.main
	_full = foe.hp
	_moves = MOVES.get(meeting(), LAST_MOVES)
	marks = MarksScript.new()
	marks.main = main
	main.add_child(marks)
	portal = PortalScript.new(main.cassettes.COVERS[main.genre]["cover"], BodyScript.PORTAL)
	portal.add_to_group("fx")
	portal.z_index = -1
	portal.position = feet()
	main.add_child(portal)
	body = BodyScript.new()
	body.brain = self
	foe.add_child(body)


## Какая это встреча с Цензором за забег; в бесконечном режиме он сразу умеет всё.
func meeting() -> int:
	return maxi(1, int(main.take / main.BOSS_EVERY)) if main.run_mode == "campaign" else 4


func feet() -> Vector2:
	return foe.position + Vector2(0.0, foe.h / 2.0)


func hero_feet() -> Vector2:
	return main.player.position + Vector2(0.0, HERO_FEET)


## Под полом: пули и лучи его не достают.
func is_under() -> bool:
	return move == "chase"


## Во сколько раз больнее ему сейчас.
func weakness() -> float:
	return STUCK_DMG if move == "stuck" else 1.0


func tick(delta: float) -> void:
	t += delta
	_steal_t -= delta
	var way := _ground(hero_feet() - feet())
	if move in ["walk", "stuck", "free", "rage", "enter"]:
		foe.flip = way.x < 0.0
	_check_rage()
	match move:
		"enter":
			_enter()
		"walk":
			_walk(way, delta)
		"aim":
			_aim(way)
		"lunge":
			_lunge(delta)
		"stuck":
			if t >= STUCK_TIME * _pace():
				_go("free")
				Sound.play("switch", 0.7)
		"free":
			if t >= 0.32:
				_rest()
		"hole":
			_hole()
		"whip":
			_whip(way, delta)
		"pull":
			_pull()
		"snip":
			_snip()
		"dive":
			portal.open = clampf(t / 0.25, 0.0, 1.0)
			if t >= DIVE_TIME:
				_go("chase")
		"chase":
			_chase(delta)
		"rise":
			_rise()
		"steal":
			_steal()
		"rage":
			if t >= RAGE_TIME:
				_rest(0.2)
	if (
		move != "chase"
		and move != "dive"
		and Ground.far(hero_feet() - feet()) < TOUCH
		and not move in ["enter", "stuck", "free"]
	):
		main.player_died()


## Дубль отмотали назад: все начатые удары отменяются.
func calm() -> void:
	marks.stop()
	whip_at = -1.0
	portal.open = 0.0
	_again = 0
	if move == "chase":
		foe.position = main.player.position + Vector2(0.0, -260.0)
	_rest(1.2)


## Цензор повержен: всё, что он наделал, пропадает.
func stop() -> void:
	marks.stop()
	portal.queue_free()
	main.get_tree().call_group("stolen", "give_back")


func _pace() -> float:
	return HASTE if rage else 1.0


## Направление на экране — в направление по земле.
func _ground(way: Vector2) -> Vector2:
	return Vector2(way.x, way.y / Ground.SQUASH) / Ground.WIDE


func _screen(way: Vector2) -> Vector2:
	return Vector2(way.x, way.y * Ground.SQUASH) * Ground.WIDE


func _go(next: String) -> void:
	move = next
	t = 0.0
	_is_done = false


func _rest(wait: float = -1.0) -> void:
	_go("walk")
	_wait = wait if wait >= 0.0 else randf_range(STROLL.x, STROLL.y) * _pace()


func _check_rage() -> void:
	if rage or foe.hp > _full * 0.5 or not move in ["walk", "stuck", "free"]:
		return
	rage = true
	_go("rage")
	Sound.play("boss", 1.25, -3.0)
	main.vhs.pulse(0.6)
	main.cam.shake(0.4)


func _enter() -> void:
	portal.open = smoothstep(0.0, 0.3, t)
	if t >= ENTER_TIME:
		_go("rise")
		_is_done = true  # первый выход никого не ранит
		Sound.play("dash", 0.7, 4.0)


func _walk(way: Vector2, delta: float) -> void:
	portal.open = maxf(0.0, portal.open - delta * 4.0)
	var far := way.length()
	aim = way / maxf(far, 0.01)
	var fast := 1.0 + 1.6 * smoothstep(FAR * 0.6, FAR, far) + (0.25 if rage else 0.0)
	foe.position += foe.way * foe.speed * fast * delta
	gait += delta * fast
	if t < _wait:
		return
	if far > LOST:
		_start_dive(false)
		return
	_start(_choose(far))


## Чем ударить: линия отреза чаще всего, но один и тот же приём, кроме неё, подряд не идёт.
func _choose(far: float) -> String:
	var fit: Array = []
	for one: String in _moves:
		var suits: bool = one != _last or one == "cut"
		match one:
			"hole":
				suits = suits and marks.holes() < HOLES_MAX and not main.censor_frame.active
			"whip":
				suits = suits and far < WHIP_LONG
			"steal":
				suits = suits and _steal_t <= 0.0 and StolenScript.can_take(main)
			"cut":
				if _last == "cut" and _moves.size() > 1 and randf() < 0.7:
					suits = false
		if suits:
			fit.append(one)
	return "cut" if fit.is_empty() else fit[randi() % fit.size()]


func _start(what: String) -> void:
	_last = what
	match what:
		"cut":
			_again = 1 if rage else 0
			_start_cut()
		"hole":
			_go("hole")
		"whip":
			_go("whip")
			whip_at = -1.0
			_caught = false
			Sound.play("card", 0.7, 3.0)
		"dive":
			_again = 1 if rage else 0
			_start_dive(true)
		"steal":
			_go("steal")
			_steal_t = STEAL_EVERY


# ---------- линия отреза ----------


func _start_cut() -> void:
	_go("aim")
	Sound.play("snip", 0.8)
	marks.show_line("cut", feet(), aim, CUT_LONG, CUT_WIDE)


func _aim(way: Vector2) -> void:
	var long := AIM_TIME * _pace()
	if t < long - AIM_LOCK:
		aim = way.normalized()
	elif not _is_done:
		_is_done = true
		Sound.play("snip", 1.15)
		marks.lock_line()
	marks.move_line(feet(), aim, clampf(t / long, 0.0, 1.0))
	if t >= long:
		_go("lunge")
		_from = feet()
		_gone = 0.0
		_moved = Vector2.INF
		Sound.play("dash", 0.75, 6.0)
		main.cam.shake(0.2)


func _lunge(delta: float) -> void:
	# Прошлый шаг съел предмет или край вырезанного кадра — в него и воткнулся.
	var is_blocked: bool = _moved != Vector2.INF and foe.position.distance_to(_moved) > CUT_SPEED * delta * 0.4
	var before := feet()
	if not is_blocked:
		var step := minf(CUT_SPEED * delta, CUT_LONG - _gone)
		_gone += step
		foe.position += _screen(aim * step)
		_moved = foe.position
	if _reaches(before, feet() + _screen(aim * 46.0), CUT_WIDE):
		main.player_died()
	if not is_blocked and _gone < CUT_LONG:
		return
	marks.cut_line()
	Sound.play("stamp", 1.3)
	main.cam.shake(0.3)
	if _again > 0:
		_again -= 1
		aim = _ground(hero_feet() - feet()).normalized()
		_start_cut()
	else:
		_go("stuck")


## Задел ли героя отрезок на земле шириной wide в каждую сторону.
func _reaches(from: Vector2, to: Vector2, wide: float) -> bool:
	var hero := _ground(hero_feet())
	return hero.distance_to(Geometry2D.get_closest_point_to_segment(hero, _ground(from), _ground(to))) < wide


# ---------- вырезанный кадр ----------


func _hole() -> void:
	foe.flip = hero_feet().x < feet().x
	if not _is_done and t >= HOLE_AT:
		_is_done = true
		Sound.play("snip", 0.9)
		var spot := hero_feet()
		marks.add_hole(spot)
		if rage:  # второй — туда, куда герой бежит
			var ahead: Vector2 = main.player.velocity * 0.75
			marks.add_hole(
				spot + (ahead if ahead.length() > 60.0 else _screen(Vector2.from_angle(randf() * TAU) * 170.0))
			)
	if t >= HOLE_TIME:
		_rest()


# ---------- плёнка-хлыст ----------


func _whip(way: Vector2, delta: float) -> void:
	if t < WHIP_WIND - WHIP_LOCK:
		aim = way.normalized()
		marks.show_line("whip", feet(), aim, WHIP_LONG, WHIP_WIDE)
	marks.move_line(feet(), aim, clampf(t / WHIP_WIND, 0.0, 1.0))
	if t < WHIP_WIND:
		return
	if whip_at < 0.0:
		whip_at = 0.0
		marks.lock_line()
		Sound.play("dash", 1.35, 5.0)
	if _caught:
		return
	whip_at = minf(whip_at + WHIP_SPEED * delta, WHIP_LONG)
	if main.invuln <= 0.0 and _reaches(feet(), feet() + _screen(aim * whip_at), WHIP_WIDE):
		_from = main.player.position
		_go("pull")
		marks.drop_line()
		Sound.play("snip", 0.6)
		main.cam.shake(0.25)
	elif t >= WHIP_WIND + 0.55:
		whip_at = -1.0
		marks.drop_line()
		_rest(1.0 * _pace())


## Поймал: тянет к себе. Героя держит плёнка, стрелять он может.
func _pull() -> void:
	var k := smoothstep(0.0, 1.0, t / PULL_TIME)
	var spot := feet() + _screen(aim * PULL_TO) - Vector2(0.0, HERO_FEET)
	var at := _from.lerp(spot, k) + Vector2(0.0, HERO_FEET)
	main.player.position = main.backdrop.arena_set.obstacles.outside(at, 12.0) - Vector2(0.0, HERO_FEET)
	whip_at = maxf(_ground(hero_feet() - feet()).length(), 1.0)
	if t >= PULL_TIME:
		whip_at = -1.0
		_go("snip")
		marks.show_ring(feet(), SNIP_R, SNIP_TIME)
		Sound.play("gun_aim", 0.8)


## Герой рядом, ножницы раскрыты: из круга надо выбежать.
func _snip() -> void:
	if t < SNIP_TIME:
		return
	if not _is_done:
		_is_done = true
		Sound.play("snip", 0.7, 5.0)
		main.cam.shake(0.3)
		if Ground.far(hero_feet() - feet()) < SNIP_R:
			main.player_died()
	if t >= SNIP_TIME + 0.45:
		_rest()


# ---------- нырок ----------


## under_hero — вырасти под ногами; иначе просто догнать.
func _start_dive(under_hero: bool) -> void:
	_go("dive")
	_is_hunting = under_hero
	portal.position = feet()
	Sound.play("focus_on", 1.2, -3.0)


func _chase(delta: float) -> void:
	if t < 0.22:  # старый портал схлопнулся
		portal.open = 1.0 - t / 0.22
		_target = hero_feet()
		if not _is_hunting:
			_target += _screen(_ground(feet() - hero_feet()).normalized() * NEAR_RISE)
		return
	if portal.position != _target and portal.open <= 0.1:
		portal.position = _target
	var wait := CHASE_TIME * _pace()
	if _is_hunting and t < wait:
		_target = _target.move_toward(hero_feet(), CHASE_SPEED * delta)
		portal.position = _target
	portal.open = 0.55 + 0.05 * sin(t * 30.0) if t < wait else lerpf(0.55, 1.0, clampf((t - wait) / 0.2, 0.0, 1.0))
	if t >= wait and not _is_done:
		_is_done = true
		Sound.play("scan_mark", 0.7, 3.0)
		if _is_hunting:
			marks.show_ring(_target, RISE_R, CHASE_LOCK)
	if t >= wait + CHASE_LOCK:
		foe.position = _target - Vector2(0.0, foe.h / 2.0)
		_go("rise")
		_is_done = not _is_hunting
		Sound.play("dash", 0.7, 6.0)
		Sound.play("snip", 0.8, 3.0)
		main.cam.shake(0.35)


func _rise() -> void:
	if not _is_done and t < RISE_HIT and Ground.far(hero_feet() - feet()) < RISE_R:
		main.player_died()
	portal.open = 1.0 - smoothstep(0.35, 0.6, t)
	if t < RISE_TIME:
		return
	if _again > 0:
		_again -= 1
		_start_dive(true)
	elif t >= RISE_TIME + DAZED * _pace():
		_rest(0.5)


# ---------- кража дубля ----------


func _steal() -> void:
	foe.flip = hero_feet().x < feet().x
	if not _is_done and t >= STEAL_AT:
		_is_done = true
		Sound.play("snip", 0.8)
		Sound.play("glitch", 0.7)
		StolenScript.take(main)
	if t >= STEAL_TIME:
		_rest()
