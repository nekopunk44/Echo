extends RefCounted
## Проверки новых врагов биомов (kind 7–14) и их атак для дымового прогона.

const AttackScript := preload("res://actors/enemy_attack.gd")

var t


func _init(host) -> void:
	t = host


func run() -> void:
	t.main.run_menu.campaign_requested.emit("clerk")
	await t._frames(5)
	for k in range(7, 15):
		await _check_kind(k)
	await _check_hacker_cap()
	await _check_tumbleweed_despawn()
	await _check_grenade_kills()
	t.main._on_menu_requested()


func _check_kind(kind: int) -> void:
	t.main._clear_world()
	t.main.spawn_timer = 999.0
	t.main.wave_timer = 999.0
	t.main.take_time = 0.0  # восемь врагов по 4 с дольше дубля: без сброса дубль закончится посреди проверки
	var e = t.main.spawner.spawn_enemy(kind, t.main.player.position + Vector2(240.0, 0.0))
	t._expect(e != null and e.kind == kind, "враг kind=%d не появился" % kind)
	if e == null:
		return
	t._expect(e.tex != null, "враг kind=%d без спрайта" % kind)
	e.hp = 500.0
	await t._frames(240)
	t._expect(t.main.state == t.main.State.PLAY, "враг kind=%d нарушил ход боя: state=%d" % [kind, t.main.state])


func _check_hacker_cap() -> void:
	t.main._clear_world()
	t.main.spawn_timer = 999.0
	t.main.wave_timer = 999.0
	t.main.take_time = 0.0  # восемь врагов по 4 с дольше дубля: без сброса дубль закончится посреди проверки
	var h = t.main.spawner.spawn_enemy(14, t.main.player.position + Vector2(260.0, 0.0))
	h.hp = 500.0
	for i in 5:
		h._summon_drone()
	t._expect(h.minions.size() == 3, "хакер вызвал %d дронов вместо 3" % h.minions.size())
	for d in h.minions:
		t._expect(is_instance_valid(d) and d.kind == 2, "хакер вызвал не дрона")


func _check_tumbleweed_despawn() -> void:
	t.main._clear_world()
	t.main.spawn_timer = 999.0
	t.main.wave_timer = 999.0
	t.main.take_time = 0.0  # восемь врагов по 4 с дольше дубля: без сброса дубль закончится посреди проверки
	var kills_before: int = t.main.kills
	var tw = t.main.spawner.spawn_enemy(12, t.main.player.position + Vector2(1100.0, 0.0))
	tw.hp = 500.0
	tw.dash_dir = Vector2.RIGHT
	tw.life_t = 7.95
	await t._frames(15)
	t._expect(not is_instance_valid(tw), "перекати-поле не исчезло через 8 с вдалеке")
	t._expect(t.main.kills == kills_before, "исчезнувшее перекати-поле засчиталось в убийства")


func _check_grenade_kills() -> void:
	t.main._clear_world()
	t.main.spawn_timer = 999.0
	t.main.wave_timer = 999.0
	t.main.take_time = 0.0  # восемь врагов по 4 с дольше дубля: без сброса дубль закончится посреди проверки
	t.main.invuln = 0.0
	t.main.armor_charges = 0
	t.main.rewind_tokens = 0
	var g = t.main.spawner.spawn_enemy(9, t.main.player.position + Vector2(300.0, 0.0))
	g.hp = 500.0
	g.action_cd = 0.02
	var hero_pos: Vector2 = t.main.player.position
	var saw_zone := false
	for i in 120:
		await t.get_tree().physics_frame
		if t.main.state == t.main.State.PICK:
			t._pick()
			continue
		if t.main.state != t.main.State.PLAY:
			break
		t.main.player.position = hero_pos
		t.main.invuln = 0.0
		t.main.armor_charges = 0
		for fx in t.get_tree().get_nodes_in_group("fx"):
			if fx.get_script() == AttackScript and fx.kind == AttackScript.Kind.ZONE:
				saw_zone = true
	t._expect(saw_zone, "гренадёр не бросил гранату")
	t._expect(
		t.main.state == t.main.State.DEAD or t.main.state == t.main.State.LAST_CHANCE,
		"граната без неуязвимости не убила героя: state=%d" % t.main.state
	)
