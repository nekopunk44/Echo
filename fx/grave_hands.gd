extends Node2D
## Костяные руки склепа: пол трескается, и из него вырастают руки. Не убивают, а держат: герой в их круге еле идёт,
## враги стоят на месте. Опасны тем, кто идёт следом. Место узла — точка на полу.

const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Art := preload("res://core/art.gd")
const Hands := preload("res://assets/biomes/crypt/hands.png")

const IS_DEADLY := false
const WARN := 1.0
const HOLD := 3.0
const SINK := 0.35
const RADIUS := 92.0
const SLOW := 0.34  # во сколько раз медленнее идёт герой
const COUNT := 11
const CELL := Vector2(110, 150)
const SIZE := Vector2(40, 54.5)
const GLOW := Color(0.25, 1.0, 0.60)

var main
var t := 0.0
var _floor: Node2D
var _hands: Array = []  # [место, вид, отражена, когда вылезла, качание]
var _is_up := false


func _ready() -> void:
	add_to_group("fx")
	add_to_group("lamps")
	z_index = -1
	_floor = Node2D.new()
	_floor.z_index = -1
	_floor.draw.connect(_draw_floor)
	add_child(_floor)
	for i in COUNT:
		var angle := i * 2.39996 + randf_range(-0.2, 0.2)  # золотой угол: ложатся ровно, но не рядами
		var far := RADIUS * 0.94 * sqrt((i + 0.6) / COUNT)
		var spot := Vector2(cos(angle), sin(angle) * Ground.SQUASH) * far * Ground.WIDE
		_hands.append([spot, randi() % 3, randf() < 0.5, randf_range(0.0, 0.25), randf() * TAU])
	_hands.sort_custom(func(a: Array, b: Array) -> bool: return a[0].y < b[0].y)
	Sound.play("glitch", 0.5, 2.0)


## Где светло: трещины горят зеленью, иначе в темноте их не увидеть.
func lamp() -> Vector3:
	return Vector3(position.x, position.y, RADIUS * 1.9)


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	t += delta
	if not _is_up and t >= WARN:
		_is_up = true
		Sound.play("stamp", 1.4, -2.0)
		Sound.play("switch", 0.5, 3.0)
		main.cam.shake(0.2)
	if t >= WARN + HOLD + SINK:
		queue_free()
		return
	if _is_up and t < WARN + HOLD:
		_grab()
	queue_redraw()
	_floor.queue_redraw()


func _grab() -> void:
	if Ground.far(main.player.position + Vector2(0.0, 36.0) - position) < RADIUS:
		main.player.mire(0.12, SLOW)
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.kind != 6 and not e.dead and not e.kind in e.GHOSTLY:
			if Ground.far(e.position + Vector2(0.0, e.h / 2.0) - position) < RADIUS:
				e.freeze(0.12)


func _draw_floor() -> void:
	var gone := clampf((t - WARN - HOLD) / SINK, 0.0, 1.0)
	var k := clampf(t / WARN, 0.0, 1.0)
	_floor.draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.6))
	FxKit.glow(_floor, Vector2.ZERO, RADIUS * 1.7, Color(GLOW, 0.42 * k * (1.0 - gone)))
	Ground.lay(_floor, 0.0)
	_floor.draw_circle(Vector2.ZERO, RADIUS * k, Color(0.01, 0.05, 0.04, 0.45 * (1.0 - gone)))
	for i in 9:  # трещины ползут от середины
		var way := Vector2.from_angle(i * TAU / 9.0 + 0.3)
		var long := RADIUS * (0.72 + 0.28 * sin(i * 2.7)) * k
		var line := PackedVector2Array(
			[way * 8.0, way.rotated(0.18) * long * 0.45, way.rotated(-0.06) * long * 0.75, way * long]
		)
		_floor.draw_polyline(line, Color(0.01, 0.03, 0.03, 1.0 - gone), 7.0)
		_floor.draw_polyline(line, Color(GLOW, (0.55 + 0.35 * sin(t * 16.0 + i)) * (1.0 - gone)), 2.6)
	for i in 14:
		var from := i * TAU / 14.0 - t * 0.6
		_floor.draw_arc(Vector2.ZERO, RADIUS, from, from + TAU / 24.0, 5, Color(GLOW, 0.9 * (1.0 - gone)), 4.0)
	Ground.rise(_floor)


func _draw() -> void:
	if not _is_up:
		return
	for hand: Array in _hands:
		var since := t - WARN - float(hand[3])
		if since <= 0.0:
			continue
		var out := minf(1.0, since / 0.16) * (1.0 + 0.22 * exp(-since * 7.0) * sin(since * 26.0))
		out *= 1.0 - clampf((t - WARN - HOLD - float(hand[3]) * 0.4) / SINK, 0.0, 1.0)
		if out <= 0.02:
			continue
		# Рука растёт из пола: видна верхняя часть картинки, остальное ещё под плитой.
		var tall := minf(out, 1.0)
		var lean := 0.16 * sin(t * 5.0 + float(hand[4])) + 0.06 * sin(t * 13.0 + float(hand[4]))
		draw_set_transform(hand[0], lean, Vector2(-1.0 if hand[2] else 1.0, maxf(1.0, out)))
		var box := Rect2(-SIZE.x / 2.0, -SIZE.y * tall, SIZE.x, SIZE.y * tall)
		draw_texture_rect_region(Hands, box, Rect2(CELL.x * hand[1], 0.0, CELL.x, CELL.y * tall), Color(1.3, 1.4, 1.3))
	draw_set_transform(Vector2.ZERO)
