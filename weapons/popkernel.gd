extends Node2D
## Зерно попкорна: летит, взрывается о первого врага или в конце дальности (взрыв по области).

const Ground := preload("res://fx/ground.gd")
const BoomScript := preload("res://fx/boom.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const LEAVE := 0.16  # с: за столько зерно с раструба пушки выходит на свой настоящий путь

var main
var bearer: Node2D  # чья пушка
var source := "player"
var vel := Vector2.ZERO
var damage := 1.0
var radius := 55.0
var max_range := 480.0
var travelled := 0.0
var spin := 0.0
var _age := 0.0
var _muzzle := Vector2.ZERO  # раструб от середины героя


func _ready() -> void:
	add_to_group("bullets")


func _physics_process(delta: float) -> void:
	spin += delta * 10.0
	_age += delta
	position += vel * delta
	travelled += vel.length() * delta
	var boom := travelled >= max_range
	if not boom and (Engine.get_physics_frames() + get_instance_id() / 2) % 2 == 0:  # через тик: зерно не проскочит
		for e in get_tree().get_nodes_in_group("enemies"):
			if not e.dead and Ground.far(e.position - position) < radius * 0.7 + e.hit_r * 0.5:  # подрыв рядом с врагом
				boom = true
				break
	if boom:
		main.explode_at(position, radius, damage, source, BoomScript.Kind.POPCORN)
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	if _age < 0.04 and is_instance_valid(bearer):
		_muzzle = bearer.sprite.left_spot("popcorn")
	var spot := (_muzzle - vel.normalized() * minf(_muzzle.length(), travelled)) * (1.0 - smoothstep(0.0, LEAVE, _age))
	var tint := Color("ffe184") if source == "player" else Color("7af0ff")
	var back := -vel.normalized()
	for i in 3:  # штрихи скорости
		var aside := vel.normalized().orthogonal() * (i - 1) * 6.0
		var from := spot + aside
		draw_line(from + back * 14.0, from + back * (30.0 - absf(i - 1.0) * 8.0), Color(1, 1, 1, 0.5), 2.0)
	draw_set_transform(spot, spin, Vector2.ONE)
	draw_texture_rect(FxKit.corn_texture(), Rect2(-17, -17, 34, 34), false, tint.lerp(Color("fff7d6"), 0.6))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
