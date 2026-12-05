extends CharacterBody2D
## Игрок: левый стик (плавающий, в любом месте экрана) или WASD/стрелки. Стартовое оружие бьёт, пока зажата
## кнопка огня (или пробел), остальное оружие атакует само.
## Рисуется кадрами ходьбы из assets/player_walk.png (запасные варианты: одиночный спрайт, затем силуэт из art.gd).

const Art := preload("res://core/art.gd")
const WeaponPropsScript := preload("res://weapons/weapon_props.gd")
const SPEED := 340.0
const SPRITE_H := 80.0  # высота спрайта в игре, px
const BODY := 12.0  # полуширина ступней: ближе к стене не подойти
const RECOIL_TIME := 0.06  # длительность визуальной отдачи при выстреле, с
const RECOIL_DIST := 3.0  # сдвиг спрайта назад от цели, px
const LENS := {  # где на спрайте объектив (для вспышки выстрела)
	"clerk": Vector2(0.0, -16.0),
	"courier": Vector2(-1.2, -17.2),
	"guard": Vector2(-1.4, -17.0),
	"projectionist": Vector2(-2.1, -16.6),
	"popcorn": Vector2(19.8, -23.0),
	"critic": Vector2(19.0, -26.9),
}
const WALK_FRAMES := 8
const IDLE_FRAME := 2  # кадр "ноги вместе"
const WALK_FPS := 18.0  # скорость анимации при полном ходе
# Мигание неуязвимости (откат, броня): белый — голубой. Яркость сверх 1 добавляет свечения; героя видно всегда,
# а полупрозрачный терялся на фоне перемотки VHS.
const INVULN_TINT := Color(0.55, 1.2, 1.5)
const INVULN_RING_R := 38.0  # кольцо у ног, пока идёт неуязвимость

var walk_tex: Texture2D  # лента кадров ходьбы
var tex: Texture2D  # одиночный спрайт (запасной)
var flip := false  # true = смотрит влево
var anim_t := float(IDLE_FRAME)
var frame := IDLE_FRAME

var active := true
var touching := false
var touch_index := -1
var stick_origin := Vector2.ZERO
var stick_pos := Vector2.ZERO
var cds := {}  # перезарядки оружия
var firing := false  # зажат огонь: стартовое оружие стреляет
var main
var weapon_props := WeaponPropsScript.new()
var recoil_t := 0.0
var recoil_dir := Vector2.ZERO
var manual_aim_dir := Vector2.RIGHT
var manual_aim_t := 0.0

# анимация процедурной заглушки
var facing := 0.0
var facing_target := 0.0
var aim_hold := 0.0
var bob_t := 0.0
var bob := 0.0
var t := 0.0
var lean := 0.0
var breathe := 0.0
var flash_t := 0.0


func _ready() -> void:
	main = get_parent()
	var hero: String = Recorder.hero
	var hp := "res://assets/hero_%s.png" % hero
	if hero == "clerk" and ResourceLoader.exists("res://assets/player_walk.png"):
		walk_tex = load("res://assets/player_walk.png")  # у клерка есть кадры ходьбы
	elif ResourceLoader.exists(hp):
		tex = load(hp)  # у остальных пока один спрайт + покачивание
	elif ResourceLoader.exists("res://assets/player.png"):
		tex = load("res://assets/player.png")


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
	velocity = dir * SPEED * lo.mult("speed")
	move_and_slide()  # карта бесконечная: границ нет
	var feet := Vector2(0.0, SPRITE_H / 2.0 - 6.0)
	var arena = main.backdrop.arena_set
	position = arena.obstacles.outside(position + feet, BODY) - feet
	arena.hero_foot = position + feet

	var ratio := clampf(velocity.length() / SPEED, 0.0, 1.0)
	# кадры ходьбы: темп зависит от скорости, на остановке — кадр покоя
	if ratio > 0.05:
		anim_t += ratio * delta * WALK_FPS
		frame = int(anim_t) % WALK_FRAMES
	else:
		anim_t = float(IDLE_FRAME)
		frame = IDLE_FRAME
	t += delta
	# для запасных вариантов
	bob_t += ratio * delta * 14.0
	bob = sin(bob_t) * ratio
	lean = lerpf(lean, clampf(velocity.x / SPEED, -1.0, 1.0), 1.0 - exp(-12.0 * delta))
	# Сглаживаем дыхание, чтобы при остановке и старте не было резкого скачка по высоте.
	var breathe_target := sin(t * 2.4) if velocity.length() < 10.0 else 0.0
	breathe = lerpf(breathe, breathe_target, 1.0 - exp(-12.0 * delta))
	aim_hold = maxf(0.0, aim_hold - delta)
	flash_t = maxf(0.0, flash_t - delta)

	firing = main.hud.fire_held() or Input.is_key_pressed(KEY_SPACE) or main.auto_fire
	var aim: Vector2 = main.tick_weapons(self, "player", lo, cds, delta)
	if aim != Vector2.ZERO:
		facing_target = aim.angle()
		if absf(aim.x) > 0.05:
			flip = aim.x < 0.0
		aim_hold = 0.3
		flash_t = 0.08

	if aim_hold <= 0.0 and velocity.length() > 10.0:
		facing_target = velocity.angle()
		if absf(velocity.x) > 10.0:
			flip = velocity.x < 0.0
	facing = lerp_angle(facing, facing_target, minf(1.0, 15.0 * delta))
	var held_id := _manual_weapon_id(lo) if firing else ""
	var held_dir := manual_aim_dir if manual_aim_t > 0.0 else Vector2.from_angle(facing)
	weapon_props.set_held(held_id, held_dir, delta)
	queue_redraw()


## Данные кадра для анимации смерти: текстура, число кадров, текущий кадр.
## Вынесено сюда, чтобы main.gd не лез во внутренние поля hero.
func death_frame_data() -> Dictionary:
	return {
		"tex": walk_tex if walk_tex else tex,
		"frames": WALK_FRAMES if walk_tex else 1,
		"frame": frame,
		"flip": flip,
		"h": SPRITE_H
	}


## Сбрасывает виртуальный стик (после паузы выбора палец мог уже оторваться).
func reset_input() -> void:
	touching = false
	touch_index = -1


## Выстрел оружия: запускает вспышку реквизита и короткую отдачу спрайта.
func weapon_fired(id: String, dir: Vector2) -> void:
	weapon_props.trigger(id, dir)
	if dir != Vector2.ZERO:
		var d := dir.normalized()
		recoil_dir = -d  # перезаписываем сдвиг, чтобы одновременные залпы не складывались
		recoil_t = RECOIL_TIME
		if main._manual_weapon(id):
			manual_aim_dir = d
			manual_aim_t = 0.45


func _manual_weapon_id(lo) -> String:
	for id in lo.levels:
		if main._manual_weapon(id):
			return id
	return ""


func _muzzle_flash(ofs: Vector2) -> void:
	if flash_t > 0.0:
		var dir := -1.0 if flip else 1.0
		var lens: Vector2 = LENS.get(Recorder.hero, Vector2(0.0, -16.0))
		draw_circle(
			ofs + Vector2(lens.x * dir + 10.0 * dir, lens.y), 10.0 * flash_t / 0.08, Color(1.0, 0.96, 0.31, 0.9)
		)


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
	if walk_tex:
		Art.shadow(self, 24.0, 0.35, SPRITE_H / 2.0 - 4.0)
		Art.sprite_frame(self, walk_tex, WALK_FRAMES, frame, SPRITE_H, flip, Color.WHITE, ofs)
		_muzzle_flash(ofs)
	elif tex:
		Art.shadow(self, 24.0, 0.35, SPRITE_H / 2.0 - 4.0)
		Art.sprite(self, tex, SPRITE_H, flip, bob, Color.WHITE, ofs, lean, breathe)
		_muzzle_flash(ofs)
	else:
		draw_circle(Vector2.ZERO, 28.0, Color(0.0, 0.94, 1.0, 0.07))  # мягкое свечение
		Art.shadow(self, 16.0)
		var rec_on := fmod(Time.get_ticks_msec() / 1000.0, 1.0) < 0.5
		Art.clerk(self, facing, Art.WHITE, Art.CYAN, Art.YELLOW, bob, rec_on, flash_t / 0.08, ofs)
	weapon_props.draw(self, 1.0, ofs)
