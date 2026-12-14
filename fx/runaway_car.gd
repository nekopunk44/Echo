extends Node2D
## Машина без водителя: на полу загорается полоса, слышно мотор, потом по ней через весь кадр пролетает машина и сбивает
## всех, кто стоит на пути. Сама машина — предмет листа парковки, её рисует толпа по глубине (movers в arena_set.gd).
## Место узла — точка на полу, через которую проходит полоса.

const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Art := preload("res://core/art.gd")

const WARN := 1.35
const LONG := 700.0  # в каждую сторону, по земле
const WIDE := 35.0  # полуширина полосы
const HALF := 72.0  # половина длины машины
const SPEED := 1180.0  # по земле
const DAMAGE := 60.0
const PUSH := 130.0  # сбитого отбрасывает вбок
const FADE := 0.5  # следы шин тают
const BODY := 30.0  # по такой ширине ищет дорогу без предметов
const TRIES := 9
const TRY_STEP := 24.0
const AMBER := Color("ffb52e")
const BEAM := Color(1.0, 0.92, 0.66)

var main
var t := 0.0
var _way := Vector2(1, 1).normalized()  # машина снята носом вправо вниз, поэтому едет только вниз: вправо или влево
var _is_gone := false
var _hit := {}  # кого уже сбила


func _init() -> void:
	if randf() < 0.5:
		_way.x = -_way.x


func _ready() -> void:
	add_to_group("fx")
	add_to_group("lamps")
	z_index = -3
	Sound.play("drone_call", 0.5, 4.0)
	Sound.play("gun_aim", 0.45, 2.0)


func _exit_tree() -> void:
	if not is_instance_valid(main.backdrop):  # игра закрывается
		return
	main.backdrop.arena_set.movers.erase(self)


## Из нескольких полос рядом выбрать ту, на которой меньше предметов: сквозь колонны машина ехать не должна.
func aim() -> void:
	var solids = main.backdrop.arena_set.obstacles
	var best := INF
	var chosen := [position, _way]
	for turn: float in [_way.x, -_way.x]:
		var way := Vector2(turn, _way.y)
		for i in TRIES:
			var shift := (i - TRIES / 2) * TRY_STEP
			var from := position + _screen(way.orthogonal() * shift)
			var price := absf(shift) * 0.01
			for k in range(-12, 13):
				var at := from + _screen(way * 40.0 * k)
				if solids.outside(at, BODY) != at:
					price += 1.0
			if price < best:
				best = price
				chosen = [from, way]
	position = chosen[0]
	_way = chosen[1]


func lamp() -> Vector3:
	var at := position + _screen(_way * clampf(_along(), -LONG, LONG))
	return Vector3(at.x, at.y, 240.0)


static func _screen(ground: Vector2) -> Vector2:
	return Vector2(ground.x, ground.y * Ground.SQUASH) * Ground.WIDE


## Где машина на полосе сейчас.
func _along() -> float:
	return -LONG + SPEED * (t - WARN)


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	var before := t
	t += delta
	if before < WARN - 0.35 and t >= WARN - 0.35:
		Sound.play("dash", 0.55, 7.0)
	if t >= WARN and not _is_gone:
		var at := _along()
		main.backdrop.arena_set.movers[self] = ["runaway", position + _screen(_way * at), _way.x < 0.0, 0.0, false]
		_run_over(at)
		if before < WARN:
			Sound.play("explosion", 0.8, -7.0)
			main.cam.shake(0.25)
		if at > LONG:
			_is_gone = true
			main.backdrop.arena_set.movers.erase(self)
	if t >= WARN + 2.0 * LONG / SPEED + FADE:
		queue_free()
		return
	queue_redraw()


func _is_under(foot: Vector2, at: float) -> bool:
	var spot := Vector2((foot - position).x, (foot - position).y / Ground.SQUASH) / Ground.WIDE
	return absf(spot.dot(_way.orthogonal())) < WIDE and absf(spot.dot(_way) - at) < HALF


func _run_over(at: float) -> void:
	if _is_under(main.player.position + Vector2(0.0, 36.0), at):
		main.player_died()
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.dead or _hit.has(e) or not _is_under(e.position + Vector2(0.0, e.h / 2.0), at):
			continue
		_hit[e] = true
		var aside := _screen(_way.orthogonal()).normalized()
		e.shove = aside * PUSH * (1.0 if (e.position - position).dot(aside) > 0.0 else -1.0)
		main.hit_fx.add_pow(e.position, 46.0, "ghost")
		e.hit(DAMAGE, "ghost")


func _draw() -> void:
	Ground.lay(self, 0.0)
	var side := _way.orthogonal() * WIDE
	var at := _along()
	if not _is_gone:
		_draw_lane(side, maxf(-LONG, at + HALF))
	if t > WARN:  # горелая резина за машиной
		var fade := 1.0 - smoothstep(0.0, FADE, t - WARN - 2.0 * LONG / SPEED)
		var end := minf(LONG, at)
		for edge: Vector2 in [side * 0.62, -side * 0.62]:
			draw_line(-_way * LONG + edge, _way * end + edge, Color(0.03, 0.02, 0.06, 0.55 * fade), 9.0)
	Ground.rise(self)
	if not _is_gone:  # свет фар бежит впереди машины
		var nose := clampf(at + 150.0, -LONG, LONG)
		var k := smoothstep(WARN - 0.5, WARN, t)
		for i in 3:
			FxKit.glow(self, _screen(_way * (nose + 75.0 * i)), 120.0 + 20.0 * i, Color(BEAM, 0.42 * k))


## Полоса и бегущие по ней углы: туда она и поедет. Перед рывком всё мигает.
func _draw_lane(side: Vector2, from: float) -> void:
	var k := minf(1.0, t / WARN)
	var reach := lerpf(-LONG, LONG, minf(1.0, k * 2.4))
	if reach <= from:
		return
	var hot := 0.5 + 0.5 * sin(k * k * 46.0)
	var paint := AMBER.lerp(Color("ff5a3c"), hot * k)
	draw_colored_polygon(
		PackedVector2Array([_way * from + side, _way * reach + side, _way * reach - side, _way * from - side]),
		Color(paint, 0.12 + 0.12 * k + 0.10 * hot * k)
	)
	for edge: Vector2 in [side, -side]:
		draw_line(_way * from + edge, _way * reach + edge, Art.DARK, 7.0)
		draw_line(_way * from + edge, _way * reach + edge, paint, 3.0)
	for i in 15:
		var spot := _way * (fmod(i * 100.0 + t * 320.0, LONG * 2.0 + 100.0) - LONG)
		if spot.dot(_way) > from + 20.0 and spot.dot(_way) < reach:
			var arrow := PackedVector2Array([spot - _way * 22.0 + side * 0.62, spot, spot - _way * 22.0 - side * 0.62])
			draw_polyline(arrow, Art.DARK, 11.0)
			draw_polyline(arrow, paint, 6.0)
