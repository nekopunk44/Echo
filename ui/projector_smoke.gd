extends Control
## Рисованный дым и искры над сломанным проектором: сколько — говорит booth_3d.gd (smoke()). Лежит между комнатой и Лео.

const VENT := Vector3(1.02, 2.55, -0.80)  # верх фонаря
const GATE := Vector3(-0.16, 2.09, -0.70)  # фильмовый канал
const INK := Color("120a26")
const PALE := Color("e6dcf8")
const SHADE := Color("a995cf")
const SPARK := Color("ffd23a")
const LIMIT := 40

var booth  # booth_3d.gd
var _puffs: Array = []  # [место, скорость, возраст, срок, размер]
var _sparks: Array = []  # [место, скорость, возраст, срок]
var _next_puff := 0.0
var _next_spark := 0.0
var _rng := RandomNumberGenerator.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	visibility_changed.connect(_clear)


func _clear() -> void:
	_puffs.clear()
	_sparks.clear()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	var power: float = booth.smoke()
	if power <= 0.0 and _puffs.is_empty() and _sparks.is_empty():
		return
	_next_puff -= delta * power
	_next_spark -= delta * power
	if power > 0.0 and _next_puff <= 0.0 and _puffs.size() < LIMIT:
		_next_puff = 0.04
		var from: Vector2 = booth.on_screen(VENT if _rng.randf() < 0.65 else GATE)
		var drift := Vector2(_rng.randf_range(-34.0, 16.0), _rng.randf_range(-120.0, -70.0))
		_puffs.append([from, drift, 0.0, _rng.randf_range(0.9, 1.6), _rng.randf_range(18.0, 30.0 + 22.0 * power)])
	if power > 0.3 and _next_spark <= 0.0:
		_next_spark = 0.16
		for i in 3:
			var way := Vector2.from_angle(_rng.randf_range(-2.9, -0.3)) * _rng.randf_range(160.0, 340.0)
			_sparks.append([booth.on_screen(GATE), way, 0.0, _rng.randf_range(0.25, 0.5)])
	var haste := 1.0 if power > 0.0 else 3.0  # починился — дыма как не бывало
	for puff: Array in _puffs:
		puff[2] += delta * haste
		puff[0] += puff[1] * delta
	for spark: Array in _sparks:
		spark[2] += delta
		spark[0] += spark[1] * delta
		spark[1].y += 620.0 * delta
	_puffs = _puffs.filter(func(puff: Array): return puff[2] < puff[3])
	_sparks = _sparks.filter(func(spark: Array): return spark[2] < spark[3])
	queue_redraw()


## Клубы — одним облаком: сперва тушь под всеми, потом тень, потом светлый верх.
func _draw() -> void:
	for layer: Array in [[INK, 5.0, Vector2.ZERO], [SHADE, 0.0, Vector2.ZERO], [PALE, -3.0, Vector2(-0.16, -0.20)]]:
		for puff: Array in _puffs:
			var k: float = puff[2] / puff[3]
			var radius: float = puff[4] * sin(PI * pow(k, 0.6))
			if radius > 3.0:
				draw_circle(
					puff[0] + layer[2] * radius, radius * (1.0 if layer[1] >= 0.0 else 0.78) + layer[1], layer[0]
				)
	for spark: Array in _sparks:
		var tail: Vector2 = spark[1] * 0.045
		draw_line(spark[0], spark[0] - tail, INK, 8.0)
		draw_line(spark[0], spark[0] - tail, SPARK, 4.0)
