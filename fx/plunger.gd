extends Node2D
## Вантуз Водолаза на верёвке: летит по прямой, прилипает к герою и тащит его к хозяину, потом возвращается в ружьё.
## Сам не ранит: опасно то, к кому тянут и кто стоит по дороге. Можно упираться, уводить вбок или убить хозяина —
## верёвка сразу отпускает.

enum Step { OUT, STUCK, BACK, LOST }

const FxKit := preload("res://fx/fx_kit.gd")

const REACH := 340.0
const SPEED := 620.0
const BACK_SPEED := 700.0
const CATCH := 26.0  # так близко к герою — прилип
const PULL := 190.0  # px/с: меньше, чем бежит герой, но вырваться прямо назад долго
const HOLD := 1.15
const LET_GO := 74.0  # притянул вплотную: дальше Водолаз справится сам
const SLOW := 0.72
const FADE := 0.4
const MUZZLE := 30.0
const UP := -6.0  # ружьё выше середины фигуры
const INK := Color("120a26")
const ROPE := Color("b4976a")
const CUP := Color("a8404a")
const CUP_LOW := Color("6e2a3a")
const WOOD := Color("a87c50")

var main
var diver
var dir := Vector2.RIGHT
var step := Step.OUT
var _gone := 0.0
var _held := 0.0
var _lost := 0.0


static func fire(from) -> void:
	var cup: Node2D = new()
	cup.main = from.main
	cup.diver = from
	cup.dir = from.dash_dir
	cup.position = from.position + from.dash_dir * MUZZLE + Vector2(0.0, UP)
	from.main.add_child(cup)


func _ready() -> void:
	add_to_group("fx")
	add_to_group("lamps")
	z_index = 2


func lamp() -> Vector3:
	return Vector3(position.x, position.y + 30.0, 80.0)


func _muzzle() -> Vector2:
	return diver.position + Vector2(dir.x * MUZZLE, dir.y * MUZZLE * 0.7 + UP)


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	queue_redraw()
	if step == Step.LOST:
		_lost += delta
		if _lost > FADE:
			queue_free()
		return
	if not is_instance_valid(diver) or diver.dead:
		step = Step.LOST
		return
	if diver.freeze_t > 0.0:
		return
	if diver.blind_t > 0.0 and step != Step.BACK:
		step = Step.BACK
	match step:
		Step.OUT:
			_fly(delta)
		Step.STUCK:
			_pull(delta)
		Step.BACK:
			_return(delta)


func _fly(delta: float) -> void:
	position += dir * SPEED * delta
	_gone += SPEED * delta
	if position.distance_to(main.player.position) < CATCH:
		step = Step.STUCK
		Sound.play("stamp", 1.5, -1.0)
		main.cam.shake(0.12)
		main.player.hurt()
		return
	var feet := Vector2(0.0, 40.0)
	if _gone >= REACH or main.backdrop.arena_set.obstacles.outside(position + feet, 4.0) != position + feet:
		step = Step.BACK


func _pull(delta: float) -> void:
	_held += delta
	var hero: Vector2 = main.player.position
	var way := _muzzle() - hero
	if _held >= HOLD or way.length() < LET_GO:
		step = Step.BACK
		Sound.play("stamp", 1.9, -5.0)
		return
	# Рывками: он перебирает верёвку руками.
	var jerk := 0.6 + 0.8 * maxf(0.0, sin(_held * 22.0))
	main.player.position = hero + way.normalized() * PULL * jerk * delta
	main.player.mire(0.08, SLOW)
	position = main.player.position + way.normalized() * 10.0
	dir = -way.normalized()


func _return(delta: float) -> void:
	position = position.move_toward(_muzzle(), BACK_SPEED * delta)
	if position.distance_to(_muzzle()) < 6.0:
		diver.catch_rope()
		queue_free()


func _draw() -> void:
	var fade := 1.0 - _lost / FADE
	if is_instance_valid(diver) and not diver.dead:
		_draw_rope(to_local(_muzzle()))
	draw_set_transform(Vector2.ZERO, dir.angle(), Vector2.ONE)
	draw_line(Vector2(-20.0, 0.0), Vector2(4.0, 0.0), Color(INK, fade), 7.0)
	draw_line(Vector2(-19.0, 0.0), Vector2(4.0, 0.0), Color(WOOD, fade), 3.4)
	var flat := 0.62 if step == Step.STUCK else 1.0  # прижался к герою — сплющен
	var cup := PackedVector2Array(
		[
			Vector2(1, -3.5),
			Vector2(6 * flat, -9),
			Vector2(12 * flat, -11),
			Vector2(12 * flat, 11),
			Vector2(6 * flat, 9),
			Vector2(1, 3.5)
		]
	)
	draw_colored_polygon(FxKit.grown(cup, 2.8), Color(INK, fade))
	draw_colored_polygon(cup, Color(CUP, fade))
	draw_line(Vector2(12.0 * flat, -9.5), Vector2(12.0 * flat, 9.5), Color(CUP_LOW, fade), 3.0)
	draw_line(Vector2(5.0 * flat, -5.0), Vector2(9.0 * flat, -7.0), Color(1.0, 0.8, 0.78, 0.8 * fade), 2.0)
	draw_set_transform(Vector2.ZERO)


## Натянута, пока тянет, и провисает, пока летит.
func _draw_rope(to: Vector2) -> void:
	var line := PackedVector2Array()
	var sag := 3.0 if step == Step.STUCK else 16.0
	var from := -dir * 19.0
	for i in 15:
		var k := i / 14.0
		var wave := sin(k * 18.0 + _gone * 0.05) * (0.0 if step == Step.STUCK else 2.5)
		line.append(from.lerp(to, k) + Vector2(0.0, sin(k * PI) * sag + wave))
	draw_polyline(line, INK, 6.0)
	draw_polyline(line, ROPE, 2.8)
