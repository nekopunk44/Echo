extends RefCounted
## Кирпичики трёхмерных диорам меню: коробки, цилиндры, кольца, надписи и материалы.
## Обычные материалы общие для одинаковых цветов; светящиеся и мерцающие создаются отдельно, их меняют в кадре.

static var _materials := {}


## Матовый материал цвета color; metal > 0 — металл с бликом.
static func mat(color: Color, rough: float = 0.85, metal: float = 0.0) -> StandardMaterial3D:
	var key := "%s|%.2f|%.2f" % [color.to_html(), rough, metal]
	if not _materials.has(key):
		var m := StandardMaterial3D.new()
		m.albedo_color = color
		m.roughness = rough
		m.metallic = metal
		_materials[key] = m
	return _materials[key]


## Светящийся материал: сам светится и подхватывается свечением окружения.
static func glow(color: Color, energy: float = 2.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color.darkened(0.3)
	m.emission_enabled = true
	m.emission = color
	m.emission_energy_multiplier = energy
	return m


## Полупрозрачный аддитивный материал для лучей и пыли.
static func light_beam(color: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = color
	return m


static func box(parent: Node3D, size: Vector3, pos: Vector3, material: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return _instance(parent, mesh, pos, material)


## Цилиндр вдоль оси Y; top — радиус верха, если отличается (конус).
static func cylinder(
	parent: Node3D, radius: float, height: float, pos: Vector3, material: Material, top: float = -1.0
) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.bottom_radius = radius
	mesh.top_radius = radius if top < 0.0 else top
	mesh.height = height
	mesh.radial_segments = 32
	mesh.rings = 1
	return _instance(parent, mesh, pos, material)


## Цилиндр, лежащий осью вдоль Z (диски бобин, барабаны, кнопки на лицевой стороне).
static func disc(parent: Node3D, radius: float, depth: float, pos: Vector3, material: Material) -> MeshInstance3D:
	var mi := cylinder(parent, radius, depth, pos, material)
	mi.rotation.x = PI / 2.0
	return mi


## Цилиндр осью вдоль X (объектив, фонарь, ствол).
static func rod(parent: Node3D, radius: float, length: float, pos: Vector3, material: Material) -> MeshInstance3D:
	var mi := cylinder(parent, radius, length, pos, material)
	mi.rotation.z = PI / 2.0
	return mi


## Кольцо в плоскости XY (обод бобины).
static func ring(parent: Node3D, inner: float, outer: float, pos: Vector3, material: Material) -> MeshInstance3D:
	var mesh := TorusMesh.new()
	mesh.inner_radius = inner
	mesh.outer_radius = outer
	mesh.rings = 48
	mesh.ring_segments = 12
	var mi := _instance(parent, mesh, pos, material)
	mi.rotation.x = PI / 2.0
	return mi


## Ореол вокруг кольца радиуса radius, лежащего на полу: свечение окружения живому слою меню недоступно.
static func halo(parent: Node3D, radius: float, spread: float, pos: Vector3, color: Color) -> MeshInstance3D:
	var outer := radius + spread
	var ramp := Gradient.new()
	ramp.offsets = PackedFloat32Array([0.0, (radius - spread * 0.7) / outer, radius / outer, 1.0])
	var clear := Color(color, 0.0)
	ramp.colors = PackedColorArray([clear, clear, color, clear])
	ramp.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CUBIC
	var texture := GradientTexture2D.new()
	texture.gradient = ramp
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(1.0, 0.5)
	texture.width = 128
	texture.height = 128
	var material := light_beam(Color.WHITE)
	material.albedo_texture = texture
	var mesh := PlaneMesh.new()
	mesh.size = Vector2.ONE * outer * 2.0
	return _instance(parent, mesh, pos, material)


static func sphere(parent: Node3D, radius: float, pos: Vector3, material: Material) -> MeshInstance3D:
	var mesh := SphereMesh.new()
	mesh.radius = radius
	mesh.height = radius * 2.0
	mesh.radial_segments = 16
	mesh.rings = 8
	return _instance(parent, mesh, pos, material)


## Надпись в мире: не освещается, поэтому читается и в темноте; повернуть её задаёт вызывающий.
static func label(parent: Node3D, text: String, pos: Vector3, font: Font, font_size: int, color: Color) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font = font
	l.font_size = font_size
	l.pixel_size = 0.0045
	l.modulate = color
	l.outline_size = 0
	l.position = pos
	parent.add_child(l)
	return l


## Пылинки, медленно плавающие в коробке extents: видны в луче света.
static func dust(extents: Vector3, color: Color, amount: int) -> CPUParticles3D:
	var particles := CPUParticles3D.new()
	var mote := QuadMesh.new()
	mote.size = Vector2(0.016, 0.016)
	var mote_material := light_beam(Color(color, 0.45))
	mote_material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mote.material = mote_material
	particles.mesh = mote
	particles.amount = amount
	particles.lifetime = 9.0
	particles.preprocess = 9.0
	particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	particles.emission_box_extents = extents
	particles.direction = Vector3(0, 1, 0)
	particles.spread = 180.0
	particles.gravity = Vector3.ZERO
	particles.initial_velocity_min = 0.01
	particles.initial_velocity_max = 0.05
	return particles


## Повернуть узел так, чтобы его ось Y смотрела из from в to, и поставить его посередине.
static func aim_y(node: Node3D, from: Vector3, to: Vector3) -> void:
	var up := (to - from).normalized()
	var side := up.cross(Vector3.FORWARD)
	if side.length() < 0.01:
		side = up.cross(Vector3.RIGHT)
	side = side.normalized()
	node.basis = Basis(side, up, side.cross(up).normalized())
	node.position = (from + to) / 2.0


static func _instance(parent: Node3D, mesh: Mesh, pos: Vector3, material: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = pos
	mi.material_override = material
	parent.add_child(mi)
	return mi
