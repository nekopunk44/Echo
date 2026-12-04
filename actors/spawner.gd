extends RefCounted
## Появление врагов: обычные — за краем кадра вокруг камеры, раз в несколько секунд — кольцо вокруг героя.
## Тип врага берётся из жанра кассеты, здоровье и скорость растут с номером дубля, этапом и уровнем героя.

const EnemyScript := preload("res://actors/enemy.gd")

const SPAWN_MARGIN := 60.0  # враги появляются сразу за краем кадра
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
		spawn_enemy(kinds[i % kinds.size()], p)
		main.spawn_burst(p, Color(EnemyScript.BURST_COLOR[kinds[i % kinds.size()]], 0.8))
	main.vhs.pulse(0.35)
	main.cam.shake(0.25)
	Sound.play("wave")


func spawn_enemy(force_kind: int = -1, at := Vector2.INF) -> Node2D:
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
		Sound.play("boss")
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
		7:  # сталкер: быстрые рывки, меньше здоровья
			e.hp = maxf(1.0, e.hp - 0.5)
		8:  # кукла: медленная, но живучая из-за глитча
			e.speed *= 0.6
			e.hp += 1.5
		9:  # гренадёр: держится на дистанции, плотный
			e.speed *= 0.85
			e.hp += 1.5
		10:  # байкер: несётся рывками, мало здоровья
			e.hp = maxf(1.0, e.hp - 1.0)
		11:  # стрелок: держится вдали, хрупкий
			e.speed *= 0.9
			e.hp = maxf(1.0, e.hp - 0.5)
		12:  # перекати-поле: быстрый, легко разбить
			e.speed *= 1.8
			e.hp = maxf(1.0, e.hp - 1.0)
		13:  # сканер: держится вдали, средняя живучесть
			e.speed *= 0.85
			e.hp += 0.5
		14:  # хакер: медленный призыватель, крепкий
			e.speed *= 0.7
			e.hp += 2.0
	e.target = main.player
	e.main = main
	main.add_child(e)
	return e


## Точка за краем кадра: враг выходит из-за экрана со случайной стороны.
func _spawn_point() -> Vector2:
	var size: Vector2 = main.cam.get_viewport_rect().size / main.cam.zoom
	var view := Rect2(main.cam.position - size / 2.0, size).grow(SPAWN_MARGIN)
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
	return p
