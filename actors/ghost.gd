extends Node2D
## Копия: повторяет записанный путь и атакует так же, как игрок.
## Кадры те же, что у игрока (hero_sprite.gd): красный и голубой силуэты со сдвигом (RGB), бледное ядро,
## полосы VHS и редкий глитч-рывок. Чем старше дубль (age), тем темнее и глитчевее.

const Art := preload("res://core/art.gd")
const LoadoutScript := preload("res://weapons/loadout.gd")
const HeroSprite := preload("res://actors/hero_sprite.gd")
const WeaponPropsScript := preload("res://weapons/weapon_props.gd")
const SPRITE_H := 80.0

var path := PackedVector2Array()
var start_levels := {}  # плёнки на начало записанного дубля
var events: Array = []  # [[тик, id], ...] выборы внутри дубля
var ev_i := 0
var lo  # набор плёнок копии
var age := 0
var idx := 0
var cds := {}
var main

var t := 0.0
var sprite: HeroSprite
var facing := 0.0
var facing_target := 0.0
var aim_hold := 0.0
var jitter := 0.0
var jitter_x := 0.0
var weapon_props := WeaponPropsScript.new()


func _ready() -> void:
	main = get_parent()
	add_to_group("ghosts")
	lo = LoadoutScript.new()
	lo.levels = start_levels.duplicate()
	lo.set_hero(Recorder.hero)
	sprite = HeroSprite.new(Recorder.hero)
	if path.size() > 0:
		position = path[0]


## Перемотка на тик записи (REWIND героя): шаг абсолютный, потому что копии не останавливаются на смерти героя
## и успевают уйти вперёд. Сборку пересобираем по событиям, чтобы она совпала со сборкой героя в этой точке.
func seek(tick: int) -> void:
	idx = tick
	if path.size() > 0:  # при tick == 0 — начало записи, иначе копия стоит не там до следующего тика
		position = path[clampi(tick, 1, path.size()) - 1]
	lo.levels = start_levels.duplicate()
	ev_i = 0
	while ev_i < events.size() and events[ev_i][0] <= idx:
		lo.add(events[ev_i][1])
		ev_i += 1
	cds.clear()
	weapon_props.clear()


func _physics_process(delta: float) -> void:
	t += delta
	while ev_i < events.size() and events[ev_i][0] <= idx:
		lo.add(events[ev_i][1])
		ev_i += 1
	var prev := position
	if idx < path.size():
		position = path[idx]
		idx += 1
	var step := position - prev

	var ratio := clampf(step.length() / delta / 340.0, 0.0, 1.0)
	aim_hold = maxf(0.0, aim_hold - delta)
	weapon_props.tick(delta)

	if main.is_playing():
		var aim: Vector2 = main.tick_weapons(self, "ghost", lo, cds, delta)
		if aim != Vector2.ZERO:
			facing_target = aim.angle()
			aim_hold = maxf(0.3, sprite.toss_time())
	if aim_hold <= 0.0 and step.length() > 0.5:
		facing_target = step.angle()
	facing = lerp_angle(facing, facing_target, minf(1.0, 15.0 * delta))
	sprite.left.wear(lo)
	sprite.tick(ratio, Vector2.from_angle(facing_target), step.normalized(), delta)

	jitter = maxf(0.0, jitter - delta)
	if jitter <= 0.0 and randf() < 0.01:
		jitter = 0.1
		jitter_x = randf_range(-1.0, 1.0) * (4.0 + age * 2.0)
	queue_redraw()


func weapon_fired(id: String, dir: Vector2) -> void:
	if sprite.throws(id):
		sprite.toss()
	elif not sprite.fire_left(id):
		weapon_props.trigger(id, dir)


## Вот-вот выстрелит оружие левой руки: поднимает его и поворачивается к цели.
func raise_left(id: String, way: Vector2) -> void:
	facing_target = way.angle()
	aim_hold = 0.1
	sprite.raise(id)


## Копия ловит вернувшуюся кассету так же, как герой.
func catch_tape(way: Vector2) -> void:
	if sprite.catch_tape():
		facing_target = way.angle()
		aim_hold = 0.3


## Пока луч фонаря горит, копия держит фонарь и смотрит туда, куда он светит.
func hold_lamp(id: String, dir: Vector2, _is_search: bool) -> void:
	if sprite.shine(id):
		facing_target = dir.angle()
		aim_hold = 0.1


func _draw() -> void:
	var a := maxf(0.3, 0.85 - 0.18 * age)
	var ofs := Vector2(jitter_x if jitter > 0.0 else 0.0, 0.0)
	Art.shadow(self, 26.0, 0.5 * a, SPRITE_H / 2.0 - 4.0)
	sprite.draw_copy(self, ofs, a, t)
	weapon_props.draw(self, a)
