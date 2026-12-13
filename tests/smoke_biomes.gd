extends RefCounted
## Проверки биомов: декорации всех четырёх жанров, твёрдые предметы, обход и безопасность атак врагов.

const AttackScript := preload("res://actors/enemy_attack.gd")
const CrowdScript := preload("res://actors/crowd.gd")
const Obstacles := preload("res://fx/obstacles.gd")

var t


func _init(host) -> void:
	t = host


func run() -> void:
	for genre in 4:
		await _check_floor(genre)
	t.main.forced_genre = -1
	await _check_places()
	t.main._on_menu_requested()
	await _check_grenade_away()
	await _check_bullet_expires()
	t.main._on_menu_requested()


func _check_floor(genre: int) -> void:
	t.main.forced_genre = genre
	t.main.run_menu.campaign_requested.emit("clerk")
	await t._frames(5)
	var backdrop = t.main.backdrop
	t._expect(backdrop.genre == genre, "жанр %d не включился: %d" % [genre, backdrop.genre])
	t._expect(backdrop.arena_set.visible, "у жанра %d нет декораций" % genre)
	await _check_set(backdrop.arena_set, backdrop.SETS[backdrop.BIOMES[genre]])


## Забег в «Ужасах» не уходит из фильма: с актом меняется место, враги те же. Опасность места падает и бьёт.
func _check_places() -> void:
	var main = t.main
	var backdrop = main.backdrop
	main.forced_genre = 0
	main.run_menu.campaign_requested.emit("clerk")
	var seen := []
	for take in [1, 3, 4, 7]:
		main.take = take
		main._fresh_for = take
		main._start_take()
		await t._frames(3)
		t._expect(main.genre == 0, "дубль %d: забег ушёл из «Ужасов» в жанр %d" % [take, main.genre])
		t._expect(backdrop.arena_set.biome == "horror", "в месте «%s» чужие враги" % backdrop.place)
		seen.append(backdrop.place)
	t._expect(seen[0] == seen[1] and seen[2] != seen[1], "место меняется не по актам: %s" % [seen])
	for place: String in backdrop.PLACES["horror"].slice(1):
		main.take = 1 + main.BOSS_EVERY * backdrop.PLACES["horror"].find(place)
		main._start_take()
		await _check_set(backdrop.arena_set, backdrop.SETS[place])
		var kind: GDScript = backdrop.arena_set.hazard()
		t._expect(kind != null, "у места «%s» нет своей опасности" % place)
		if kind != null:
			await _check_hazard(kind)
	main.forced_genre = -1


func _check_hazard(kind: GDScript) -> void:
	var main = t.main
	_prepare_battle()
	main.armor_charges = 1
	var victim = main.spawner.spawn_enemy(0, main.player.position)
	victim.hp = 5.0
	victim.freeze(9.0)
	var hazard: Node2D = kind.new()
	hazard.main = main
	hazard.position = main.player.position + Vector2(0.0, 36.0)
	main.add_child(hazard)
	for i in 150:
		await t.get_tree().physics_frame
		if main.state == main.State.PICK:
			t._pick()
		if main.armor_charges == 0:
			break
	t._expect(main.armor_charges == 0, "опасность места не задела героя, стоящего под ней")
	t._expect(not is_instance_valid(victim) or victim.dead, "опасность места не задела врага под ней")


## Каждый предмет сценок есть на листе, сквозь склеп не пройти, а рядом с местом появления героя пусто.
func _check_set(arena, description: GDScript) -> void:
	var cells: Dictionary = description.Cells.CELLS
	for scene in description.SCENES:
		for entry in scene:
			t._expect(cells.has(entry[0]), "предмета «%s» нет на листе декораций" % entry[0])
	for names in [description.LIGHTS, description.SOLID]:
		for item_name in names:
			t._expect(cells.has(item_name), "«%s» светит или мешает пройти, но на листе его нет" % item_name)
	await t._frames(3)
	t._expect(not arena._items.is_empty(), "вокруг героя нет декораций")
	for item in arena._items:
		t._expect(
			item[1].distance_to(arena.START) > arena.START_CLEAR, "«%s» стоит там, где появляется герой" % item[0]
		)
	var far := Vector2(1e5, 1e5)
	t._expect(arena.obstacles.outside(far, 13.0) == far, "декорации сдвинули того, кто от них далеко")
	for item_name in cells:
		var stops: bool = description.SOLID.has(item_name) or item_name in description.FLAT
		t._expect(stops, "«%s»: сквозь предмет можно пройти" % item_name)
	t._expect(arena.cells.size() + CrowdScript.SCENERY <= CrowdScript.KINDS, "полосы декораций не помещаются в шейдер")
	_check_walls()
	await _check_detour()


## Стена, круг и здание выталкивают наружу; вдоль стены можно скользить.
func _check_walls() -> void:
	var solids = Obstacles.new()
	solids.add(PackedVector2Array([Vector2(-60, -36), Vector2(60, 36)]), 14.0)
	solids.add(PackedVector2Array([Vector2(400, 0)]), 30.0)
	solids.add(PackedVector2Array([Vector2(700, 0), Vector2(800, -60), Vector2(900, 0), Vector2(800, 60)]), 2.0)
	for spot in [Vector2(3, 2), Vector2(40, 30), Vector2(404, 3), Vector2(800, 5), Vector2(760, 0)]:
		var out: Vector2 = solids.outside(spot, 13.0)
		t._expect(out != spot, "предмет не вытолкнул из точки %s" % spot)
		t._expect(solids.outside(out, 12.5).distance_to(out) < 1.0, "из точки %s вытолкнуло внутрь предмета" % spot)


## Враг за стеной обходит её и добирается до героя, призрак идёт насквозь.
func _check_detour() -> void:
	var main = t.main
	_prepare_battle()
	var solids = main.backdrop.arena_set.obstacles
	solids.clear()
	var hero: Vector2 = main.player.position
	var feet := Vector2(0, 40)
	solids.add(PackedVector2Array([hero + feet + Vector2(-150, -90), hero + feet + Vector2(150, -90)]), 14.0)
	main.auto_fire = false
	for kind in [0, 1]:
		var e = main.spawner.spawn_enemy(kind, hero + Vector2(0, -210))
		e.hp = 1e6
		e.speed = 130.0
		var crossed := false
		var arrived := false
		for i in 420:
			await t._frames(1)
			main.take_time = 0.0
			main.player.position = hero
			var foot: Vector2 = e.position + Vector2(0, e.h / 2.0 - 6.0) - hero - feet
			crossed = crossed or (absf(foot.x) < 140.0 and absf(foot.y + 90.0) < 10.0)
			arrived = arrived or e.position.distance_to(hero) < 40.0
		t._expect(arrived, "враг kind=%d застрял за стеной" % kind)
		t._expect(crossed == (kind == 1), "враг kind=%d: насквозь через стену — %s" % [kind, crossed])
		e.dead = true
		e.queue_free()
	main.auto_fire = true


func _check_grenade_away() -> void:
	t.main.run_menu.campaign_requested.emit("clerk")
	await t._frames(5)
	_prepare_battle()
	var hero: Vector2 = t.main.player.position
	var zone = AttackScript.new()
	zone.kind = AttackScript.Kind.ZONE
	zone.main = t.main
	zone.position = hero + Vector2(400.0, 0.0)
	zone.radius = 70.0
	zone.fuse = 0.2
	t.main.add_child(zone)
	var exploded := false
	for i in 60:
		await t.get_tree().physics_frame
		if t.main.state == t.main.State.PICK:
			t._pick()
			continue
		if t.main.state != t.main.State.PLAY:
			break
		# _frames() держит героя неуязвимым, а здесь важно, что граната не убивает именно без брони.
		t.main.player.position = hero
		t.main.invuln = 0.0
		t.main.armor_charges = 0
		if not is_instance_valid(zone):
			exploded = true
	t._expect(exploded, "граната в 400 px от героя не взорвалась")
	t._expect(t.main.state == t.main.State.PLAY, "граната в 400 px убила героя: state=%d" % t.main.state)


func _check_bullet_expires() -> void:
	_prepare_battle()
	var bullet = AttackScript.new()
	bullet.kind = AttackScript.Kind.BULLET
	bullet.main = t.main
	bullet.position = t.main.player.position + Vector2(0.0, -300.0)
	bullet.dir = Vector2.UP
	t.main.add_child(bullet)
	t._expect(is_instance_valid(bullet), "пуля врага не появилась")
	await t._frames(180)
	t._expect(not is_instance_valid(bullet), "пуля врага не исчезла через 3 с")
	t._expect(t.main.state == t.main.State.PLAY, "пуля мимо героя убила его: state=%d" % t.main.state)


func _prepare_battle() -> void:
	t.main._clear_world()
	t.main.spawn_timer = 999.0
	t.main.wave_timer = 999.0
	t.main.take_time = 0.0
	t.main.invuln = 0.0
	t.main.armor_charges = 0
	t.main.rewind_tokens = 0
