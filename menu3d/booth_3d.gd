extends "res://menu3d/diorama_view.gd"
## Стартовая сцена меню в 3D: изометрическая диорама проекционной (модель assets/menu/booth.glb, собирается
## скриптом tools/blender/menu_booth.py). Здесь — свет, луч проектора с пылью и всё, что движется:
## бобины крутятся, луч мерцает с частотой плёнки, на корпусе мигает лампочка, камера чуть плывёт.

const Art := preload("res://core/art.gd")
const MODEL := "res://assets/menu/booth.glb"

const REEL_SPEED := 0.9
const FRAME_RATE := 24.0
const WARM := Color("ffb357")
const BEAM := Color("fff0cc")

var _model: Node3D
var _reels: Array = []  # [узел, скорость]
var _beam_materials: Array = []
var _beam_alpha: Array = []
var _bulb: OmniLight3D
var _indicator: StandardMaterial3D
var _clock: Label3D
var _flicker := 1.0
var _frame_clock := 0.0


func _init() -> void:
	view_size = 11.5  # комната заполняет весь экран, края уходят за кадр
	view_target = Vector3(0.3, 2.4, 0.3)
	sway = 0.035


func _build() -> void:
	_model = (load(MODEL) as PackedScene).instantiate() if from_models else open_baked("booth")
	world.add_child(_model)
	_build_lights()
	_build_beam()
	_build_labels()
	for reel_def in [["FeedReel", 1.0], ["TakeReel", -1.6]]:
		var node := _find(reel_def[0])
		if node != null:
			_reels.append([node, reel_def[1]])
	var indicator := _find("Indicator") as MeshInstance3D
	if indicator != null and indicator.get_active_material(0) is StandardMaterial3D:
		_indicator = indicator.get_active_material(0).duplicate()
		indicator.set_surface_override_material(0, _indicator)


func _tick(delta: float) -> void:
	for reel in _reels:
		reel[0].rotation.z = -time * REEL_SPEED * reel[1]
	_frame_clock += delta
	if _frame_clock >= 1.0 / FRAME_RATE:
		_frame_clock = 0.0
		_flicker = _rng.randf_range(0.8, 1.0)
		for i in _beam_materials.size():
			_beam_materials[i].albedo_color.a = _beam_alpha[i] * _flicker
	if _bulb != null:
		_bulb.light_energy = 2.4 + 0.15 * sin(time * 7.0) * sin(time * 2.3)
	if _indicator != null:
		_indicator.emission_energy_multiplier = 6.0 if fposmod(time, 1.6) < 0.8 else 0.4
	if _clock != null:
		_clock.text = "23:58" if fposmod(time, 1.0) < 0.5 else "23 58"


func _build_lights() -> void:
	_bulb = _omni("LampBulb", WARM, 2.4, 4.5, true)
	_omni("LampHouse", Color("ff8a3c"), 1.6, 3.0, false)
	_omni("HallLight", Color("8ad8ff"), 1.2, 2.2, false)
	_omni("PosterLight", Art.PINK, 1.0, 2.6, false)
	var lens := _find("Lens")
	var port := _find("PortWindow")
	if lens != null and port != null:
		var spot := SpotLight3D.new()
		spot.light_color = BEAM
		spot.light_energy = 4.0
		spot.spot_range = 4.0
		spot.spot_angle = 14.0
		world.add_child(spot)
		spot.look_at_from_position(lens.global_position, port.global_position)


func _omni(anchor: String, color: Color, energy: float, light_range: float, shadow: bool) -> OmniLight3D:
	var node := _find(anchor)
	if node == null:
		return null
	var light := OmniLight3D.new()
	light.light_color = color
	light.light_energy = energy
	light.omni_range = light_range
	light.shadow_enabled = shadow
	world.add_child(light)
	light.global_position = node.global_position
	return light


## Луч проектора: два вложенных конуса от объектива к окошку и пыль внутри.
func _build_beam() -> void:
	var lens := _find("Lens")
	var port := _find("PortWindow")
	if lens == null or port == null:
		return
	var from := lens.global_position
	var to := port.global_position
	var length := from.distance_to(to)
	for def in [[0.07, 0.5, 0.10], [0.04, 0.3, 0.12]]:
		var cone := Node3D.new()
		world.add_child(cone)
		D.aim_y(cone, to, from)
		var material := D.light_beam(Color(BEAM, def[2]))
		_beam_materials.append(material)
		_beam_alpha.append(def[2])
		D.cylinder(cone, def[1], length, Vector3.ZERO, material, def[0])
	var holder := Node3D.new()
	world.add_child(holder)
	D.aim_y(holder, to, from)
	holder.add_child(D.dust(Vector3(0.2, length * 0.45, 0.2), BEAM, 46))


## Надписи на стене: часы смены и текст афиши ночного сеанса.
func _build_labels() -> void:
	var face := _find("ClockFace")
	if face != null:
		_clock = D.label(world, "23:58", face.global_position + Vector3(0, 0, 0.03), Art.OSD_FONT, 34, Color("ff4d4d"))
	var poster := _find("PosterText")
	if poster != null and from_models:  # афиша не меняется: она уже на картинке
		D.label(world, "СЕАНС", poster.global_position + Vector3(0, 0.08, 0.04), Art.BOLD_FONT, 52, Art.WHITE)
		D.label(world, "23:00", poster.global_position + Vector3(0, -0.2, 0.04), Art.OSD_FONT, 30, Art.WHITE)


func _find(node_name: String) -> Node3D:
	return _model.find_child(node_name, true, false) as Node3D
