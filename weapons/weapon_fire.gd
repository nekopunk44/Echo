extends RefCounted
## Выстрелы оружия: каждое оружие выпускает свои снаряды и эффекты и возвращает направление атаки
## (ZERO — целей нет). Перезарядки, урон и уровни считает main.tick_weapons, здесь — только сам выстрел.

const BoomerangScript := preload("res://weapons/boomerang.gd")
const SwingScript := preload("res://weapons/swing_fx.gd")
const PulseScript := preload("res://weapons/pulse_fx.gd")
const BeamScript := preload("res://weapons/beam.gd")
const FlashFxScript := preload("res://weapons/flash_fx.gd")
const PopKernelScript := preload("res://weapons/popkernel.gd")
const TagShotScript := preload("res://weapons/tagshot.gd")

var main


## Ближайшие живые враги: [[расстояние, враг], ...] по возрастанию.
func nearest_enemies(pos: Vector2, max_dist: float, count: int) -> Array:
	var arr: Array = []
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		var d: float = pos.distance_to(e.position)
		if d <= max_dist:
			arr.append([d, e])
	arr.sort_custom(func(a, b): return a[0] < b[0])
	return arr.slice(0, count)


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


func fire_bat(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var radius: float = float(prm["radius"]) * size
	var near := nearest_enemies(actor.position, radius * 1.4, 1)
	if near.is_empty():
		return Vector2.ZERO
	var dir: Vector2 = (near[0][1].position - actor.position).normalized()
	var arc: float = prm["arc"]
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		var v: Vector2 = e.position - actor.position
		if v.length() > radius + e.hit_r * 0.5:
			continue
		if arc < 359.0 and absf(angle_difference(dir.angle(), v.angle())) > deg_to_rad(arc) / 2.0:
			continue
		e.hit(dmg, source)
		if not e.dead and e.kind != 6:
			e.position += v.normalized() * 36.0  # отбрасывание
	var col := Color("fff44f") if source == "main.player" else Color("00f0ff")
	var fx := SwingScript.new()
	fx.position = actor.position
	fx.dir_angle = dir.angle()
	fx.radius = radius
	fx.arc_deg = arc
	fx.color = col
	main.add_child(fx)
	if prm.has("boom_r"):  # Монтаж «Хоум-ран»: ослепляющий взрыв в точке удара
		var c: Vector2 = actor.position + dir * radius * 0.7
		var boom_r: float = float(prm["boom_r"]) * size
		var k: float = dmg / float(prm["dmg"])
		for e in main.get_tree().get_nodes_in_group("enemies"):
			if not e.dead and c.distance_to(e.position) <= boom_r + e.hit_r * 0.5:
				e.blind(float(prm["blind"]), float(prm["hit"]) * k, source)
		var bfx := PulseScript.new()
		bfx.position = c
		bfx.radius = boom_r
		bfx.color = Color("ffffff")
		bfx.bars = false
		bfx.life = 0.4
		main.add_child(bfx)
	return dir


func fire_remote(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var radius: float = float(prm["radius"]) * size
	var near := nearest_enemies(actor.position, radius * 1.1, 1)
	if near.is_empty():
		return Vector2.ZERO
	var dir: Vector2 = (near[0][1].position - actor.position).normalized()
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		if actor.position.distance_to(e.position) > radius + e.hit_r * 0.3:
			continue
		e.hit(dmg, source)
		e.freeze(float(prm["freeze"]))
	var fx := PulseScript.new()
	fx.position = actor.position
	fx.radius = radius
	fx.color = Color("fff44f") if source == "main.player" else Color("00f0ff")
	main.add_child(fx)
	return dir


func fire_flash(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float) -> Vector2:
	var radius: float = float(prm["radius"]) * size
	var near := nearest_enemies(actor.position, radius, 1)
	if near.is_empty():
		return Vector2.ZERO
	var dir: Vector2 = (near[0][1].position - actor.position).normalized()
	var arc: float = prm["arc"]
	var k: float = dmg / float(prm["dmg"])
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		var v: Vector2 = e.position - actor.position
		if v.length() > radius + e.hit_r * 0.5:
			continue
		if arc < 359.0 and absf(angle_difference(dir.angle(), v.angle())) > deg_to_rad(arc) / 2.0:
			continue
		e.hit(dmg, source)
		e.blind(float(prm["blind"]), float(prm["hit"]) * k, source)
	var fx := FlashFxScript.new()
	fx.position = actor.position
	fx.dir_angle = dir.angle()
	fx.radius = radius
	fx.arc_deg = arc
	fx.color = Color("fff44f") if source == "main.player" else Color("00f0ff")
	main.add_child(fx)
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
	b.position = actor.position
	main.add_child(b)
	return dir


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
	var near := nearest_enemies(actor.position, 520.0, 1)
	if near.is_empty():
		return Vector2.ZERO
	var dir1: Vector2 = (near[0][1].position - actor.position).normalized()
	var n := int(prm["count"])
	for i in n:
		var spread := (float(i) - (n - 1) / 2.0) * 0.16  # веером; при чётном числе зёрен ни одно не улетает мимо
		var k := PopKernelScript.new()
		k.position = actor.position
		k.main = main
		k.source = source
		k.vel = dir1.rotated(spread) * 520.0
		k.damage = dmg
		k.radius = float(prm["radius"]) * size
		main.add_child(k)
	return dir1


func fire_pricetags(prm: Dictionary, actor: Node2D, source: String, dmg: float, size: float, lo) -> Vector2:
	var near := nearest_enemies(actor.position, 520.0, int(prm["count"]))
	if near.is_empty():
		return Vector2.ZERO
	for item in near:
		var t := TagShotScript.new()
		t.position = actor.position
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
