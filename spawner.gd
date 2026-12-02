extends RefCounted
## Появление врагов: обычные — за краем кадра вокруг камеры, раз в несколько секунд — кольцо вокруг героя.
## Тип врага берётся из жанра кассеты, здоровье и скорость растут с номером дубля, этапом и уровнем героя.

const EnemyScript := preload("res://enemy.gd")

const SPAWN_MARGIN := 60.0  # враги появляются сразу за краем кадра, а не у дальней стены арены
# Кольцо: раз в WAVE_EVERY секунд враги встают кругом вокруг героя и сходятся. Стоять на месте нельзя —
# окружат; из кольца надо прорываться.
const WAVE_FIRST := 7.0
const WAVE_EVERY := 11.0
const WAVE_RADIUS := 640.0  # чуть за краем кадра по бокам: кольцо видно, но враги не появляются вплотную
const WAVE_BASE := 10
const WAVE_PER_TAKE := 2
const WAVE_MAX := 28
const LEVEL_HP := 0.06  # враги крепнут вместе с уровнем героя: сильная сборка не выкашивает всё на подходе

var main


## Кольцо врагов вокруг героя: они появляются со всплеском и сходятся к нему.
func spawn_wave() -> void:
	var n := mini(WAVE_BASE + WAVE_PER_TAKE * (main.take - 1), WAVE_MAX)
	var turn := randf() * TAU
	var kinds: Array = main.GENRES[main.genre]["kinds"]
	for i in n:
		var p: Vector2 = main.player.position + Vector2.from_angle(turn + i * TAU / n) * WAVE_RADIUS
		p = p.clamp(-Vector2.ONE * SPAWN_MARGIN, main.ARENA + Vector2.ONE * SPAWN_MARGIN)
		spawn_enemy(kinds[i % kinds.size()], p)
		main.spawn_burst(p, Color(EnemyScript.BURST_COLOR[kinds[i % kinds.size()]], 0.8))
	main.vhs.pulse(0.35)
	main.cam.shake(0.25)


func spawn_enemy(force_kind: int = -1, at := Vector2.INF) -> void:
	var e := EnemyScript.new()
	var p := _spawn_point() if at == Vector2.INF else at
	var kinds: Array = main.GENRES[main.genre]["kinds"]
	if force_kind >= 0:
		e.kind = force_kind
	elif main.is_boss_take() and not main.boss_spawned:
		e.kind = 6
		main.boss_spawned = true
	else:
		e.kind = kinds[randi() % kinds.size()]
	if e.kind == 6:
		main.boss_spawned = true
		main.vhs.pulse(0.6)
		main.cam.shake(0.35)
	e.position = p
	var difficulty_mult: float = (1.0 + 0.06 * (main.take - 1)) * float(main.ACT_RULES[main.act_index]["health"])
	e.hp = (2.5 + 1.3 * (main.take - 1)) * difficulty_mult * (1.0 + LEVEL_HP * (main.level - 1))
	e.speed = (randf_range(90.0, 140.0) + main.take * 8.0) * float(main.ACT_RULES[main.act_index]["speed"])
	match e.kind:
		1:  # призрак: медленнее, но крепче
			e.speed *= 0.8
			e.hp += 1.0
		2:  # дрон: быстрый и хрупкий
			e.speed *= 1.3
			e.hp = maxf(1.0, e.hp - 1.0)
		4:  # наёмник: крепкий
			e.speed *= 0.9
			e.hp += 2.0
		5:  # робот: медленный танк
			e.speed *= 0.75
			e.hp += 3.0
		6:  # Цензор, босс
			e.speed = 55.0
			e.hp = (50.0 + 15.0 * (main.take - 1)) * difficulty_mult
	e.target = main.player
	e.main = main
	main.add_child(e)


## Точка за краем кадра: враг выходит из-за экрана, а не появляется у дальней стены арены.
## За стену арены точка не уходит дальше отступа, поэтому у края арены враги приходят с открытых сторон.
func _spawn_point() -> Vector2:
	var view := Rect2(main.cam.position - main.VIEW / 2.0, main.VIEW).grow(SPAWN_MARGIN)
	var p := Vector2.ZERO
	match randi() % 4:
		0:
			p = Vector2(randf_range(view.position.x, view.end.x), view.position.y)
		1:
			p = Vector2(randf_range(view.position.x, view.end.x), view.end.y)
		2:
			p = Vector2(view.position.x, randf_range(view.position.y, view.end.y))
		_:
			p = Vector2(view.end.x, randf_range(view.position.y, view.end.y))
	return p.clamp(-Vector2.ONE * SPAWN_MARGIN, main.ARENA + Vector2.ONE * SPAWN_MARGIN)
