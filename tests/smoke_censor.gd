extends RefCounted
## Проверки боя с Цензором для дымового прогона: каждый приём начинается, бьёт того, кто стоит на разметке, и кончается;
## застрявшему больнее; откат и смерть Цензора убирают всё, что он начертил, и возвращают украденную копию.

const Brain := preload("res://actors/censor_brain.gd")
const LIMIT := 60 * 12

var smoke
var main


func _init(host) -> void:
	smoke = host
	main = host.main


func run() -> void:
	await _check_meetings()
	for move: String in Brain.LAST_MOVES:
		await _check_move(move)
	await _check_hole()
	await _check_calm()
	await _check_stolen()


## Забег сразу с дубля take, с копиями, без толпы; возвращает Цензора.
func _fight(take: int):
	main.run_menu.campaign_requested.emit("clerk")
	var path := PackedVector2Array()
	for i in 1800:
		path.append(main.ARENA / 2.0 + Vector2(120.0, i % 90))
	for i in 2:
		Recorder.ghosts.append({"path": path, "levels": main.loadout.levels.duplicate(), "events": []})
	main.take = take
	main._fresh_for = take
	main._start_take()
	main.auto_fire = false
	main.spawn_timer = 1e6
	main.wave_timer = 1e6
	await smoke._frames(3)
	main.spawn_boss()
	var boss = smoke._find_boss()
	boss.hp = 1e7
	boss.brain._full = 1e7
	return boss


func _done() -> void:
	main.auto_fire = true


func _check_meetings() -> void:
	var known := 0
	for take in [3, 6, 9, 12]:
		var boss = await _fight(take)
		smoke._expect(boss.brain._moves.size() > known, "Цензор в дубле %d не выучил нового" % take)
		known = boss.brain._moves.size()
	_done()


## Приём от начала до возвращения к шагу. Герой стоит: прикосновение и разметка должны его задеть.
func _check_move(move: String) -> void:
	var boss = await _fight(12)
	var brain = boss.brain
	brain._moves = [move]
	brain._steal_t = 0.0
	var seen := {}
	var is_hit := false
	var guard := 0
	while guard < LIMIT and not (seen.has("walk") and seen.size() > 3 and brain.move == "walk"):
		main.armor_charges = 5
		await smoke._step()
		main.invuln = 0.0
		is_hit = is_hit or main.armor_charges < 5
		seen[brain.move] = true
		if move == "steal" and not main.get_tree().get_nodes_in_group("stolen").is_empty():
			break
		guard += 1
	smoke._expect(guard < LIMIT, "Цензор: приём %s не кончился, был в %s" % [move, seen.keys()])
	if move in ["cut", "whip", "dive"]:
		smoke._expect(is_hit, "Цензор: приём %s не задел стоящего героя" % move)
	_done()


## Вырезанный кадр: пока пунктир — цел, потом проваливается тот, кто стоит внутри, рядом безопасно.
func _check_hole() -> void:
	var boss = await _fight(12)
	var marks = boss.brain.marks
	var spot: Vector2 = main.player.position + Vector2(0.0, 36.0)
	boss.brain._go("walk")
	boss.brain._wait = 1e6  # сам он ничего не вырежет
	marks.add_hole(spot)
	smoke._expect(not marks.swallows(spot), "вырезанный кадр проглотил героя ещё пунктиром")
	await smoke._frames(90)
	smoke._expect(marks.swallows(spot), "вырезанный кадр не открылся")
	smoke._expect(not marks.swallows(spot + Vector2(160.0, 0.0)), "вырезанный кадр глотает и рядом с собой")
	await smoke._frames(330)
	smoke._expect(marks.holes() == 0, "вырезанный кадр не затянулся")
	_done()


func _check_calm() -> void:
	var boss = await _fight(12)
	var brain = boss.brain
	brain._start_cut()
	brain.calm()
	smoke._expect(brain.move == "walk" and brain.marks._line.is_empty(), "после отката Цензор продолжил удар")
	var before: float = boss.hp
	boss.hit(10.0, "player")
	var plain: float = before - boss.hp
	brain._go("stuck")
	boss.last_hit = {"player": -99.0, "ghost": -99.0}
	before = boss.hp
	boss.hit(10.0, "player")
	smoke._expect(before - boss.hp > plain * 1.3, "застрявшему Цензору не больнее")
	_done()


func _check_stolen() -> void:
	var boss = await _fight(12)
	var tree: SceneTree = main.get_tree()
	boss.brain.StolenScript.take(main)
	var hidden := 0
	for g in tree.get_nodes_in_group("ghosts"):
		hidden += 0 if g.visible else 1
	smoke._expect(hidden == 1 and tree.get_nodes_in_group("stolen").size() == 1, "Цензор не украл копию")
	boss.brain._go("walk")
	boss.hit(1e9, "player")
	for g in tree.get_nodes_in_group("ghosts"):
		smoke._expect(g.visible, "украденная копия не вернулась после гибели Цензора")
	await smoke._frames(2)
	main._on_menu_requested()
	_done()
