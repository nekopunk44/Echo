extends RefCounted
## Одевает модели комнат меню в рисованные поверхности (surface.gdshaderinc). Какая поверхность у материала,
## видно по началу его имени из Blender; светящиеся, экраны и стекло не трогает. Зовёт съёмка (tools/menu_bake).

enum { PAINT, WOOD, PLASTER, PANEL, TILE, STONE, METAL, CLOTH, CARD }

const BakedShader := preload("res://menu3d/surface_baked.gdshader")
const PrintShader := preload("res://menu3d/surface_print.gdshader")
const LiveShader := preload("res://menu3d/surface_live.gdshader")

# Начало имени -> поверхность; первое совпадение. Остальное с металлом — METAL, прочее — PAINT.
const KINDS := [
	["Plank", WOOD],
	["Wood", WOOD],
	["Batten", WOOD],
	["Bench", WOOD],
	["Pallet", WOOD],
	["BatWood", WOOD],
	["Shelf", WOOD],
	["Counter", WOOD],
	["Trim", WOOD],
	["KeyBoard", WOOD],
	["Seat", CLOTH],
	["Wainscot", PANEL],
	["Panel", PANEL],
	["Wall", PLASTER],
	["Tile", TILE],
	["Slab", STONE],
	["Brick", STONE],
	["Mortar", STONE],
	["Asphalt", STONE],
	["Rug", CLOTH],
	["Carpet", CLOTH],
	["Curtain", CLOTH],
	["Velvet", CLOTH],
	["Bag", CLOTH],
	["Chair", CLOTH],
	["Cardboard", CARD],
	["Paper", CARD],
	["Stripe", PLASTER],
]
const SKIP := ["Ink", "Hall", "Film", "Glass", "Screen", "Neon", "Blink", "Grout", "MenuInk", "Puddle", "BlackPlastic"]


static func dress(meshes: Array, is_live: bool) -> void:
	var made := {}
	for mesh_node: MeshInstance3D in meshes:
		if mesh_node.mesh == null:
			continue
		var axis := _longest_axis(mesh_node.mesh.get_aabb().size)
		for i in mesh_node.mesh.get_surface_count():
			var source := mesh_node.mesh.surface_get_material(i) as StandardMaterial3D
			if source == null or _is_plain(source):
				continue
			var key := [source, axis]
			if not made.has(key):
				made[key] = _surface(source, axis, is_live)
			mesh_node.set_surface_override_material(i, made[key])


static func _is_plain(source: StandardMaterial3D) -> bool:
	if source.emission_enabled and source.emission_energy_multiplier > 0.0 and source.emission != Color.BLACK:
		return true
	for word: String in SKIP:
		if source.resource_name.begins_with(word):
			return true
	return false


static func _surface(source: StandardMaterial3D, axis: int, is_live: bool) -> ShaderMaterial:
	var kind := METAL if source.metallic > 0.05 else PAINT
	for rule: Array in KINDS:
		if source.resource_name.begins_with(rule[0]):
			kind = rule[1]
			break
	var paint := ShaderMaterial.new()
	if source.resource_name.begins_with("Print"):  # комиксовый рисунок: проектор и вещи вокруг Лео
		paint.shader = PrintShader
		paint.set_shader_parameter("tint", source.albedo_color)
		paint.set_shader_parameter("shine", source.metallic)
		paint.set_shader_parameter("seed", float(absi(hash(source.resource_name)) % 97) * 0.37)
		return paint
	paint.shader = LiveShader if is_live else BakedShader
	paint.set_shader_parameter("tint", source.albedo_color)
	paint.set_shader_parameter("rough", source.roughness)
	paint.set_shader_parameter("metal", source.metallic)
	paint.set_shader_parameter("kind", kind)
	paint.set_shader_parameter("grain_axis", axis)
	paint.set_shader_parameter("seed", float(absi(hash(source.resource_name)) % 97) * 0.1)
	return paint


static func _longest_axis(size: Vector3) -> int:
	return size.max_axis_index()
