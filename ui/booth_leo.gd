extends Control
## Лео на стартовом экране: сидит в кинокресле посреди проекционной и смотрит фильм с ведром попкорна (сценка из
## tools/blender/leo_booth.py). Кресло и ноги неподвижны и лежат одной картинкой, в листе — только та часть, где что-то
## меняется. Свет от экрана красит его вместе с комнатой.

const STILL := "res://assets/heroes/clerk_booth.webp"
const SHOW := "res://assets/heroes/clerk_booth_show.webp"
# Размеры печатает tools/art/hero_sheets.py … movie: точка пола под креслом, место подвижной части, строки листа.
const FOOT := Vector2(400.0, 600.0)
const PART := Rect2(174, 54, 496, 510)
const COLUMNS := 10
const CELL := Vector2(397, 408)  # подвижная часть в листе: он мельче рисунка
const BEATS := [
	5,
	2,
	2,
	2,
	2,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	1,
	3,
	1,
	1,
	1,
	1,
	1,
	2,
	2,
	2,
	2,
	4,
	2,
	2,
	1,
	1,
	1,
	1,
	6,
	2,
	2,
	2,
	2,
	2,
	2,
	2
]  # сколько долей держится каждый кадр
const GAP := 2.0

const SCALE := 0.71  # точка картинки в единицах вёрстки
const FPS := 12.0
const SPOT := Vector3(-1.05, 0.0, 0.62)  # где кресло стоит в комнате
const DARK := Color(0.66, 0.58, 0.86)  # каким Лео виден без света экрана

var booth  # booth_3d.gd: даёт место на экране и свет фильма
var _still: Texture2D
var _sheet: Texture2D
var _frame := 0
var _beat := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_still = load(STILL)
	visibility_changed.connect(_load_sheet)
	_load_sheet()


## Лист большой: в памяти он, только пока стартовый экран открыт.
func _load_sheet() -> void:
	_sheet = null
	if is_visible_in_tree():
		ResourceLoader.load_threaded_request(SHOW)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if _sheet == null:
		if ResourceLoader.load_threaded_get_status(SHOW) == ResourceLoader.THREAD_LOAD_LOADED:
			_sheet = ResourceLoader.load_threaded_get(SHOW)
			queue_redraw()
		return
	_beat += delta * FPS
	if _beat >= BEATS[_frame]:
		_beat -= BEATS[_frame]
		_frame = (_frame + 1) % BEATS.size()
	queue_redraw()


func _draw() -> void:
	if _sheet == null:
		return
	var at: Vector2 = booth.on_screen(SPOT)
	# Мягкая тень: без неё кресло висит над полом.
	draw_set_transform(at + Vector2(-6, 8), 0.0, Vector2(1.0, 0.42))
	for i in 6:
		draw_circle(Vector2.ZERO, 215.0 - i * 26.0, Color(0.02, 0.0, 0.06, 0.13))
	draw_set_transform(at, 0.0, Vector2.ONE * SCALE)
	var glow: Color = booth.film_colour
	var tint := Color(
		minf(DARK.r + glow.r * 0.62, 1.25), minf(DARK.g + glow.g * 0.62, 1.25), minf(DARK.b + glow.b * 0.5, 1.25)
	)
	draw_texture(_still, -FOOT, tint)
	var cell := Vector2(_frame % COLUMNS, _frame / COLUMNS) * (CELL + Vector2.ONE * GAP)
	draw_texture_rect_region(_sheet, Rect2(PART.position - FOOT, PART.size), Rect2(cell, CELL), tint)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
