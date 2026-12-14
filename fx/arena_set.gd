extends Node2D
## Декорации арены: земля с лунным светом и туманом, сценки из крупных предметов, фонари, молния.
## Что где стоит, описывает файл биома (fx/sets/<биом>.gd). Карта бесконечная: сценка квадрата выбирается по сиду
## из его координат, расстановка пересчитывается, только когда камера перешла в другой квадрат.
## Стоячие предметы рисует толпа (actors/crowd.gd) вместе с врагами по глубине: кто стоит за стеной, тот ею закрыт.
## Для этого длинные предметы нарезаны на полосы (pieces), у каждой своя линия земли. Сквозь предметы не ходят:
## это считает obstacles.gd.

const FxKit := preload("res://fx/fx_kit.gd")
const ObstaclesScript := preload("res://fx/obstacles.gd")
const GroundShader := preload("res://fx/night_ground.gdshader")
const MistShader := preload("res://fx/night_mist.gdshader")
const FlickerShader := preload("res://fx/flicker.gdshader")
const DarknessShader := preload("res://fx/darkness.gdshader")

const SCENE := 720.0
const MARGIN := 330.0  # дерево видно, когда его ступня уже далеко за нижним краем
const DETAIL := 2.0  # точек листа на единицу игры
const SLOPE := 0.6  # на сколько стена уходит вниз на каждый шаг вбок
const START_CLEAR := 150.0  # вокруг места появления героя пусто
const START := Vector2(1080, 1920)
const SHADOW := Color(0.02, 0.0, 0.06, 0.62)
const FLASH_FIRST := 7.0
const FLASH_EVERY := Vector2(15.0, 27.0)  # пауза между молниями: событие, а не мигалка
const FLASH_TIME := 0.9
const THUNDER_DELAY := 0.7
const LAMPS := 20  # как в darkness.gdshader
const HERO_LAMP := 250.0  # сколько видно вокруг героя в темноте
const DUSK := 0.45  # во столько раз светлее, пока в кадре Цензор: его удары должно быть видно

var cam: Camera2D
var hero := Vector2.ZERO
var hero_foot := Vector2.ZERO
var obstacles := ObstaclesScript.new()
var sheet: Texture2D
var cells: Array = []  # ячейки полос в долях листа: номер в pieces -> Rect2
var place := ""  # имя папки места
var biome := ""  # фильм: имя папки его первого места, по нему толпа берёт врагов фильма
var pieces: Array = []  # [номер ячейки, середина, размер (x < 0 — зеркально), линия земли]
# Кто движется по арене: узел -> [предмет листа, место, зеркально ли, высота над полом, твёрдый ли]; рисует толпа, по
# глубине.
var movers := {}
var flash := 0.0  # сила молнии сейчас
var _set: GDScript  # описание биома
var _strips := {}  # имя -> [[номер ячейки, x слева от ступни, ширина, линия земли], ...]
var _shown := Rect2i()
var _woken := {}  # ступня предмета -> что стоит на его месте: рыцарь сошёл с постамента (actors/ambush.gd)
var _items: Array = []  # [имя, ступня, зеркально] в кадре
var _ground := Node2D.new()
var _pools := Node2D.new()
var _flats := Node2D.new()
var _halos := Node2D.new()
var _mist := Node2D.new()
var _dark := Node2D.new()
var _gloom := 1.0
var _motes := CPUParticles2D.new()
var _rng := RandomNumberGenerator.new()
var _until_flash := FLASH_FIRST
var _strike := -1.0
var _thundered := true


func _ready() -> void:
	_layer(_ground, -10, GroundShader, _draw_ground)
	_layer(_pools, -9, FlickerShader, _draw_pools)
	_layer(_flats, -8, null, _draw_flats)
	_layer(_dark, 30, DarknessShader, _draw_dark)
	_layer(_halos, 31, FlickerShader, _draw_halos)
	_layer(_mist, 32, MistShader, _draw_mist)
	_build_motes()
	visible = false
	set_process(false)
	set_physics_process(false)


func _layer(node: Node2D, z: int, shader: Shader, painter: Callable) -> void:
	node.z_index = z
	if shader != null:
		var paint := ShaderMaterial.new()
		paint.shader = shader
		node.material = paint
	node.draw.connect(painter)
	add_child(node)


## Показать декорации биома; null — у биома их ещё нет.
func open(description: GDScript) -> void:
	_set = description
	visible = _set != null
	set_process(visible)
	set_physics_process(visible)
	_motes.emitting = visible
	_items.clear()
	_woken.clear()
	movers.clear()
	pieces.clear()
	cells.clear()
	_strips.clear()
	obstacles.clear()
	_shown = Rect2i()
	if _set == null:
		sheet = null
		return
	sheet = load(_set.FOLDER + "set.png")
	var own: Dictionary = _set.get_script_constant_map()
	place = _set.FOLDER.trim_suffix("/").get_file()
	biome = own.get("FILM", place)
	for item_name in _set.Cells.CELLS:
		if not item_name in _set.FLAT:
			_cut(item_name)
	var noise: Texture2D = load(_set.FOLDER + "mist.png")
	var ground := _ground.material as ShaderMaterial
	for part in ["ground_a", "ground_b", "tufts"]:
		ground.set_shader_parameter(part, load("%s%s.png" % [_set.FOLDER, part]))
	ground.set_shader_parameter("noise", noise)
	for key in _set.LOOK:
		ground.set_shader_parameter(key, _set.LOOK[key])
	(_mist.material as ShaderMaterial).set_shader_parameter("noise", noise)
	(_mist.material as ShaderMaterial).set_shader_parameter("tint", Color(_set.LOOK["fog"] * 1.9, 0.2))
	_dark.visible = own.has("DARK")
	_fill_air(_set.MOTES)
	_until_flash = FLASH_FIRST
	_strike = -1.0
	flash = 0.0
	_look_around()


## Нарезать предмет на полосы: у стены, уходящей вглубь, каждая полоса стоит на своей линии земли.
func _cut(item_name: String) -> void:
	var cell: Rect2 = _set.Cells.CELLS[item_name][0]
	var foot: Vector2 = _set.Cells.CELLS[item_name][1]
	var rule: Array = _set.STRIPS.get(item_name, [1, Vector2.ZERO])
	var count: int = rule[0]
	var wide := cell.size.x / count
	_strips[item_name] = []
	for i in count:
		var part := Rect2(cell.position + Vector2(wide * i, 0.0), Vector2(wide, cell.size.y))
		var left := (wide * i - foot.x) / DETAIL
		var middle := left + wide / DETAIL / 2.0
		# Линия земли уходит вверх в обе стороны от переднего угла предмета.
		var line: float = rule[1].y - absf(middle - rule[1].x) * SLOPE if count > 1 else 0.0
		_strips[item_name].append([cells.size(), left, wide / DETAIL, line])
		cells.append(Rect2(part.position / sheet.get_size(), part.size / sheet.get_size()))


## Кто в этом месте притворяется предметом: {"item", "kind", "left"}; пусто — никто.
func ambush() -> Dictionary:
	return _set.get_script_constant_map().get("AMBUSH", {}) if _set != null else {}


## Враги, которые добавляются к врагам фильма только здесь.
func guests() -> Array:
	return _set.get_script_constant_map().get("GUESTS", []) if _set != null else []


## Ступни всех предметов с этим именем, которые сейчас стоят вокруг камеры.
func spots_of(item_name: String) -> PackedVector2Array:
	var found := PackedVector2Array()
	for item in _items:
		if item[0] == item_name:
			found.append(item[1])
	return found


## Предмет ожил: на его месте остаётся другой.
func swap(foot: Vector2, left: String) -> void:
	_woken[Vector2i(foot)] = left
	_rebuild()


## Новый дубль: всё снова на своих местах.
func mend() -> void:
	if not _woken.is_empty():
		_woken.clear()
		_rebuild()


func _rebuild() -> void:
	_collect()
	for layer in [_pools, _flats, _halos]:
		layer.queue_redraw()


## Опасность места (fx/hazards.gd); null — её здесь нет.
func hazard() -> GDScript:
	return _set.get_script_constant_map().get("HAZARD") if _set != null else null


func _process(delta: float) -> void:
	_look_around()
	for layer in [_ground, _mist]:
		(layer.material as ShaderMaterial).set_shader_parameter("hero", hero)
	_motes.position = cam.position
	if _dark.visible:
		_light_up(delta)
	_tick_lightning(delta)


func _physics_process(_delta: float) -> void:
	obstacles.tick(hero_foot)


func _look_around() -> void:
	var view := cam.get_viewport_rect().size / cam.zoom
	var seen := Rect2(cam.position - view / 2.0, view).grow(MARGIN)
	var from := Vector2i((seen.position / SCENE).floor())
	var span := Rect2i(from, Vector2i((seen.end / SCENE).floor()) - from + Vector2i.ONE)
	if span == _shown:
		return
	_shown = span
	_collect()
	for layer in [_ground, _pools, _flats, _halos, _mist, _dark]:
		layer.queue_redraw()


## Молния: две вспышки подряд и гром чуть погодя. Сила зависит от настройки помех: кому мелькание мешает, убавит.
func _tick_lightning(delta: float) -> void:
	if not _set.THUNDER:
		return
	if _strike < 0.0:
		_until_flash -= delta
		if _until_flash > 0.0:
			return
		_until_flash = _rng.randf_range(FLASH_EVERY.x, FLASH_EVERY.y)
		_strike = 0.0
		_thundered = false
	_strike += delta
	var first := smoothstep(0.0, 0.05, _strike) * (1.0 - smoothstep(0.05, 0.22, _strike))
	var second := smoothstep(0.24, 0.30, _strike) * (1.0 - smoothstep(0.30, FLASH_TIME, _strike))
	flash = (first * 0.6 + second) * Settings.vhs_strength()
	(_ground.material as ShaderMaterial).set_shader_parameter("flash", flash)
	_flats.modulate = Color.WHITE.lerp(Color(1.35, 1.4, 1.6), flash)
	if not _thundered and _strike >= THUNDER_DELAY:
		_thundered = true
		Sound.play("thunder")
	if _strike >= FLASH_TIME:
		_strike = -1.0
		flash = 0.0


# ---------- расстановка ----------


func _collect() -> void:
	_items.clear()
	for cy in range(_shown.position.y, _shown.end.y):
		for cx in range(_shown.position.x, _shown.end.x):
			var chosen := scene_at(cx, cy)
			var mirrored := chosen.y == 1
			for entry in _set.SCENES[chosen.x]:
				var x: float = SCENE - entry[1] if mirrored else entry[1]
				var foot := Vector2(cx * SCENE + x, cy * SCENE + entry[2])
				if foot.distance_to(START) > START_CLEAR:
					# Вывеску зеркалить нельзя: её читали бы задом наперёд. Такой предмет только переставляется.
					var turned: bool = mirrored != (entry.size() > 3) and not entry[0] in _set.WORDS
					_items.append([_woken.get(Vector2i(foot), entry[0]), foot, turned])
	pieces.clear()
	obstacles.clear()
	for item in _items:
		_place(item[0], item[1], -1.0 if item[2] else 1.0)
	for mover: Array in movers.values():
		if mover[4]:
			_block(mover[0], mover[1], 1.0)


func _place(item_name: String, foot: Vector2, side: float) -> void:
	if _strips.has(item_name):
		_add_strips(pieces, item_name, foot, side)
	_block(item_name, foot, side)


func _block(item_name: String, foot: Vector2, side: float) -> void:
	for solid in _set.SOLID.get(item_name, []):
		var outline := PackedVector2Array()
		for p: Vector2 in solid[0]:
			outline.append(foot + Vector2(p.x * side, p.y))
		obstacles.add(outline, solid[1])


func _add_strips(bag: Array, item_name: String, foot: Vector2, side: float, high := 0.0) -> void:
	var up: float = _set.Cells.CELLS[item_name][1].y / DETAIL
	var tall: float = _set.Cells.CELLS[item_name][0].size.y / DETAIL
	for strip in _strips[item_name]:
		var middle := Vector2((strip[1] + strip[2] / 2.0) * side, tall / 2.0 - up - high)
		bag.append([strip[0], foot + middle, Vector2(strip[2] * side, tall), foot.y + strip[3]])


## Груз встал на пол или поднялся: вставший — преграда, как любой предмет.
func settle(mover: Node, is_solid: bool) -> void:
	movers[mover][4] = is_solid
	_collect()


## Всё, что рисует толпа: стоячие предметы и те, что сейчас едут.
func all_pieces() -> Array:
	if movers.is_empty():
		return pieces
	var bag := pieces.duplicate()
	for mover: Array in movers.values():
		_add_strips(bag, mover[0], mover[1], -1.0 if mover[2] else 1.0, mover[3])
	return bag


## Какая сценка стоит в квадрате (x) и зеркальна ли она (y). Соседи по строке всегда разные.
func scene_at(cx: int, cy: int) -> Vector2i:
	var count: int = _set.SCENES.size()
	_rng.seed = hash(cy * 7919 + 17)
	var start := _rng.randi_range(0, count - 1)
	var stride := 1 + 4 * _rng.randi_range(0, 1)  # 1 и 5 взаимно просты с шестью сценками
	return Vector2i(posmod(start + cx * stride, count), absi(hash(Vector2i(cx, cy))) % 2)


# ---------- рисование ----------


func _area() -> Rect2:
	return Rect2(Vector2(_shown.position) * SCENE, Vector2(_shown.size) * SCENE)


func _draw_ground() -> void:
	_ground.draw_rect(_area(), Color.WHITE)


func _draw_mist() -> void:
	_mist.draw_rect(_area(), Color.WHITE)


func _draw_dark() -> void:
	_dark.draw_rect(_area(), Color.WHITE)


## Огни для темноты: герой, всё, что само светит (группа lamps), потом ближние огни места.
func _light_up(delta: float) -> void:
	var lamps := PackedVector3Array([Vector3(hero.x, hero.y + 20.0, HERO_LAMP)])
	for node in get_tree().get_nodes_in_group("lamps"):
		if lamps.size() < LAMPS:
			lamps.append(node.lamp())
	var view := Rect2(cam.position, Vector2.ZERO).grow_individual(560, 800, 560, 800)
	for item in _items:
		if lamps.size() >= LAMPS:
			break
		if _set.LIGHTS.has(item[0]) and view.has_point(item[1]):
			lamps.append(Vector3(item[1].x + _lamp_offset(item).x, item[1].y - 20.0, _set.LIGHTS[item[0]][2] * 1.05))
	var count := lamps.size()
	lamps.resize(LAMPS)
	_gloom = move_toward(_gloom, DUSK if get_tree().get_nodes_in_group("censor").size() > 0 else 1.0, delta * 0.6)
	var paint := _dark.material as ShaderMaterial
	paint.set_shader_parameter("lamps", lamps)
	paint.set_shader_parameter("count", count)
	paint.set_shader_parameter("dark", _set.DARK * _gloom * (1.0 - flash))


## Тени стоячих предметов и всё, что лежит на земле.
func _draw_flats() -> void:
	for item in _items:
		if not item[0] in _set.FLAT:
			var half: float = _set.Cells.CELLS[item[0]][0].size.x / DETAIL * 0.36
			# Луна слева сверху: тень уходит вправо от ступни.
			var spot := Rect2(item[1] - Vector2(half * 0.75, 15.0), Vector2(half * 2.3, 32.0))
			_flats.draw_texture_rect(FxKit.glow_texture(), spot, false, SHADOW)
	for item in _items:
		if item[0] in _set.FLAT:
			var cell: Array = _set.Cells.CELLS[item[0]]
			_flats.draw_set_transform(item[1], 0.0, Vector2(-1.0 if item[2] else 1.0, 1.0))
			_flats.draw_texture_rect_region(sheet, Rect2(-cell[1] / DETAIL, cell[0].size / DETAIL), cell[0])
	_flats.draw_set_transform(Vector2.ZERO)


func _draw_pools() -> void:
	for item in _items:
		if _set.LIGHTS.has(item[0]):
			var light: Array = _set.LIGHTS[item[0]]
			var at: Vector2 = item[1] + Vector2(_lamp_offset(item).x, 0.0)
			var size := Vector2(light[2] * 2.0, light[2] * 1.3)
			_glow(_pools, at, size, Color(light[1], 0.85), item[1])


func _draw_halos() -> void:
	for item in _items:
		if _set.LIGHTS.has(item[0]):
			var light: Array = _set.LIGHTS[item[0]]
			var size: Vector2 = Vector2.ONE * light[2] * 0.62
			_glow(_halos, item[1] + _lamp_offset(item), size, Color(light[1], 0.7), item[1])


func _lamp_offset(item: Array) -> Vector2:
	var offset: Vector2 = _set.LIGHTS[item[0]][0]
	return Vector2(-offset.x, offset.y) if item[2] else offset


## У каждого огня своя фаза дрожания: она спрятана в едва заметном сдвиге зелёного (см. flicker.gdshader).
func _glow(layer: Node2D, at: Vector2, size: Vector2, color: Color, place: Vector2) -> void:
	color.g += float(absi(hash(place)) % 100) * 0.0001
	layer.draw_texture_rect(FxKit.glow_texture(), Rect2(at - size / 2.0, size), false, color)


func _build_motes() -> void:
	_motes.z_index = 33
	_motes.local_coords = false
	_motes.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	_motes.gravity = Vector2.ZERO
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.3, 0.7, 1.0])
	fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)])
	_motes.color_ramp = fade
	_motes.material = FxKit.additive()
	add_child(_motes)


## Что летает вокруг камеры: огоньки, пыль, искры или дождь — по описанию биома.
func _fill_air(air: Dictionary) -> void:
	var speed: float = air["velocity"].length()
	_motes.color = air["color"]
	_motes.amount = air["amount"]
	_motes.lifetime = air["life"]
	_motes.preprocess = air["life"]
	_motes.direction = air["velocity"].normalized()
	_motes.spread = air["spread"]
	_motes.initial_velocity_min = speed * 0.7
	_motes.initial_velocity_max = speed * 1.2
	_motes.scale_amount_min = air["size"].x
	_motes.scale_amount_max = air["size"].y
	_motes.particle_flag_align_y = air["streak"]
	_motes.texture = _streak_texture() if air["streak"] else FxKit.glow_texture()
	# Быстрые капли рождаются с запасом выше кадра, иначе низ экрана остался бы сухим.
	_motes.emission_rect_extents = Vector2(420, 640) if speed < 300.0 else Vector2(480, 900)


## Росчерк капли: тонкая вертикальная полоска, тающая к хвосту.
func _streak_texture() -> Texture2D:
	var ramp := Gradient.new()
	ramp.colors = PackedColorArray([Color(1, 1, 1, 0), Color.WHITE])
	var streak := GradientTexture2D.new()
	streak.gradient = ramp
	streak.width = 2
	streak.height = 34
	streak.fill_from = Vector2.ZERO
	streak.fill_to = Vector2(0, 1)
	return streak
