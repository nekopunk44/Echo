extends Control
## Луч фонаря героя на экране выбора: рисованный герой держит фонарь, а светит он уже здесь — луч прозрачный и падает
## поверх комнаты. Куда светит, известно по кадрам (hero_lamps.gd): вбок — конус, на зрителя — ореол вокруг стекла.

const BeamShader := preload("res://ui/lamp_beam.gdshader")
const Lamps := preload("res://ui/hero_lamps.gd")

const GLASS := 0.085  # радиус стекла, метров
const REACH := 1.25  # длина луча, если фонарь повёрнут ровно вбок
const SPREAD := 0.42  # на сколько луч расширяется к концу
const HALO := 0.42  # радиус ореола, когда фонарь смотрит на зрителя
const SIDES := 32

var _row: Array = []
var _feet := Vector2.ZERO
var _scale := 1.0  # точек на метр


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	material = ShaderMaterial.new()
	material.shader = BeamShader


## Есть ли у героя фонарь.
static func has_lamp(hero: String) -> bool:
	return Lamps.LAMPS.has(hero)


## Показать луч для кадра сценки; пустой герой или кадр без фонаря — темно.
func shine(hero: String, frame: int, feet: Vector2, points_per_meter: float) -> void:
	var rows: Array = Lamps.LAMPS.get(hero, [])
	var row: Array = rows[frame] if frame < rows.size() else []
	if row == _row and feet == _feet:
		return
	_row = row
	_feet = feet
	_scale = points_per_meter
	queue_redraw()


func _draw() -> void:
	if _row.is_empty():
		return
	var glass := _feet + Vector2(_row[0], _row[1]) * _scale
	var way := Vector2(_row[2], _row[3])
	var light: float = _row[5]
	var aside := smoothstep(0.30, 0.70, way.length())  # вбок ли светит
	if aside > 0.0:
		_draw_cone(glass, way, light * aside)
	var ahead := smoothstep(0.35, 1.0, _row[4] as float)
	if ahead > 0.0:
		_draw_halo(glass, light * ahead * 0.55)


func _draw_cone(glass: Vector2, way: Vector2, power: float) -> void:
	var tip := glass + way * REACH * _scale
	var side := way.normalized().orthogonal()
	var near := side * GLASS * _scale
	var far := side * (GLASS + SPREAD) * _scale
	var tint := Color(1, 1, 1, power)
	# Середина отдельной точкой: иначе на шве двух треугольников луч переламывается.
	for k: float in [-1.0, 1.0]:
		draw_polygon(
			PackedVector2Array([glass, glass + near * k, tip + far * k, tip]),
			PackedColorArray([tint, tint, tint, tint]),
			PackedVector2Array([Vector2(0, 0), Vector2(0, 1), Vector2(1, 1), Vector2(1, 0)])
		)


func _draw_halo(glass: Vector2, power: float) -> void:
	var tint := Color(1, 1, 1, power)
	for i in SIDES:
		var a := Vector2.from_angle(TAU * i / SIDES) * HALO * _scale
		var b := Vector2.from_angle(TAU * (i + 1) / SIDES) * HALO * _scale
		draw_polygon(
			PackedVector2Array([glass, glass + a, glass + b]),
			PackedColorArray([tint, tint, tint]),
			PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 0)])
		)
