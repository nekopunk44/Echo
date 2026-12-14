extends Node2D
## Вся толпа — враги, их тени и осколки опыта — и стоячие декорации арены рисуются парой вызовов, по глубине:
## кто ниже на экране, тот ближе и закрывает дальних. Враги — с листа assets/crowd/crowd.png, декорации — с листа биома.
## Раньше каждый враг перерисовывал себя сам каждый тик, и на двухстах врагах игра теряла три четверти кадров.
## Походку (шаг, дыхание, наклон) считает crowd.gdshader. Поверх толпы враг сам рисует только метки.
## Герой виден поверх врагов; если его закрывает предмет, этот предмет и всё, что ближе, уходит в верхний слой.

const Cells := preload("res://actors/crowd_cells.gd")
const Sheet := preload("res://assets/crowd/crowd.png")
const CrowdShader := preload("res://actors/crowd.gdshader")
const Enemy := preload("res://actors/enemy.gd")
const Pickup := preload("res://actors/pickup.gd")
const Art := preload("res://core/art.gd")
const Motion := preload("res://actors/foe_motion.gd")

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
const BOSS := 6
const SHARD := 20
const SHARD_H := 30.0
const STEPS := 1
const BREATHES := 2
const LOOKS_LEFT := 4
const ONLY_SHADOW := 8
const GUEST := 32  # кадр с листа места; всегда вместе с DRAWN
const DRAWN := 16  # кадр с листа фильма, вместо вида — его номер
const MAP_WIDTH := 256  # кадров в строке таблицы мест
const SCENERY := 21  # с этого номера идут полосы декораций
const KINDS := 112  # как в шейдере
const WALKERS := 32  # у кого есть походка: враги и осколок; полосам декораций она не нужна
const FRONT_Z := 2  # выше героя, копий и снарядов
const HERO_HALF := Vector2(20, 42)


## Сетка одного слоя. Помнит, что уже записано: вид, наклон и вспышка меняются редко, их не шлём каждый кадр.
class Layer:
	var mesh := MultiMesh.new()
	var used := 0
	var _looks := PackedColorArray()
	var _flashes := PackedColorArray()

	func reserve(count: int) -> void:
		used = 0
		if count <= mesh.instance_count:
			return
		mesh.instance_count = ceili(float(count) / GROW) * GROW
		_looks.clear()
		_looks.resize(mesh.instance_count)
		_looks.fill(Color(-1, -1, -1, -1))
		_flashes = _looks.duplicate()

	func put(where: Transform2D, look: Color, flash: Color) -> void:
		mesh.set_instance_transform_2d(used, where)
		if _looks[used] != look:
			_looks[used] = look
			mesh.set_instance_custom_data(used, look)
		if _flashes[used] != flash:
			_flashes[used] = flash
			mesh.set_instance_color(used, flash)
		used += 1


var cam: Camera2D
var arena  # arena_set.gd: стоячие декорации
var actors_drawn := 0  # врагов и осколков в кадре
var film: GDScript  # враги нынешнего фильма, нарисованные кадрами; у остальных фильмов их пока нет
var film_sheet: Texture2D
var guests: GDScript  # враги, которые живут только в этом месте (Рыцарь, Мумия)
var guest_sheet: Texture2D
var _back := Layer.new()
var _front := Layer.new()
var _paints: Array = []  # тени, нижний слой, верхний слой
var _aspect := PackedFloat32Array()
var _clock := 0.0
var _scenery: Texture2D
var _order := PackedInt64Array()
var _step := 0.0


## Место врага на листе в точках: для тени от вспышки и снимка на карточке.
static func picture(kind: int) -> Rect2:
	var cell: Rect2 = Cells.ENEMIES[kind]
	var sheet_size := Sheet.get_size()
	return Rect2(cell.position * sheet_size, cell.size * sheet_size)


func _ready() -> void:
	process_priority = 100  # после всех, кто двигается
	process_mode = Node.PROCESS_MODE_ALWAYS  # убранные на паузе враги не должны остаться на экране
	var quad := _quad()
	for layer: Layer in [_back, _front]:
		layer.mesh.transform_format = MultiMesh.TRANSFORM_2D
		layer.mesh.use_colors = true
		layer.mesh.use_custom_data = true
		layer.mesh.mesh = quad
		# Толпа вокруг камеры есть всегда: считать её границы по каждому врагу незачем.
		layer.mesh.custom_aabb = AABB(Vector3(-1e6, -1e6, -1.0), Vector3(2e6, 2e6, 2.0))
	_add_pass(_back, true, 0)  # сначала все тени: чужая тень не ложится на спину
	_add_pass(_back, false, 0)
	_add_pass(_front, false, FRONT_Z)
	_fit_scenery()


func _add_pass(layer: Layer, is_shadow: bool, z: int) -> void:
	var node := MultiMeshInstance2D.new()
	node.multimesh = layer.mesh
	node.texture = Sheet
	node.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	node.z_index = z
	node.material = ShaderMaterial.new()
	node.material.shader = CrowdShader
	node.material.set_shader_parameter("is_shadow", is_shadow)
	_paints.append(node.material)
	add_child(node)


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


## Рассказать шейдеру, где чья ячейка: враги, осколок и полосы декораций нынешнего биома.
func _fit_scenery() -> void:
	_scenery = arena.sheet
	_fit_film()
	var cells: Array = []
	var gait: Array = []
	var hover: Array = []
	_aspect.resize(SHARD + 1)
	for kind in SHARD + 1:
		var cell: Rect2 = Cells.SHARD if kind == SHARD else Cells.ENEMIES[kind]
		cells.append(Vector4(cell.position.x, cell.position.y, cell.size.x, cell.size.y))
		_aspect[kind] = cell.size.x / cell.size.y
		var tall: float = SHARD_H if kind == SHARD else Enemy.SPRITE_H[kind]
		var step: Array = STEP.get(kind, [0.0, 0.0])
		gait.append(Vector4(step[0], step[1], STEP_TURN, STEP_LIFT / tall))
		var float_by: Array = HOVER.get(kind, [0.0, 0.0, 0.0])
		hover.append(Vector4(float_by[0], float_by[1] / tall, float_by[2] / tall, 1.0))
	gait[SHARD] = Vector4(3.0, 1.0, 0.2, 0.0)  # осколок покачивается на месте и тени не бросает
	hover[SHARD] = Vector4(4.0, 2.0 / SHARD_H, 0.0, 0.0)
	for cell: Rect2 in arena.cells:
		cells.append(Vector4(cell.position.x, cell.position.y, cell.size.x, cell.size.y))
	assert(cells.size() <= KINDS, "полос декораций больше, чем помещается в шейдер")
	while cells.size() < KINDS:
		cells.append(Vector4.ZERO)
	while gait.size() < WALKERS:
		gait.append(Vector4.ZERO)
		hover.append(Vector4.ZERO)
	var blot := Cells.SHADOW
	for paint: ShaderMaterial in _paints:
		paint.set_shader_parameter("cells", cells)
		paint.set_shader_parameter("gait", gait)
		paint.set_shader_parameter("hover", hover)
		paint.set_shader_parameter("scenery", _scenery)
		paint.set_shader_parameter("shadow_cell", Vector4(blot.position.x, blot.position.y, blot.size.x, blot.size.y))


## Листы врагов фильма и врагов места и таблицы, где на них какой кадр.
func _fit_film() -> void:
	film = Motion.film_of(arena.biome)
	film_sheet = _hang(film, arena.biome, "film", "film_cells")
	guests = Motion.film_of(arena.place) if arena.place != arena.biome else null
	guest_sheet = _hang(guests, arena.place, "guests", "guest_cells")


func _hang(rows_of: GDScript, sheet_name: String, sheet_slot: String, cells_slot: String) -> Texture2D:
	if rows_of == null:
		return null
	var picture_sheet: Texture2D = load("res://assets/crowd/foes_%s.webp" % sheet_name)
	var size := picture_sheet.get_size()
	var rows := ceili(float(rows_of.CELLS.size()) / MAP_WIDTH)
	var places := PackedFloat32Array()
	places.resize(MAP_WIDTH * rows * 4)
	for i in rows_of.CELLS.size():
		var cell: Array = rows_of.CELLS[i]
		places[i * 4] = cell[0] / size.x
		places[i * 4 + 1] = cell[1] / size.y
		places[i * 4 + 2] = cell[2] / size.x
		places[i * 4 + 3] = cell[3] / size.y
	var image := Image.create_from_data(MAP_WIDTH, rows, false, Image.FORMAT_RGBAF, places.to_byte_array())
	var table := ImageTexture.create_from_image(image)
	for paint: ShaderMaterial in _paints:
		paint.set_shader_parameter(sheet_slot, picture_sheet)
		paint.set_shader_parameter(cells_slot, table)
	return picture_sheet


## Чей это враг: кадры фильма, кадры места или null — кадров нет.
func rows_for(kind: int) -> GDScript:
	if Motion.is_in(guests, kind):
		return guests
	return film if Motion.is_in(film, kind) else null


func sheet_for(kind: int) -> Texture2D:
	return guest_sheet if Motion.is_in(guests, kind) else film_sheet


## Есть ли у этого врага кадры на листе нынешнего фильма или места.
func is_drawn(kind: int) -> bool:
	return rows_for(kind) != null


func _process(delta: float) -> void:
	_step = 0.0 if get_tree().paused else delta
	if arena.sheet != _scenery:
		_fit_scenery()
	if not get_tree().paused:
		_clock += delta
	for paint: ShaderMaterial in _paints:
		paint.set_shader_parameter("clock", _clock)
		paint.set_shader_parameter("flash_light", arena.flash)
	_paints[2].set_shader_parameter("hero", arena.hero)
	var enemies := get_tree().get_nodes_in_group("enemies")
	var pickups := get_tree().get_nodes_in_group("pickups")
	var pieces: Array = arena.all_pieces()
	_back.reserve(enemies.size() * 2 + pickups.size() + pieces.size())
	_front.reserve(enemies.size() + pieces.size())
	var view := _view()
	for p: Pickup in pickups:
		if not p.is_token and view.has_point(p.position):
			var size := Vector2(p.size_px * _aspect[SHARD], p.size_px)
			_back.put(Transform2D(0.0, size, 0.0, p.position), Color(SHARD, p.phase, 0.0, STEPS), NO_FLASH)
	actors_drawn = _back.used
	_put_by_depth(enemies, pieces, view)
	_back.mesh.visible_instance_count = _back.used
	_front.mesh.visible_instance_count = _front.used


## Дальние раньше ближних. Порядок считается сортировкой чисел (линия земли и номер в одном числе): это встроенная
## сортировка, а не вызов скрипта на каждое сравнение.
func _put_by_depth(enemies: Array[Node], pieces: Array, view: Rect2) -> void:
	_order.clear()
	var top := view.position.y - 1000.0
	for i in enemies.size():
		var e: Enemy = enemies[i]
		if e.brain == null and view.has_point(e.position):  # Цензор рисует себя сам
			_order.append(_key(e.position.y + e.h / 2.0 - top, i))
	actors_drawn += _order.size()
	var closest := INF  # самый дальний из предметов, закрывающих героя
	var hero_box := Rect2(arena.hero - HERO_HALF, HERO_HALF * 2.0)
	for i in pieces.size():
		var piece: Array = pieces[i]
		var half: Vector2 = piece[2].abs() / 2.0
		var box := Rect2(piece[1] - half, half * 2.0)
		if not view.intersects(box):
			continue
		_order.append(_key(piece[3] - top, enemies.size() + i))
		if piece[3] > arena.hero_foot.y and box.intersects(hero_box):
			closest = minf(closest, piece[3])
	_order.sort()
	for key in _order:
		var index := key & 0xFFF
		if index < enemies.size():
			_put_enemy(enemies[index], closest)
			continue
		var piece: Array = pieces[index - enemies.size()]
		var size: Vector2 = piece[2]
		var look := Color(SCENERY + piece[0], 0.0, 0.0, LOOKS_LEFT if size.x < 0.0 else 0)
		var layer := _front if piece[3] >= closest else _back
		layer.put(Transform2D(0.0, size.abs(), 0.0, piece[1]), look, NO_FLASH)


func _key(depth: float, index: int) -> int:
	return (int(maxf(depth, 0.0) * 8.0) << 12) | index


func _view() -> Rect2:
	var size := get_viewport_rect().size / cam.zoom
	return Rect2(cam.position + cam.offset - size / 2.0, size).grow(MARGIN)


## Враг, нарисованный кадрами. Тень под ним — отдельной записью: у неё размер по росту, а не по кадру.
func _put_drawn(e: Enemy, closest: float) -> void:
	Motion.tick(e, _step)
	var rows := rows_for(e.kind)
	var frame := Motion.frame_of(e, rows)
	var box := Motion.box_of(rows, frame, e.kind)
	if e.hit_flash > 0.0:
		var grown := 1.0 + HIT_POP * e.hit_flash / Enemy.HIT_FLASH
		box = Rect2(box.position * grown, box.size * grown)
	var foot := e.position + Vector2(0.0, e.h / 2.0)
	var flags := DRAWN + (GUEST if rows == guests else 0) + (LOOKS_LEFT if Motion.mirrored else 0)
	var look := Color(frame, 0.0, 0.0, flags)
	var layer := _back if foot.y < closest else _front
	layer.put(Transform2D(0.0, box.size, 0.0, foot + box.get_center() - Vector2(0.0, e.high)), look, _flash_of(e))
	var wide := Vector2(e.h * _aspect[e.kind], e.h)
	_back.put(Transform2D(0.0, wide, 0.0, e.position), Color(e.kind, 0.0, 0.0, ONLY_SHADOW), NO_FLASH)


func _put_enemy(e: Enemy, closest: float) -> void:
	if is_drawn(e.kind):
		_put_drawn(e, closest)
		return
	var kind: int = e.kind
	var tall: float = e.h
	if e.hit_flash > 0.0:
		tall *= 1.0 + (HIT_POP * 0.5 if kind == BOSS else HIT_POP) * e.hit_flash / Enemy.HIT_FLASH
	var flags := LOOKS_LEFT if e.flip else 0
	var lean := 0.0
	var phase: float = e.phase
	if e.freeze_t <= 0.0:
		lean = snappedf(e.lean * LEAN_TURN, LEAN_GRAIN)
		flags += BREATHES if e.stands() else BREATHES + STEPS
	var where := Transform2D(0.0, Vector2(tall * _aspect[kind], tall), 0.0, e.position)
	if e.position.y + e.h / 2.0 < closest:
		_back.put(where, Color(kind, phase, lean, flags), _flash_of(e))
		return
	_front.put(where, Color(kind, phase, lean, flags), _flash_of(e))
	_back.put(where, Color(kind, phase, lean, flags + ONLY_SHADOW), NO_FLASH)


func _flash_of(e: Enemy) -> Color:
	if e.sync_flash > 0.0:
		return Color(Art.YELLOW, 0.85)
	if e.hit_flash > 0.0:  # белый костюм Цензора на белой вспышке не видно
		return Color(Art.PINK if e.kind == BOSS else Art.WHITE, 0.85)
	if e.freeze_t > 0.0:
		return FROZEN
	return BLINDED if e.blind_t > 0.0 else NO_FLASH
