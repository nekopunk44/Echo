extends Node2D
## Разряд лаборатории: по швам пола через весь кадр протягивается дорожка, по ней бегут искры, потом по всей длине
## бьёт молния. Ранит и героя, и врагов, кто стоит на дорожке. Место узла — точка на полу, через которую она идёт.

const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Art := preload("res://core/art.gd")

const WARN := 1.25
const STRIKE := 0.42  # столько горит молния; бьёт в первые HURT
const HURT := 0.14
const LONG := 760.0  # в каждую сторону, по земле
const WIDE := 25.0
const DAMAGE := 30.0
const VOLT := Color(0.60, 0.52, 1.0)
const CORE := Color(0.94, 0.92, 1.0)

var main
var t := 0.0
var _way := Vector2.RIGHT  # направление по земле: вдоль швов плит
var _is_done := false
var _bolts: Array = []
var _redraw_t := 0.0


func _ready() -> void:
	add_to_group("fx")
	add_to_group("lamps")
	z_index = -1
	# Плиты лежат ромбами: их швы идут под 45 градусов по земле.
	_way = Vector2.from_angle(PI / 4.0 * (1.0 if randf() < 0.5 else 3.0))
	Sound.play("scan_mark", 0.6, 3.0)


func lamp() -> Vector3:
	return Vector3(position.x, position.y, 260.0)


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	t += delta
	if not _is_done and t >= WARN:
		_is_done = true
		Sound.play("scan_strike", 0.7, 4.0)
		Sound.play("explosion", 1.5, -6.0)
		main.cam.shake(0.32)
		_hurt_crowd()
	if _is_done and t < WARN + HURT and _is_on(main.player.position + Vector2(0.0, 36.0)):
		main.player_died()
	if t >= WARN + STRIKE:
		queue_free()
		return
	_redraw_t -= delta
	if _redraw_t <= 0.0:
		_redraw_t = 0.045
		_bolts.clear()
		for i in 3:
			_bolts.append(_bolt(13.0 + 8.0 * i))
	queue_redraw()


## Стоит ли нога на дорожке.
func _is_on(foot: Vector2) -> bool:
	var spot := Vector2((foot - position).x, (foot - position).y / Ground.SQUASH) / Ground.WIDE
	return absf(spot.dot(_way.orthogonal())) < WIDE and absf(spot.dot(_way)) < LONG


func _hurt_crowd() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if not e.dead and _is_on(e.position + Vector2(0.0, e.h / 2.0)):
			e.hit(DAMAGE, "ghost")


## Край дорожки: пила, как ток на табличке «Не влезай».
func _rim(edge: Vector2, reach: float) -> PackedVector2Array:
	var line := PackedVector2Array()
	var steps := maxi(2, int(reach / 14.0))
	for i in steps + 1:
		var tooth := 1.0 if i % 2 == 0 else 0.72
		line.append(_way * lerpf(-reach, reach, float(i) / steps) + edge * tooth)
	return line


## Ломаная молния вдоль всей дорожки, по земле.
func _bolt(spread: float) -> PackedVector2Array:
	var line := PackedVector2Array()
	var steps := 34
	for i in steps + 1:
		var along := lerpf(-LONG, LONG, float(i) / steps)
		line.append(_way * along + _way.orthogonal() * randf_range(-spread, spread))
	return line


func _draw() -> void:
	Ground.lay(self, 0.0)
	var side := _way.orthogonal() * WIDE
	if not _is_done:
		var k := t / WARN
		var reach := LONG * minf(1.0, k * 2.6)
		var hot := 0.5 + 0.5 * sin(k * k * 52.0)
		draw_colored_polygon(
			PackedVector2Array([-_way * reach + side, _way * reach + side, _way * reach - side, -_way * reach - side]),
			Color(VOLT, 0.10 + 0.14 * k + 0.12 * hot * k)
		)
		for edge: Vector2 in [side, -side]:
			var rim := _rim(edge, reach)
			draw_polyline(rim, Art.DARK, 7.0)
			draw_polyline(rim, VOLT.lerp(CORE, hot * k), 3.0)
		for i in 22:  # искры сбегаются по дорожке к середине и обратно
			var at := fmod(i * 71.0 + t * 620.0, LONG * 2.0) - LONG
			if absf(at) < reach:
				var spot := _way * at + side * sin(i * 2.4) * 0.7
				# Изломом, а не чёрточкой: прямые штрихи вдоль дорожки читались как разметка на шоссе.
				var kink := _way.orthogonal() * (7.0 if i % 2 == 0 else -7.0)
				draw_polyline(
					PackedVector2Array([spot, spot - _way * 9.0 + kink, spot - _way * 15.0 - kink, spot - _way * 26.0]),
					Color(CORE, 0.9),
					2.5
				)
		if k > 0.55 and not _bolts.is_empty():  # первые пробои
			draw_polyline(_bolts[0], Color(VOLT, 0.35 * hot), 3.0)
	else:
		var fade := 1.0 - (t - WARN) / STRIKE
		draw_colored_polygon(
			PackedVector2Array([-_way * LONG + side, _way * LONG + side, _way * LONG - side, -_way * LONG - side]),
			Color(0.05, 0.03, 0.14, 0.45 * fade)
		)
		for i in _bolts.size():
			draw_polyline(_bolts[i], Color(VOLT, 0.55 * fade), 15.0 - 3.0 * i)
		for line: PackedVector2Array in _bolts:
			draw_polyline(line, Color(CORE, fade), 4.5)
	Ground.rise(self)
	if _is_done:
		var flash := clampf(1.0 - (t - WARN) / 0.18, 0.0, 1.0)
		for i in range(-3, 4):
			var spot := Vector2(_way.x, _way.y * Ground.SQUASH) * Ground.WIDE * i * 130.0
			FxKit.glow(self, spot, 170.0, Color(VOLT, 0.5 * flash))
