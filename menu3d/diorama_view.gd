extends Control
## Основа трёхмерных сцен меню. Неподвижная часть комнаты — готовая картинка с картой глубины (assets/menu/baked,
## снимает tools/menu_bake), по которой шейдер покачивает её, как настоящую. Поверх — живой слой: ортокамера
## в изометрии и то, что движется. Живые предметы теней не бросают, но лампы остаются «теневыми»: такие движок
## накладывает отдельным проходом, и без него металл выходит тусклее. Целиком в 3D комнату рисует только съёмка
## (from_models). Модели из Blender оживляются по именам (см. menu_rooms.py):
## пустышки Light_/Spot_ становятся лампами, SpinY_/SpinZ_ крутятся, Sway_ качаются, материалы Neon… мерцают,
## Blink… мигают, Screen… показывают помехи, Glass… становятся прозрачными.
## Наследник задаёт кадр в _init() и строит сцену в _build(); своё движение — в _tick().

const D := preload("res://menu3d/diorama.gd")
const ScreenShader := preload("res://menu3d/menu_screen.gdshader")
const BakedShader := preload("res://menu3d/baked_view.gdshader")
const BAKED_PATH := "res://assets/menu/baked/%s"

const BAKED_SIZE := Vector2(750, 1722)  # что помещается на картинке, в единицах вёрстки: запас на покачивание и высоту
const DEPTH_RANGE := 16.0
const NEON_DIP := 0.25  # до какой яркости проседает неон; с такой же снята «тёмная» картинка

const KEY_COLOR := Color("a596dc")
const SPOT_ANGLE := 22.0
const FRAME := 1.0 / 30.0

static var from_models := false  # съёмка картинок (tools/menu_bake): вся комната настоящая, с тенями и свечением

var view_size := 11.5  # высота кадра ортокамеры в метрах
var view_target := Vector3.ZERO
var view_dir := Vector3(1.0, 0.88, 1.0)  # из угла комнаты, сверху ~32°: изометрия
var sway := 0.05  # рад: камера медленно покачивается, чтобы была видна глубина
var glow_threshold := 0.9
var glow_intensity := 0.9
var baked_rise := 0.0  # на сколько середина картинки выше центра комнаты: сцене, прижатой к низу, нужен запас сверху
var bottom_anchor := false  # true: сцена прижата к низу экрана, как вёрстка поверх неё (выбор героя)
var live_area := Rect2(-360, -640, 720, 1280)  # где что-то движется: в единицах вёрстки от центра комнаты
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
var _live: SubViewportContainer  # живой слой
var _stage: SubViewport  # картинка и живой слой вместе
var _clock_left := 0.0  # до следующего кадра сцены
var _since_frame := 0.0
var _picture: ColorRect  # картинка комнаты под живым слоем
var _flicker_clock := 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_live = _window(self)
	viewport = _live.get_child(0)
	viewport.own_world_3d = true
	viewport.msaa_3d = Viewport.MSAA_4X
	if not from_models:
		_build_stage()
	world = Node3D.new()
	viewport.add_child(world)
	_build_environment()
	_build_camera()
	_build_key_light()
	_build()


## Картинка и живой слой собираются в одном окне, а на экран оно выводится готовым кадром.
func _build_stage() -> void:
	var holder := _window(self)
	holder.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_stage = holder.get_child(0)
	_picture = ColorRect.new()
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_picture.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_picture.material = _picture_material()
	_stage.add_child(_picture)
	viewport.transparent_bg = true
	# Края живого слоя уже умножены на прозрачность: обычное смешивание дало бы им тёмную кайму.
	var premultiplied := CanvasItemMaterial.new()
	premultiplied.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA
	_live.material = premultiplied
	_live.reparent(_stage, false)


func _window(parent: Node) -> SubViewportContainer:
	var container := SubViewportContainer.new()
	container.stretch = true
	container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	container.size = Vector2(720, 1280)
	parent.add_child(container)
	var window := SubViewport.new()
	window.render_target_update_mode = SubViewport.UPDATE_DISABLED
	container.add_child(window)
	return container


## Сцена идёт с частотой плёнки, а не экрана: между её кадрами видеокарта рисует только интерфейс.
## Пока сцена скрыта, она не рисуется совсем.
func _process(delta: float) -> void:
	if not is_visible_in_tree():
		_clock_left = 0.0
		_update(SubViewport.UPDATE_DISABLED)  # контейнер, попав в дерево, сам включает постоянную отрисовку
		return
	_since_frame += delta
	_clock_left -= delta
	if _clock_left > 0.0:
		return
	_clock_left = maxf(_clock_left + FRAME, 0.0)
	time += _since_frame
	_animate(_since_frame)
	_tick(_since_frame)
	_since_frame = 0.0
	_place_camera(sin(time * 0.35) * sway)
	_update(SubViewport.UPDATE_ONCE)


func _update(mode: SubViewport.UpdateMode) -> void:
	viewport.render_target_update_mode = mode
	if _stage != null:
		_stage.render_target_update_mode = mode


func _picture_material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = BakedShader
	m.set_shader_parameter("baked_size", BAKED_SIZE)
	m.set_shader_parameter("rise", baked_rise)
	m.set_shader_parameter("depth_range", DEPTH_RANGE)
	m.set_shader_parameter("px_per_metre", 1280.0 / view_size)
	m.set_shader_parameter("pitch_sin", view_dir.normalized().y)
	return m


## Всё, что нужно комнате: живые предметы, картинка, она же с просевшим неоном и карта глубины.
static func baked_files(id: String) -> Array:
	var files := []
	for ending in [".scn", ".webp", "_dim.webp", "_depth.png"]:
		files.append(BAKED_PATH % (id + ending))
	return files


## Начать загрузку комнаты в фоновых потоках.
static func request(id: String) -> void:
	for path in baked_files(id):
		if not ResourceLoader.has_cached(path) and not _is_requested(path):
			ResourceLoader.load_threaded_request(path)


static func is_loading(id: String) -> bool:
	for path in baked_files(id):
		if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return true
	return false


## Файл из фоновой загрузки (дождаться, если ещё идёт) или обычной, если фон не запрашивали.
static func fetch(path: String) -> Resource:
	return ResourceLoader.load_threaded_get(path) if _is_requested(path) else load(path)


static func _is_requested(path: String) -> bool:
	return ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE


## Показать картинку комнаты и вернуть её живые предметы.
func open_baked(id: String) -> Node3D:
	var files := baked_files(id)
	var material := _picture.material as ShaderMaterial
	material.set_shader_parameter("room", fetch(files[1]))
	material.set_shader_parameter("room_dim", fetch(files[2]))
	material.set_shader_parameter("depth_map", fetch(files[3]))
	var model: Node3D = (fetch(files[0]) as PackedScene).instantiate()
	material.set_shader_parameter("depth_limits", model.get_meta("depth_limits"))
	live_area = model.get_meta("live_area")
	return model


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
		if _picture != null:
			var level := NEON_DIP if _rng.randf() < 0.04 else _rng.randf_range(0.92, 1.0)
			(_picture.material as ShaderMaterial).set_shader_parameter("dim", (1.0 - level) / (1.0 - NEON_DIP))
		for n in _neon:
			n[0].emission_energy_multiplier = n[1] * (NEON_DIP if _rng.randf() < 0.025 else _rng.randf_range(0.92, 1.0))
	for b in _blink:
		b[0].emission_energy_multiplier = b[1] if fposmod(time, 1.6) < 0.8 else b[1] * 0.08


func _build_environment() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("0b0416")  # виден и в металле: он отражает фон
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("3b2a5e")
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = from_models  # на картинке свечение уже есть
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
	camera.near = 0.1
	camera.far = 200.0
	world.add_child(camera)
	_place_camera(0.0)
	camera.current = true


## Поворот камеры вокруг комнаты и место живого слоя: он занимает на экране только ту область, где что-то движется.
func _place_camera(yaw: float) -> void:
	var metre := view_size / 1280.0
	camera.size = _live.size.x * metre
	camera.look_at_from_position(view_target + view_dir.normalized().rotated(Vector3.UP, yaw) * 40.0, view_target)
	if _picture == null:
		return
	# Лишняя высота экрана у прижатой сцены уходит вверх: то, что было у низа, у низа и остаётся.
	var extra := maxf(0.0, size.y - 1280.0) if bottom_anchor else 0.0
	var centre := Vector2(size.x, size.y + extra) / 2.0
	_live.position = centre + live_area.position
	_live.size = live_area.size
	camera.size = live_area.size.x * metre
	camera.h_offset = live_area.get_center().x * metre
	camera.v_offset = -live_area.get_center().y * metre
	var material := _picture.material as ShaderMaterial
	material.set_shader_parameter("yaw", yaw)
	material.set_shader_parameter("view", size)
	material.set_shader_parameter("target", centre)


## Где на экране точка комнаты.
func on_screen(point: Vector3) -> Vector2:
	return _live.position + camera.unproject_position(point)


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
