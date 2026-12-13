extends Node2D
## Лужа зелья Лаборанта: пузырится несколько секунд, герой в ней вязнет. Не убивает. Место узла — точка на полу.

const Ground := preload("res://fx/ground.gd")

const LIFE := 4.5
const SLOW := 0.5
const INK := Color("120a26")
const ACID := Color("5f8f2c")
const SHINE := Color("a6e04c")
const CROWDED := 8  # больше стольких луж разом не бывает: старые высыхают раньше

static var _pools: Array = []

var main
var radius := 52.0
var t := 0.0
var _seed := randf() * TAU


func _ready() -> void:
	add_to_group("fx")
	add_to_group("lamps")
	z_index = -2
	_pools = _pools.filter(func(pool) -> bool: return is_instance_valid(pool))
	_pools.append(self)
	if _pools.size() > CROWDED:
		_pools[0].t = maxf(_pools[0].t, LIFE - 0.4)


func lamp() -> Vector3:
	return Vector3(position.x, position.y, radius * 2.0)


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	t += delta
	if t >= LIFE:
		queue_free()
		return
	if Ground.far(main.player.position + Vector2(0.0, 36.0) - position) < radius * 0.92:
		main.player.mire(0.12, SLOW)
	queue_redraw()


func _draw() -> void:
	var k := minf(1.0, t / 0.18) * (1.0 - smoothstep(LIFE - 0.45, LIFE, t))
	if k <= 0.01:
		return
	Ground.lay(self, 0.0)
	for layer: Array in [[1.06, INK], [1.0, ACID], [0.72, ACID.lightened(0.14)]]:
		var ring := PackedVector2Array()
		for i in 26:
			var a := i * TAU / 26.0
			var wave := 1.0 + 0.10 * sin(a * 3.0 + _seed) + 0.07 * sin(a * 5.0 - _seed * 2.0 + t * 1.6)
			ring.append(Vector2.from_angle(a) * radius * wave * float(layer[0]) * k)
		draw_colored_polygon(ring, layer[1])
	for i in 7:  # пузыри растут и лопаются
		var beat := fmod(t * 1.3 + i * 0.37, 1.0)
		var spot := Vector2.from_angle(i * 2.4 + _seed) * radius * 0.62 * sqrt((i + 1.0) / 7.0)
		if beat < 0.82:
			draw_circle(spot, 9.0 * beat * k, INK)
			draw_circle(spot, 7.0 * beat * k, SHINE)
		else:
			draw_arc(spot, 9.0 + 14.0 * (beat - 0.82), 0.0, TAU, 12, Color(SHINE, (1.0 - beat) * 5.0), 2.0)
	Ground.rise(self)
