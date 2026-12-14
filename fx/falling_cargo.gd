extends Node2D
## Груз крана: тень ползёт за героем, контейнер качается над ним, тень замирает — и он падает. Бьёт всех, кто под ним, и
## стоит преградой, пока кран не поднимет его назад. Контейнер — предмет листа порта, его рисует толпа (movers в
## arena_set.gd). Место узла — середина тени на полу.

const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Art := preload("res://core/art.gd")
const WaveScript := preload("res://fx/ground_wave.gd")

const TRACK := 1.25  # тень идёт за героем
const LOCK := 0.62  # замерла: пора отбегать
const FALL := 0.24
const REST := 2.8
const LIFT := 0.8
const CHASE := 165.0  # px/с: бегущего не догонит
const HIGH := 800.0
const HANG := 340.0  # так высоко висит, пока целится
const DAMAGE := 70.0
const HALF := Vector2(1.18, 0.74)  # половины груза, м; чуть шире картинки
const STEP := Vector2(42.4, 25.5)  # метр предмета на экране: x + y вбок, x - y вниз
const HOOK := 102.0  # крюк над полом груза
const AMBER := Color("ffb52e")

var main
var t := 0.0
var _high := HIGH
var _is_down := false
var _is_up := false
var _floor: Node2D


func _ready() -> void:
	add_to_group("fx")
	add_to_group("lamps")
	z_index = 3
	_floor = Node2D.new()
	_floor.z_index = -6  # под ногами
	_floor.draw.connect(_draw_floor)
	add_child(_floor)
	main.backdrop.arena_set.movers[self] = ["cargo", position, false, _high, false]
	Sound.play("switch", 0.5, 4.0)


func _exit_tree() -> void:
	if not is_instance_valid(main.backdrop):  # игра закрывается
		return
	var arena = main.backdrop.arena_set
	if arena.movers.has(self):
		var was_solid: bool = arena.movers[self][4]
		if was_solid:
			arena.settle(self, false)
		arena.movers.erase(self)


func lamp() -> Vector3:
	return Vector3(position.x, position.y, 190.0)


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	var before := t
	t += delta
	if t < TRACK:
		position = position.move_toward(main.player.position + Vector2(0.0, 36.0), CHASE * delta)
		_high = lerpf(HIGH, HANG, smoothstep(0.0, 1.0, t / TRACK))
	elif t < TRACK + LOCK:
		_high = HANG + 5.0 * sin(t * 46.0)  # трос трещит
		if before < TRACK:
			Sound.play("gun_aim", 0.55, 3.0)
	elif t < TRACK + LOCK + FALL:
		if before < TRACK + LOCK:
			Sound.play("dash", 0.5, 6.0)
		var k := (t - TRACK - LOCK) / FALL
		_high = HANG * (1.0 - k * k)
	elif not _is_down:
		_land()
	elif t > TRACK + LOCK + FALL + REST:
		_raise()
	if t > TRACK + LOCK + FALL + REST + LIFT:
		queue_free()
		return
	var mover: Array = main.backdrop.arena_set.movers.get(self, [])
	if not mover.is_empty():  # место сменилось — декорации уже другие
		mover[1] = position
		mover[3] = _high
	queue_redraw()
	_floor.queue_redraw()


## Стоит ли нога под грузом.
func is_under(foot: Vector2) -> bool:
	var spot := (foot - position) / STEP
	return absf(spot.x + spot.y) * 0.5 < HALF.x and absf(spot.x - spot.y) * 0.5 < HALF.y


func _land() -> void:
	_is_down = true
	_high = 0.0
	Sound.play("explosion", 0.9, 0.0)
	Sound.play("stamp", 0.55, 3.0)
	main.cam.shake(0.5)
	var wave := WaveScript.new()
	wave.position = position - Vector2(0.0, Ground.FEET)
	wave.radius = 130.0
	wave.color = Color("9fb0c4")
	wave.life = 0.45
	main.add_child(wave)
	if is_under(main.player.position + Vector2(0.0, 36.0)):
		main.player_died()
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e.dead and is_under(e.position + Vector2(0.0, e.h / 2.0)):
			e.hit(DAMAGE, "ghost")
	var arena = main.backdrop.arena_set
	if arena.movers.has(self):
		arena.movers[self][1] = position
		arena.settle(self, true)


func _raise() -> void:
	var arena = main.backdrop.arena_set
	if not _is_up:
		_is_up = true
		Sound.play("switch", 0.5, 2.0)
		if arena.movers.has(self):
			arena.settle(self, false)
	var k := (t - TRACK - LOCK - FALL - REST) / LIFT
	_high = HIGH * k * k


static func _corner(x: float, y: float) -> Vector2:
	return Vector2((x + y) * STEP.x, (x - y) * STEP.y)


func _outline(k: float) -> PackedVector2Array:
	var half := HALF * k
	return PackedVector2Array(
		[_corner(-half.x, -half.y), _corner(half.x, -half.y), _corner(half.x, half.y), _corner(-half.x, half.y)]
	)


func _draw_floor() -> void:
	if _is_up:
		return
	var k := minf(1.0, t / (TRACK + LOCK))
	_floor.draw_colored_polygon(_outline(0.6 + 0.4 * k), Color(0.01, 0.0, 0.05, 0.34 + 0.34 * k))
	if _is_down:
		return
	var is_locked := t >= TRACK
	var hot := 0.5 + 0.5 * sin(t * (44.0 if is_locked else 12.0))
	var paint := AMBER.lerp(Color("ff4a38"), hot if is_locked else 0.0)
	var ring := _outline(1.0)
	if is_locked:
		_floor.draw_colored_polygon(ring, Color(paint, 0.16 + 0.18 * hot))
	ring.append(ring[0])
	_floor.draw_polyline(ring, Art.DARK, 7.0)
	_floor.draw_polyline(ring, paint, 3.4)
	for i in 4:  # уголки сходятся к середине: сюда и упадёт
		var from: Vector2 = ring[i]
		var pull := 0.30 + 0.16 * sin(t * 9.0)
		var tip := from * (1.0 - pull)
		for along: Vector2 in [ring[i + 1] - from, ring[i - 1 if i > 0 else 3] - from]:
			_floor.draw_line(tip, tip + along.normalized() * 15.0, Art.DARK, 8.0)
			_floor.draw_line(tip, tip + along.normalized() * 15.0, paint, 4.5)


func _draw() -> void:
	var top := Vector2(0.0, -_high - HOOK)
	draw_line(top, top - Vector2(0.0, 900.0), Color("120a26"), 7.0)
	draw_line(top, top - Vector2(0.0, 900.0), Color("8e98ac"), 3.0)
	if _is_down:
		var dust := clampf(1.0 - (t - TRACK - LOCK - FALL) / 0.5, 0.0, 1.0)
		if dust > 0.0 and not _is_up:
			for i in 10:
				var spot := Vector2.from_angle(i * TAU / 10.0) * Vector2(104.0, 62.0) * (1.25 - 0.35 * dust)
				FxKit.glow(self, spot, 30.0 + 26.0 * (1.0 - dust), Color(0.66, 0.72, 0.80, 0.55 * dust))
