extends RefCounted
## Выстрелы оружия: каждое оружие выпускает свои снаряды и эффекты и возвращает направление атаки
## (ZERO — целей нет). Перезарядки, урон и уровни считает main.tick_weapons, здесь — только сам выстрел.

const BoomerangScript := preload("res://weapons/boomerang.gd")
const SwingScript := preload("res://weapons/swing_fx.gd")
const KnockScript := preload("res://fx/knock_fx.gd")
const HomerunScript := preload("res://weapons/homerun_fx.gd")
const PauseFxScript := preload("res://weapons/pause_fx.gd")
const BeamScript := preload("res://weapons/beam.gd")
const FlashFxScript := preload("res://weapons/flash_fx.gd")
const PhotoCardScript := preload("res://weapons/photo_card.gd")
const PopPuffScript := preload("res://weapons/pop_puff.gd")
const PopKernelScript := preload("res://weapons/popkernel.gd")
const TagShotScript := preload("res://weapons/tagshot.gd")
const GainFx := preload("res://fx/gain_fx.gd")
const LeftHand := preload("res://actors/left_hand.gd")
const Ground := preload("res://fx/ground.gd")

const KNOCK := 36.0  # на сколько бита отбрасывает
const SWING_DELAY := 0.045  # с: на столько рисованный удар Искры начинается позже выстрела

const GAIN_TIME := 0.5

var main


## Ближайшие живые враги: [[расстояние, враг], ...] по возрастанию. on_ground — мерить овалом на земле, как бьёт
## само оружие.
func nearest_enemies(pos: Vector2, max_dist: float, count: int, on_ground: bool = false) -> Array:
	var found: Array = []
	var gaps := PackedFloat32Array()
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if e.dead or e.is_under():
			continue
		var way: Vector2 = e.position - pos
		var d := Ground.far(way) if on_ground else way.length()
		if d <= max_dist:
			found.append(e)
			gaps.append(d)
	# Нужны один-пять ближайших: выбрать их проходами в разы быстрее, чем сортировать всю толпу.
	var near: Array = []
	for k in mini(count, found.size()):
		var best := 0
		for i in range(1, gaps.size()):
			if gaps[i] < gaps[best]:
				best = i
		near.append([gaps[best], found[best]])
		gaps[best] = INF
	return near


func fire_cassette(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var n := int(prm["count"])
	var near := nearest_enemies(actor.position, 600.0, n)
	if near.is_empty():
		return Vector2.ZERO
	var dir1: Vector2 = (near[0][1].position - actor.position).normalized()
	var dirs: Array = []
	for i in n:
		if i < near.size():
			dirs.append((near[i][1].position - actor.position).normalized())
		else:  # врагов меньше, чем кассет: лишние летят веером
			dirs.append(dir1.rotated(0.45 * float(i - near.size() + 1) * (1.0 if i % 2 == 1 else -1.0)))
	for d in dirs:
		var b := BoomerangScript.new()
		b.position = actor.position
		b.owner_node = actor
		b.source = source
		b.dir = d
		b.damage = dmg
		b.size_mult = size
		b.pierce = int(prm["pierce"])
		b.ret_mult = float(prm["ret"])
		b.pull_r = float(prm.get("pull_r", 0.0)) * size
		b.pull = float(prm.get("pull", 0.0))
		main.add_child(b)
	return dir1


## Удар по воздуху: след и свист, урона нет.
func wave_bat(actor: Node2D, angle: float) -> void:
	var fx := SwingScript.new()
	fx.position = actor.position
	fx.dir_angle = angle
	fx.radius = 78.0
	fx.arc_deg = 100.0
	_ride_swing(fx, actor)
	fx.side = _bat_side(Vector2.from_angle(angle))
	main.add_child(fx)
	Sound.play("shot_bat", 1.25, -6.0)


## След подгоняется под того, кто бьёт: у Искры ждёт, пока бита пойдёт, и на полу остаются следы её роликов.
func _ride_swing(fx: Node2D, actor: Node2D) -> void:
	if actor.sprite.is_batter():
		fx.delay = SWING_DELAY
		fx.skates = true
	elif actor.sprite.left.owns("bat"):  # остальные бьют левой: след идёт в другую сторону
		fx.side = -fx.side


## Бьёт правша: след идёт справа налево от героя, а если рисунок отражён — наоборот.
func _bat_side(dir: Vector2) -> float:
	return 1.0 if dir.x < 0.0 else -1.0


func fire_bat(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var radius: float = float(prm["radius"]) * size
	var near := nearest_enemies(actor.position, radius * 1.4, 1, true)
	if near.is_empty():
		return Vector2.ZERO
	var dir: Vector2 = (near[0][1].position - actor.position).normalized()
	var arc: float = prm["arc"]
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		var v: Vector2 = e.position - actor.position
		if Ground.far(v) > radius + e.hit_r * 0.5:
			continue
		if arc < 359.0 and absf(angle_difference(Ground.angle(dir), Ground.angle(v))) > deg_to_rad(arc) / 2.0:
			continue
		e.hit(dmg, source)
		main.hit_fx.add_pow(
			e.position - v.normalized() * e.hit_r * 0.6,
			34.0,
			source,
			SWING_DELAY + 0.02 if actor.sprite.is_batter() else 0.0
		)
		if not e.dead and e.kind != 6:
			e.shove += v.normalized() * KNOCK
			if KnockScript.alive >= KnockScript.CROWDED:
				continue
			var knock := KnockScript.new()
			knock.position = e.position
			knock.way = v.normalized()
			knock.far = KNOCK
			knock.tall = e.h
			main.add_child(knock)
	var fx := SwingScript.new()
	fx.position = actor.position
	fx.dir_angle = dir.angle()
	fx.radius = radius
	fx.arc_deg = arc
	fx.side = _bat_side(dir)
	if source == "ghost":
		fx.core = Color("a8f8ff")
		fx.color = Color("ff4aa0")
	if prm.has("boom_r"):  # усиленная бита — золотая и шире
		fx.core = Color("fff6c8")
		fx.color = Color("ffb01e") if source == "player" else Color("ff4aa0")
		fx.thick = 1.35
	_ride_swing(fx, actor)
	main.add_child(fx)
	if prm.has("boom_r"):  # Монтаж «Хоум-ран»: ослепляющий взрыв в точке удара
		var c: Vector2 = actor.position + dir * radius * 0.7
		var boom_r: float = float(prm["boom_r"]) * size
		var k: float = dmg / float(prm["dmg"])
		for e in main.get_tree().get_nodes_in_group("enemies"):
			if not e.dead and Ground.far(e.position - c) <= boom_r + e.hit_r * 0.5:
				e.blind(float(prm["blind"]), float(prm["hit"]) * k, source)
		var party := HomerunScript.new()
		party.position = c
		party.radius = boom_r
		party.way = dir
		party.batter = actor.position - c
		party.delay = fx.delay
		main.add_child(party)
	return dir


func fire_remote(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var radius: float = float(prm["radius"]) * size
	var near := nearest_enemies(actor.position, radius * 1.1, 1, true)
	if near.is_empty():
		return Vector2.ZERO
	var dir: Vector2 = (near[0][1].position - actor.position).normalized()
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		if Ground.far(e.position - actor.position) > radius + e.hit_r * 0.3:
			continue
		e.hit(dmg, source)
		e.freeze(float(prm["freeze"]))
	var fx := PauseFxScript.new()
	fx.position = actor.position
	fx.bearer = actor
	fx.radius = radius
	fx.color = Color("fff44f") if source == "player" else Color("00f0ff")
	if prm.has("bdmg"):
		fx.held = "stopframe"
	main.add_child(fx)
	return dir


## Кронид нажал на паузу впустую: слабая волна вокруг него, никого не трогает. Видно, что кнопка сработала.
func click_remote(actor: Node2D) -> void:
	var fx := PauseFxScript.new()
	fx.position = actor.position
	fx.bearer = actor
	fx.radius = 92.0
	fx.strength = 0.45
	main.add_child(fx)
	Sound.play("shot_remote", 1.25, -8.0)


## Новое оружие: герой поднимает его над головой. Стоя он на это время придерживает своё, иначе жеста не увидеть.
func show_gain(actor: Node2D, id: String) -> void:
	actor.sprite.gain(id)
	if actor.velocity.length() < 20.0:
		actor.facing_target = 1.1  # к зрителю
		actor.aim_hold = GAIN_TIME
		for own: String in actor.cds:
			if main._manual_weapon(own):
				actor.cds[own] = maxf(actor.cds[own], GAIN_TIME)
	var fx := GainFx.new()
	fx.bearer = actor
	fx.id = id
	fx.position = actor.position
	main.add_child(fx)


## Оружие левой руки: перед выстрелом герой его поднимает; рука занята — выстрел ждёт, но не дольше LeftHand.WAIT.
## left — сколько осталось до перезарядки; возвращает, ждать ли ещё.
func left_waits(actor: Node2D, id: String, prm: Dictionary, size: float, left: float) -> bool:
	if not actor.sprite.left.owns(id) or left > LeftHand.RAISE_TIME or actor.sprite.throws(id):
		return false
	if left <= 0.0:
		return not actor.sprite.can_aim() and left > -LeftHand.WAIT
	if actor.sprite.can_aim():
		var is_far := LeftHand.REACH.has(id)
		var reach: float = LeftHand.REACH[id] if is_far else float(prm.get("radius", prm.get("len", 0.0))) * size
		var near := nearest_enemies(actor.position, reach, 1, not is_far)
		if not near.is_empty():
			actor.raise_left(id, near[0][1].position - actor.position)
	return false


func fire_flash(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var radius: float = float(prm["radius"]) * size
	var near := nearest_enemies(actor.position, radius, 1, true)
	if near.is_empty():
		return Vector2.ZERO
	var dir: Vector2 = (near[0][1].position - actor.position).normalized()
	var arc: float = prm["arc"]
	var k: float = dmg / float(prm["dmg"])
	var caught: Array = []
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		var v: Vector2 = e.position - actor.position
		if Ground.far(v) > radius + e.hit_r * 0.5:
			continue
		if arc < 359.0 and absf(angle_difference(Ground.angle(dir), Ground.angle(v))) > deg_to_rad(arc) / 2.0:
			continue
		caught.append(e)
		e.hit(dmg, source)
		e.blind(float(prm["blind"]), float(prm["hit"]) * k, source)
	var fx := FlashFxScript.new()
	fx.position = actor.position
	fx.dir_angle = dir.angle()
	fx.radius = radius
	fx.arc_deg = arc
	fx.color = Color("fff44f") if source == "player" else Color("00f0ff")
	fx.burn = (1.0 if source == "player" else 0.4) * (0.6 if arc >= 359.0 else 1.0)  # белый круг на весь экран режет глаз
	fx.bearer = actor
	fx.caught = caught
	main.add_child(fx)
	if source == "player":  # карточка одна за выстрел; копии снимают без печати
		var card := PhotoCardScript.new()
		card.position = actor.position
		card.kind = near[0][1].kind
		card.start = dir * FlashFxScript.REACH + Vector2(0, 8)
		var aside := dir.orthogonal() if dir.orthogonal().y > 0.0 else -dir.orthogonal()
		card.goal = (aside * randf_range(58.0, 84.0) + dir * 30.0) * Vector2(1.0, Ground.SQUASH) + Vector2(0, 34)
		main.add_child(card)
	return dir


## Монтаж «Стоп-кадр»: волна паузы пульта, затем луч сжигает замороженных.
func fire_stopframe(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var dir := fire_remote(prm, actor, source, dmg, size)
	if dir == Vector2.ZERO:
		return Vector2.ZERO
	var k: float = dmg / float(prm["dmg"])
	var b := BeamScript.new()
	b.owner_node = actor
	b.main = main
	b.source = source
	b.dir = dir
	b.damage = float(prm["bdmg"]) * k
	b.length = float(prm["len"]) * size
	b.width = float(prm["w"]) * size
	b.duration = float(prm["dur"])
	b.ramp = float(prm["ramp"])
	b.held = "stopframe"
	b.position = actor.position
	main.add_child(b)
	return dir


## Огонь зажат, а светить не в кого: герой с фонарём обшаривает темноту. Возвращает луч — его гасят, когда нашёлся враг.
func search_lamp(actor: Node2D, prm: Dictionary, size: float) -> Node2D:
	var b := BeamScript.new()
	b.owner_node = actor
	b.main = main
	b.is_search = true
	b.held = actor._manual_weapon_id(main.loadout)
	b.dir = Vector2.from_angle(actor.facing)
	b.length = float(prm["len"]) * size
	b.width = float(prm["w"]) * size
	b.duration = INF
	b.position = actor.position
	main.add_child(b)
	Sound.play("shot_flashlight", 1.2, -8.0)
	return b


func fire_flashlight(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var length: float = float(prm["len"]) * size
	var near := nearest_enemies(actor.position, length, 1)
	if near.is_empty():
		return Vector2.ZERO
	var b := BeamScript.new()
	b.owner_node = actor
	b.main = main
	b.source = source
	b.dir = (near[0][1].position - actor.position).normalized()
	b.damage = dmg
	b.length = length
	b.width = float(prm["w"]) * size
	b.duration = float(prm["dur"])
	b.ramp = float(prm["ramp"])
	b.position = actor.position
	main.add_child(b)
	return b.dir


func fire_popgun(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var near := nearest_enemies(actor.position, LeftHand.REACH["popgun"], 1)
	if near.is_empty():
		return Vector2.ZERO
	var dir1: Vector2 = (near[0][1].position - actor.position).normalized()
	var n := int(prm["count"])
	var puff := PopPuffScript.new()
	puff.position = actor.position
	puff.bearer = actor
	puff.way = dir1
	if source == "ghost":
		puff.color = Color("7af0ff")
	main.add_child(puff)
	for i in n:
		var spread := (float(i) - (n - 1) / 2.0) * 0.16  # веером; при чётном числе зёрен ни одно не улетает мимо
		var k := PopKernelScript.new()
		k.position = actor.position
		k.bearer = actor
		k.main = main
		k.source = source
		k.vel = dir1.rotated(spread) * 520.0
		k.damage = dmg
		k.radius = float(prm["radius"]) * size
		main.add_child(k)
	return dir1


func fire_pricetags(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float, lo) -> Vector2:
	var near := nearest_enemies(actor.position, LeftHand.REACH["pricetags"], int(prm["count"]))
	if near.is_empty():
		return Vector2.ZERO
	for item in near:
		var t := TagShotScript.new()
		t.position = actor.position
		t.bearer = actor
		t.main = main
		t.target = item[1]
		t.source = source
		t.damage = dmg
		t.mark_dur = float(prm["dur"]) * lo.mult("mark_time")
		t.mark_mult = float(prm["mult"])
		t.boom_r = float(prm["boom_r"]) * size
		t.boom_dmg = float(prm["boom_dmg"]) * lo.mult("damage") * main._dmg_scale(source)
		t.pop_r = float(prm.get("pop_r", 0.0)) * size
		t.pop_dmg = float(prm.get("pop_dmg", 0.0)) * lo.mult("damage") * main._dmg_scale(source)
		main.add_child(t)
	return (near[0][1].position - actor.position).normalized()
