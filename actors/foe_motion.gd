extends RefCounted
## Движения врагов, нарисованных кадрами (foes_<фильм>.gd): какой кадр показать. Поведение и урон — в enemy.gd,
## здесь только вид: походка, замах, когда герой рядом, удар в упор, испуг от попадания. Кадры есть у врагов
## нынешнего фильма, остальные пока покачиваются одной картинкой (crowd.gdshader).

const FILMS := {
	"horror": preload("res://actors/foes_horror.gd"),
	"action": preload("res://actors/foes_action.gd"),
	"western": preload("res://actors/foes_western.gd"),
	"castle": preload("res://actors/foes_castle.gd"),  # Рыцарь: только в замке, поверх врагов «Ужасов»
	"crypt": preload("res://actors/foes_crypt.gd"),
	"lab": preload("res://actors/foes_lab.gd"),
	"parking": preload("res://actors/foes_parking.gd"),
	"port": preload("res://actors/foes_port.gd"),
	"helipad": preload("res://actors/foes_helipad.gd"),
}
const NAMES := {
	0: "butcher",
	1: "phantom",
	2: "drone",
	3: "bandit",
	4: "extra",
	7: "stalker",
	8: "doll",
	9: "grenadier",
	10: "biker",
	11: "gunslinger",
	12: "tumbleweed",
	15: "knight",
	16: "mummy",
	17: "assistant",
	18: "stuntman",
	19: "diver",
	20: "rocketeer",
}
# Единиц игры в метре: рост врага в бою. Байкер мельче пеших: с мотоциклом он длинный и закрывал бы соседей.
const UNITS := {
	0: 45.0,
	1: 44.0,
	2: 56.0,
	3: 46.0,
	4: 47.0,
	7: 48.0,
	8: 54.0,
	9: 46.0,
	10: 43.0,
	11: 46.0,
	12: 60.0,
	15: 50.0,
	16: 51.0,
	17: 56.0,
	18: 50.0,
	19: 54.0,
	20: 51.0,
}
# Кругов походки на единицу пути (быстрый перебирает ногами чаще) и пределы, кругов в секунду.
const GAIT := {
	0: 0.0145,
	1: 0.0185,
	2: 0.0110,
	3: 0.0165,
	4: 0.0165,
	7: 0.0098,
	8: 0.0190,
	9: 0.0180,
	10: 0.0090,
	11: 0.0130,
	12: 0.0062,
	15: 0.0150,
	16: 0.0160,
	17: 0.0210,
	18: 0.0160,
	19: 0.0170,
	20: 0.0170,
}
const PACE := {
	0: Vector2(1.1, 2.1),
	1: Vector2(1.3, 2.7),
	2: Vector2(1.1, 1.7),
	3: Vector2(1.2, 2.4),
	4: Vector2(1.2, 2.4),
	7: Vector2(2.6, 3.4),
	8: Vector2(1.0, 2.0),
	9: Vector2(1.1, 2.1),
	10: Vector2(2.2, 2.9),
	11: Vector2(0.9, 1.6),
	12: Vector2(1.2, 2.0),
	15: Vector2(0.9, 1.5),
	16: Vector2(0.8, 1.3),
	17: Vector2(1.4, 2.6),
	18: Vector2(1.3, 2.6),
	19: Vector2(0.8, 1.4),
	20: Vector2(1.2, 2.4),
}
const RUSH := {7: 3.0, 10: 2.5}  # во сколько раз быстрее на рывке: как в enemy.gd
# стоит на месте: кругов в секунду
const WAIT_PACE := {7: 0.9, 9: 0.8, 10: 1.6, 11: 0.85, 15: 0.0, 16: 0.0, 17: 1.1, 18: 1.0, 19: 0.0, 20: 0.0}
# кадров в ударе, у остальных шесть: Гренадёр после броска достаёт новый ананас
const CHOPS := {9: 8, 15: 8, 16: 8, 17: 7, 18: 8, 19: 8, 20: 8}
# кто бьёт издалека и раз во сколько секунд: как в enemy.gd
const SHOOTS := {9: 3.5, 11: 3.0, 15: 2.4, 16: 2.8, 17: 3.4, 18: 3.0, 19: 3.2, 20: 3.4}
const WINDUP := 0.55  # с: за столько до броска Гренадёр замахивается
const NEAR := 78.0  # ближе этого сверх касания — замахивается
const FAR := 40.0  # на столько дальше отпускает замах
const STRIKE := 16.0  # и бьёт, когда до касания осталось столько
const RAISE_FPS := 15.0
const CHOP_FPS := 15.0
const CHOP_SLOW := {15: 10.0}  # рыцарь долго выдёргивает меч
const HURT_FPS := 11.0
const HURT_REST := 0.75  # с: под лучом враг не дёргается без остановки
const HOP_TIME := 0.42  # с: сколько Кукла приходит в себя после переноса
const HOP_EVERY := 3.0  # как в enemy.gd
const TURN_SLACK := 0.62  # доля шага: на границе ракурсов враг не дрожит

static var mirrored := false  # к последнему frame_of(): кадр отражён


static func film_of(biome: String) -> GDScript:
	return FILMS.get(biome)


## Есть ли у врага кадры в этом фильме: Дрон летает в двух.
static func is_in(film: GDScript, kind: int) -> bool:
	return film != null and NAMES.has(kind) and film.ROWS.has(NAMES[kind])


## Прошло delta секунд: переключить движение.
static func tick(e: Node2D, delta: float) -> void:
	if e.freeze_t > 0.0:
		return
	var kind: int = e.kind
	var pace: Vector2 = PACE[kind]
	var steps := clampf(e.speed * RUSH.get(kind, 1.0) * GAIT[kind], pace.x, pace.y)
	e.gait += delta * (WAIT_PACE[kind] if e.stands() else -steps if e.backs_off else steps)
	e.pose_t += delta
	e.hurt_rest -= delta
	if e.wake_t > 0.0:
		_start(e, "wake")
		return
	var length: int = CHOPS.get(kind, 6)
	# бросил или выстрелил, что бы ни показывал до этого; за кадром враг не рисуется, старое не показываем
	if e.threw:
		e.threw = false
		if e.action_cd > SHOOTS[kind] - 0.2:
			_start(e, "chop")
	var is_busy: bool = e.pose == "chop" or (kind in [15, 16, 17, 18, 19, 20] and e.aim_t > 0.0)
	if e.hit_flash > 0.0 and e.hurt_rest <= 0.0 and not is_busy:
		e.hurt_rest = HURT_REST
		_start(e, "hurt")
	if e.pose == "hurt" and e.pose_t * HURT_FPS < 3.0:
		return
	if e.blind_t > 0.0 or not is_instance_valid(e.target):
		_start(e, "")
		return
	# держит бумагу, пока рулон катается, или тянет верёвку с вантузом
	if kind in [16, 19] and e.pose == "chop" and (not e.has_roll or e.rest_t > 0.0):
		return
	if kind in [18, 20] and e.pose == "chop" and (e.dashing or e.rest_t > 0.0):  # летит, приземляется, встаёт
		return
	if e.pose == "chop" and e.pose_t * CHOP_SLOW.get(kind, CHOP_FPS) < length:
		return
	if kind == 9:  # бьёт только ананасом, поэтому замах не от близости, а от скорого броска
		_start(e, "raise" if e.action_cd < WINDUP else "")
		return
	# Скелет только стреляет, Рыцарь рубит, Мумия катит, Лаборант бросает: оружие занесено, пока целится.
	# Каскадёр присел перед прыжком, Водолаз вскинул ружьё, Ракетчик дёрнул рычаг
	if kind in [11, 15, 16, 17, 18, 19, 20]:
		_start(e, "raise" if e.aim_t > 0.0 else "")
		return
	if kind == 12 and e.dash_dir.dot(e.look) < 0.3:  # прокатился мимо: бодать уже некого
		_start(e, "")
		return
	var gap: float = e.position.distance_to(e.target.position) - e.touch_r
	if gap < STRIKE and (e.pose != "raise" or e.pose_t > 0.18):
		_start(e, "chop")
	elif gap < NEAR or (e.pose == "raise" and gap < NEAR + FAR):
		if e.pose != "raise":
			_start(e, "raise")
	else:
		_start(e, "")


static func _start(e: Node2D, pose: String) -> void:
	if e.pose != pose or pose == "chop":
		e.pose = pose
		e.pose_t = 0.0


## Номер кадра в листе фильма.
static func frame_of(e: Node2D, film: GDScript) -> int:
	var rows: Dictionary = film.ROWS[NAMES[e.kind]]
	var side := _side(e)
	var row := "walk"
	var at := 0
	match e.pose:
		"raise":
			row = "raise"
			at = int(e.pose_t * RAISE_FPS)
			# Перекати-поле не замахивается, а бежит на своих ногах
			at = at % 4 if e.kind == 12 else mini(at, 3)
		"chop":
			row = "chop"
			at = mini(int(e.pose_t * CHOP_SLOW.get(e.kind, CHOP_FPS)), rows[row][1] - 1)
			if e.kind == 16:
				at = _reel_frame(e)
			elif e.kind == 18:
				at = _stunt_frame(e)
			elif e.kind == 19:
				at = _rope_frame(e)
			elif e.kind == 20:
				at = _jet_frame(e)
		"wake":
			row = "wake"
			at = mini(int(e.waking() * rows[row][1]), rows[row][1] - 1)
		"hurt":
			row = "hurt"
			at = mini(int(e.pose_t * HURT_FPS), 2)
		_:
			var hop := HOP_EVERY - float(e.action_cd) if e.kind == 8 else INF
			if hop < HOP_TIME:
				row = "hop"
				at = 1 + mini(int(hop / HOP_TIME * 3.0), 2)
			elif e.kind == 8 and e.action_cd < 0.16:
				row = "hop"
			else:
				if rows.has("wait") and e.stands():
					row = "wait"
				at = int(fposmod(e.gait + e.phase, 1.0) * rows[row][1])
	return rows[row][0] + side * rows[row][1] + at


## Мумия: бросок, потом держит конец бумаги и перебирает пальцами, рулон вернулся — ловит и наматывает.
static func _reel_frame(e: Node2D) -> int:
	if e.has_roll:
		return 5 + clampi(int((1.0 - e.rest_t / 0.5) * 3.0), 0, 2)
	var at := int(e.pose_t * CHOP_FPS)
	return at if at < 3 else 3 + int(e.pose_t * 4.0) % 2


## Каскадёр: ласточка и кувырок — ровно на прыжок, потом встал и показывает большой палец.
static func _stunt_frame(e: Node2D) -> int:
	if e.dashing:
		return clampi(int((1.0 - e.phase_t / 0.5) * 5.0), 0, 4)
	return 5 if e.rest_t > 0.8 else 6 + int(e.pose_t * 5.0) % 2


## Водолаз: выстрел с отдачей, потом перебирает верёвку руками; вантуз вернулся — заряжает.
static func _rope_frame(e: Node2D) -> int:
	if e.has_roll:
		return 5 + clampi(int((1.0 - e.rest_t / 0.5) * 3.0), 0, 2)
	return mini(int(e.pose_t * 12.0), 1) if e.pose_t < 0.25 else 2 + int(e.pose_t * 7.0) % 3


## Ракетчик: взлёт и полёт по доле пути, приземлился на три точки, потом стучит по пустым огнетушителям.
static func _jet_frame(e: Node2D) -> int:
	if e.dashing:
		var k: float = 1.0 - e.phase_t
		return 0 if k < 0.10 else (1 if k < 0.26 else (4 if k > 0.74 else 2 + int(e.pose_t * 9.0) % 2))
	return 5 if e.rest_t > 1.0 else 6 + int(e.pose_t * 6.0) % 2


## Кадр падения: их снято два ракурса, спереди и сзади. k — доля падения.
static func fall_frame(e: Node2D, film: GDScript) -> int:
	var row: Array = film.ROWS[NAMES[e.kind]]["fall"]
	return row[0] + (row[1] if _side(e) > 2 else 0)


## Ракурс от лица (0) до спины (4). Направление на экране круче, чем на земле: она сжата по высоте.
static func _side(e: Node2D) -> int:
	var way: Vector2 = e.way if e.in_detour else e.look
	if e.blind_t > 0.0 and e.wander != Vector2.ZERO:
		way = e.wander
	elif e.kind == 7 and e.dashing:
		way = e.way
	elif e.kind == 12 or (e.kind in [10, 18, 20] and e.dashing):
		way = e.dash_dir
	var want := (PI / 2.0 - Vector2(way.x, way.y / 0.6).angle()) / (PI / 4.0)
	if absf(wrapf(want - e.side, -4.0, 4.0)) > TURN_SLACK:
		e.side = wrapi(roundi(want), -3, 5)
	mirrored = e.side < 0
	return absi(e.side)


## Место кадра на листе и прямоугольник от ступней в единицах игры.
static func box_of(film: GDScript, frame: int, kind: int) -> Rect2:
	var cell: Array = film.CELLS[frame]
	var k: float = UNITS[kind] / film.PX_PER_METER
	var box := Rect2(cell[4] * k, cell[5] * k, cell[2] * k, cell[3] * k)
	if mirrored:
		box.position.x = -box.end.x
	return box
