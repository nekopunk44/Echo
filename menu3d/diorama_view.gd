extends Control
## Основа трёхмерных сцен меню: своё окно отрисовки во весь экран, ортокамера в изометрии с медленным
## покачиванием, ночное окружение со свечением. Модели из Blender оживляются по именам (см. menu_rooms.py):
## пустышки Light_/Spot_ становятся лампами, SpinY_/SpinZ_ крутятся, Sway_ качаются, материалы Neon… мерцают,
## Blink… мигают, Screen… показывают помехи, Glass… становятся прозрачными.
## Наследник задаёт кадр в _init() и строит сцену в _build(); своё движение — в _tick().

const D := preload("res://menu3d/diorama.gd")
const ScreenShader := preload("res://menu3d/menu_screen.gdshader")

const KEY_COLOR := Color("a596dc")
const SPOT_ANGLE := 22.0

var view_size := 11.5  # высота кадра ортокамеры в метрах
var view_target := Vector3.ZERO
var view_dir := Vector3(1.0, 0.88, 1.0)  # из угла комнаты, сверху ~32°: изометрия
var sway := 0.05  # рад: камера медленно покачивается, чтобы была видна глубина
var glow_threshold := 0.9
var glow_intensity := 0.9
var bottom_anchor := false  # true: сцена прижата к низу экрана, как вёрстка поверх неё (выбор героя)
var viewport: SubViewport
var world: Node3D
var camera: Camera3D
var time := 0.0
var _spinners: Array = []  # [узел, исходный basis, ось, скорость]
var _swingers: Array = []  # [узел, исходный basis, амплитуда, фаза]
var _neon: Array = []  # [материал, исходная яркость]
var _blink: Array = []  # [материал, исходная яркость]
# Замены экранов и стекла живут дольше модели: если освободить их вместе с ней, рендер ещё успевает
# обратиться к ним у движущихся деталей (оружие качается) и роняет в лог ошибку о пустом материале.
var _overrides := {}
var _flicker_clock := 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var container := SubViewportContainer.new()
	container.stretch = true
	container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	container.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(container)
	viewport = SubViewport.new()
	viewport.own_world_3d = true
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.size = Vector2i(720, 1280)
	container.add_child(viewport)
	world = Node3D.new()
	viewport.add_child(world)
	_build_environment()
	_build_camera()
	_build_key_light()
	_build()


func _process(delta: float) -> void:
	# Пока сцена скрыта, она не рисуется: на телефоне это лишняя работа видеокарты.
	var shown := is_visible_in_tree()
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS if shown else SubViewport.UPDATE_DISABLED
	if not shown:
		return
	time += delta
	_animate(delta)
	_tick(delta)
	_place_camera(sin(time * 0.35) * sway)


## Сцена наследника: модель, свои лампы и эффекты.
func _build() -> void:
	pass


## Своё движение наследника, раз в кадр, пока сцена видна.
func _tick(_delta: float) -> void:
	pass


## Пройти по модели и оживить её по именам узлов и материалов.
func prepare(model: Node3D) -> void:
	_spinners.clear()
	_swingers.clear()
	_neon.clear()
	_blink.clear()
	var seen := {}
	for node in model.find_children("*", "Node3D", true, false):
		var parts := String(node.name).split("_")
		var kind := parts[0]
		if kind.begins_with("Light") or kind.begins_with("Spot"):
			if parts.size() >= 4:
				_add_light(node, parts)
		elif kind == "SpinY" or kind == "SpinZ":
			var axis := Vector3.UP if kind == "SpinY" else Vector3.BACK
			_spinners.append([node, node.basis, axis, float(parts[1]) / 100.0])
		elif kind == "Sway":
			_swingers.append([node, node.basis, float(parts[1]) / 100.0, _rng.randf_range(0.0, TAU)])
		if node is MeshInstance3D:
			_prepare_surfaces(node, seen)


func _add_light(node: Node3D, parts: PackedStringArray) -> void:
	var light: Light3D
	if parts[0].begins_with("Spot"):
		var spot := SpotLight3D.new()
		spot.spot_range = float(parts[3]) / 100.0
		spot.spot_angle = SPOT_ANGLE
		light = spot
	else:
		var omni := OmniLight3D.new()
		omni.omni_range = float(parts[3]) / 100.0
		light = omni
	light.light_color = Color(parts[1])
	light.light_energy = float(parts[2]) / 100.0
	light.shadow_enabled = parts[0].ends_with("Shadow")
	node.add_child(light)


func _prepare_surfaces(mesh_node: MeshInstance3D, seen: Dictionary) -> void:
	if mesh_node.mesh == null:
		return
	for i in mesh_node.mesh.get_surface_count():
		var material := mesh_node.mesh.surface_get_material(i) as StandardMaterial3D
		if material == null:
			continue
		var tag := material.resource_name
		if tag.begins_with("Screen") or tag.begins_with("Glass"):
			if not _overrides.has(material):
				_overrides[material] = _screen_material(material) if tag.begins_with("Screen") else _glass(material)
			mesh_node.set_surface_override_material(i, _overrides[material])
		elif (tag.begins_with("Neon") or tag.begins_with("Blink")) and not seen.has(material):
			seen[material] = material
			# Материал общий с ресурсом модели и мог остаться «просевшим» с прошлого показа: исходная яркость
			# запоминается на нём самом при первой встрече.
			if not material.has_meta("base_energy"):
				material.set_meta("base_energy", material.emission_energy_multiplier)
			var entry := [material, material.get_meta("base_energy")]
			(_neon if tag.begins_with("Neon") else _blink).append(entry)


## Экран с помехами: строки развёртки, зерно и ползущая полоса; у киноэкрана — только мягкое мерцание.
func _screen_material(source: StandardMaterial3D) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = ScreenShader
	m.set_shader_parameter("tint", source.emission)
	m.set_shader_parameter("energy", source.emission_energy_multiplier)
	var film := source.resource_name.begins_with("ScreenFilm")
	m.set_shader_parameter("grain", 0.12 if film else 0.4)
	m.set_shader_parameter("scan", 0.0 if film else 0.3)
	m.set_shader_parameter("film", 0.6 if film else 0.0)
	m.set_shader_parameter("seed", _rng.randf_range(0.0, 10.0))
	return m


func _glass(source: StandardMaterial3D) -> StandardMaterial3D:
	var m := source.duplicate() as StandardMaterial3D
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color.a = 0.16
	m.roughness = 0.05
	m.metallic_specular = 1.0
	return m


func _animate(delta: float) -> void:
	for s in _spinners:
		s[0].basis = s[1] * Basis(s[2], time * s[3])
	for s in _swingers:
		var angle: float = s[2] * sin(time * 1.3 + s[3])
		s[0].basis = s[1] * Basis(Vector3.RIGHT, angle) * Basis(Vector3.BACK, angle * 0.6)
	_flicker_clock += delta
	if _flicker_clock >= 1.0 / 24.0:
		_flicker_clock = 0.0
		# Неон изредка проседает на кадр-другой, как старая трубка.
		for n in _neon:
			n[0].emission_energy_multiplier = n[1] * (0.25 if _rng.randf() < 0.025 else _rng.randf_range(0.92, 1.0))
	for b in _blink:
		b[0].emission_energy_multiplier = b[1] if fposmod(time, 1.6) < 0.8 else b[1] * 0.08


func _build_environment() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("0b0416")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("3b2a5e")
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = true
	env.glow_intensity = glow_intensity
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = glow_threshold
	var holder := WorldEnvironment.new()
	holder.environment = env
	world.add_child(holder)


func _build_camera() -> void:
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	# Ширина кадра постоянна: на вытянутом телефоне сцена не обрезается по бокам, а видна выше и ниже.
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.size = view_size * 720.0 / 1280.0
	camera.near = 0.1
	camera.far = 200.0
	world.add_child(camera)
	_place_camera(0.0)
	camera.current = true


func _place_camera(yaw: float) -> void:
	var dir := view_dir.normalized().rotated(Vector3.UP, yaw)
	camera.look_at_from_position(view_target + dir * 40.0, view_target)
	if bottom_anchor:  # лишняя высота экрана уходит вверх: то, что было у низа, у низа и остаётся
		var extra := maxf(0.0, float(viewport.size.y) - 1280.0)
		camera.v_offset = extra / 2.0 / (1280.0 / view_size)


## Холодный лунный «ключ» сверху спереди: даёт форму предметам и тени на полу.
func _build_key_light() -> void:
	var key := DirectionalLight3D.new()
	key.light_color = KEY_COLOR
	key.light_energy = 0.55
	key.shadow_enabled = true
	key.directional_shadow_max_distance = 60.0
	world.add_child(key)
	key.look_at_from_position(Vector3(5, 9, 6), Vector3.ZERO)


## Узел модели по началу имени: Blender и импорт Godot дописывают к повторам суффиксы.
static func find_prefixed(root: Node, prefix: String) -> Node3D:
	if root.name.begins_with(prefix):
		return root as Node3D
	for child in root.get_children():
		var found := find_prefixed(child, prefix)
		if found != null:
			return found
	return null
