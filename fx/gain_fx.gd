extends Node2D
## Новое оружие: над героем лучи в туши, а в них сам предмет. Стоя герой поднимает его рукой (hero_sprite.gd), на бегу
## и в драке предмет просто всплывает над головой.

const FxKit := preload("res://fx/fx_kit.gd")
const Upgrades := preload("res://weapons/upgrades.gd")
const Icons := preload("res://assets/upgrade_icons.svg")

const INK := Color("120a26")
const LIFE := 0.95
const RAYS := 9
const CELL := 128  # клетка листа значков, шесть в ряду
const COLUMNS := 6

var bearer: Node2D
var id := ""
var time := 0.0
var _spot := Vector2(0.0, -66.0)


func _ready() -> void:
	add_to_group("fx")
	z_index = 1


func _process(delta: float) -> void:
	time += delta
	if time >= LIFE or not is_instance_valid(bearer):
		queue_free()
		return
	position = bearer.position
	queue_redraw()


func _draw() -> void:
	var k := time / LIFE
	var raised: Vector2 = bearer.sprite.left_spot()
	_spot = _spot.lerp(raised if raised != Vector2.ZERO else Vector2(0.0, -72.0), 0.4)
	var grown := minf(time / 0.12, 1.0) * (1.0 - smoothstep(0.82, 1.0, k))
	if grown < 0.05:
		return  # лучи нулевой длины не рисуются
	var turn := floorf(time * 12.0) * 0.09  # рывками, как в рисованном кино
	for layer in 2:
		for i in RAYS:
			var way := Vector2.from_angle(turn + i * TAU / RAYS)
			var far := (44.0 if i % 2 == 0 else 35.0) * grown
			var wide := way.orthogonal() * (4.6 if layer == 1 else 7.6) * grown
			var tip := way * (far + (4.0 if layer == 0 else 0.0))
			var root := way * 25.0 * grown
			draw_colored_polygon(
				PackedVector2Array([_spot + root - wide * 0.35, _spot + tip - wide, _spot + tip + wide]),
				INK if layer == 0 else Color("ffd23a")
			)
	if raised != Vector2.ZERO and bearer.sprite.left.item != "":
		return
	var hand = bearer.sprite.left
	if hand.item != "":  # предмет уже нарисован: он виднее значка
		var cell: Array = hand.item_cell(["gain", 1], 1)
		var size := Vector2(cell[2], cell[3]) * 0.62 * grown
		var from := Rect2(cell[0], cell[1], cell[2], cell[3])
		draw_texture_rect_region(hand.sheet(hand.item), Rect2(_spot - size / 2.0, size), from)
		return
	var side := 46.0 * grown
	var number := int(Upgrades.CATALOG[id]["icon"])
	var part := Rect2(number % COLUMNS * CELL, floori(float(number) / COLUMNS) * CELL, CELL, CELL)
	draw_texture_rect_region(Icons, Rect2(_spot - Vector2.ONE * side / 2.0, Vector2.ONE * side), part)
