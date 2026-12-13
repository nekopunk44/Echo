extends RefCounted
## Проверки новых врагов биомов (kind 7–14) и их атак для дымового прогона.

const AttackScript := preload("res://actors/enemy_attack.gd")
const CrowdScript := preload("res://actors/crowd.gd")
const CrowdCells := preload("res://actors/crowd_cells.gd")
const Boom := preload("res://fx/boom.gd")
const Motion := preload("res://actors/foe_motion.gd")
const FoeFall := preload("res://fx/foe_fall.gd")

var t


func _init(host) -> void:
	t = host


func run() -> void:
	t.main.run_menu.campaign_requested.emit("clerk")
	await t._frames(5)
	for k in range(7, 15):
		await _check_kind(k)
	await _check_crowd()
	await _check_mess()
	_check_films()
	await _check_drawn()
	await _check_hacker_cap()
	await _check_tumbleweed_despawn()
	await _check_grenade_kills()
	await _check_censor_frame()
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
	t._expect(CrowdCells.ENEMIES.has(kind), "врага kind=%d нет на листе толпы" % kind)
	e.hp = 500.0
	await t._frames(240)
	t._expect(t.main.state == t.main.State.PLAY, "враг kind=%d нарушил ход боя: state=%d" % [kind, t.main.state])


## Листы врагов: у каждого движения есть все кадры, и они внутри листа.
func _check_films() -> void:
	for biome: String in Motion.FILMS:
		var film: GDScript = Motion.film_of(biome)
		var sheet: Texture2D = load("res://assets/crowd/foes_%s.webp" % biome)
		var bounds := Rect2(Vector2.ZERO, sheet.get_size())
		for cell: Array in film.CELLS:
			t._expect(bounds.encloses(Rect2(cell[0], cell[1], cell[2], cell[3])), "враги %s: кадр вне листа" % biome)
		var next := 0
		for foe: String in film.ROWS:
			for row: String in film.ROWS[foe]:
				var place: Array = film.ROWS[foe][row]
				t._expect(place[0] == next, "враги %s: ряд %s у %s сбился" % [biome, row, foe])
				next += place[1] * (2 if row == "fall" else 5)
			for row: String in ["walk", "raise", "chop", "hurt", "fall"]:
				t._expect(film.ROWS[foe].has(row), "у врага %s нет движения %s" % [foe, row])
		t._expect(next == film.CELLS.size(), "враги %s: кадров %d вместо %d" % [biome, film.CELLS.size(), next])


## Нарисованный враг замахивается рядом с героем, пугается попадания, а убитый падает.
func _check_drawn() -> void:
	var main = t.main
	var was: int = main.genre
	for genre in main.BIOMES.size():
		var film: GDScript = Motion.film_of(main.BIOMES[genre])
		main.genre = genre
		main.backdrop.set_genre(genre)
		for kind: int in Motion.NAMES:
			if Motion.is_in(film, kind):
				await _check_foe(kind)
	main.invuln = 0.0
	main.genre = was
	main.backdrop.set_genre(was)


func _check_foe(kind: int) -> void:
	var main = t.main
	main._clear_world()
	main.spawn_timer = 999.0
	main.wave_timer = 999.0
	main.take_time = 0.0
	main.invuln = 99.0
	await t._frames(2)
	t._expect(main.crowd.is_drawn(kind), "у врага kind=%d нет кадров в его фильме" % kind)
	var enemy = main.spawner.spawn_enemy(kind, main.player.position + Vector2(-330.0, 0.0))
	enemy.hp = 1000.0
	enemy.speed = 0.0
	await t._frames(6)
	t._expect(enemy.pose == "", "враг kind=%d замахнулся издалека" % kind)
	enemy.hit(1.0, "player")
	await t._frames(2)
	t._expect(enemy.pose == "hurt", "враг kind=%d не испугался попадания" % kind)
	enemy.position = main.player.position + Vector2(-90.0, 0.0)
	# Гренадёр и Скелет замахиваются не от близости, а перед броском и выстрелом.
	enemy.action_cd = 0.45 if kind == 9 else 0.1
	await t._frames(24)
	t._expect(enemy.pose in ["raise", "chop"], "враг kind=%d рядом, а не замахнулся" % kind)
	t._expect(enemy.side > 0, "враг kind=%d смотрит не на героя: ракурс %d" % [kind, enemy.side])
	if kind == 9:
		await t._frames(12)
		t._expect(enemy.pose == "chop", "Гренадёр бросил ананас без броска")
	enemy.hit(1e6, "player")
	await t._frames(2)
	t._expect(FoeFall.alive == 1, "убитый kind=%d не упал" % kind)
	await t._frames(90)
	t._expect(FoeFall.alive == 0, "упавший kind=%d не растаял" % kind)


## Каша из взрывов: сколько бы копий ни стреляло, рисуется не больше предела, а урон получают все.
func _check_mess() -> void:
	t.main._clear_world()
	await t._frames(2)
	var spot: Vector2 = t.main.player.position + Vector2(900.0, 0.0)
	var enemy = t.main.spawner.spawn_enemy(0, spot)
	enemy.hp = 1000.0
	enemy.speed = 0.0
	for i in 60:
		t.main.explode_at(spot, 60.0, 1.0, "ghost" if i % 2 else "player", Boom.Kind.POPCORN)
	t._expect(Boom.alive <= t.main.BOOMS_MAX, "взрывов на экране %d" % Boom.alive)
	t._expect(enemy.hp <= 940.0, "в каше потерялся урон: осталось %.1f" % enemy.hp)
	enemy.queue_free()
	await t._frames(150)
	t._expect(Boom.alive == 0, "взрывы не погасли: %d" % Boom.alive)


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


## Время дубля вышло, Цензор жив: кадр сжимается рывками, Цензор стоит в нём, новых врагов нет,
## за рамкой — гибель, а смерть Цензора убирает полосы и закрывает дубль.
func _check_censor_frame() -> void:
	var main = t.main
	main.restart_run()
	await t._frames(5)
	main._clear_world()
	main.take = main.BOSS_EVERY
	var boss = main.spawner.spawn_enemy(6, main.player.position + Vector2(3000.0, 0.0))
	boss.hp = 1e6
	main.take_time = main.ROUND_TIME
	main.spawn_timer = 0.5
	await t._frames(3)
	var frame = main.censor_frame
	t._expect(frame.active and frame.visible, "время вышло, Цензор жив, а кадр не сжимается")
	t._expect(frame.contains(boss.position), "Цензор остался за рамкой")
	await t._frames(60)
	t._expect(t.get_tree().get_nodes_in_group("enemies").size() == 1, "в сжатом кадре появились новые враги")
	var full: Vector2 = frame.size_now()
	main.take_time = main.ROUND_TIME + frame.STEP_EVERY * (frame.STEPS + 1)
	main.player.position = frame.center + Vector2(0.0, 150.0)
	await t._frames(3)
	t._expect(full == frame.START and frame.size_now() == frame.FINISH, "рамка не сжалась: %s" % frame.size_now())
	t._expect(frame.contains(boss.position), "рамка сжалась, а Цензор за ней")
	t._expect(main.state == main.State.PLAY, "герой внутри рамки погиб: state=%d" % main.state)
	boss.hit(1e9, "player")
	await t._frames(3)
	t._expect(not frame.active, "Цензор погиб, а рамка осталась")
	t._expect(main.state == main.State.PLAY, "дубль закрылся, не дав Цензору уйти")
	await t._frames(100)
	t._expect(main.state == main.State.BANKING, "Цензор погиб в сжатом кадре, а дубль не закрылся")
	await _check_out_of_frame()


## Герой за рамкой погибает, даже если рядом никого нет.
func _check_out_of_frame() -> void:
	var main = t.main
	main.restart_run()
	await t._frames(5)
	main._clear_world()
	main.take = main.BOSS_EVERY
	var boss = main.spawner.spawn_enemy(6, main.player.position + Vector2(0.0, -500.0))
	boss.hp = 1e6
	main.take_time = main.ROUND_TIME
	await t._frames(3)
	main.player.position = main.censor_frame.center + Vector2(main.censor_frame.START.x, 0.0)
	main.armor_charges = 0
	main.invuln = 0.0
	await t.get_tree().physics_frame
	await t.get_tree().physics_frame
	t._expect(main.state == main.State.DEAD, "герой вышел за рамку и не погиб: state=%d" % main.state)


## Толпа рисуется общей сеткой: в ней ровно те, кто в кадре, а убранных нет.
func _check_crowd() -> void:
	var main = t.main
	main._clear_world()
	main.spawn_timer = 999.0
	main.wave_timer = 999.0
	main.take_time = 0.0
	await t._frames(2)
	var hero: Vector2 = main.player.position
	for kind in 15:
		main.spawner.spawn_enemy(kind, hero + Vector2(-300.0 + kind * 40.0, 300.0)).hp = 500.0
	main.spawner.spawn_enemy(0, hero + Vector2(4000.0, 0.0))
	main._drop(hero + Vector2(0.0, -300.0), 1)
	await t._frames(3)
	var crowd = null
	for node in main.get_children():
		if node.get_script() == CrowdScript:
			crowd = node
	crowd._process(0.0)
	var drawn: int = crowd.actors_drawn
	t._expect(drawn == 15, "в кадре 14 врагов (Цензор рисует себя сам) и осколок, а нарисовано %d" % drawn)
	main._clear_world()
	crowd._process(0.0)
	t._expect(crowd.actors_drawn == 0, "убранные враги остались на экране")
