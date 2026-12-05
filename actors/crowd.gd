extends Node2D
## Вся толпа — враги, их тени и осколки опыта — рисуется двумя вызовами с общего листа assets/crowd/crowd.png.
## Раньше каждый враг перерисовывал себя сам каждый тик, и на двухстах врагах игра теряла три четверти кадров.
## Походку (шаг, дыхание, наклон) считает crowd.gdshader. Поверх толпы враг сам рисует только метки.

const Cells := preload("res://actors/crowd_cells.gd")
const Sheet := preload("res://assets/crowd/crowd.png")
const CrowdShader := preload("res://actors/crowd.gdshader")
const Enemy := preload("res://actors/enemy.gd")
const Pickup := preload("res://actors/pickup.gd")
const Art := preload("res://core/art.gd")

const GROW := 256  # места в сетке добавляются такими порциями
const MARGIN := 130.0  # за краем кадра враг виден ещё на половину роста Цензора
# Походка: [частота шага, размах]. Кто летает, у того покачивание: [частота, размах, подъём в px].
const STEP := {
	0: [9.0, 0.8],  # маньяк: тяжёлый шаг
	2: [6.0, 0.4],
	3: [9.0, 0.7],  # бандит крадётся
	4: [8.0, 0.6],
	5: [6.0, 0.5],  # робот: медленный и тяжёлый
	6: [4.0, 0.4],  # Цензор: размеренный шаг
	7: [11.0, 0.7],  # сталкер рвётся рывками
	8: [5.0, 0.4],  # кукла: скованный шаг
	9: [7.0, 0.6],
	10: [14.0, 0.5],  # байкер вибрирует на разгоне
	11: [7.0, 0.5],
	14: [5.0, 0.4],
}
const HOVER := {1: [3.0, 4.0, 6.0], 2: [5.0, 3.0, 8.0], 13: [4.0, 3.0, 5.0]}
const STEP_TURN := 0.05
const STEP_LIFT := 4.0  # px
const LEAN_TURN := 0.12
const LEAN_GRAIN := 0.02  # наклон меньше этого шага на глаз не отличить, а пересылать его — работа
const HIT_POP := 0.12  # коэффициент вздутия спрайта при вспышке для сочности удара
const NO_FLASH := Color(0, 0, 0, 0)
const FROZEN := Color(0.55, 0.9, 1.0, 0.4)
const BLINDED := Color(1.0, 1.0, 0.7, 0.3)
const TUMBLEWEED := 12
const BOSS := 6
const SHARD := 15
const SHARD_H := 30.0
const STEPS := 1
const BREATHES := 2
const LOOKS_LEFT := 4

var cam: Camera2D
var _mesh := MultiMesh.new()
var _paints: Array = []
var _aspect := PackedFloat32Array()
var _used := 0
var _clock := 0.0
# Что уже записано в сетку: вид, наклон и вспышка меняются редко, их не шлём каждый кадр.
var _looks := PackedColorArray()
var _flashes := PackedColorArray()


func _ready() -> void:
	process_priority = 100  # после всех, кто двигается
	process_mode = Node.PROCESS_MODE_ALWAYS  # убранные на паузе враги не должны остаться на экране
	_mesh.transform_format = MultiMesh.TRANSFORM_2D
	_mesh.use_colors = true
	_mesh.use_custom_data = true
	_mesh.mesh = _quad()
	# Толпа вокруг камеры есть всегда: считать её границы по каждому врагу незачем.
	_mesh.custom_aabb = AABB(Vector3(-1e6, -1e6, -1.0), Vector3(2e6, 2e6, 2.0))
	for is_shadow in [true, false]:  # сначала все тени: чужая тень не ложится на спину
		var layer := MultiMeshInstance2D.new()
		layer.multimesh = _mesh
		layer.texture = Sheet
		layer.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		layer.material = _paint(is_shadow)
		add_child(layer)


func _quad() -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector2Array(
		[Vector2(-0.5, -0.5), Vector2(0.5, -0.5), Vector2(0.5, 0.5), Vector2(-0.5, 0.5)]
	)
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_FLAG_USE_2D_VERTICES)
	return mesh


func _paint(is_shadow: bool) -> ShaderMaterial:
	var cells: Array = []
	var gait: Array = []
	var hover: Array = []
	for kind in SHARD + 1:
		var cell: Rect2 = Cells.SHARD if kind == SHARD else Cells.ENEMIES[kind]
		cells.append(Vector4(cell.position.x, cell.position.y, cell.size.x, cell.size.y))
		var tall: float = SHARD_H if kind == SHARD else Enemy.SPRITE_H[kind]
		var step: Array = STEP.get(kind, [0.0, 0.0])
		gait.append(Vector4(step[0], step[1], STEP_TURN, STEP_LIFT / tall))
		var float_by: Array = HOVER.get(kind, [0.0, 0.0, 0.0])
		hover.append(Vector4(float_by[0], float_by[1] / tall, float_by[2] / tall, 1.0))
	gait[SHARD] = Vector4(3.0, 1.0, 0.2, 0.0)  # осколок покачивается на месте и тени не бросает
	hover[SHARD] = Vector4(4.0, 2.0 / SHARD_H, 0.0, 0.0)
	_aspect.resize(SHARD + 1)
	for kind in SHARD + 1:
		_aspect[kind] = cells[kind].z / cells[kind].w
	var paint := ShaderMaterial.new()
	paint.shader = CrowdShader
	paint.set_shader_parameter("cells", cells)
	paint.set_shader_parameter("gait", gait)
	paint.set_shader_parameter("hover", hover)
	paint.set_shader_parameter("is_shadow", is_shadow)
	var blot := Cells.SHADOW
	paint.set_shader_parameter("shadow_cell", Vector4(blot.position.x, blot.position.y, blot.size.x, blot.size.y))
	_paints.append(paint)
	return paint


func _process(delta: float) -> void:
	if not get_tree().paused:
		_clock += delta
		_paints[1].set_shader_parameter("clock", _clock)
	var enemies := get_tree().get_nodes_in_group("enemies")
	var pickups := get_tree().get_nodes_in_group("pickups")
	_reserve(enemies.size() + pickups.size())
	_used = 0
	var view := _view()
	for p: Pickup in pickups:
		if not p.is_token and view.has_point(p.position):
			var tall: float = p.size_px
			_put(p.position, tall * _aspect[SHARD], tall, 0.0, Color(SHARD, p.phase, 0.0, STEPS), NO_FLASH)
	for e: Enemy in enemies:
		if view.has_point(e.position):
			_put_enemy(e)
	_mesh.visible_instance_count = _used


func _view() -> Rect2:
	var size := get_viewport_rect().size / cam.zoom
	return Rect2(cam.position + cam.offset - size / 2.0, size).grow(MARGIN)


func _reserve(count: int) -> void:
	if count <= _mesh.instance_count:
		return
	_mesh.instance_count = ceili(float(count) / GROW) * GROW
	_looks.clear()
	_looks.resize(_mesh.instance_count)
	_looks.fill(Color(-1, -1, -1, -1))
	_flashes = _looks.duplicate()


func _put(at: Vector2, wide: float, tall: float, turn: float, look: Color, flash: Color) -> void:
	_mesh.set_instance_transform_2d(_used, Transform2D(turn, Vector2(wide, tall), 0.0, at))
	if _looks[_used] != look:
		_looks[_used] = look
		_mesh.set_instance_custom_data(_used, look)
	if _flashes[_used] != flash:
		_flashes[_used] = flash
		_mesh.set_instance_color(_used, flash)
	_used += 1


func _put_enemy(e: Enemy) -> void:
	var kind: int = e.kind
	var tall: float = e.h
	if e.hit_flash > 0.0:
		tall *= 1.0 + (HIT_POP * 0.5 if kind == BOSS else HIT_POP) * e.hit_flash / Enemy.HIT_FLASH
	var flash := _flash_of(e)
	if kind == TUMBLEWEED:
		_put(e.position, tall * _aspect[kind], tall, e.roll_angle, Color(kind, 0.0, 0.0, 0.0), flash)
		return
	var flags := LOOKS_LEFT if e.flip else 0
	var lean := 0.0
	if e.freeze_t <= 0.0:
		lean = snappedf(e.lean * LEAN_TURN, LEAN_GRAIN)
		flags += BREATHES if e.stands() else BREATHES + STEPS
	_put(e.position, tall * _aspect[kind], tall, 0.0, Color(kind, e.phase, lean, flags), flash)


func _flash_of(e: Enemy) -> Color:
	if e.sync_flash > 0.0:
		return Color(Art.YELLOW, 0.85)
	if e.hit_flash > 0.0:  # белый костюм Цензора на белой вспышке не видно
		return Color(Art.PINK if e.kind == BOSS else Art.WHITE, 0.85)
	if e.freeze_t > 0.0:
		return FROZEN
	return BLINDED if e.blind_t > 0.0 else NO_FLASH
