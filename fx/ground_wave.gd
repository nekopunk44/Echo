extends Node2D
## Волна света на земле (ground_wave.gdshader): овал под ногами у фигур. Растёт рывком, держится и гаснет. Урон и толчок
## считает тот, кто её пустил.

enum Mode { DIAL, SHOCK, REWIND, FOCUS, LIGHT }

const Ground := preload("res://fx/ground.gd")
const WaveShader := preload("res://fx/ground_wave.gdshader")

const SPIN := [7.5, 0.0, -9.0, 1.6, 0.0]  # рад: на сколько за рост волны провернутся стрелки, галочки или лепестки

var mode := Mode.SHOCK
var radius := 170.0
var color := Color("fff44f")
var strength := 1.0
var life := 0.62
var grow := 0.22  # с: за столько волна доходит до края
var hold := 0.45  # до какой доли жизни волна горит в полную силу
var is_real := false  # считает настоящее время, а не замедленное: «Фокус»
var aim := 0.0  # у вспышки: направление на земле и половина угла
var half_angle := PI
var follow: Node2D  # за кем идёт: «Фокус» держится вокруг героя
var time := 0.0
var _look: ShaderMaterial


func _ready() -> void:
	_look = ShaderMaterial.new()
	_look.shader = WaveShader
	_look.set_shader_parameter("mode", mode)
	_look.set_shader_parameter("tint", Vector3(color.r, color.g, color.b))
	_look.set_shader_parameter("radius", radius)
	_look.set_shader_parameter("aim", aim)
	_look.set_shader_parameter("half_angle", half_angle)
	var half := Vector2(radius, radius * Ground.SQUASH) * Ground.WIDE
	var wave := ColorRect.new()
	wave.position = Vector2(0.0, Ground.FEET) - half
	wave.size = half * 2.0
	wave.material = _look
	wave.mouse_filter = Control.MOUSE_FILTER_IGNORE
	wave.z_index = -1  # лежит на земле: ни героя, ни врагов не засвечивает
	add_child(wave)
	_step()


func _process(delta: float) -> void:
	time += delta / maxf(Engine.time_scale, 0.01) if is_real else delta
	if time >= life:
		queue_free()
		return
	if is_instance_valid(follow):
		position = follow.position
	_step()


## Погаснуть, не дожидаясь срока.
func put_out() -> void:
	time = maxf(time, life * hold)


func _step() -> void:
	var grown := 1.0 - pow(1.0 - minf(time / grow, 1.0), 3.0)
	_look.set_shader_parameter("spread", grown * 0.98)
	_look.set_shader_parameter("turn", SPIN[mode] * grown + (time * 0.5 if mode == Mode.FOCUS else 0.0))
	_look.set_shader_parameter("fade", strength * (1.0 - smoothstep(hold, 1.0, time / life)))
	queue_redraw()
