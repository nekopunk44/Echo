extends Node2D
## Удар битой: мазок кисти по дуге (swing_fx.gdshader), который начинается у самой биты и идёт с ней в такт. Бита летит
## вдоль земли, поэтому и дуга — овал (ground.gd). Искра бьёт с разворота: на полу остаётся след роликов, летят искры.
## dir_angle — направление на экране.

const Ground := preload("res://fx/ground.gd")
const SmearShader := preload("res://weapons/swing_fx.gdshader")

const SWEEP := 0.085  # с: за столько бита проходит дугу
const LINGER := 0.07  # с: столько след держится целиком
const MELT := 0.13  # с: и за столько тает с хвоста
const FPS := 30.0  # след движется рывками, как нарисованы герои
const WAIST := 4.0  # на какой высоте бьют: чуть ниже середины героя
const MARK_TIME := 1.1  # с: столько виден след роликов

var dir_angle := 0.0
var radius := 100.0
var arc_deg := 110.0
var color := Color("18d4e8")
var core := Color.WHITE
var thick := 1.0  # во сколько раз мазок шире: «Хоум-ран»
var side := 1.0  # 1 — по часовой стрелке
var delay := 0.0  # с: сколько ждать замаха, если бьёт нарисованный герой
var skates := false  # бьёт на роликах
var time := 0.0
var _smear: ColorRect
var _look: ShaderMaterial
var _floor: Node2D
var _arc := 0.0
var _from := 0.0
var _sparks: Array = []  # [направление, дальность]


func _ready() -> void:
	_arc = deg_to_rad(minf(arc_deg, 330.0))
	_from = Ground.angle(Vector2.from_angle(dir_angle)) - side * _arc / 2.0
	_look = ShaderMaterial.new()
	_look.shader = SmearShader
	_look.set_shader_parameter("tint", Vector3(color.r, color.g, color.b))
	_look.set_shader_parameter("core", Vector3(core.r, core.g, core.b))
	_look.set_shader_parameter("from", _from)
	_look.set_shader_parameter("side", side)
	_look.set_shader_parameter("radius", radius)
	_look.set_shader_parameter("thick", thick)
	var half := Vector2(radius, radius * Ground.SQUASH) * Ground.WIDE * 1.12
	_smear = ColorRect.new()
	_smear.position = Vector2(0.0, WAIST) - half
	_smear.size = half * 2.0
	_smear.material = _look
	_smear.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_smear.visible = false
	add_child(_smear)
	if skates:
		_floor = Ground.layer(self, _draw_marks)
		for i in 7:
			_sparks.append([_from + side * randf_range(0.0, _arc) + PI, randf_range(16.0, 40.0)])


func _process(delta: float) -> void:
	time += delta
	var age := time - delay
	if age >= (MARK_TIME if skates else SWEEP + LINGER + MELT):
		queue_free()
		return
	if age < 0.0:
		return
	var step := (floorf(age * FPS) + 1.0) / FPS
	var gone := clampf((step - SWEEP - LINGER) / MELT, 0.0, 1.0)
	_smear.visible = gone < 1.0
	if _smear.visible:
		_look.set_shader_parameter("head", _arc * clampf(step / SWEEP, 0.0, 1.0))
		_look.set_shader_parameter("tail", _arc * 0.86 * gone)
		_look.set_shader_parameter("worn", gone)
	if _floor != null:
		_floor.queue_redraw()


## След роликов: две короткие дуги под ногами и искры из-под колёс, пока идёт разворот.
func _draw_marks(ground: Node2D) -> void:
	var age := time - delay
	if age < 0.0:
		return
	Ground.lay(ground)
	var turned := clampf(age / (SWEEP * 1.6), 0.0, 1.0)
	var fade := 1.0 - smoothstep(0.4, 1.0, age / MARK_TIME)
	for wheel in 2:
		var line := PackedVector2Array()
		for i in 13:
			var a := _from + PI * 0.35 * side + side * _arc * 0.95 * turned * i / 12.0
			line.append(Vector2.from_angle(a) * (24.0 + 10.0 * wheel + 0.9 * i))
		ground.draw_polyline(line, Color("120a26", 0.75 * fade), 6.0)
		ground.draw_polyline(line, Color("ff3a90" if wheel == 0 else "18d4e8", 0.75 * fade), 2.4)
	var k := age / 0.22
	if k < 1.0:
		for spark: Array in _sparks:
			var way := Vector2.from_angle(spark[0])
			var far: float = 26.0 + spark[1] * (1.0 - pow(1.0 - k, 2.0))
			ground.draw_line(way * far, way * (far + 13.0 * (1.0 - k)), Color("ffd84a", 1.0 - k), 4.0)
	Ground.rise(ground)
