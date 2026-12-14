extends Node2D
## Луч фонаря: следит за ближайшим врагом и жжёт всё в конусе.
## Чем дольше враг в луче, тем сильнее ожог (если ramp > 0). Против жанра «Ужасы» урон ×1.5.
## Рисуется растром (beam.gdshader): конус, пятно света на полу и пылинки. Луч выходит из стекла фонаря в руках героя:
## у Потапа он в правой, у остальных в левой, — и герой держит его, пока луч горит. is_search — огонь зажат, а врага
## нет: светит, куда смотрит.

const BeamShader := preload("res://weapons/beam.gdshader")
const TICK := 0.12
const MOTES := 9
const FADE := 0.12  # с: луч загорается и гаснет
const GROUND := 0.6  # пятно на полу сплюснуто, как и сам пол
const POOL_SIDES := 24
const SEARCH_POWER := 0.45  # поиск светит вполсилы: видно, что ещё не жжёт

static var _shared: ShaderMaterial

var owner_node: Node2D
var main
var source := "player"
var dir := Vector2.RIGHT
var damage := 0.45
var length := 260.0
var width := 36.0
var duration := 1.2
var ramp := 0.0
var is_search := false
var held := "flashlight"  # чем светят: фонарём или пультом с фонарём («Стоп-кадр»)

var t := 0.0
var tick_t := 0.0
var in_beam := {}  # id врага -> сколько секунд в луче


func _ready() -> void:
	add_to_group("bullets")
	add_to_group("lamps")
	if _shared == null:
		_shared = ShaderMaterial.new()
		_shared.shader = BeamShader
	material = _shared


## Луч разгоняет темноту склепа: кто с фонарём, тот видит дальше.
func lamp() -> Vector3:
	var spot := position + dir * length * 0.6
	return Vector3(spot.x, spot.y, length * 0.85)


func _physics_process(delta: float) -> void:
	t += delta
	if t >= duration or not is_instance_valid(owner_node):
		queue_free()
		return
	position = owner_node.position
	owner_node.hold_lamp(held, dir, is_search)
	if is_search:
		dir = Vector2.from_angle(owner_node.facing)
		if not owner_node.firing:
			put_out()
		queue_redraw()
		return

	# довернуть к ближайшему врагу
	var best = null
	var best_d := length * length * 1.6
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.dead or e.is_under():
			continue
		var d := position.distance_squared_to(e.position)
		if d < best_d:
			best_d = d
			best = e
	if best != null:
		var want: Vector2 = (best.position - position).normalized()
		var mixed := dir.lerp(want, minf(1.0, 10.0 * delta))
		dir = mixed.normalized() if mixed.length() > 0.01 else want

	tick_t -= delta
	if tick_t <= 0.0:
		tick_t = TICK
		_burn()
	queue_redraw()


## Погаснуть, не дожидаясь срока.
func put_out() -> void:
	duration = minf(duration, t + FADE)


func _burn() -> void:
	var seen := {}
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		var v: Vector2 = e.position - position
		var along := v.dot(dir)
		if along < -10.0 or along > length + e.hit_r:
			continue
		var half: float = width / 2.0 * (0.35 + 0.65 * clampf(along / length, 0.0, 1.0)) + e.hit_r * 0.5
		if absf(v.cross(dir)) > half:
			continue
		var id: int = e.get_instance_id()
		seen[id] = true
		in_beam[id] = float(in_beam.get(id, 0.0)) + TICK
		var k := 1.0
		if ramp > 0.0:
			k = 1.0 + minf(1.0, float(in_beam[id]) / ramp)
		if main.genre == 0:
			k *= 1.5
		e.hit(damage * k, source)
	for id in in_beam.keys():
		if not seen.has(id):
			in_beam.erase(id)


func _draw() -> void:
	var col := Color("fff44f") if source == "player" else Color("00f0ff")
	var fade := clampf(minf(t, duration - t) / FADE, 0.0, 1.0) * (SEARCH_POWER if is_search else 1.0)
	var flicker := 0.85 + 0.15 * sin(t * 61.0)  # лампа фонаря дрожит
	var glass := Vector2.ZERO
	if is_instance_valid(owner_node):
		glass = owner_node.sprite.light_spot(held, dir)
	var tip := dir * length
	var way := (tip - glass).normalized()
	var side := way.orthogonal()
	var near := side * width / 2.0 * 0.35
	var far := side * width / 2.0
	var tint := Color(col, fade * flicker)
	# Середина отдельной точкой: иначе на шве двух треугольников луч переламывается.
	for k: float in [-1.0, 1.0]:
		draw_polygon(
			PackedVector2Array([glass, glass + near * k, tip + far * k, tip]),
			PackedColorArray([tint, tint, tint, tint]),
			PackedVector2Array([Vector2.ZERO, Vector2(0, 1), Vector2.ONE, Vector2(1, 0)])
		)
	_draw_pool(tip, Vector2(1.0, GROUND) * width * 0.62, Color(tint, tint.a * 0.7))
	_draw_pool(glass, Vector2.ONE * 15.0, Color(tint, tint.a * 0.9))
	for i in MOTES:  # пылинки летят вдоль луча
		var along := fposmod(t * 170.0 / length + i * 0.14, 1.0)
		var drift := side * sin(i * 2.3) * width * 0.35 * along
		draw_rect(Rect2(glass.lerp(tip, along) + drift, Vector2.ONE * 2.5), Color(1, 1, 1, 0.8 * fade))


## Пятно света: ярче к середине.
func _draw_pool(center: Vector2, size: Vector2, tint: Color) -> void:
	var points := PackedVector2Array([center])
	var uvs := PackedVector2Array([Vector2.ZERO])
	var order := PackedInt32Array()
	for i in POOL_SIDES:
		points.append(center + Vector2.from_angle(TAU * i / POOL_SIDES) * size)
		uvs.append(Vector2(0, 1))
		order.append_array(PackedInt32Array([0, i + 1, (i + 1) % POOL_SIDES + 1]))
	var colors := PackedColorArray([tint])
	RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), order, points, colors, uvs)
