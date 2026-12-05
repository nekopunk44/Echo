extends Node2D
## Пол под жанр кассеты. Карта бесконечная: пол собирается из квадратов CHUNK вокруг камеры, а плитка пола
## и расстановка предметов по чанкам строятся по сиду из координат — вернёшься туда же, увидишь те же детали.
## Перерисовка — только когда камера перешла в другой квадрат. Текстуры притемняются, чтобы герой,
## копии и враги читались поверх; если картинок биома нет, рисуется запасной процедурный пол.

const ARENA := Vector2(2160, 3840)  # стартовая область: герой появляется в её центре, за край можно уйти
const CHUNK := 720.0  # кратно плитке (80), полосам (240) и гребням дюн (90): узор стыкуется без швов
const MARGIN := 240.0  # квадраты рисуются с запасом за краем кадра: тряска и наезд не открывают пустоту
const TILE := 80.0
const BASE := [Color("150a24"), Color("140f1e"), Color("1c0e1c"), Color("0d0a20")]
const VIEW := Vector2(720, 1280)
const FxKit := preload("res://fx/fx_kit.gd")
const ArenaSetScript := preload("res://fx/arena_set.gd")
# Биомы с большими декорациями; остальные пока на плитке с мелкими предметами.
const SETS := {"horror": preload("res://fx/sets/horror.gd")}
const BIOMES := ["horror", "action", "western", "cyber"]
const MIRROR := false
const PROP_FILES := 4  # вариантов предметов на биом: _prop_1 .. _prop_4
const PROP_COUNT_MAX := 3  # в каждом чанке от 0 до 3 предметов
const PROP_MIN_SIZE := 45.0  # мельче героя (~80 px): крупный предмет читается как передний план
const PROP_MAX_SIZE := 75.0
const FLOOR_COLOR := Color(0.62, 0.62, 0.62, 1.0)  # пол уходит в тень: враги и герой читаются поверх
const PROP_COLOR := Color(0.36, 0.33, 0.46, 0.85)  # предметы — часть пола: тёмные, в лиловой тени, не спорят с врагами
const SHADOW_COLOR := Color(0.0, 0.0, 0.0, 0.42)
const SHADOW_SQUASH := 0.38
const CHUNK_CACHE_LIMIT := 256
const EMPTY_PROPS := []

var genre := -1
var cam: Camera2D  # main.cam: по нему видно, какие квадраты сейчас в кадре
var arena_set  # arena_set.gd: земля, предметы, свет и туман
var _drawn := Rect2i()
var _floor_tex: Texture2D
var _prop_texs: Array = []
var _chunk_props := {}
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	arena_set = ArenaSetScript.new()


func _ready() -> void:
	add_child(arena_set)
	z_index = -10
	arena_set.z_as_relative = false


func set_genre(value: int) -> void:
	if value == genre:
		return
	genre = value
	_floor_tex = null
	_prop_texs.clear()
	_chunk_props.clear()
	if genre >= 0:
		var biome: String = BIOMES[genre % BIOMES.size()]
		arena_set.cam = cam
		arena_set.open(SETS.get(biome))
		if not SETS.has(biome):
			_load_biome(biome)
	queue_redraw()


func _load_biome(biome: String) -> void:
	var floor_path := "res://assets/biomes/%s_floor.png" % biome
	if ResourceLoader.exists(floor_path):
		_floor_tex = load(floor_path) as Texture2D
	for i in range(1, PROP_FILES + 1):
		var prop_path := "res://assets/biomes/%s_prop_%d.png" % [biome, i]
		if ResourceLoader.exists(prop_path):
			var tex := load(prop_path) as Texture2D
			if tex != null:
				_prop_texs.append(tex)


func _process(_delta: float) -> void:
	if genre < 0 or arena_set.visible:
		return
	var span := _chunk_span()
	if span != _drawn:
		queue_redraw()


## Квадраты, которые закрывают кадр камеры с запасом.
func _chunk_span() -> Rect2i:
	var center := cam.position if cam != null else ARENA / 2.0
	var view := cam.get_viewport_rect().size if cam != null else VIEW
	var half := view / 2.0 + Vector2.ONE * MARGIN
	var from := Vector2i(floori((center.x - half.x) / CHUNK), floori((center.y - half.y) / CHUNK))
	var to := Vector2i(floori((center.x + half.x) / CHUNK), floori((center.y + half.y) / CHUNK))
	return Rect2i(from, to - from + Vector2i.ONE)


func _draw() -> void:
	if genre < 0 or arena_set.visible:
		return
	_drawn = _chunk_span()
	var area := Rect2(Vector2(_drawn.position) * CHUNK, Vector2(_drawn.size) * CHUNK)
	draw_rect(area, BASE[genre % BASE.size()])
	if _floor_tex == null:
		_draw_procedural()
		return
	_draw_floor(area)
	if not _prop_texs.is_empty():
		_draw_props()


## Плитки бесшовные (tools/art/seamless.py), кладутся встык. Зеркалить соседей (MIRROR) — запасной путь
## для небесшовной текстуры: на крупных пятнах он даёт заметный «калейдоскоп».
func _draw_floor(area: Rect2) -> void:
	var tile := _floor_tex.get_size()
	if tile.x <= 0.0 or tile.y <= 0.0:
		return
	var tx_from := floori(area.position.x / tile.x)
	var tx_to := floori((area.end.x - 0.001) / tile.x)
	var ty_from := floori(area.position.y / tile.y)
	var ty_to := floori((area.end.y - 0.001) / tile.y)
	for ty in range(ty_from, ty_to + 1):
		var flip_y := MIRROR and posmod(ty, 2) == 1
		var oy := ty * tile.y + (tile.y if flip_y else 0.0)
		var sy := -1.0 if flip_y else 1.0
		for tx in range(tx_from, tx_to + 1):
			var flip_x := MIRROR and posmod(tx, 2) == 1
			var ox := tx * tile.x + (tile.x if flip_x else 0.0)
			var sx := -1.0 if flip_x else 1.0
			draw_set_transform(Vector2(ox, oy), 0.0, Vector2(sx, sy))
			draw_texture(_floor_tex, Vector2.ZERO, FLOOR_COLOR)
	draw_set_transform(Vector2.ZERO)


func _draw_props() -> void:
	if _chunk_props.size() > CHUNK_CACHE_LIMIT:
		_prune_chunk_props()
	var shown := []
	for cy in range(_drawn.position.y, _drawn.end.y):
		for cx in range(_drawn.position.x, _drawn.end.x):
			shown.append_array(_get_chunk_props(cx, cy))
	# Одинаковые картинки подряд видеокарта рисует разом: сначала все тени, потом предметы по видам.
	for item in shown:
		var rx: float = item["shadow_rx"]
		var ry := rx * SHADOW_SQUASH
		var spot := Rect2(item["pos"] - Vector2(rx, ry + 2.0), Vector2(rx, ry) * 2.0)
		draw_texture_rect(FxKit.glow_texture(), spot.grow(4.0), false, SHADOW_COLOR)
	for tex in _prop_texs:
		for item in shown:
			if item["tex"] == tex:
				_draw_prop(item)
	draw_set_transform(Vector2.ZERO)


func _get_chunk_props(cx: int, cy: int) -> Array:
	var key := Vector2i(cx, cy)
	if _chunk_props.has(key):
		return _chunk_props[key]
	_rng.seed = hash(Vector3i(genre, cx, cy))
	var count := _rng.randi_range(0, PROP_COUNT_MAX)
	if count == 0:
		_chunk_props[key] = EMPTY_PROPS
		return EMPTY_PROPS
	var origin := Vector2(cx, cy) * CHUNK
	var items: Array = []
	for i in count:
		var tex: Texture2D = _prop_texs[_rng.randi_range(0, _prop_texs.size() - 1)]
		var tex_size := tex.get_size()
		var long_side := maxf(tex_size.x, tex_size.y)
		if long_side <= 0.0:
			continue
		var pos := _spot(origin, _rng)
		var scale := _rng.randf_range(PROP_MIN_SIZE, PROP_MAX_SIZE) / long_side
		var flip_x := _rng.randf() < 0.5
		var rx := maxf(tex_size.x * scale * 0.42, tex_size.y * scale * 0.16)
		items.append({"tex": tex, "pos": pos, "scale": scale, "flip_x": flip_x, "shadow_rx": rx})
	if items.size() > 1:
		items.sort_custom(_sort_prop_y)
	_chunk_props[key] = items
	return items


func _prune_chunk_props() -> void:
	for key in _chunk_props.keys():
		if not _drawn.has_point(key):
			_chunk_props.erase(key)


func _sort_prop_y(a: Dictionary, b: Dictionary) -> bool:
	return a["pos"].y < b["pos"].y


func _draw_prop(item: Dictionary) -> void:
	var pos: Vector2 = item["pos"]
	var tex: Texture2D = item["tex"]
	var tex_size := tex.get_size()
	var scale: float = item["scale"]
	var sx := -scale if item["flip_x"] else scale
	draw_set_transform(pos, 0.0, Vector2(sx, scale))
	draw_texture(tex, Vector2(-tex_size.x * 0.5, -tex_size.y), PROP_COLOR)


func _draw_procedural() -> void:
	for cy in range(_drawn.position.y, _drawn.end.y):
		for cx in range(_drawn.position.x, _drawn.end.x):
			var origin := Vector2(cx, cy) * CHUNK
			_rng.seed = hash(Vector3i(genre, cx, cy))
			match genre % 4:
				0:
					_horror(origin, _rng)
				1:
					_action(origin, _rng)
				2:
					_western(origin, cy, _rng)
				3:
					_cyber(origin, _rng)


func _spot(origin: Vector2, rng: RandomNumberGenerator) -> Vector2:
	return origin + Vector2(rng.randf_range(40, CHUNK - 40), rng.randf_range(40, CHUNK - 40))


## Ужасы: шахматный кафель, туман и надгробия.
func _horror(origin: Vector2, rng: RandomNumberGenerator) -> void:
	var cells := int(CHUNK / TILE)
	var base_x := int(origin.x / TILE)
	var base_y := int(origin.y / TILE)
	for y in cells:
		for x in cells:
			if (base_x + x + base_y + y) % 2 == 0:
				draw_rect(Rect2(origin + Vector2(x, y) * TILE, Vector2.ONE * TILE), Color("1b0e2e"))
	for i in 4:
		_soft_circle(_spot(origin, rng), rng.randf_range(120, 220))
	for i in 5:
		_gravestone(_spot(origin, rng), rng.randf_range(0.8, 1.2), rng.randf() < 0.4)


func _soft_circle(center: Vector2, radius: float) -> void:
	for k in 4:
		draw_circle(center, radius * (1.0 - k * 0.22), Color(0.42, 0.31, 0.66, 0.025))


func _gravestone(pos: Vector2, s: float, cross: bool) -> void:
	var col := Color("24133a")
	if cross:
		draw_rect(Rect2(pos + Vector2(-5, -40) * s, Vector2(10, 46) * s), col)
		draw_rect(Rect2(pos + Vector2(-17, -30) * s, Vector2(34, 9) * s), col)
	else:
		draw_rect(Rect2(pos + Vector2(-16, -22) * s, Vector2(32, 28) * s), col)
		draw_circle(pos + Vector2(0, -22) * s, 16 * s, col)
	draw_rect(Rect2(pos + Vector2(-22, 4) * s, Vector2(44, 6) * s), Color("1e1030"))


## Боевик: асфальт, разметка, зебры и люки.
func _action(origin: Vector2, rng: RandomNumberGenerator) -> void:
	var line := Color(1.0, 0.96, 0.31, 0.10)
	for lane in 3:
		var x := origin.x + lane * 240.0 + 120.0
		var y := origin.y
		while y < origin.y + CHUNK:
			draw_rect(Rect2(x - 4, y + 20, 8, 50), line)
			y += 100.0
	if rng.randf() < 0.5:  # зебра в половине квадратов: улица не одинаковая на каждом шагу
		var zebra_y := origin.y + rng.randf_range(80, CHUNK - 200)
		for i in int(CHUNK / 70.0):
			draw_rect(Rect2(origin.x + 10 + i * 70, zebra_y, 40, 120), Color(0.96, 0.94, 1.0, 0.035))
	for i in 2:
		var c := _spot(origin, rng)
		draw_circle(c, 26, Color("1e1828"))
		draw_arc(c, 26, 0, TAU, 24, Color("261f33"), 3.0)
	for i in 3:
		var p := _spot(origin, rng)
		var pts := PackedVector2Array([p])
		for k in 4:
			p += Vector2(rng.randf_range(-30, 30), rng.randf_range(10, 40))
			pts.append(p)
		draw_polyline(pts, Color("0c0912"), 2.0)


## Вестерн: тёплый песок, гребни дюн, кактусы и камни. Фаза гребня зависит от номера строки на всей карте,
## поэтому дюна продолжается из квадрата в квадрат.
func _western(origin: Vector2, cy: int, rng: RandomNumberGenerator) -> void:
	var rows := int(CHUNK / 90.0)
	for i in rows:
		var row := cy * rows + i
		var y0 := origin.y + 45.0 + i * 90.0
		var phase := float(absi(hash(row)) % 1000) / 1000.0 * TAU
		var pts := PackedVector2Array()
		for k in int(CHUNK / 30.0) + 1:
			var x := origin.x + k * 30.0
			pts.append(Vector2(x, y0 + sin(x / 110.0 + phase) * 18.0))
		draw_polyline(pts, Color("2a1424"), 3.0)
	for i in 4:
		var pos := _spot(origin, rng)
		if rng.randf() < 0.6:
			_cactus(pos, rng.randf_range(0.8, 1.3))
		else:
			draw_circle(pos, rng.randf_range(10, 18), Color("2b1626"))


func _cactus(pos: Vector2, s: float) -> void:
	var col := Color("2f1630")
	draw_rect(Rect2(pos + Vector2(-7, -56) * s, Vector2(14, 60) * s), col)
	draw_circle(pos + Vector2(0, -56) * s, 7 * s, col)
	draw_rect(Rect2(pos + Vector2(-24, -38) * s, Vector2(17, 8) * s), col)
	draw_rect(Rect2(pos + Vector2(-24, -52) * s, Vector2(8, 22) * s), col)
	draw_rect(Rect2(pos + Vector2(7, -30) * s, Vector2(15, 8) * s), col)
	draw_rect(Rect2(pos + Vector2(15, -44) * s, Vector2(8, 22) * s), col)


## Киберпанк: неоновая сетка и дорожки схем.
func _cyber(origin: Vector2, rng: RandomNumberGenerator) -> void:
	var cells := int(CHUNK / TILE)
	for i in cells:
		var gx := int(origin.x / TILE) + i
		var x := origin.x + i * TILE
		draw_line(
			Vector2(x, origin.y), Vector2(x, origin.y + CHUNK), Color(0, 0.94, 1, 0.12 if gx % 3 == 0 else 0.05), 2.0
		)
		var gy := int(origin.y / TILE) + i
		var y := origin.y + i * TILE
		draw_line(
			Vector2(origin.x, y), Vector2(origin.x + CHUNK, y), Color(0, 0.94, 1, 0.12 if gy % 3 == 0 else 0.05), 2.0
		)
	var trace := Color(1.0, 0.18, 0.53, 0.16)
	for i in 6:
		var p := origin + Vector2(rng.randi_range(1, cells - 2), rng.randi_range(1, cells - 2)) * TILE
		var pts := PackedVector2Array([p])
		for k in 3:
			var step := Vector2(rng.randi_range(-2, 2), 0) if k % 2 == 0 else Vector2(0, rng.randi_range(-2, 2))
			p += step * TILE
			pts.append(p)
		draw_polyline(pts, trace, 3.0)
		draw_circle(pts[0], 6, trace)
		draw_circle(pts[pts.size() - 1], 6, trace)
