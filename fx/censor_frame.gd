extends Node2D
## Цензура кадра: время дубля вышло, а Цензор жив — он вырезает кадр. Вокруг места, где героя застал конец
## дубля, со всех сторон стоят чёрные цензурные полосы с мозаикой по краю; каждые STEP_EVERY с рамка рывком
## сжимается, а перед рывком мигает контур следующей. Выйти за рамку — погибнуть. Цензор входит в кадр
## и остаётся в нём: бегать от него негде, приходится драться.
## Размер рамки считается от времени дубля, поэтому откат возвращает и её: старое место героя всегда внутри.
## Полосы лежат в мире (не на экране): камера идёт за героем, а рамка стоит на месте.

const Art := preload("res://core/art.gd")

const STEP_EVERY := 4.0
const STEP_TIME := 0.45  # рывок рамки к следующему размеру
const WARN_TIME := 1.4  # за столько до рывка виден контур следующей рамки: успеть отойти от края
const STEPS := 6
const START := Vector2(720, 1280)  # рамка начинается с размера кадра — полосы сразу видны у краёв экрана
const FINISH := Vector2(260, 380)  # меньше не сжимается: Цензору и герою остаётся пятачок
const BOSS_ENTER := Vector2(0, -400)  # где Цензор входит в кадр, если был за ним: выше героя, но под шапкой
const BOSS_INSET := Vector2(70, 90)  # Цензор стоит в кадре целиком, а не наполовину под полосой
const RETRACT := 0.5  # после гибели Цензора полосы уезжают за кадр
const MOSAIC := 22.0  # клетка мозаики по краю полосы
const FAR := 4000.0  # полосы тянутся далеко за кадр, чтобы тряска камеры не открывала пустоту
const NIGHT := Color("0b0416")

var main
var active := false
var center := Vector2.ZERO
var _t := 0.0  # секунд сверх времени дубля
var _step := 0
var _retract := -1.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	z_index = 40  # поверх врагов и героя: всё, что за рамкой, вырезано
	visible = false


func start(at: Vector2) -> void:
	active = true
	center = at
	_t = 0.0
	_step = 0
	_retract = -1.0
	visible = true
	Sound.play("stamp")
	main.cam.shake(0.4)
	main.vhs.pulse(0.5)
	for e in main.get_tree().get_nodes_in_group("enemies"):
		if e.kind == 6 and not contains(e.position):
			e.position = center + BOSS_ENTER
			main.spawn_burst(e.position, Art.PINK)


## Цензор повержен или дубль отмотан назад: полосы уезжают.
func stop() -> void:
	if active:
		active = false
		_retract = 0.0


## Сразу убрать (новый забег, выход в меню).
func clear() -> void:
	active = false
	_retract = -1.0
	visible = false


func contains(pos: Vector2) -> bool:
	return _rect(size_now()).has_point(pos)


func size_now() -> Vector2:
	var step := floorf(_t / STEP_EVERY)
	if step < 1.0:
		return START
	return _size_of(step - 1.0 + smoothstep(0.0, STEP_TIME, _t - step * STEP_EVERY))


## Размер рамки после steps рывков.
func _size_of(steps: float) -> Vector2:
	return START.lerp(FINISH, clampf(steps / STEPS, 0.0, 1.0))


func _rect(s: Vector2) -> Rect2:
	return Rect2(center - s / 2.0, s)


func _physics_process(delta: float) -> void:
	if _retract >= 0.0:
		_retract += delta
		if _retract >= RETRACT:
			clear()
		queue_redraw()
		return
	if not active or not main.is_playing():
		return
	_t = main.take_time - main.ROUND_TIME
	if _t < 0.0:  # откат вернул героя в само время дубля
		_t = 0.0
		stop()
		return
	var step := mini(int(_t / STEP_EVERY), STEPS)
	if step > _step:
		Sound.play("stamp")
		main.cam.shake(0.25)
	_step = step
	_hold_boss()
	if not contains(main.player.position):
		main.player_died()
	queue_redraw()


## Цензор не выходит из кадра, даже когда его отбросило или рамка сжалась.
func _hold_boss() -> void:
	var half := size_now() / 2.0 - BOSS_INSET
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.kind == 6 and not e.dead:
			e.position = e.position.clamp(center - half, center + half)


func _draw() -> void:
	var s := size_now()
	if _retract >= 0.0:  # уезжают: рамка быстро раздвигается за край кадра
		var k := _retract / RETRACT
		s = s.lerp(START * 1.6, k * k)
	var r := _rect(s)
	draw_rect(Rect2(r.position.x - FAR, r.position.y - FAR, s.x + FAR * 2.0, FAR), NIGHT)
	draw_rect(Rect2(r.position.x - FAR, r.end.y, s.x + FAR * 2.0, FAR), NIGHT)
	draw_rect(Rect2(r.position.x - FAR, r.position.y, FAR, s.y), NIGHT)
	draw_rect(Rect2(r.end.x, r.position.y, FAR, s.y), NIGHT)
	_draw_mosaic(r)
	draw_rect(r, Color(Art.PINK, 0.55 + 0.45 * sin(_t * 9.0)), false, 4.0)
	if active:
		_draw_next()


## Контур следующей рамки перед рывком: всё между ним и краем вот-вот вырежут.
func _draw_next() -> void:
	var left := STEP_EVERY - fmod(_t, STEP_EVERY)
	if left > WARN_TIME or _step >= STEPS:
		return
	var k := 1.0 - left / WARN_TIME
	var now := _rect(size_now())
	var next := _rect(_size_of(_step + 1.0))
	var fill := Color(Art.PINK, 0.05 + 0.17 * k)
	draw_rect(Rect2(now.position, Vector2(now.size.x, next.position.y - now.position.y)), fill)
	draw_rect(Rect2(now.position.x, next.end.y, now.size.x, now.end.y - next.end.y), fill)
	draw_rect(Rect2(now.position.x, next.position.y, next.position.x - now.position.x, next.size.y), fill)
	draw_rect(Rect2(next.end.x, next.position.y, now.end.x - next.end.x, next.size.y), fill)
	draw_rect(next, Color(Art.PINK, 0.35 + 0.5 * k), false, 3.0)


## Мозаика цензуры по внутреннему краю полос: клетки мерцают с частотой кадров плёнки.
func _draw_mosaic(r: Rect2) -> void:
	_rng.seed = int(_t * 12.0)
	var x := r.position.x - MOSAIC
	while x < r.end.x + MOSAIC:
		_cell(Vector2(x, r.position.y - MOSAIC))
		_cell(Vector2(x, r.end.y))
		x += MOSAIC
	var y := r.position.y
	while y < r.end.y:
		_cell(Vector2(r.position.x - MOSAIC, y))
		_cell(Vector2(r.end.x, y))
		y += MOSAIC


func _cell(at: Vector2) -> void:
	var v := _rng.randf()
	var col := Color(0.18, 0.08, 0.28) if v < 0.5 else (Color(0.42, 0.2, 0.55) if v < 0.85 else Color(Art.PINK, 0.7))
	draw_rect(Rect2(at, Vector2.ONE * (MOSAIC - 2.0)), col)
