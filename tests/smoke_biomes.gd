extends RefCounted
## Проверки биомов: плитки пола всех четырёх жанров и безопасность атак врагов для дымового прогона.

const AttackScript := preload("res://actors/enemy_attack.gd")

var t


func _init(host) -> void:
	t = host


func run() -> void:
	for genre in 4:
		await _check_floor(genre)
	t.main.forced_genre = -1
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
	t._expect(backdrop._floor_tex != null, "у жанра %d нет плитки пола" % genre)
	if backdrop._floor_tex != null:
		t._expect(backdrop._floor_tex.get_size().x > 0.0, "плитка пола жанра %d пустая" % genre)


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
