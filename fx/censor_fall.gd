extends Node2D
## Цензор побеждён. До последней встречи он только уходит: падает на колени, грозит кулаком и проваливается в портал.
## В последней — роняет ножницы, пласты головы проворачиваются, и он падает ничком.

const Cells := preload("res://actors/censor_cells.gd")
const BodyScript := preload("res://actors/censor_body.gd")
const PortalScript := preload("res://fx/floor_portal.gd")

const FPS := 9.0
const OPENS := 3.0  # с какого кадра под ним открывается портал
const FADE := Vector2(2.4, 3.0)  # с: когда тает упавший

var is_last := false
var film := "horror"
var is_flipped := false
var _time := 0.0
var _portal: PortalScript
var _sheet: Texture2D


func _ready() -> void:
	add_to_group("fx")
	_sheet = load(BodyScript.SHEET)
	if not is_last:
		_portal = PortalScript.new(film, Cells.PORTAL)
		_portal.show_behind_parent = true
		add_child(_portal)


func _process(delta: float) -> void:
	var before := int(_time * FPS)
	_time += delta
	var frame := _time * FPS
	var count: int = Cells.ROWS["fall" if is_last else "kneel"][0]
	if before < 5 and int(frame) >= 5 and not is_last:
		Sound.play("focus_off", 0.9)
	if is_last:
		modulate.a = 1.0 - smoothstep(FADE.x, FADE.y, _time)
	else:
		_portal.open = smoothstep(OPENS, OPENS + 2.0, frame) * (1.0 - smoothstep(count + 1.0, count + 3.0, frame))
	if _time > FADE.y:
		queue_free()
	queue_redraw()


func _draw() -> void:
	var row: Array = Cells.ROWS["fall" if is_last else "kneel"]
	var frame := int(_time * FPS)
	if not is_last and frame >= row[0]:
		return
	var cell: Array = Cells.CELLS[row[1][0] + mini(frame, row[0] - 1)]
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(-1.0 if is_flipped else 1.0, 1.0))
	var size := Vector2(cell[2], cell[3])
	draw_texture_rect_region(
		_sheet,
		Rect2(Vector2(cell[4], cell[5]) * Cells.UNITS, size * Cells.UNITS),
		Rect2(Vector2(cell[0], cell[1]), size)
	)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
