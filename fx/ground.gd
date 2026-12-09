extends RefCounted
## Земля арены видна под углом: круг на ней — сплюснутый овал. Всё, что лежит на земле (волны, взрывы, удар с размаха,
## опасные зоны), и рисуется, и попадает по одному правилу отсюда: кого овал накрыл, того и задело.
## Овал вытянут вбок ровно настолько, чтобы почти не потерять площадь прежнего круга: сила оружия не меняется.

const SQUASH := 0.6  # во столько раз земля сжата по вертикали; то же в night_ground.gdshader и obstacles.gd
const WIDE := 1.2
const FEET := 32.0  # середина героя или врага выше земли на столько


## Расстояние по земле в долях обычного радиуса: сравнивать с радиусом оружия вместо длины.
static func far(way: Vector2) -> float:
	return Vector2(way.x, way.y / SQUASH).length() / WIDE


## Направление на земле: по нему меряют дуги и сектора.
static func angle(way: Vector2) -> float:
	return Vector2(way.x, way.y / SQUASH).angle()


## Отдельный слой под ногами у героя и врагов: свет на земле не засвечивает фигуры. paint рисует в него, получив
## сам слой.
static func layer(host: Node2D, paint: Callable) -> Node2D:
	var floor_layer := Node2D.new()
	floor_layer.z_index = -1
	floor_layer.material = host.material
	floor_layer.draw.connect(func(): paint.call(floor_layer))
	host.add_child(floor_layer)
	return floor_layer


## Дальше рисовать на земле: круги и дуги лягут овалом. lift — на сколько ниже середины фигуры.
static func lay(ci: CanvasItem, lift: float = FEET) -> void:
	ci.draw_set_transform(Vector2(0.0, lift), 0.0, Vector2(WIDE, WIDE * SQUASH))


## Снова рисовать стоймя, как обычно.
static func rise(ci: CanvasItem) -> void:
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
