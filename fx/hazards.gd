extends Node
## Опасности места: у каждого своя (HAZARD в файле места fx/sets/…), раз в несколько секунд она случается рядом с
## героем. Пока жив Цензор, место молчит: в бою с ним хватает его собственных ударов.

const FIRST := 8.0
const EVERY := Vector2(8.0, 13.0)
const AHEAD := 0.55  # с: целит туда, куда герой бежит
const AROUND := 70.0
const PAUSE := 3.5  # с: столько тихо после долгой опасности: двух вертолётов разом не бывает

var main
var _left := FIRST
var _last: Node2D


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	var kind: GDScript = main.backdrop.arena_set.hazard()
	if kind == null or main.take_time < 0.1:
		_left = FIRST
		return
	if main.is_boss_take() and not main.boss_defeated or main.take_time > main.ROUND_TIME - 1.5:
		return
	_left -= delta
	if is_instance_valid(_last):
		_left = maxf(_left, PAUSE)
	if _left > 0.0:
		return
	_left = randf_range(EVERY.x, EVERY.y)
	drop(kind)


## Случиться сейчас, рядом с героем.
func drop(kind: GDScript) -> Node2D:
	var hazard: Node2D = kind.new()
	hazard.main = main
	var ahead: Vector2 = main.player.velocity * AHEAD
	hazard.position = main.player.position + Vector2(0.0, 36.0) + ahead + Vector2.from_angle(randf() * TAU) * AROUND
	if hazard.has_method("aim"):  # сама выберет, где ей удобнее
		hazard.aim()
	main.add_child(hazard)
	_last = hazard
	return hazard
