extends Node2D
## Атаки врагов: предупреждающая зона (граната, метка сканера) и пуля стрелка.

enum Kind { ZONE, BULLET }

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


func _ready() -> void:
	add_to_group("fx")
	z_index = -1 if kind == Kind.ZONE else 1


func _physics_process(delta: float) -> void:
	if not is_instance_valid(main) or not main.is_playing() or not is_instance_valid(main.player):
		queue_free()
		return
	elapsed += delta
	if kind == Kind.ZONE:
		if elapsed >= fuse:
			if position.distance_to(main.player.position) <= radius:
				main.player_died()
			main.spawn_burst(position, color)
			if boom_sound != "":
				Sound.play(boom_sound)
			queue_free()
			return
		queue_redraw()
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
		var t := clampf(elapsed / maxf(fuse, 0.01), 0.0, 1.0)
		draw_circle(Vector2.ZERO, radius, Color(color, 0.14))
		draw_circle(Vector2.ZERO, radius * t, Color(color, 0.3 + 0.35 * t))
		draw_arc(Vector2.ZERO, radius, 0.0, TAU, 36, Color(color, 0.85), 2.5)
		draw_arc(Vector2.ZERO, radius * t, 0.0, TAU, 36, Color(color, 0.95), 2.0)
		return
	draw_line(-dir * 12.0, dir * 6.0, color, 5.0)
	draw_circle(Vector2.ZERO, 4.5, Color.WHITE)
