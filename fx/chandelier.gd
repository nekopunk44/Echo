extends Node2D
## Люстра замка: на полу качается тень и сжимается кольцо, сверху звенит цепь, потом люстра падает и бьёт всех, кто
## под ней, — и героя, и врагов. Обломки ещё немного горят, но уже не ранят. Место узла — точка на полу.

const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Art := preload("res://core/art.gd")
const Picture := preload("res://assets/biomes/castle/chandelier.png")

const WARN := 1.7
const FALL := 0.30  # последняя часть предупреждения: люстра уже летит
const HIGH := 720.0  # откуда летит, единиц экрана
const RADIUS := 82.0
const DAMAGE := 40.0
const REST := 1.5  # догорает
const SIZE := Vector2(178, 177)
const RIM := 60.0  # обод люстры выше нижнего края картинки на столько: на него она и падает
const WARM := Color(1.0, 0.62, 0.24)

var main
var t := 0.0
var _is_down := false
var _floor: Node2D
var _sparks: Array = []


func _ready() -> void:
	add_to_group("fx")
	z_index = 3
	_floor = Node2D.new()
	_floor.z_index = -4  # на полу, под ногами
	_floor.draw.connect(_draw_floor)
	add_child(_floor)
	Sound.play("switch", 0.6, 2.0)


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	var before := t
	t += delta
	for at: float in [0.45, 0.9]:  # цепь рвётся звено за звеном
		if before < at and t >= at:
			Sound.play("switch", 0.7 + at * 0.3, 3.0)
	if before < WARN - FALL and t >= WARN - FALL:
		Sound.play("dash", 0.6, 5.0)
	if not _is_down and t >= WARN:
		_land()
	if t >= WARN + REST:
		queue_free()
		return
	queue_redraw()
	_floor.queue_redraw()


func _land() -> void:
	_is_down = true
	Sound.play("explosion", 1.25, -3.0)
	Sound.play("stamp", 0.7)
	main.cam.shake(0.4)
	_sparks = FxKit.spray(18, 60.0, 150.0)
	if Ground.far(main.player.position + Vector2(0.0, 36.0) - position) < RADIUS:
		main.player_died()
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e.dead and Ground.far(e.position + Vector2(0.0, e.h / 2.0) - position) < RADIUS:
			e.hit(DAMAGE, "ghost")


func _draw_floor() -> void:
	Ground.lay(_floor, 0.0)
	if not _is_down:
		var k := t / WARN
		var sway := Vector2(sin(t * 7.0) * 10.0 * (1.0 - k), 0.0)
		_floor.draw_circle(sway, RADIUS * lerpf(0.45, 0.92, k), Color(0.03, 0.0, 0.08, 0.30 + 0.35 * k))
		_floor.draw_arc(Vector2.ZERO, RADIUS, 0.0, TAU, 48, Art.DARK, 7.0)
		for i in 12:
			var from := i * TAU / 12.0 + t * 0.9
			var paint := WARM.lerp(Color.WHITE, 0.5 + 0.5 * sin(k * k * 46.0) if k > 0.5 else 0.0)
			_floor.draw_arc(Vector2.ZERO, RADIUS, from, from + TAU / 20.0, 5, paint, 4.0)
		_floor.draw_arc(Vector2.ZERO, RADIUS * (1.0 - k) + 6.0, 0.0, TAU, 40, Color(WARM, 0.55), 3.0)
	else:
		var fade := 1.0 - (t - WARN) / REST
		_floor.draw_circle(Vector2.ZERO, RADIUS * 0.9, Color(0.03, 0.0, 0.08, 0.5 * fade))
		for i in 9:  # трещины в плитах
			var way := Vector2.from_angle(i * TAU / 9.0 + 0.3)
			var long := RADIUS * (0.7 + 0.35 * sin(i * 2.7))
			_floor.draw_polyline(
				[way * 24.0, way.rotated(0.14) * long * 0.6, way * long], Color(0.04, 0.01, 0.09, fade), 3.0
			)
	Ground.rise(_floor)
	if _is_down:
		_floor.draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.6))
		FxKit.glow(_floor, Vector2.ZERO, 150.0, Color(WARM, 0.55 * (1.0 - (t - WARN) / REST)))
		_floor.draw_set_transform(Vector2.ZERO)


func _draw() -> void:
	var corner := Vector2(-SIZE.x / 2.0, RIM - SIZE.y)
	if not _is_down:
		var k := (t - WARN + FALL) / FALL
		if k > 0.0:
			var high := HIGH * (1.0 - k * k)
			draw_line(Vector2(0.0, corner.y - high), Vector2(0.0, corner.y - high - 260.0), Color("2c2848"), 4.0)
			draw_texture_rect(Picture, Rect2(corner - Vector2(0.0, high), SIZE), false)
			FxKit.glow(self, Vector2(0.0, -high - 26.0), 150.0, Color(WARM, 0.55))
		return
	var since := t - WARN
	var squash := 0.62 + 0.10 * exp(-since * 9.0) * sin(since * 40.0)
	var fade := clampf((REST - since) / 0.45, 0.0, 1.0)
	draw_set_transform(Vector2(0.0, 14.0), 0.06, Vector2(1.06, squash))
	draw_texture_rect(Picture, Rect2(corner, SIZE), false, Color(0.86, 0.80, 0.86, fade))
	draw_set_transform(Vector2.ZERO)
	if since < 0.16:
		FxKit.glow(self, Vector2(0.0, -10.0), 210.0, Color(1.0, 0.86, 0.6, 0.9 * (1.0 - since / 0.16)))
	if since < 0.5:
		FxKit.streaks(self, _sparks, since / 0.5, WARM, 3.0)
