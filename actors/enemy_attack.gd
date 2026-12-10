extends Node2D
## Атаки врагов: опасное место на полу и пуля стрелка. Место размечено (fx/zone.gdshader): граната прилетает к нему
## по дуге, скачет и мигает, а сканер наводит сетку и бьёт столбом света (fx/scan_strike.gd).

enum Kind { ZONE, BULLET }

const Ground := preload("res://fx/ground.gd")
const BoomScript := preload("res://fx/boom.gd")
const StrikeScript := preload("res://fx/scan_strike.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Pineapple := preload("res://assets/pineapple.webp")
const ZoneShader := preload("res://fx/zone.gdshader")

const INK := Color("120a26")
const FLIGHT := 0.42  # какую долю срока граната летит, остальное лежит и мигает
const FRUIT_H := 34.0  # рост ананаса в полёте, как в руке у Гренадёра
const HOP := 0.16  # и сколько ещё подскакивает
const BULLET_SPEED := 600.0
const BULLET_HIT_R := 18.0
const BULLET_LIFE := 2.5

var kind := Kind.ZONE
var main
var color := Color("ff2e88")
var radius := 70.0
var fuse := 1.0
var dir := Vector2.RIGHT
var elapsed := 0.0
var boom_sound := "grenade_boom"
var from := Vector2.INF  # откуда бросили; не сказано — граната уже на месте
var is_scan := false
var _look: ShaderMaterial
var _body: Node2D  # сама граната: лежит на земле, но выше разметки


func _ready() -> void:
	add_to_group("fx")
	z_index = -1 if kind == Kind.ZONE else 1
	if kind == Kind.ZONE:
		_build_zone()


func _build_zone() -> void:
	_look = ShaderMaterial.new()
	_look.shader = ZoneShader
	_look.set_shader_parameter("mode", 1 if is_scan else 0)
	_look.set_shader_parameter("tint", Vector3(color.r, color.g, color.b))
	_look.set_shader_parameter("radius", radius)
	var half := Vector2(radius, radius * Ground.SQUASH) * Ground.WIDE
	var mark := ColorRect.new()
	mark.position = Vector2(0.0, Ground.FEET) - half
	mark.size = half * 2.0
	mark.material = _look
	mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(mark)
	if not is_scan:
		_body = Node2D.new()
		_body.z_index = 2
		_body.draw.connect(_draw_grenade)
		add_child(_body)


func _physics_process(delta: float) -> void:
	if not is_instance_valid(main) or not main.is_playing() or not is_instance_valid(main.player):
		queue_free()
		return
	elapsed += delta
	if kind == Kind.ZONE:
		if elapsed >= fuse:
			if Ground.far(main.player.position - position) <= radius:
				main.player_died()
			var boom: Node2D = StrikeScript.new() if is_scan else BoomScript.new()
			boom.position = position
			boom.radius = radius
			if is_scan:
				boom.color = color
			main.add_child(boom)
			if boom_sound != "":
				Sound.play(boom_sound)
			queue_free()
			return
		_look.set_shader_parameter("t", clampf(elapsed / maxf(fuse, 0.01), 0.0, 1.0))
		if _body != null:
			_body.queue_redraw()
		return
	position += dir * BULLET_SPEED * delta
	if position.distance_to(main.player.position) < BULLET_HIT_R:
		main.player_died()
		main.spawn_burst(position, color)
		queue_free()
		return
	if elapsed >= BULLET_LIFE:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	if kind == Kind.ZONE:
		return
	draw_line(-dir * 12.0, dir * 6.0, color, 5.0)
	draw_circle(Vector2.ZERO, 4.5, Color.WHITE)


## Граната Гренадёра — ананас с чекой: летит по дуге и кувыркается, подскакивает, катится и мигает всё чаще.
func _draw_grenade() -> void:
	var t := clampf(elapsed / maxf(fuse, 0.01), 0.0, 1.0)
	var start := from - position if from != Vector2.INF else Vector2.ZERO
	var spot := Vector2.ZERO
	var high := 0.0
	var turn := 0.0
	if t < FLIGHT and from != Vector2.INF:
		var k := t / FLIGHT
		spot = start * (1.0 - k)
		high = 4.0 * k * (1.0 - k) * (70.0 + start.length() * 0.22) + 24.0 * (1.0 - k)
		turn = k * 13.0
	else:
		var k := clampf((t - FLIGHT) / HOP, 0.0, 1.0)
		high = 4.0 * k * (1.0 - k) * 26.0
		var roll := clampf((t - FLIGHT) / (1.0 - FLIGHT), 0.0, 1.0)
		var way := -start.normalized() if from != Vector2.INF else Vector2.RIGHT
		spot = way * 13.0 * (1.0 - pow(1.0 - roll, 2.0))
		turn = 13.0 + 2.2 * (1.0 - pow(1.0 - roll, 2.0))
	var ground := spot + Vector2(0.0, Ground.FEET)
	var small := 1.0 - clampf(high / 260.0, 0.0, 0.5)
	_body.draw_texture_rect(
		FxKit.disc_texture(), Rect2(ground - Vector2(13, 6) * small, Vector2(26, 12) * small), false, Color(INK, 0.45)
	)
	var lamp := 0.5 + 0.5 * sin(t * t * 60.0)
	_body.draw_set_transform(ground - Vector2(0.0, high + 9.0), turn, Vector2.ONE)
	var fruit := Vector2(FRUIT_H * Pineapple.get_width() / Pineapple.get_height(), FRUIT_H)
	_body.draw_texture_rect(Pineapple, Rect2(Vector2(-0.5, -0.62) * fruit, fruit), false)
	_body.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if t > FLIGHT:  # огонёк
		FxKit.glow(_body, ground - Vector2(0.0, high + 9.0), 12.0 + 16.0 * lamp * t, Color(1.0, 0.25, 0.2, 0.75 * lamp))
