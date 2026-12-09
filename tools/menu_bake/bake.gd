extends Node
## Съёмка комнат меню: из моделей assets/menu/*.glb получаются картинки и живой слой assets/menu/baked.
## Запуск после любой правки моделей или света в menu3d (нужен настоящий рендер, без --headless):
## godot --path . res://tools/menu_bake/bake.tscn [-- booth clerk …], затем godot --headless --path . --import
## Для каждой комнаты: <имя>.webp — всё неподвижное со светом, тенями и свечением; <имя>_dim.webp — то же
## с просевшим неоном; <имя>_depth.png — карта глубины; <имя>.scn — живые предметы, лампы и «ластик»:
## неподвижные предметы, которые стоят перед живыми, слитые в одну сетку. У проекционной ещё booth_glow.webp:
## что высвечивает в ней киноэкран (белым; цвет даёт фильм).

const View := preload("res://menu3d/diorama_view.gd")
const BoothScript := preload("res://menu3d/booth_3d.gd")
const RoomScript := preload("res://menu3d/room_3d.gd")
const DepthShader := preload("res://tools/menu_bake/depth.gdshader")
const Surfaces := preload("res://menu3d/surfaces.gd")
const EraserShader := preload("res://menu3d/eraser.gdshader")

const OUT_DIR := "res://assets/menu/baked/"
const PICTURE := Vector2i(1080, 2480)
const HALF := Vector2i(540, 1240)  # глубина и просевший неон мелких деталей не несут
const QUALITY := 0.92
const DILATE := 1  # глубина переднего плана шире на столько пикселей: тянется фон у края, а не сам предмет
const LIVE_NODES := ["SpinY", "SpinZ", "Sway", "WeaponSpot", "FeedReel", "TakeReel", "Indicator"]
const MERGED := ["FeedReel", "TakeReel"]
const LIVE_MATERIALS := ["Screen", "Blink"]
# По этим узлам код комнат находит места ламп, луча и надписей: они остаются, даже если сама сетка не нужна.
const ANCHORS := ["LampBulb", "LampHouse", "HallLight", "PosterLight", "Lens", "PortWindow", "ClockFace", "PosterText"]
const ANCHOR_KINDS := ["Garland", "Light", "LightShadow", "Spot", "SpotShadow", "HeroSpot", "WeaponBeam"]


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_DIR))
	View.from_models = true
	var chosen := OS.get_cmdline_user_args()
	if chosen.is_empty() or "booth" in chosen:
		await _bake("booth", BoothScript.new(), BoothScript.MODEL)
	for hero in RoomScript.ROOM_HEROES:
		if not chosen.is_empty() and not hero in chosen:
			continue
		var room := RoomScript.new()
		room.hero = hero
		await _bake(hero, room, RoomScript.ROOM_PATH % hero)
	get_tree().quit(0)


func _bake(id: String, view: View, model_path: String) -> void:
	add_child(view)
	view.set_process(false)
	if view is RoomScript:
		view.show_room(view.hero, false)
	view._live.stretch = false
	view.viewport.size = PICTURE
	view.viewport.msaa_3d = Viewport.MSAA_8X
	view.viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var metre: float = view.view_size / 1280.0
	view.camera.size = view.view_size * View.BAKED_SIZE.x / 1280.0
	view.camera.v_offset = view.baked_rise * metre
	var model: Node3D = view._model
	# Всё, что собирает код (луч, пыль, надписи, круг под героем), движется — это живой слой.
	for child in view.world.get_children():
		var stays: bool = child is Light3D or child is Camera3D or (child is Label3D and child != view.get("_clock"))
		if child != model and child is Node3D and not stays:
			child.visible = false
	var live := _live_meshes(model)
	Surfaces.dress(model.find_children("*", "MeshInstance3D", true, false), false)
	for mesh in live:  # самих предметов на картинке нет, но тень от них остаётся
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	for light in model.find_children("*", "Light3D", true, false):  # пятно от мигалки и фонаря застыло бы на стене
		light.visible = not _is_under(light, model, ["SpinY", "SpinZ", "WeaponSpot"])
	(await _shoot(view)).save_webp(OUT_DIR + id + ".webp", true, QUALITY)
	if view is BoothScript:
		await _shoot_glow(id, view)
	for neon in view._neon:
		neon[0].emission_energy_multiplier = neon[1] * View.NEON_DIP
	var dimmed := await _shoot(view)
	dimmed.resize(HALF.x, HALF.y, Image.INTERPOLATE_LANCZOS)
	dimmed.save_webp(OUT_DIR + id + "_dim.webp", true, QUALITY)
	for neon in view._neon:
		neon[0].emission_energy_multiplier = neon[1]
	var fresh := _live_scene(model_path, model, live, view)
	print("  живой слой: ", fresh.get_meta("live_area"))
	fresh.set_meta("depth_limits", await _shoot_depth(id, view, model, live))
	_save(id, fresh)
	view.queue_free()
	await get_tree().process_frame
	print("снято: ", id, ", живых сеток ", live.size())


## Свет киноэкрана отдельно: все лампы погашены, а то, что светится само, вычитается вторым снимком.
func _shoot_glow(id: String, view: BoothScript) -> void:
	var env: Environment = view.world.find_children("*", "WorldEnvironment", true, false)[0].environment
	var ambient := env.ambient_light_energy
	env.ambient_light_energy = 0.0
	var lamps := []
	for light in view.world.find_children("*", "Light3D", true, false):
		if light.visible and not light in view.film_lamps:
			light.visible = false
			lamps.append(light)
	for lamp in view.film_lamps:
		lamp.visible = true
	var lit := await _shoot(view)
	for lamp in view.film_lamps:
		lamp.visible = false
	var dark := await _shoot(view)
	for image: Image in [lit, dark]:
		image.resize(HALF.x, HALF.y, Image.INTERPOLATE_LANCZOS)
	var with_film := lit.get_data()
	var without := dark.get_data()
	for i in with_film.size():
		with_film[i] = maxi(with_film[i] - without[i], 0)
	Image.create_from_data(HALF.x, HALF.y, false, Image.FORMAT_RGB8, with_film).save_webp(
		OUT_DIR + id + "_glow.webp", true, QUALITY
	)
	env.ambient_light_energy = ambient
	for light in lamps:
		light.visible = true


func _shoot(view: View) -> Image:
	for i in 4:
		await RenderingServer.frame_post_draw
	var image := view.viewport.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	return image


func _shoot_depth(id: String, view: View, model: Node3D, live: Array) -> Vector2:
	var material := ShaderMaterial.new()
	material.shader = DepthShader
	material.set_shader_parameter("centre", view.view_target)
	material.set_shader_parameter("towards", Vector3(view.view_dir.x, 0.0, view.view_dir.z).normalized())
	material.set_shader_parameter("depth_range", View.DEPTH_RANGE)
	for mesh in model.find_children("*", "MeshInstance3D", true, false):
		mesh.visible = not mesh in live
		mesh.material_override = material
		if _is_glass(mesh):
			mesh.visible = false
	var env: Environment = view.world.find_children("*", "WorldEnvironment", true, false)[0].environment
	env.glow_enabled = false
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.background_color = Color(0.5, 0.5, 0.5)
	view.viewport.msaa_3d = Viewport.MSAA_DISABLED  # среднее двух глубин на краю — точка, которой нет
	var depth := await _shoot(view)
	depth.resize(HALF.x, HALF.y, Image.INTERPOLATE_NEAREST)
	depth.convert(Image.FORMAT_L8)
	depth = _dilated(depth)
	depth.save_png(OUT_DIR + id + "_depth.png")
	var values := Array(depth.get_data())
	return Vector2(values.min() / 255.0 - 0.5, values.max() / 255.0 - 0.5) * View.DEPTH_RANGE


func _dilated(image: Image) -> Image:
	var size := image.get_size()
	var from := image.get_data()
	var to := from.duplicate()
	for pass_no in DILATE:
		for y in range(1, size.y - 1):
			for x in range(1, size.x - 1):
				var i := y * size.x + x
				to[i] = maxi(maxi(maxi(from[i - 1], from[i + 1]), maxi(from[i - size.x], from[i + size.x])), from[i])
		from = to.duplicate()
	return Image.create_from_data(size.x, size.y, false, Image.FORMAT_L8, to)


# ---------- живой слой ----------


func _live_meshes(model: Node3D) -> Array:
	var live := []
	for mesh in model.find_children("*", "MeshInstance3D", true, false):
		if _is_under(mesh, model, LIVE_NODES) or _has_material(mesh, LIVE_MATERIALS):
			live.append(mesh)
	return live


func _is_under(node: Node, model: Node3D, kinds: Array) -> bool:
	while node != model:
		if _kind_in(node, kinds):
			return true
		node = node.get_parent()
	return false


func _kind_in(node: Node, kinds: Array) -> bool:
	for kind in kinds:
		if String(node.name) == kind or String(node.name).begins_with(kind + "_") or _is_repeat(node.name, kind):
			return true
	return false


## Импорт дописывает к повторам номер: WeaponSpot2.
func _is_repeat(node_name: String, kind: String) -> bool:
	return node_name.begins_with(kind) and node_name.trim_prefix(kind).is_valid_int()


func _has_material(mesh: MeshInstance3D, tags: Array) -> bool:
	if mesh.mesh == null:
		return false
	for i in mesh.mesh.get_surface_count():
		var material := mesh.mesh.surface_get_material(i)
		for tag in tags:
			if material != null and material.resource_name.begins_with(tag):
				return true
	return false


func _is_glass(mesh: MeshInstance3D) -> bool:
	return _has_material(mesh, ["Glass"])


func _live_scene(model_path: String, model: Node3D, live: Array, view: View) -> Node3D:
	var fresh: Node3D = (load(model_path) as PackedScene).instantiate()
	add_child(fresh)
	var keep := {}
	for mesh in live:
		if fresh.has_node(model.get_path_to(mesh)):
			keep[fresh.get_node(model.get_path_to(mesh))] = true
	var eraser := MeshInstance3D.new()
	eraser.name = "Eraser"
	var zones := _live_zones(fresh, keep, view)
	eraser.mesh = _eraser_mesh(fresh, keep, zones, view)
	fresh.set_meta("live_area", _live_area(zones, view))
	for mesh in fresh.find_children("*", "MeshInstance3D", true, false):
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if not keep.has(mesh):
			mesh.mesh = null
	Surfaces.dress(keep.keys(), true)
	for reel_name in MERGED:
		var reel := fresh.find_child(reel_name, true, false) as Node3D
		if reel != null:
			_merge(reel, keep)
	for moving in (
		fresh.find_children("Spin*", "Node3D", true, false) + fresh.find_children("WeaponSpot*", "", true, false)
	):
		if moving.find_children("*", "MeshInstance3D", true, false).size() > 3:
			_merge(moving, keep)
	_prune(fresh, keep)
	eraser.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fresh.add_child(eraser)
	_own(fresh, fresh)
	remove_child(fresh)
	return fresh


## Детали бобины движутся вместе: одна сетка с поверхностью на материал вместо десятка сеток.
func _merge(node: Node3D, keep: Dictionary) -> void:
	var builders := {}
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		var place := node.global_transform.affine_inverse() * mesh.global_transform
		for i in mesh.mesh.get_surface_count():
			var material := mesh.get_active_material(i)
			if not builders.has(material):
				builders[material] = SurfaceTool.new()
				builders[material].begin(Mesh.PRIMITIVE_TRIANGLES)
			builders[material].append_from(mesh.mesh, i, place)
		keep.erase(mesh)
		mesh.mesh = null
	var whole := MeshInstance3D.new()
	whole.name = node.name + "Whole"
	whole.mesh = ArrayMesh.new()
	whole.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for material: Material in builders:
		builders[material].index()
		builders[material].set_material(material)
		builders[material].commit(whole.mesh)
	node.add_child(whole)
	keep[whole] = true


func _save(id: String, fresh: Node3D) -> void:
	fresh.scene_file_path = ""
	var scene := PackedScene.new()
	scene.pack(fresh)
	var error := ResourceSaver.save(scene, OUT_DIR + id + ".scn", ResourceSaver.FLAG_COMPRESS)
	assert(error == OK)
	fresh.free()


## Где на экране что-то движется: прямоугольники в метрах от центра комнаты и самая дальняя точка каждого.
func _live_zones(root: Node3D, keep: Dictionary, view: View) -> Array:
	var zones := []
	for mesh in keep:
		var zone := _zone(mesh, view)
		zone["rect"] = zone["rect"].grow(zone["rect"].size.length() * 0.15 + 0.1)  # предмет качается и крутится
		zones.append(zone)
	# Круг под героем и луч фонаря рисует код.
	for spot in [["HeroSpot", Vector2(1.0, 0.7)], ["WeaponBeam", Vector2(2.2, 1.6)]]:
		var node := View.find_prefixed(root, spot[0])
		if node != null:
			var at: Vector3 = view.camera.global_transform.affine_inverse() * node.global_position
			zones.append({"rect": Rect2(Vector2(at.x, at.y) - spot[1], spot[1] * 2.0), "far": at.z - spot[1].x})
	var clock := root.find_child("ClockFace", true, false) as Node3D
	if clock != null:
		var at: Vector3 = view.camera.global_transform.affine_inverse() * clock.global_position
		zones.append({"rect": Rect2(at.x - 0.5, at.y - 0.4, 1.0, 0.8), "far": at.z - 0.2})
	for bulb: Node3D in root.find_children("Garland_*", "", true, false):  # ореолы лампочек рисует код
		var at: Vector3 = view.camera.global_transform.affine_inverse() * bulb.global_position
		zones.append({"rect": Rect2(at.x - 0.25, at.y - 0.25, 0.5, 0.5), "far": at.z - 0.05})
	if root.find_child("Lens", true, false) != null:  # луч проектора — от объектива до окошка
		var a: Vector3 = view.camera.global_transform.affine_inverse() * root.find_child("Lens").global_position
		var b: Vector3 = view.camera.global_transform.affine_inverse() * root.find_child("PortWindow").global_position
		var beam := Rect2(a.x, a.y, 0, 0).expand(Vector2(b.x, b.y)).grow(0.5)
		zones.append({"rect": beam, "far": minf(a.z, b.z)})
	return zones


## Общий прямоугольник живого слоя в единицах вёрстки, y вниз; шире экрана (с запасом на покачивание) не нужен.
func _live_area(zones: Array, view: View) -> Rect2:
	var area: Rect2 = zones[0]["rect"]
	for zone in zones:
		area = area.merge(zone["rect"])
	var px := 1280.0 / view.view_size
	var on_page := Rect2(area.position.x * px, -area.end.y * px, area.size.x * px, area.size.y * px).grow(12.0)
	var visible_part := on_page.intersection(Rect2(-372.0, -1060.0, 744.0, 1720.0))
	return Rect2(visible_part.position.floor(), visible_part.size.ceil())


## Неподвижные предметы, которые на экране пересекаются с живыми и стоят не дальше них.
func _eraser_mesh(root: Node3D, keep: Dictionary, zones: Array, view: View) -> ArrayMesh:
	var builder := SurfaceTool.new()
	builder.begin(Mesh.PRIMITIVE_TRIANGLES)
	for mesh in root.find_children("*", "MeshInstance3D", true, false):
		if keep.has(mesh) or mesh.mesh == null or _is_glass(mesh):
			continue
		var place := _zone(mesh, view)
		for zone in zones:
			if zone["rect"].intersects(place["rect"]) and place["near"] >= zone["far"]:
				for i in _cover_surfaces(mesh.mesh):
					builder.append_from(_positions_only(mesh.mesh, i), 0, mesh.global_transform)
				break
	builder.index()
	var material := ShaderMaterial.new()
	material.shader = EraserShader
	material.render_priority = -100  # до лучей и пыли: они проверяют глубину уже по ластику
	builder.set_material(material)
	return builder.commit()


## У предмета с тушью оболочка закрывает его целиком: сам он «ластику» не нужен, и сетка вдвое легче.
func _cover_surfaces(mesh: Mesh) -> Array:
	var all := range(mesh.get_surface_count())
	for i: int in all:
		if mesh.surface_get_material(i) != null and mesh.surface_get_material(i).resource_name == "InkHull":
			return [i]
	return all


func _positions_only(mesh: Mesh, surface: int) -> ArrayMesh:
	var source := mesh.surface_get_arrays(surface)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = source[Mesh.ARRAY_VERTEX]
	arrays[Mesh.ARRAY_INDEX] = source[Mesh.ARRAY_INDEX]
	var bare := ArrayMesh.new()
	bare.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return bare


## Прямоугольник предмета в плоскости кадра и его ближняя и дальняя точки (в осях камеры, z растёт к зрителю).
func _zone(mesh: MeshInstance3D, view: View) -> Dictionary:
	var to_camera := view.camera.global_transform.affine_inverse() * mesh.global_transform
	var box := to_camera * mesh.get_aabb()
	return {
		"rect": Rect2(box.position.x, box.position.y, box.size.x, box.size.y),
		"near": box.end.z,
		"far": box.position.z,
	}


## Убрать пустые узлы, на которые никто не смотрит.
func _prune(node: Node, keep: Dictionary) -> void:
	for child in node.get_children():
		_prune(child, keep)
		var is_anchor := String(child.name) in ANCHORS or _kind_in(child, ANCHOR_KINDS + LIVE_NODES)
		if child.get_child_count() == 0 and not keep.has(child) and not is_anchor:
			node.remove_child(child)
			child.free()


func _own(node: Node, owner_node: Node) -> void:
	for child in node.get_children():
		child.scene_file_path = ""
		child.owner = owner_node
		_own(child, owner_node)
