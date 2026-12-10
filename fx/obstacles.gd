extends RefCounted
## Твёрдые предметы арены: сквозь них не ходят ни герой, ни враги (кроме призраков и летающих), а враг,
## упёршийся в стену, находит путь в обход. Расчёт идёт в плоскости земли: на экране она сжата по высоте,
## поэтому круг под предметом на экране — овал.
## Обход: от героя по клеткам расходится волна, и каждая клетка помнит соседа, который к нему ближе. Одна волна
## на всех врагов, считается понемногу каждый тик, поэтому толпа не тормозит.

const SQUASH := 0.6  # как у земли в night_ground.gdshader
const BUCKET := 160.0  # предметы разложены по квадратам: каждый ходок сверяется только с ближними
const REACH := 40.0  # запас на толщину ходока
const CELL := 40.0  # клетка волны
const WAVE_CELLS := 1500  # дальше кадра обход не нужен
const WAVE_STEP := 100  # клеток за тик, пока кто-то идёт в обход
const WAVE_IDLE := 30  # и когда обходить некому: волна наготове, но почти ничего не стоит
const ASK_TICKS := 30  # столько тиков после последнего вопроса волна идёт в полную силу
const LOOK_STEP := 22.0
const WALKER := 13.0  # полуширина ступней в волне
const SIDES := [
	Vector2i(1, 0),
	Vector2i(-1, 0),
	Vector2i(0, 1),
	Vector2i(0, -1),
	Vector2i(1, 1),
	Vector2i(-1, 1),
	Vector2i(1, -1),
	Vector2i(-1, -1),
]

var _buckets := {}  # квадрат -> [[точки контура в плоскости земли, радиус], ...]
var _blocked := {}  # клетка волны -> занята ли; предметы не двигаются, поэтому память надолго
var _next := {}  # клетка -> (сосед ближе к герою, сколько шагов до героя), готовая волна
var _wave := {}  # волна, которая ещё считается
var _queue: Array[Vector2i] = []
var _head := 0
var _asked := 0


static func to_ground(point: Vector2) -> Vector2:
	return Vector2(point.x, point.y / SQUASH)


static func to_screen(point: Vector2) -> Vector2:
	return Vector2(point.x, point.y * SQUASH)


func clear() -> void:
	_buckets.clear()
	_blocked.clear()
	_next.clear()
	_wave.clear()
	_queue.clear()
	_head = 0


## Предмет: выпуклый контур (одна точка — круг, две — стена, четыре — здание) и толщина вокруг него.
func add(outline: PackedVector2Array, radius: float) -> void:
	var points := PackedVector2Array()
	for p in outline:
		points.append(to_ground(p))
	var area := Rect2(points[0], Vector2.ZERO)
	for p in points:
		area = area.expand(p)
	area = area.grow(radius + REACH)
	var from := Vector2i((area.position / BUCKET).floor())
	var to := Vector2i((area.end / BUCKET).floor())
	for y in range(from.y, to.y + 1):
		for x in range(from.x, to.x + 1):
			var key := Vector2i(x, y)
			if not _buckets.has(key):
				_buckets[key] = []
			_buckets[key].append([points, radius])


## Новые предметы появились в кадре: клетки, которые считались свободными, надо проверить заново.
func forget_cells() -> void:
	_blocked.clear()


## Куда встать ступням foot толщиной body, если они зашли в предмет: на ближайший край, поэтому вдоль стен скользят.
func outside(foot: Vector2, body: float) -> Vector2:
	var here := to_ground(foot)
	var near: Array = _buckets.get(Vector2i((here / BUCKET).floor()), [])
	if near.is_empty():
		return foot
	var moved := false
	for solid in near:
		var edge := _nearest(solid[0], here)
		var reach: float = solid[1] + body
		var away := here - edge
		var inside: bool = solid[0].size() > 2 and Geometry2D.is_point_in_polygon(here, solid[0])
		if inside:
			away = -away
		elif away.length_squared() >= reach * reach:
			continue
		here = edge + (away.normalized() if away.length_squared() > 0.0001 else Vector2.DOWN) * reach
		moved = true
	return to_screen(here) if moved else foot


func _nearest(points: PackedVector2Array, here: Vector2) -> Vector2:
	if points.size() == 1:
		return points[0]
	var best := points[0]
	var closest := INF
	var sides := points.size() if points.size() > 2 else 1
	for i in sides:
		var p := Geometry2D.get_closest_point_to_segment(here, points[i], points[(i + 1) % points.size()])
		var d := here.distance_squared_to(p)
		if d < closest:
			closest = d
			best = p
	return best


# ---------- обход ----------


## Продолжить волну от ступней героя; дошла до края — враги переходят на неё, а от героя идёт следующая.
func tick(hero_foot: Vector2) -> void:
	if _buckets.is_empty():
		return
	if _head >= _queue.size() or _wave.size() >= WAVE_CELLS:
		if not _wave.is_empty():
			_next = _wave
		var start := _cell(hero_foot)
		_wave = {start: Vector3i(start.x, start.y, 0)}
		_queue = [start]
		_head = 0
	_asked = maxi(_asked - 1, 0)
	for i in WAVE_STEP if _asked > 0 else WAVE_IDLE:
		if _head >= _queue.size():
			return
		var cell := _queue[_head]
		_head += 1
		var steps: int = _wave[cell].z + 1
		for side: Vector2i in SIDES:
			var other := cell + side
			if _wave.has(other) or _is_blocked(other):
				continue
			# По диагонали не проскочить между двумя углами.
			if side.x != 0 and side.y != 0:
				if _is_blocked(cell + Vector2i(side.x, 0)) or _is_blocked(cell + Vector2i(0, side.y)):
					continue
			_wave[other] = Vector3i(cell.x, cell.y, steps)
			_queue.append(other)


## Направление обхода для ступней foot; ZERO — волна сюда не дошла, пусть идёт напрямик.
func way_from(foot: Vector2) -> Vector2:
	_asked = ASK_TICKS
	var cell := _cell(foot)
	if not _next.has(cell):
		return _way_out(foot, cell)
	var ahead := _nearer(cell)
	ahead = _nearer(ahead)  # на клетку дальше: путь выходит плавнее
	return (_centre(ahead) - foot).normalized() if ahead != cell else Vector2.ZERO


func _nearer(cell: Vector2i) -> Vector2i:
	var link: Vector3i = _next[cell]
	return Vector2i(link.x, link.y)


## Прижавшийся к стене стоит в клетке, которая считается занятой. Выход — соседняя клетка волны, самая близкая
## к герою из тех, куда можно шагнуть не сквозь предмет.
func _way_out(foot: Vector2, cell: Vector2i) -> Vector2:
	var best := Vector2.ZERO
	var fewest := 1 << 30
	for side: Vector2i in SIDES:
		var other := cell + side
		if not _next.has(other) or _next[other].z >= fewest:
			continue
		var at := _centre(other)
		if is_clear(foot, at, WALKER - 2.0):
			fewest = _next[other].z
			best = (at - foot).normalized()
	return best


## Можно ли дойти от одних ступней до других по прямой: по пути нет предметов.
func is_clear(from: Vector2, to: Vector2, body: float) -> bool:
	var steps := ceili(to_ground(to - from).length() / LOOK_STEP)
	for i in range(1, steps + 1):
		var at := from.lerp(to, float(i) / steps)
		if not outside(at, body).is_equal_approx(at):
			return false
	return true


func _cell(foot: Vector2) -> Vector2i:
	return Vector2i((to_ground(foot) / CELL).floor())


func _centre(cell: Vector2i) -> Vector2:
	return to_screen((Vector2(cell) + Vector2.ONE * 0.5) * CELL)


func _is_blocked(cell: Vector2i) -> bool:
	if not _blocked.has(cell):
		var at := _centre(cell)
		_blocked[cell] = not outside(at, WALKER).is_equal_approx(at)
	return _blocked[cell]
