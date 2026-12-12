extends Node2D
## Кассета-бумеранг: летит во врага, пробивает нескольких, разворачивается и возвращается к владельцу.
## Каждого врага бьёт один раз за полёт туда и один раз на возврате. За кассетой тянется
## размотанная плёнка.

const GroundWave := preload("res://fx/ground_wave.gd")
const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const TapeFx := preload("res://weapons/tape_fx.gd")
const INK := Color("120a26")
const TAPE := Color("7a3a4c")
const SPEED := 640.0
const TRAIL := 16  # точек плёнки
const BODY := Vector2(46.0, 29.0)
const HAND_SCALE := 0.4  # у руки героя кассета маленькая и не закрывает его, в полёте дорастает
const GROW_FROM := 16.0
const GROW_TO := 80.0
const CATCH_FROM := 95.0  # ближе этого хозяин тянется поймать
const LINGER := 0.15  # с: на развороте кассета зависает, только на картинке
const LEAVE := 0.14  # с: за столько кассета с левой ладони выходит на свой настоящий путь
const PRINTS := 3  # смазанных отпечатков позади
const CROWDED := 7  # с этого числа кассет плёнка рисуется вдвое грубее

static var alive := 0

var owner_node: Node2D
var source := "player"
var dir := Vector2.RIGHT
var damage := 1.0
var size_mult := 1.0
var pierce := 3
var ret_mult := 1.0
var max_range := 340.0
var pull_r := 0.0  # Монтаж «Перемотка»: на возврате тянет врагов
var pull := 0.0

var returning := false
var travelled := 0.0
var leg_hits := 0
var hit_this_leg := {}
var spin := 0.0
var _trail := PackedVector2Array()
var _floor: Node2D
var _turned_at := Vector2.ZERO  # где развернулась
var _since_turn := 0.0
var _is_awaited := false
var _age := 0.0
var _palm := Vector2.ZERO  # чужую кассету бросают левой: откуда она вылетела, от середины героя


func _ready() -> void:
	add_to_group("bullets")
	alive += 1
	scale = Vector2.ONE * size_mult
	_floor = Ground.layer(self, _draw_shadow)


func _exit_tree() -> void:
	alive -= 1


func _start_return() -> void:
	returning = true
	hit_this_leg.clear()
	leg_hits = 0
	_turned_at = position
	_puff(TapeFx.Kind.TURN, position)
	if pull_r > 0.0:  # тянет врагов за собой: видно, докуда достаёт
		var wave := GroundWave.new()
		wave.mode = GroundWave.Mode.REWIND
		wave.position = position
		wave.follow = self
		wave.radius = pull_r
		wave.color = Color("00f0ff") if source == "ghost" else Color("fff44f")
		wave.life = 0.7
		get_parent().add_child(wave)


func _shell() -> Color:
	if source == "player":
		return Color("7a3df0") if pull_r > 0.0 else Color("ffd23a")  # «Перемотка» — лиловая, как у героя в руке
	return Color("7af0ff")


func _puff(kind: TapeFx.Kind, spot: Vector2) -> void:
	if TapeFx.alive >= TapeFx.CROWDED and (source == "ghost" or kind == TapeFx.Kind.HIT):
		return
	var fx := TapeFx.new()
	fx.kind = kind
	fx.way = dir
	fx.color = Color("ffd23a") if source == "player" else _shell()
	fx.position = spot
	get_parent().add_child(fx)


## Кассета попала: маленькая звезда и обрывки плёнки со стороны, откуда прилетела.
func _strike(e: Node2D) -> void:
	var spot := e.position.move_toward(position, e.hit_r * 0.6)
	get_parent().hit_fx.add_pow(spot, 16.0, source)
	_puff(TapeFx.Kind.HIT, spot)


## Подлетает к хозяину: тот вовремя вскидывает руку.
func _come_home(gap: float) -> void:
	if gap < CATCH_FROM and not _is_awaited:
		_is_awaited = true
		if owner_node.has_method("catch_tape"):
			owner_node.catch_tape(position - owner_node.position)
	if gap < 30.0:
		_puff(TapeFx.Kind.CATCH, position)
		queue_free()


func _physics_process(delta: float) -> void:
	spin += delta * 18.0
	_age += delta
	_trail.append(position)
	while _trail.size() > (TRAIL if not returning else maxi(TRAIL - int(_since_turn * 26.0), 5)):  # назад — сматывает
		_trail.remove_at(0)
	if not returning:
		position += dir * SPEED * delta
		travelled += SPEED * delta
		if travelled >= max_range:
			_start_return()
	else:
		if not is_instance_valid(owner_node):
			queue_free()
			return
		_since_turn += delta
		var to := owner_node.position - position
		_come_home(to.length())
		if is_queued_for_deletion():
			return
		dir = to.normalized()
		position += to.normalized() * SPEED * 1.1 * delta
		if pull_r > 0.0:
			for e in get_tree().get_nodes_in_group("enemies"):
				if e.dead or e.kind == 6:
					continue
				var v: Vector2 = position - e.position
				if v.length() < pull_r and v.length() > 24.0:
					e.position += v.normalized() * pull * delta

	# За тик кассета пролетает вчетверо меньше, чем враг в поперечнике: сверяться со всей толпой хватает через тик.
	if (Engine.get_physics_frames() + get_instance_id() / 2) % 2 == 0:
		_hit_around()
	queue_redraw()
	_floor.queue_redraw()


func _hit_around() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		var reach: float = e.hit_r * size_mult + 8.0
		if position.distance_squared_to(e.position) >= reach * reach or e.dead or e.is_under():
			continue
		var id: int = e.get_instance_id()
		if hit_this_leg.has(id):
			continue
		hit_this_leg[id] = true
		leg_hits += 1
		_strike(e)
		e.hit(damage * (ret_mult if returning else 1.0), source)
		if not returning and leg_hits >= pierce:
			_start_return()
			break


## Насколько картинка отстаёт от настоящего места: вылетает с ладони, а сразу после разворота ещё висит в дальней точке.
func _lag() -> Vector2:
	if not returning and _age < LEAVE:
		if _age < 0.04 and is_instance_valid(owner_node):
			_palm = owner_node.sprite.left_spot("rewind" if pull_r > 0.0 else "tape")
		return _palm / scale.x * (1.0 - smoothstep(0.0, LEAVE, _age))
	if not returning or _since_turn >= LINGER:
		return Vector2.ZERO
	return (_turned_at - position) / scale.x * (1.0 - smoothstep(0.35, 1.0, _since_turn / LINGER))


func _grown() -> float:
	if not is_instance_valid(owner_node):
		return 1.0
	var away := position.distance_to(owner_node.position)
	return lerpf(HAND_SCALE, 1.0, clampf((away - GROW_FROM) / (GROW_TO - GROW_FROM), 0.0, 1.0))


func _draw_shadow(ground: Node2D) -> void:
	var half := Vector2(26.0, 26.0 * Ground.SQUASH) * _grown()
	var middle := _lag() + Vector2(0.0, Ground.FEET)
	ground.draw_texture_rect(FxKit.disc_texture(), Rect2(middle - half, half * 2.0), false, Color(INK, 0.5))


func _draw() -> void:
	var grown := _grown()
	_draw_tape(grown)
	var lag := _lag()
	var shell := _shell()
	if lag == Vector2.ZERO:
		_draw_rush(grown, shell)
	if pull_r > 0.0:  # кассета лежит в подкове магнита
		var horseshoe := FxKit.shape("tape_magnet", _magnet_parts)
		draw_mesh(horseshoe, null, Transform2D(spin, Vector2.ONE * grown, 0.0, lag))
	var body := FxKit.shape("tape" + shell.to_html(), _body_parts.bind(shell))
	draw_mesh(body, null, Transform2D(spin, Vector2.ONE * grown, 0.0, lag))


func _body_parts(shell: Color) -> Array:
	return [
		[FxKit.box(Rect2(-BODY / 2.0, BODY).grow(3.0)), INK],
		[FxKit.box(Rect2(-BODY / 2.0, BODY)), shell],
		[FxKit.box(Rect2(-19, -11, 38, 16)), Color("fff0d2")],
		[FxKit.box(Rect2(-19, -11, 38, 4)), Color("ff2e88")],
		[FxKit.box(Rect2(-13, -5, 26, 8)), INK],
		[FxKit.disc(Vector2(-7.0, -1.0), 3.0), Color("fff0d2")],
		[FxKit.disc(Vector2(7.0, -1.0), 3.0), Color("fff0d2")],
		[FxKit.box(Rect2(-14, 9, 28, 4)), shell.darkened(0.25)],
	]


## Подкова: красная дуга под кассетой, стальные концы торчат над ней.
func _magnet_parts() -> Array:
	var parts: Array = []
	for layer in 2:
		var half := 9.5 if layer == 0 else 6.0
		var bend := PackedVector2Array()
		for i in 13:
			var a := PI * i / 12.0
			bend.append(Vector2(cos(a) * 26.0, 2.0 + sin(a) * 19.0))
		for i in 12:
			var from := bend[i] + (bend[i] - bend[i + 1]).normalized()
			var to := bend[i + 1] + (bend[i + 1] - bend[i]).normalized()
			var aside := (to - from).normalized().orthogonal() * half
			var piece := PackedVector2Array([from + aside, to + aside, to - aside, from - aside])
			parts.append([piece, INK if layer == 0 else Color("ff2f3e")])
		for side: float in [-1.0, 1.0]:
			var leg := Rect2(
				side * 26.0 - half, -20.0 if layer == 1 else -23.5, half * 2.0, 23.0 if layer == 1 else 26.0
			)
			parts.append([FxKit.box(leg), INK if layer == 0 else Color("ff2f3e")])
			if layer == 1:
				parts.append([FxKit.box(Rect2(leg.position, Vector2(half * 2.0, 10.0))), Color("dfe6ff")])
	return parts


## Скорость: смазанные отпечатки корпуса и штрихи в туши по бокам.
func _draw_rush(grown: float, shell: Color) -> void:
	for i in range(PRINTS, 0, -1):
		draw_set_transform(-dir * 17.0 * i * grown, spin - 0.5 * i, Vector2.ONE * grown * (1.0 - 0.08 * i))
		draw_rect(Rect2(-BODY / 2.0, BODY), Color(shell, 0.42 - 0.11 * i))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for side: float in [-1.0, 1.0]:
		var from := dir.orthogonal() * side * 23.0 * grown - dir * 16.0 * grown
		var long := (34.0 + 12.0 * sin(spin * 1.7 + side)) * grown
		draw_line(from, from - dir * (long + 4.0), INK, 5.5 * grown)
		draw_line(from, from - dir * long, Color.WHITE, 2.4 * grown)


## Размотанная плёнка: идёт волной, к хвосту тоньше.
func _draw_tape(grown: float) -> void:
	var count := _trail.size()
	if count < 3:
		return
	var line := PackedVector2Array()
	var is_rough := alive >= CROWDED
	var step := 2 if is_rough else 1
	for i in range((count - 1) % step, count, step):  # последняя точка — сама кассета
		var way := _trail[mini(i + 1, count - 1)] - _trail[maxi(i - 1, 0)]
		var loose := float(count - 1 - i) / count  # чем дальше от кассеты, тем шире болтается
		var wave := way.normalized().orthogonal() * sin(i * 0.95 + spin * 0.35) * 15.0 * loose
		line.append((_trail[i] - position) / scale.x + wave)
	var bag := FxKit.new_bag()
	var glint := Color("fff44f") if source == "player" else Color("00f0ff")
	for layer in 2 if is_rough else 3:
		var half := PackedFloat32Array()
		var tints := PackedColorArray()
		for i in line.size():
			var k := float(i) / line.size()
			half.append([5.5, 3.0, 0.8][layer] * (0.35 + 0.65 * k) * grown)
			var tint: Color = glint if layer == 1 and i % 3 == 0 else [INK, TAPE, Color("ffb48a")][layer]
			tints.append(Color(tint, minf(k * 2.5, 1.0)))
		FxKit.band(bag, line, half, tints)
	FxKit.flush_bands(self, bag)
