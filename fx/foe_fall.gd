extends Node2D
## Смерть врага, нарисованного кадрами: упал, полежал и растаял. Лежит на полу, под ногами у остальных.

const Motion := preload("res://actors/foe_motion.gd")

const FPS := 15.0
const REST := 0.95  # с: с этого времени тает
const LIFE := 1.25
const CROWDED := 16  # больше стольких лежачих разом глаз не различит

static var alive := 0

var sheet: Texture2D
var _parts: Array = []  # [место на листе, прямоугольник от ступней]
var _is_mirrored := false
var _time := 0.0
var _shown := -1


## Запомнить кадры: самого врага через миг уже не будет.
func take(e: Node2D, film: GDScript, picture: Texture2D) -> void:
	sheet = picture
	position = e.position + Vector2(0.0, e.h / 2.0)
	var first := Motion.fall_frame(e, film)
	_is_mirrored = Motion.mirrored
	for i in film.ROWS[Motion.NAMES[e.kind]]["fall"][1]:
		var cell: Array = film.CELLS[first + i]
		_parts.append([Rect2(cell[0], cell[1], cell[2], cell[3]), Motion.box_of(film, first + i, e.kind)])


func _ready() -> void:
	add_to_group("fx")
	alive += 1
	z_index = -1


func _exit_tree() -> void:
	alive -= 1


func _process(delta: float) -> void:
	_time += delta
	if _time >= LIFE:
		queue_free()
		return
	modulate.a = 1.0 - smoothstep(REST, LIFE, _time)
	if int(_time * FPS) != _shown:
		_shown = int(_time * FPS)
		queue_redraw()


func _draw() -> void:
	var part: Array = _parts[clampi(_shown, 0, _parts.size() - 1)]
	var box: Rect2 = part[1]
	if _is_mirrored:  # отрицательная ширина отражает картинку
		box = Rect2(box.end.x, box.position.y, -box.size.x, box.size.y)
	draw_texture_rect_region(sheet, box, part[0])
