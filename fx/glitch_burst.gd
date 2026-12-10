extends Node2D
## Смерть врага: вспышка, разлёт искр и помехи (цветные блоки, привязанные к сетке 4 px). Без крови.
## Цвета складываются с ареной: вспышка светится.

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const CROWDED := 14  # больше стольких смертей разом не разглядеть

static var alive := 0

var col := Color.WHITE
var parts: Array = []
var life := 0.45
var t := 0.0
var _sparks: Array


func _ready() -> void:
	add_to_group("fx")
	alive += 1
	material = FxKit.additive()
	_sparks = FxKit.spray(8, 40.0, 110.0)
	var palette := [col, Art.CYAN, Art.PINK]
	for i in 14:
		var a := randf() * TAU
		var sp := randf_range(60.0, 260.0)
		(
			parts
			. append(
				{
					"p": Vector2(randf_range(-10, 10), randf_range(-10, 10)),
					"v": Vector2(cos(a), sin(a)) * sp,
					"s": Vector2(randf_range(4, 16), randf_range(2, 6)),
					"c": palette[randi() % 3],
				}
			)
		)


func _exit_tree() -> void:
	alive -= 1


func _process(delta: float) -> void:
	t += delta
	if t >= life:
		queue_free()
		return
	for p in parts:
		p["p"] += p["v"] * delta
		p["v"] *= 0.92
	queue_redraw()


func _draw() -> void:
	var k := 1.0 - t / life
	FxKit.glow(self, Vector2.ZERO, 70.0 * (0.6 + 0.4 * k), Color(col, 0.55 * k * k))
	FxKit.glow(self, Vector2.ZERO, 26.0, Color(1, 1, 1, 0.9 * k * k * k))
	FxKit.streaks(self, _sparks, 1.0 - k, col.lightened(0.3), 3.0)
	# быстрая горизонтальная полоса помех
	draw_rect(Rect2(-34, -1, 68, 2), Color(1, 1, 1, k * k))
	for p in parts:
		var pos: Vector2 = p["p"]
		var s: Vector2 = p["s"]
		var c: Color = p["c"]
		pos = Vector2(snappedf(pos.x, 4.0), snappedf(pos.y, 4.0))
		draw_rect(Rect2(pos - s / 2.0, s), Color(c, k))
