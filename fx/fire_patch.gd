extends Node2D
## Огонёк на полу за Каскадёром: вспыхнул, погорел и погас. Пока разгорается, не ранит. Место узла — точка на полу.

const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const BORN := 0.3  # только занялся: можно перешагнуть
const LIFE := 2.3
const FADE := 0.4
const RADIUS := 20.0
const CROWDED := 40  # больше стольких огоньков разом не бывает: старые гаснут раньше
const INK := Color("120a26")
const PAINTS := [Color("e8641c"), Color("ffb238"), Color("fff0a0")]
const WARM := Color(1.0, 0.50, 0.16)

static var _fires: Array = []

var main
var t := 0.0
var _seed := randf() * TAU


static func light(host, at: Vector2) -> void:
	_fires = _fires.filter(func(fire) -> bool: return is_instance_valid(fire))
	if _fires.size() >= CROWDED:
		_fires[0].t = maxf(_fires[0].t, LIFE - FADE)
		_fires.pop_front()
	var fire: Node2D = new()
	fire.main = host
	fire.position = at
	_fires.append(fire)
	host.add_child(fire)


func _ready() -> void:
	add_to_group("fx")
	add_to_group("lamps")
	z_index = -1


func lamp() -> Vector3:
	return Vector3(position.x, position.y, 90.0)


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	t += delta
	if t >= LIFE:
		queue_free()
		return
	if t > BORN and t < LIFE - FADE * 0.5:
		if Ground.far(main.player.position + Vector2(0.0, 36.0) - position) < RADIUS:
			main.player_died()
	queue_redraw()


func _draw() -> void:
	var k := smoothstep(0.0, BORN, t) * (1.0 - smoothstep(LIFE - FADE, LIFE, t))
	draw_texture_rect(FxKit.glow_texture(), Rect2(-30.0, -17.0, 60.0, 34.0), false, Color(0.02, 0.0, 0.04, 0.75 * k))
	draw_texture_rect(FxKit.glow_texture(), Rect2(-46.0, -34.0, 92.0, 60.0), false, Color(WARM, 0.34 * k))
	var mesh := FxKit.shape("floor_fire", _flames)
	# Два пучка качаются навстречу друг другу: одна сетка, а огонь живой.
	for side: float in [-1.0, 1.0]:
		var beat := sin(t * 11.0 + _seed + side * 1.3)
		var size := Vector2(side * (0.92 - 0.10 * beat), 0.86 + 0.20 * beat) * k
		draw_mesh(
			mesh,
			null,
			Transform2D(0.10 * sin(t * 7.0 + _seed * side), size, 0.0, Vector2(side * 7.0, side * 2.5 + 3.0))
		)


## Три языка: тушь, рыжий, жёлтый, светлый у основания.
static func _flames() -> Array:
	var parts := []
	var outline := PackedVector2Array(
		[
			Vector2(-17, 2),
			Vector2(-19, -8),
			Vector2(-14, -22),
			Vector2(-9, -13),
			Vector2(-5, -20),
			Vector2(1, -39),
			Vector2(7, -21),
			Vector2(10, -14),
			Vector2(15, -25),
			Vector2(18, -9),
			Vector2(16, 2),
			Vector2(0, 7),
		]
	)
	parts.append([FxKit.grown(outline, 2.6), INK])
	for i in PAINTS.size():
		var small := PackedVector2Array()
		for p in outline:
			small.append(Vector2(p.x * (1.0 - 0.25 * i), 5.0 + (p.y - 5.0) * (1.0 - 0.33 * i)))
		parts.append([small, PAINTS[i]])
	return parts
