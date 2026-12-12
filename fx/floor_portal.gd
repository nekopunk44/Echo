extends Node2D
## Портал на полу арены: рисованная воронка цвета фильма (ui/portal.gdshader), отсвет и искры над ней.
## Через него Цензор вышвыривает героя (arrival.gd) и сам ныряет в бою (actors/censor_brain.gd).
## open — насколько раскрыт, от 0 до 1; ведёт его хозяин.

const FxKit := preload("res://fx/fx_kit.gd")
const PortalScript := preload("res://ui/portal_drag.gd")
const PortalShader := preload("res://ui/portal.gdshader")

const SQUASH := 0.371  # наклон камеры боя
const HOLE_SCALE := 0.30  # воронка рисуется крупнее и сжимается: растр мельче, под стать бою
const SPARKS := 26

var open := 0.0
var _width := 41.0  # половина ширины, единиц игры
var _lamp := Color.WHITE
var _hole := ColorRect.new()
var _look := ShaderMaterial.new()
var _sparks: Array = []
var _clock := 0.0


func _init(film: String, width: float) -> void:
	_width = width
	_look.shader = PortalShader
	var tones: Array = PortalScript.FILMS[film]
	for i in 3:
		var tone: Color = tones[i]
		var row := PackedVector3Array()
		for k in 4:
			row.append(Vector3(tone.r, tone.g, tone.b))
		_look.set_shader_parameter(["deep", "middle", "bright"][i], row)
	_lamp = tones[2]
	_hole.size = Vector2(900, 560) * maxf(1.0, width / 60.0)
	_hole.scale = Vector2.ONE * HOLE_SCALE
	_hole.position = -_hole.size * HOLE_SCALE / 2.0
	_hole.material = _look
	_hole.show_behind_parent = true
	_hole.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hole.visible = false
	_look.set_shader_parameter("centre", _hole.size / 2.0)
	_look.set_shader_parameter("squash", SQUASH)
	add_child(_hole)


func _process(delta: float) -> void:
	_clock += delta
	_hole.visible = open > 0.02
	_look.set_shader_parameter("radius", maxf(_width / HOLE_SCALE * open * (1.0 + 0.02 * sin(_clock * 17.0)), 1.0))
	_look.set_shader_parameter("clock", _clock)
	if open > 0.3 and _sparks.size() < SPARKS:
		var spot := Vector2(randf_range(-0.9, 0.9), randf_range(-0.6, 0.8) * SQUASH) * _width
		_sparks.append([spot, randf_range(45.0, 120.0), 0.0, randf_range(0.35, 0.8)])
	for spark: Array in _sparks:
		spark[0].y -= spark[1] * delta
		spark[2] += delta
	_sparks = _sparks.filter(func(spark: Array) -> bool: return spark[2] < spark[3])
	queue_redraw()


func _draw() -> void:
	if _hole.visible:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
		FxKit.glow(self, Vector2.ZERO, _width * 2.6 * minf(open, 1.0), Color(_lamp, 0.30))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for spark: Array in _sparks:
		var fade := clampf(1.0 - spark[2] / spark[3], 0.0, 1.0)
		draw_line(spark[0], spark[0] - Vector2(0.0, spark[1] * 0.07), Color(_lamp, 0.85 * fade), 1.6 * fade + 0.4)
