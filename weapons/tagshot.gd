extends Node2D
## Ценник: летит к выбранному врагу, бьёт и вешает метку (метка усиливает урон от всех, и от копий тоже).

const BoomScript := preload("res://fx/boom.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const INK := Color("120a26")
const SPEED := 820.0

const LEAVE := 0.14  # с: за столько бирка с ладони героя выходит на свой настоящий путь

var main
var bearer: Node2D  # кто бросил
var target: Node2D
var source := "player"
var damage := 1.3
var mark_dur := 5.0
var mark_mult := 1.3
var boom_r := 0.0
var boom_dmg := 0.0
var pop_r := 0.0  # Монтаж «Распродажа»: взрыв попкорном при попадании
var pop_dmg := 0.0
var _age := 0.0
var _palm := Vector2.ZERO  # ладонь от точки выстрела
var _flown := 0.0


func _ready() -> void:
	add_to_group("bullets")


func _physics_process(delta: float) -> void:
	if not is_instance_valid(target) or target.dead:
		queue_free()
		return
	var to := target.position - position
	if to.length() < 26.0 + target.hit_r * 0.3:
		target.hit(damage, source)
		target.mark(mark_dur, mark_mult, boom_r, boom_dmg, source)
		if pop_r > 0.0:
			main.explode_at(target.position, pop_r, pop_dmg, source, BoomScript.Kind.POPCORN)
		queue_free()
		return
	position += to.normalized() * SPEED * delta
	_flown += SPEED * delta
	_age += delta
	rotation = to.angle()
	queue_redraw()


## Бирка вертится вокруг своей длины, поэтому то лицом, то ребром; следом вьётся верёвочка.
func _draw() -> void:
	if _age < 0.04 and is_instance_valid(bearer):
		_palm = bearer.sprite.left_spot("tags").rotated(-rotation)
	var spot := (_palm - Vector2(minf(_flown, _palm.length()), 0.0)) * (1.0 - smoothstep(0.0, LEAVE, _age))
	var is_ghost := source != "player"
	var col := Color("00f0ff") if is_ghost else Color("ff2e88")
	for side: float in [-1.0, 1.0]:  # штрихи скорости
		draw_line(spot + Vector2(-24.0, side * 9.0), spot + Vector2(-46.0, side * 9.0), Color(1, 1, 1, 0.55), 2.0)
	var cord := PackedVector2Array()
	for i in 9:
		cord.append(spot + Vector2(-15.0 - i * 4.2, sin(i * 0.85 - _age * 38.0) * i * 0.95))
	draw_polyline(cord, INK, 5.5)
	draw_polyline(cord, Color("fff0d2"), 2.4)
	var face := cos(_age * 26.0)
	var flat := signf(face) * maxf(absf(face), 0.16)
	var paint := col if face > 0.0 else col.darkened(0.3)
	var tag := FxKit.shape("tag" + paint.to_html(), _tag_parts.bind(paint))
	draw_mesh(tag, null, Transform2D(0.0, Vector2(1.15, flat * 1.15), 0.0, spot))


func _tag_parts(paint: Color) -> Array:
	var tag := PackedVector2Array([Vector2(16, -9), Vector2(-9, -9), Vector2(-17, 0), Vector2(-9, 9), Vector2(16, 9)])
	var aside := (Vector2(9, -5) - Vector2(0, 5)).normalized().orthogonal() * 1.3
	var sun := Color("fff44f")
	return [
		[FxKit.grown(tag, 1.5), INK],
		[FxKit.grown(tag, -1.5), paint],
		[FxKit.disc(Vector2(-10, 0), 2.4), INK],
		[
			PackedVector2Array(
				[Vector2(0, 5) + aside, Vector2(9, -5) + aside, Vector2(9, -5) - aside, Vector2(0, 5) - aside]
			),
			sun
		],
		[FxKit.disc(Vector2(0.0, -4.0), 2.5), sun],
		[FxKit.disc(Vector2(9.0, 4.0), 2.5), sun],
	]
