extends Node2D
## Враг: идёт к игроку, убивает касанием. Копии он игнорирует.
## kind: 0 маньяк, 1 призрак, 2 дрон, 3 бандит, 4 наёмник, 5 робот, 6 Цензор (босс),
## 7 сталкер, 8 кукла, 9 гренадёр, 10 байкер, 11 стрелок, 12 перекати-поле, 13 сканер, 14 хакер
## Если есть спрайты в assets/ — рисуем их, иначе процедурные силуэты из art.gd.

const Art := preload("res://core/art.gd")
const AttackScript := preload("res://actors/enemy_attack.gd")
const SPRITE_NAME := {
	0: "maniac",
	1: "phantom",
	2: "drone",
	3: "bandit",
	4: "mercenary",
	5: "robot",
	6: "censor",
	7: "stalker",
	8: "doll",
	9: "grenadier",
	10: "biker",
	11: "gunslinger",
	12: "tumbleweed",
	13: "scanner",
	14: "hacker",
}
const SPRITE_H := {
	0: 90.0,
	1: 72.0,
	2: 64.0,
	3: 88.0,
	4: 94.0,
	5: 96.0,
	6: 170.0,
	7: 88.0,
	8: 70.0,
	9: 96.0,
	10: 92.0,
	11: 94.0,
	12: 60.0,
	13: 90.0,
	14: 90.0,
}  # высота в игре, px
const BURST_COLOR := {
	0: Color("ff2e88"),
	1: Color("b69cff"),
	2: Color("ff8a00"),
	3: Color("d9904a"),
	4: Color("ff8a00"),
	5: Color("8cff4a"),
	6: Color("ff2e88"),
	7: Art.PINK,
	8: Art.CYAN,
	9: Art.YELLOW,
	10: Art.PINK,
	11: Art.YELLOW,
	12: Art.YELLOW,
	13: Art.CYAN,
	14: Art.PINK,
}
const NUMBER_INTERVAL := 0.15  # не спамить цифрами урона чаще раза в 0.15 с на врага (фонарик, попкорн)
const HIT_FLASH := 0.1  # длительность белой вспышки силуэта при попадании
const HIT_POP := 0.12  # коэффициент вздутия спрайта при вспышке для сочности удара
const ROLL_TURN_RATE := 0.35  # рад/с: перекати-поле почти не доворачивает, катится по прямой
const DESPAWN_TIME := 8.0
const DESPAWN_DIST := 900.0
const GRENADE_CD := 3.5
const GRENADE_R := 70.0
const GRENADE_FUSE := 1.0
const AIM_CD := 3.0
const AIM_TIME := 0.8
const SCAN_CD := 4.0
const SCAN_R := 60.0
const SCAN_FUSE := 1.2
const HACK_CD := 6.0
const HACK_MAX_DRONES := 3
const HACK_OFFSET := 55.0
const AUDIBLE_DIST := 700.0  # дальше этого и за экраном звуки атак не играем, чтобы толпа не шумела

var kind := 0
var hp := 2.0
var speed := 110.0
var target: Node2D
var main
var last_hit := {"player": -99.0, "ghost": -99.0}
var sync_flash := 0.0
var hit_flash := 0.0
var age := randf() * 10.0
var facing := 0.0
var look := Vector2.RIGHT
var dead := false
var freeze_t := 0.0  # пауза от пульта: враг стоит и получает больше урона
var mark_t := 0.0  # метка ценника: больше урона, взрыв при смерти (уровни 4+)
var mark_mult := 1.0
var mark_boom_r := 0.0
var mark_boom_dmg := 0.0
var mark_source := "player"
var last_sync := -99.0
var blind_t := 0.0  # ослеплён вспышкой: бредёт наугад и бьёт других врагов
var blind_hit := 1.0
var blind_source := "player"
var wander := Vector2.ZERO
var wander_t := 0.0
var bump_cd := 0.0
var hit_r := 32.0  # радиус попадания пули
var touch_r := 36.0  # на таком расстоянии враг убивает игрока
var acc_dmg := 0.0  # накопленный урон между показами цифр
var acc_source := "player"  # источник урона последней порции
var acc_synced := false  # был ли синхро-удар в накопленной порции
var number_cd := 0.0  # таймер до следующего показа цифры урона

var tex: Texture2D
var sil: Texture2D
var h := 0.0
var flip := false
var lean := 0.0
var phase_t := 0.0  # таймер рывка или паузы (сталкер, байкер)
var action_cd := 0.0  # перезарядка способности (кукла, гренадёр, стрелок, сканер, хакер)
var aim_t := 0.0  # время прицеливания стрелка до выстрела
var life_t := 0.0  # время жизни перекати-поля до исчезновения вдалеке
var dashing := false
var dash_dir := Vector2.ZERO
var roll_angle := 0.0
var minions: Array = []  # живые дроны, вызванные хакером


func _ready() -> void:
	add_to_group("enemies")
	if kind == 6:
		hit_r = 80.0
		touch_r = 70.0
	match kind:
		7:
			phase_t = 0.8  # сталкер начинает с выжидания
		8:
			action_cd = 3.0
		9:
			action_cd = GRENADE_CD
		10:
			phase_t = 0.6  # байкер начинает с короткой паузы перед разгоном
		11:
			action_cd = AIM_CD
		12:
			if is_instance_valid(target):
				var d := target.position - position
				dash_dir = d.normalized() if d.length() > 0.001 else Vector2.RIGHT
		13:
			action_cd = SCAN_CD
		14:
			action_cd = HACK_CD
	var n: String = SPRITE_NAME[kind]
	var path := "res://assets/enemy_%s.png" % n
	if ResourceLoader.exists(path):
		tex = load(path)
		sil = load("res://assets/enemy_%s_silhouette.png" % n)
		h = SPRITE_H[kind]
	else:
		scale = Vector2(1.5, 1.5)  # процедурная заглушка крупнее


func _base_color() -> Color:
	return BURST_COLOR.get(kind, Art.PINK)


func _physics_process(delta: float) -> void:
	age += delta
	sync_flash = maxf(0.0, sync_flash - delta)
	hit_flash = maxf(0.0, hit_flash - delta)
	freeze_t = maxf(0.0, freeze_t - delta)
	blind_t = maxf(0.0, blind_t - delta)
	bump_cd -= delta
	mark_t = maxf(0.0, mark_t - delta)
	number_cd = maxf(0.0, number_cd - delta)
	if number_cd <= 0.0 and acc_dmg > 0.0:
		_flush_number()
	if mark_t <= 0.0 and mark_mult != 1.0:
		mark_mult = 1.0
		mark_boom_r = 0.0
	# Убить можно только нынешнего героя: враги прошлого забега живут до конца кадра, в котором их убрали,
	# и без этой проверки задевали только что появившегося героя.
	if dead or not main.is_playing() or not is_instance_valid(target) or target != main.player:
		queue_redraw()
		return
	if freeze_t > 0.0:
		queue_redraw()
		return
	if blind_t > 0.0:  # слепой враг игрока не видит: бродит и бьёт всех, на кого наткнётся
		aim_t = 0.0
		wander_t -= delta
		if wander_t <= 0.0:
			wander_t = randf_range(0.3, 0.7)
			wander = Vector2.from_angle(randf() * TAU)
		position += wander * speed * 0.7 * delta
		if absf(wander.x) > 0.1:
			flip = wander.x < 0.0
		if bump_cd <= 0.0:
			for o in get_tree().get_nodes_in_group("enemies"):
				if o == self or o.dead:
					continue
				if position.distance_to(o.position) < (hit_r + o.hit_r) * 0.6:
					o.hit(blind_hit, blind_source)
					bump_cd = 0.5
					break
		queue_redraw()
		return
	_tick_ai(delta)
	queue_redraw()


func _tick_ai(delta: float) -> void:
	var to := target.position - position
	var dist := to.length()
	look = to / dist if dist > 0.001 else Vector2.RIGHT
	facing = look.angle()
	# Босс наклоняется вдвое слабее обычных врагов, чтобы крупный силуэт оставался устойчивым.
	lean = lerpf(lean, look.x * (0.5 if kind == 6 else 1.0), 1.0 - exp(-12.0 * delta))
	if absf(to.x) > 4.0:
		flip = to.x < 0.0
	match kind:
		7:  # сталкер: стоит 0.8 с, затем 0.35 с несётся к герою ×3
			phase_t -= delta
			if phase_t <= 0.0:
				dashing = not dashing
				phase_t = 0.35 if dashing else 0.8
				if dashing and _is_audible(dist):
					Sound.play("dash")
			if dashing:
				position += look * speed * 3.0 * delta
		8:  # кукла: идёт медленно, раз в 3 с переносится на 70 px к герою со вспышкой
			position += look * speed * delta
			action_cd -= delta
			if action_cd <= 0.0:
				action_cd = 3.0
				position += look * minf(70.0, dist)
				main.spawn_burst(position, _base_color())
				if _is_audible(dist):
					Sound.play("glitch")
		9:  # гренадёр: держится в 280–340 px, раз в 3.5 с бросает гранату в точку героя
			_move_ranged(dist, 280.0, 340.0, delta)
			action_cd -= delta
			if action_cd <= 0.0:
				action_cd = GRENADE_CD
				_spawn_zone(target.position, GRENADE_R, GRENADE_FUSE, "grenade_boom")
				if _is_audible(dist):
					Sound.play("grenade_throw")
		10:  # байкер: 1 с несётся ×2.5 в выбранном направлении без доворота, 0.6 с пауза
			phase_t -= delta
			if phase_t <= 0.0:
				dashing = not dashing
				phase_t = 1.0 if dashing else 0.6
				if dashing:
					dash_dir = look
					if _is_audible(dist):
						Sound.play("dash", 0.85)
			if dashing:
				position += dash_dir * speed * 2.5 * delta
				if absf(dash_dir.x) > 0.1:
					flip = dash_dir.x < 0.0
		11:  # стрелок: держится ~350 px, раз в 3 с целится 0.8 с и стреляет пулей
			_tick_gunslinger(dist, delta)
		12:  # перекати-поле: катится по прямой, почти не доворачивает, далеко исчезает без награды
			if _tick_tumbleweed(delta):
				return
		13:  # сканер: держится ~250 px, раз в 4 с ставит метку (удар через 1.2 с)
			_move_ranged(dist, 220.0, 280.0, delta)
			action_cd -= delta
			if action_cd <= 0.0:
				action_cd = SCAN_CD
				_spawn_zone(target.position, SCAN_R, SCAN_FUSE, "scan_strike")
				if _is_audible(dist):
					Sound.play("scan_mark")
		14:  # хакер: медленный, раз в 6 с вызывает дрона рядом (не больше 3 живых)
			position += look * speed * delta
			action_cd -= delta
			if action_cd <= 0.0:
				action_cd = HACK_CD
				_summon_drone(dist)
		_:
			position += look * speed * delta
	if position.distance_to(target.position) < touch_r:
		main.player_died()


func _move_ranged(dist: float, min_d: float, max_d: float, delta: float) -> void:
	if dist > max_d:
		position += look * speed * delta
	elif dist < min_d:
		position -= look * speed * 0.8 * delta


func _tick_gunslinger(dist: float, delta: float) -> void:
	if aim_t > 0.0:
		aim_t -= delta
		if aim_t <= 0.0:
			aim_t = 0.0
			action_cd = AIM_CD
			_spawn_bullet(look)
			if _is_audible(dist):
				Sound.play("gun_shot")
		return
	_move_ranged(dist, 320.0, 380.0, delta)
	action_cd -= delta
	if action_cd <= 0.0:
		aim_t = AIM_TIME
		if _is_audible(dist):
			Sound.play("gun_aim")


func _tick_tumbleweed(delta: float) -> bool:
	life_t += delta
	if dash_dir == Vector2.ZERO:
		dash_dir = look
	var turn := clampf(dash_dir.angle_to(look), -ROLL_TURN_RATE * delta, ROLL_TURN_RATE * delta)
	dash_dir = dash_dir.rotated(turn).normalized()
	var step := dash_dir * speed * delta
	position += step
	var r := h * 0.5 if h > 0.0 else 30.0
	roll_angle += (step.length() / r) * (1.0 if step.x >= 0.0 else -1.0)
	if life_t >= DESPAWN_TIME and position.distance_to(target.position) > DESPAWN_DIST:
		dead = true
		queue_free()
		return true
	return false


func _spawn_zone(at: Vector2, r: float, fuse_s: float, boom_sound: String = "grenade_boom") -> void:
	var atk := AttackScript.new()
	atk.kind = AttackScript.Kind.ZONE
	atk.main = main
	atk.position = at
	atk.radius = r
	atk.fuse = fuse_s
	atk.color = _base_color()
	atk.boom_sound = boom_sound
	main.add_child(atk)


func _spawn_bullet(d: Vector2) -> void:
	var atk := AttackScript.new()
	atk.kind = AttackScript.Kind.BULLET
	atk.main = main
	atk.position = position
	atk.dir = d
	atk.color = _base_color()
	main.add_child(atk)


func _summon_drone(dist: float = 0.0) -> void:
	for i in range(minions.size() - 1, -1, -1):
		if not is_instance_valid(minions[i]) or minions[i].dead:
			minions.remove_at(i)
	if minions.size() >= HACK_MAX_DRONES:
		return
	var ofs := Vector2.from_angle(randf() * TAU) * HACK_OFFSET
	var d: Node2D = main.spawner.spawn_enemy(2, position + ofs)
	if d != null:
		minions.append(d)
		main.spawn_burst(d.position, _base_color())
		if _is_audible(dist):
			Sound.play("drone_call")


func _is_audible(dist: float) -> bool:
	if dist < AUDIBLE_DIST:
		return true
	return get_viewport_rect().has_point(get_canvas_transform() * global_position)


func blind(dur: float, hit_dmg: float, source: String) -> void:
	if dead:
		return
	blind_t = maxf(blind_t, dur * (0.3 if kind == 6 else 1.0))
	blind_hit = maxf(blind_hit, hit_dmg)
	blind_source = source


func mark(dur: float, mult: float, boom_r: float, boom_dmg: float, source: String) -> void:
	if dead:
		return
	mark_t = maxf(mark_t, dur)
	mark_mult = maxf(mark_mult, mult)
	mark_boom_r = maxf(mark_boom_r, boom_r)
	mark_boom_dmg = maxf(mark_boom_dmg, boom_dmg)
	mark_source = source


func freeze(dur: float) -> void:
	if dead:
		return
	var d := dur
	if kind == 3:
		d *= 1.7  # вестерн замирает от паузы
	elif kind == 6:
		d *= 0.3  # босс почти не поддаётся
	freeze_t = maxf(freeze_t, d)


func hit(dmg: float, source: String) -> void:
	if dead:
		return
	var now := Time.get_ticks_msec() / 1000.0
	if freeze_t > 0.0:
		dmg *= 1.3  # кадр держит: замороженный получает на 30% больше
	if mark_t > 0.0:
		dmg *= mark_mult
	var other := "ghost" if source == "player" else "player"
	var is_sync := false
	# Синхро-удар: игрок и копия бьют одного врага почти одновременно -> x2 урон
	if now - last_hit[other] < main.sync_window() and now - last_sync > 0.6:  # не чаще раза в 0.6 с на врага
		is_sync = true
		dmg *= main.sync_mult()
		sync_flash = 0.25
		last_sync = now
		last_hit[other] = -99.0
	last_hit[source] = now
	hit_flash = HIT_FLASH
	Sound.play("hit")
	if is_instance_valid(main) and main.hit_fx:
		var spark_ofs := Vector2.from_angle(randf() * TAU) * randf_range(0.0, hit_r * 0.4)
		main.hit_fx.add_spark(position + spark_ofs, is_sync)
	acc_dmg += dmg
	acc_source = source
	if is_sync:
		acc_synced = true
	if number_cd <= 0.0:
		_flush_number()
	hp -= dmg
	if hp <= 0.001:
		_flush_number()
		dead = true
		Sound.play("explosion" if kind == 6 else "enemy_die", 0.7 if kind == 6 else 1.0)
		main.kills += 1
		main.spawn_shards(position, kind)
		if mark_t > 0.0 and mark_boom_r > 0.0:
			main.explode_at(position, mark_boom_r, mark_boom_dmg, mark_source, Color("ff2e88"))
		if kind == 6:
			for i in 6:
				main.spawn_burst(position + Vector2(randf_range(-40, 40), randf_range(-70, 70)), _base_color())
			main.boss_died(position)
		else:
			main.spawn_burst(position, _base_color())
		queue_free()


func _head_pos() -> Vector2:
	return position + (Vector2(0.0, -h / 2.0) if tex else Vector2(0.0, -30.0))


func _flush_number() -> void:
	if acc_dmg <= 0.0:
		return
	if is_instance_valid(main) and main.hit_fx:
		main.hit_fx.add_number(_head_pos(), acc_dmg, acc_source, acc_synced)
	acc_dmg = 0.0
	acc_synced = false
	number_cd = NUMBER_INTERVAL


func _draw() -> void:
	var col := _base_color()
	if sync_flash > 0.0:
		col = Art.YELLOW
	elif hit_flash > 0.0:
		col = Art.PINK if kind == 6 else Art.WHITE  # белый костюм Цензора на белой вспышке не видно

	if kind == 11 and aim_t > 0.0 and freeze_t <= 0.0 and blind_t <= 0.0 and is_instance_valid(target):
		var alpha := 0.35 + 0.65 * (1.0 - aim_t / AIM_TIME)
		draw_line(Vector2.ZERO, to_local(target.position), Color(_base_color(), alpha), 1.5)

	if tex:
		var ofs := Vector2.ZERO
		var bob := 0.0
		match kind:
			0:
				bob = sin(age * 9.0) * 0.8  # маньяк: тяжёлый шаг
			1:
				ofs.y = sin(age * 3.0) * 4.0 - 6.0  # призрак парит
			2:  # дрон висит и покачивается
				ofs.y = sin(age * 5.0) * 3.0 - 8.0
				bob = sin(age * 6.0) * 0.4
			3:
				bob = sin(age * 9.0) * 0.7  # бандит крадётся
			4:
				bob = sin(age * 8.0) * 0.6  # наёмник
			5:
				bob = sin(age * 6.0) * 0.5  # робот: медленный и тяжёлый
			6:
				bob = sin(age * 4.0) * 0.4  # Цензор: размеренный шаг
			7:
				bob = sin(age * 11.0) * 0.7 if dashing else 0.0  # сталкер рвётся рывками
			8:
				bob = sin(age * 5.0) * 0.4  # кукла: скованный шаг
			9:
				bob = sin(age * 7.0) * 0.6  # гренадёр
			10:
				bob = sin(age * 14.0) * 0.5 if dashing else 0.0  # байкер вибрирует на разгоне
			11:
				bob = 0.0 if aim_t > 0.0 else sin(age * 7.0) * 0.5  # стрелок замирает при прицеле
			13:
				ofs.y = sin(age * 4.0) * 3.0 - 5.0  # сканер парит
			14:
				bob = sin(age * 5.0) * 0.4  # хакер
		var cur_lean := lean
		var breathe := sin(age * 2.4)
		if freeze_t > 0.0:
			bob = 0.0
			cur_lean = 0.0
			breathe = 0.0
		var pop_k := (HIT_POP * 0.5 if kind == 6 else HIT_POP) * (hit_flash / HIT_FLASH)
		var cur_h := h * (1.0 + pop_k)
		Art.shadow(self, h * 0.3, 0.3, h / 2.0 - 4.0)
		_draw_sprite_layer(tex, cur_h, bob, Color.WHITE, ofs, cur_lean, breathe)
		if freeze_t > 0.0:
			_draw_sprite_layer(sil, cur_h, bob, Color(0.55, 0.9, 1.0, 0.4), ofs, cur_lean, breathe)
		if blind_t > 0.0:
			_draw_sprite_layer(sil, cur_h, bob, Color(1.0, 1.0, 0.7, 0.3), ofs, cur_lean, breathe)
		if sync_flash > 0.0 or hit_flash > 0.0:
			_draw_sprite_layer(sil, cur_h, bob, Color(col, 0.85), ofs, cur_lean, breathe)
		_draw_status(-cur_h / 2.0 - 6.0 + ofs.y)
		return

	match kind:
		1:
			Art.phantom(self, age, look, col)
		2:
			Art.drone(self, age, col)
		_:
			Art.maniac(self, facing, age, col)
	_draw_status(-34.0)


func _draw_sprite_layer(
	layer_tex: Texture2D, cur_h: float, bob: float, tint: Color, ofs: Vector2, cur_lean: float, breathe: float
) -> void:
	if kind == 12:
		var w := cur_h * layer_tex.get_width() / layer_tex.get_height()
		draw_set_transform(ofs, roll_angle, Vector2.ONE)
		draw_texture_rect(layer_tex, Rect2(-w / 2.0, -cur_h / 2.0, w, cur_h), false, tint)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	Art.sprite(self, layer_tex, cur_h, flip, bob, tint, ofs, cur_lean, breathe)


func _draw_status(y: float) -> void:
	_draw_mark(y)
	if blind_t > 0.0:  # звёздочки над головой ослеплённого
		for i in 3:
			var a := age * 6.0 + i * TAU / 3.0
			draw_circle(Vector2(cos(a) * 13.0, y - 16.0 + sin(a) * 4.0), 3.0, Color("fff44f"))


## Ценник над головой помеченного врага; перед исчезновением мигает.
func _draw_mark(y: float) -> void:
	if mark_t <= 0.0:
		return
	if mark_t < 1.5 and fmod(mark_t, 0.3) < 0.15:
		return
	draw_colored_polygon(
		PackedVector2Array(
			[Vector2(-12, y - 8), Vector2(6, y - 8), Vector2(14, y), Vector2(6, y + 8), Vector2(-12, y + 8)]
		),
		Color("ff2e88")
	)
	draw_rect(Rect2(-8, y - 2.5, 12, 5), Color("fff44f"))
	draw_circle(Vector2(7, y), 2.2, Color("1a0b2e"))
