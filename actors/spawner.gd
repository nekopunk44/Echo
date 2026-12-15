extends RefCounted
## Появление врагов: обычные — за краем кадра вокруг камеры, раз в несколько секунд — кольцо вокруг героя.
## Тип врага берётся из жанра кассеты, здоровье и скорость растут с номером дубля, этапом и уровнем героя.

const EnemyScript := preload("res://actors/enemy.gd")

const SPAWN_MARGIN := 60.0  # враги появляются сразу за краем кадра
# Кольцо: раз в WAVE_EVERY секунд враги встают кругом вокруг героя и сходятся. Стоять на месте нельзя —
# окружат; из кольца надо прорываться.
# Темп появления: в первых дублях толпа собиралась слишком быстро (~65 врагов за 30 с), теперь ~35.
const SPAWN_START := 1.5  # интервал между врагами в начале дубля, с
const SPAWN_RAMP := 0.012  # на сколько интервал короче с каждой секундой дубля
const SPAWN_PER_TAKE := 0.06  # и с каждым следующим дублем
const SPAWN_MIN := 0.35  # предел темпа к концу кампании: толпа плотная, но не сплошная
const WAVE_FIRST := 12.0
const WAVE_EVERY := 14.0
const WAVE_RADIUS := 640.0  # чуть за краем кадра по бокам: кольцо видно, но враги не появляются вплотную
const WAVE_BASE := 6
const WAVE_PER_TAKE := 2
const WAVE_MAX := 16
const LEVEL_HP := 0.05  # враги крепнут вместе с уровнем героя: сильная сборка не выкашивает всё на подходе
const HP_START := 2.5
const HP_PER_TAKE := 1.05
const HP_GROWTH := 0.045  # и ещё множитель за каждый дубль
const SPEED_RANGE := Vector2(85.0, 133.0)
const SPEED_PER_TAKE := 5.0
const BOSS_AWAY := Vector2(0.0, -230.0)  # Цензор выходит из портала на виду у героя
const BOSS_HP := 45.0
const BOSS_HP_PER_TAKE := 14.0

var main


## Сколько ждать до следующего врага: короче к концу дубля и с каждым дублем, правило акта меняет темп.
func next_interval() -> float:
	var t: float = main.take_time
	var take: int = main.take
	var base := maxf(SPAWN_MIN, SPAWN_START - SPAWN_RAMP * t - SPAWN_PER_TAKE * (take - 1))
	return maxf(0.08, base * float(main.ACT_RULES[main.act_index]["spawn"]) / (1.0 + 0.02 * (take - 1)))


## Кто здесь водится: враги фильма и те, кто живёт только в этом месте.
func _kinds() -> Array:
	return main.GENRES[main.genre]["kinds"] + main.backdrop.arena_set.guests()


## Кольцо врагов вокруг героя: они появляются со всплеском и сходятся к нему.
func spawn_wave() -> void:
	var n := mini(WAVE_BASE + WAVE_PER_TAKE * (main.take - 1), WAVE_MAX)
	var turn := randf() * TAU
	var kinds := _kinds()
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
	var kinds := _kinds()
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
	if e.kind == 6 and at == Vector2.INF:
		var foot: Vector2 = main.player.position + BOSS_AWAY + Vector2(0.0, 80.0)
		p = main.backdrop.arena_set.obstacles.outside(foot, 40.0) - Vector2(0.0, 80.0)
	e.position = p
	var difficulty_mult: float = (1.0 + HP_GROWTH * (main.take - 1)) * float(main.ACT_RULES[main.act_index]["health"])
	e.hp = (HP_START + HP_PER_TAKE * (main.take - 1)) * difficulty_mult * (1.0 + LEVEL_HP * (main.level - 1))
	e.speed = (
		(randf_range(SPEED_RANGE.x, SPEED_RANGE.y) + main.take * SPEED_PER_TAKE)
		* float(main.ACT_RULES[main.act_index]["speed"])
	)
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
			e.hp = (BOSS_HP + BOSS_HP_PER_TAKE * (main.take - 1)) * difficulty_mult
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
		20:  # ракетчик: ранец тяжёлый, зато летает
			e.speed *= 0.95
			e.hp += 1.5
		19:  # водолаз: свинцовые башмаки, толстый костюм
			e.speed *= 0.6
			e.hp += 3.5
		18:  # каскадёр: шустрый, в защите
			e.speed *= 1.05
			e.hp += 1.0
		17:  # лаборант: держится вдали, хлипкий
			e.speed *= 0.95
			e.hp += 0.5
		16:  # мумия: еле идёт, бумаги на ней много
			e.speed *= 0.6
			e.hp += 3.0
		15:  # рыцарь: идёт медленно, железо держит удар
			e.speed *= 0.72
			e.hp += 4.0
		14:  # хакер: медленный призыватель, крепкий
			e.speed *= 0.7
			e.hp += 2.0
	e.target = main.player
	e.main = main
	main.add_child(e)
	if e.kind == 6:  # герой виден поверх него, как поверх толпы
		main.move_child(e, main.player.get_index())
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
