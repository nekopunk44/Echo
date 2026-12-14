extends Node
## Засада: в замке среди доспехов стоят живые рыцари, в склепе в саркофагах лежат мумии, в баках лаборатории сидят
## питомцы, в багажниках на парковке — статисты, в люках порта — водолазы. Герой подошёл — один из ближних дрогнул,
## сошёл с места и пошёл на него; постамент, пустой гроб, разбитый бак или открытый багажник остаётся до конца дубля.
## Кто притворяется и чем — AMBUSH в файле места (fx/sets/…).

const FIRST := 5.0
const EVERY := Vector2(4.0, 7.5)
const NEAR := 90.0  # вплотную не оживают: увернуться было бы нельзя
const FAR := 260.0
const LIMIT := 3  # столько живых разом; у места может быть своё — limit
const STEP := 54.0  # на столько сходит к герою; у большого предмета своё — step в AMBUSH

var main
var _left := FIRST


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	var arena = main.backdrop.arena_set
	var rule: Dictionary = arena.ambush()
	if main.take_time < 0.1:
		_left = FIRST
		arena.mend()
	if main.is_boss_take() and not main.boss_defeated:  # в бою с Цензором хватает его самого
		return
	if rule.is_empty() or main.censor_frame.active or main.take_time > main.ROUND_TIME - 3.0:
		return
	_left -= delta
	if _left > 0.0:
		return
	_left = 0.4
	if _alive(rule["kind"]) < rule.get("limit", LIMIT) and rise(rule) != null:
		_left = randf_range(EVERY.x, EVERY.y)


func _alive(kind: int) -> int:
	var count := 0
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.kind == kind and not e.dead:
			count += 1
	return count


## Оживить ближайшие к герою доспехи. Рядом таких нет — null.
func rise(rule: Dictionary) -> Node2D:
	var arena = main.backdrop.arena_set
	var hero: Vector2 = main.player.position + Vector2(0.0, 36.0)
	var best := Vector2.INF
	for foot: Vector2 in arena.spots_of(rule["item"]):
		var far := foot.distance_to(hero)
		if far > NEAR and far < FAR and far < best.distance_to(hero):
			best = foot
	if best == Vector2.INF:
		return null
	arena.swap(best, rule["left"])
	var knight: Node2D = main.spawner.spawn_enemy(rule["kind"], best)
	var up := Vector2(0.0, knight.h / 2.0)
	if not knight.WAKE_TIME.has(knight.kind):  # просыпаться не умеет: выскочил сразу
		knight.position = best + (hero - best).normalized() * rule.get("step", STEP) - up
		main.spawn_burst(best - Vector2(0.0, 50.0), rule.get("burst", Color("a6e04c")))
		Sound.play("explosion", 1.7, -6.0)
		return knight
	# На волос ниже постамента: иначе тот закрыл бы стоящего на нём.
	knight.wake(best + Vector2(0.0, 2.0) - up, best + (hero - best).normalized() * rule.get("step", STEP) - up)
	main.spawn_burst(best - Vector2(0.0, 50.0), rule.get("burst", Color("8a82a6")))
	Sound.play("switch", 0.6, 3.0)
	return knight
