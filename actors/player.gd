extends CharacterBody2D
## Игрок: левый стик (плавающий, в любом месте экрана) или WASD/стрелки. Стартовое оружие бьёт, пока зажата
## кнопка огня (или пробел), остальное оружие атакует само.
## Рисует его hero_sprite.gd: бег, стойка, бросок и испуг, лицом и спиной.

const Art := preload("res://core/art.gd")
const HeroSprite := preload("res://actors/hero_sprite.gd")
const WeaponPropsScript := preload("res://weapons/weapon_props.gd")
const WeaponsScript := preload("res://weapons/weapons.gd")
const SPEED := 340.0
const SPRITE_H := 80.0  # высота спрайта в игре, px
const BODY := 12.0  # полуширина ступней: ближе к стене не подойти
const RECOIL_TIME := 0.06  # длительность визуальной отдачи при выстреле, с
const RECOIL_DIST := 3.0  # сдвиг спрайта назад от цели, px
const WIND_REACH := 230.0  # враг ближе этого — герой с битой замахивается
const DRAW_TIME := 0.16  # с: за столько до броска Лео замахивается; на бегу — короче, чтобы нога не застыла
const DRAW_TIME_RUN := 0.07
const HAND := Vector2(20.0, -4.0)  # откуда вспыхивает выстрел
# Мигание неуязвимости (откат, броня): белый — голубой. Яркость сверх 1 добавляет свечения; героя видно всегда,
# а полупрозрачный терялся на фоне перемотки VHS.
const INVULN_TINT := Color(0.55, 1.2, 1.5)
const INVULN_RING_R := 38.0  # кольцо у ног, пока идёт неуязвимость

var sprite: HeroSprite
var active := true
var touching := false
var touch_index := -1
var stick_origin := Vector2.ZERO
var stick_pos := Vector2.ZERO
var cds := {}  # перезарядки оружия
var was_firing := false
var firing := false  # зажат огонь: стартовое оружие стреляет
var main
var weapon_props := WeaponPropsScript.new()
var recoil_t := 0.0
var recoil_dir := Vector2.ZERO
var manual_aim_dir := Vector2.RIGHT
var manual_aim_t := 0.0

var facing := 0.0
var facing_target := 0.0
var aim_hold := 0.0
var flash_t := 0.0
var _mire_t := 0.0  # за ноги держат (fx/grave_hands.gd)
var _mire := 1.0
var _search: Node2D  # луч, которым ищут врага


func _ready() -> void:
	main = get_parent()
	sprite = HeroSprite.new(Recorder.hero)


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if main.hud.button_hit(event.position) or main.pause_ui.button_hit(event.position):
			return  # нажатие кнопки боя или паузы не должно начинать или отпускать виртуальный стик
		if event.pressed and touch_index == -1:
			touch_index = event.index
			touching = true
			stick_origin = event.position
			stick_pos = event.position
		elif not event.pressed and event.index == touch_index:
			touch_index = -1
			touching = false
	elif event is InputEventScreenDrag and event.index == touch_index:
		stick_pos = event.position


func _physics_process(delta: float) -> void:
	recoil_t = maxf(0.0, recoil_t - delta)
	manual_aim_t = maxf(0.0, manual_aim_t - delta)
	weapon_props.tick(delta)
	if not active:
		velocity = Vector2.ZERO
		weapon_props.set_held("", Vector2.ZERO, delta)
		queue_redraw()
		return

	var dir := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	dir += Vector2(
		float(Input.is_key_pressed(KEY_D)) - float(Input.is_key_pressed(KEY_A)),
		float(Input.is_key_pressed(KEY_S)) - float(Input.is_key_pressed(KEY_W))
	)
	dir = dir.limit_length(1.0)
	if touching:
		dir = (stick_pos - stick_origin).limit_length(100.0) / 100.0

	var lo = main.loadout
	_mire_t = maxf(0.0, _mire_t - delta)
	velocity = dir * SPEED * lo.mult("speed") * (_mire if _mire_t > 0.0 else 1.0)
	move_and_slide()  # карта бесконечная: границ нет
	var feet := Vector2(0.0, SPRITE_H / 2.0 - 6.0)
	var arena = main.backdrop.arena_set
	position = arena.obstacles.outside(position + feet, BODY) - feet
	arena.hero_foot = position + feet

	var ratio := clampf(velocity.length() / SPEED, 0.0, 1.0)
	aim_hold = maxf(0.0, aim_hold - delta)
	flash_t = maxf(0.0, flash_t - delta)

	firing = main.hud.fire_held() or Input.is_key_pressed(KEY_SPACE) or main.auto_fire
	var aim: Vector2 = main.tick_weapons(self, "player", lo, cds, delta)
	if aim != Vector2.ZERO:
		facing_target = aim.angle()
		aim_hold = maxf(0.3, sprite.toss_time())
	elif sprite.is_batter():
		_wave_bat(lo)
	elif sprite.has_lamp():
		_search_around(lo)
	elif sprite.draws():
		_draw_back(lo)
	elif firing and not was_firing:
		_click_remote(lo)
	was_firing = firing

	if aim_hold <= 0.0 and velocity.length() > 10.0:
		facing_target = velocity.angle()
	facing = lerp_angle(facing, facing_target, minf(1.0, 15.0 * delta))
	sprite.left.wear(lo)
	sprite.tick(ratio, Vector2.from_angle(facing_target), velocity.normalized(), delta)
	var held_id := _manual_weapon_id(lo) if firing else ""
	var held_dir := manual_aim_dir if manual_aim_t > 0.0 else Vector2.from_angle(facing)
	weapon_props.set_held("" if sprite.throws(held_id) else held_id, held_dir, delta)
	queue_redraw()


## Данные кадра для анимации смерти: текстура, сторона, рост и середина кадра.
## Вынесено сюда, чтобы main.gd не лез во внутренние поля hero.
func death_frame_data() -> Dictionary:
	return sprite.still()


## Ноги вязнут: seconds герой идёт в factor раз медленнее.
func mire(seconds: float, factor: float) -> void:
	_mire_t = maxf(_mire_t, seconds)
	_mire = factor


## Удар, который принял на себя бронежилет: герой отшатывается.
func hurt() -> void:
	sprite.hurt()


## Сбрасывает виртуальный стик (после паузы выбора палец мог уже оторваться).
func reset_input() -> void:
	touching = false
	touch_index = -1


## Выстрел оружия: запускает вспышку реквизита и короткую отдачу спрайта.
func weapon_fired(id: String, dir: Vector2) -> void:
	if sprite.throws(id):
		sprite.toss()
		if is_instance_valid(_search):
			_search.queue_free()
	elif not sprite.fire_left(id):
		weapon_props.trigger(id, dir)
		flash_t = 0.08
	if dir != Vector2.ZERO:
		var d := dir.normalized()
		recoil_dir = -d  # перезаписываем сдвиг, чтобы одновременные залпы не складывались
		recoil_t = RECOIL_TIME
		if main._manual_weapon(id):
			manual_aim_dir = d
			manual_aim_t = 0.45


## Бить пока некого, а огонь зажат: враг подходит — бита наготове. По самому нажатию герой машет ею впустую:
## видно, что кнопка сработала.
func _wave_bat(lo) -> void:
	var id := _manual_weapon_id(lo) if firing else ""
	if not sprite.throws(id) or aim_hold > 0.0:
		return
	if not was_firing and cds.get(id, 0.0) <= 0.1:  # 0,1 с — пауза между поисками цели в main.gd
		sprite.toss()
		main.weapon_fire.wave_bat(self, facing_target)
		aim_hold = sprite.toss_time()
	elif cds.get(id, 0.0) < 0.25 and not main.weapon_fire.nearest_enemies(position, WIND_REACH, 1).is_empty():
		sprite.wind_up()


## Вот-вот выстрелит оружие левой руки: поднимает его и поворачивается к цели.
func raise_left(id: String, way: Vector2) -> void:
	facing_target = way.angle()
	aim_hold = 0.1
	sprite.raise(id)


## Бросок вот-вот: Лео замахивается и смотрит на того, в кого бросит.
func _draw_back(lo) -> void:
	var id := _manual_weapon_id(lo) if firing else ""
	var left: float = cds.get(id, 0.0)
	if not sprite.throws(id) or left <= 0.0 or left > (DRAW_TIME_RUN if velocity.length() > 17.0 else DRAW_TIME):
		return
	var near: Array = main.weapon_fire.nearest_enemies(position, 600.0, 1)
	if near.is_empty():
		return
	facing_target = (near[0][1].position - position).angle()
	aim_hold = 0.1
	sprite.wind_up()


## Кассета вернулась: Лео поворачивается к ней и ловит.
func catch_tape(way: Vector2) -> void:
	if active and sprite.catch_tape():
		facing_target = way.angle()
		aim_hold = 0.3


## Кронид жмёт на пульт и тогда, когда останавливать некого.
func _click_remote(lo) -> void:
	var id := _manual_weapon_id(lo)
	if id in ["remote", "stopframe"] and sprite.throws(id) and aim_hold <= 0.0 and cds.get(id, 0.0) <= 0.1:
		sprite.toss()
		main.weapon_fire.click_remote(self)
		aim_hold = sprite.toss_time()


## Светить не в кого, а огонь зажат: Потап ищет лучом. Между вспышками не ищет, а хлопает фонарём по ладони.
func _search_around(lo) -> void:
	var id := _manual_weapon_id(lo) if firing else ""
	if not sprite.throws(id) or cds.get(id, 0.0) > 0.1 or is_instance_valid(_search):  # 0,1 с — пауза поиска цели
		return
	var prm: Dictionary = WeaponsScript.params(id, lo.level(id))
	_search = main.weapon_fire.search_lamp(self, prm, lo.mult("size"))


## Пока луч фонаря горит, герой держит фонарь и смотрит туда, куда он светит.
## При поиске, наоборот, луч идёт за взглядом.
func hold_lamp(id: String, dir: Vector2, is_search: bool) -> void:
	if sprite.shine(id) and not is_search:
		facing_target = dir.angle()
		aim_hold = 0.1


func _manual_weapon_id(lo) -> String:
	for id in lo.levels:
		if main._manual_weapon(id):
			return id
	return ""


func _muzzle_flash(ofs: Vector2) -> void:
	if flash_t > 0.0:
		var hand := Vector2(-HAND.x if sprite.flip else HAND.x, HAND.y)
		draw_circle(ofs + hand, 10.0 * flash_t / 0.08, Color(1.0, 0.96, 0.31, 0.9))


## Голубое кольцо у ног: пока оно есть, героя не убить. Держится всю неуязвимость, а не только в фазе мигания.
func _draw_invuln_ring() -> void:
	if main.invuln <= 0.0:
		return
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 1000.0 * 9.0)
	draw_set_transform(Vector2(0, SPRITE_H / 2.0 - 4.0), 0.0, Vector2(1.0, 0.45))  # эллипс на земле, как тень
	draw_circle(Vector2.ZERO, INVULN_RING_R, Color(Art.CYAN, 0.18))
	draw_arc(Vector2.ZERO, INVULN_RING_R, 0.0, TAU, 40, Color(Art.CYAN, 0.65 + 0.35 * pulse), 8.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw() -> void:
	_draw_invuln_ring()
	var ofs := recoil_dir * RECOIL_DIST * (recoil_t / RECOIL_TIME) if recoil_t > 0.0 else Vector2.ZERO
	Art.shadow(self, 26.0, 0.35, SPRITE_H / 2.0 - 4.0)
	sprite.draw(self, ofs, Color.WHITE)
	_muzzle_flash(ofs)
	weapon_props.draw(self, 1.0, ofs)
