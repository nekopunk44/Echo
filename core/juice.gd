extends Camera2D
## Камера и ход времени: слежение за героем по бесконечной карте, тряска, хитстоп, замедление «Фокуса»
## и наезд при смерти. Engine.time_scale меняется только здесь, чтобы эффекты не спорили друг с другом.

const MAX_SHAKE := 22.0  # смещение в px при trauma = 1
const SHAKE_DECAY := 1.8  # trauma в секунду реального времени
const HITSTOP_SCALE := 0.05
const VIEW := Vector2(720, 1280)  # кадр игры
const BASE_ZOOM := 1.25  # герой и враги крупнее: на телефоне их видно, а кадр ещё вмещает толпу
const FOLLOW := 9.0  # как быстро камера догоняет героя: чуть мягче мгновенного, но без отставания в толпе
const ZOOM_SPEED := 2.6
const BUZZ_MS := 200.0  # вибрация при amount = 1: смерть Цензора; удар по броне выходит в 100 мс

var trauma := 0.0
var focus_scale := 1.0  # скорость мира, которую просит «Фокус» или такт смерти
var target: Node2D  # за кем идёт камера
var _hitstop_left := 0.0
var _zoom_goal := 1.0


func _ready() -> void:
	anchor_mode = Camera2D.ANCHOR_MODE_DRAG_CENTER
	position = VIEW / 2.0
	make_current()


## Новый дубль: камера сразу над героем, без проезда через всю карту, и без наезда.
func follow(node: Node2D) -> void:
	target = node
	_zoom_goal = 1.0
	zoom = Vector2.ONE * BASE_ZOOM
	position = _goal()


## Крупный план сразу, без проезда: сцена начинается, пока экран закрыт порталом.
func close_up(node: Node2D, amount: float) -> void:
	target = node
	_zoom_goal = amount
	zoom = Vector2.ONE * BASE_ZOOM * amount
	position = node.global_position


## Плавный наезд (amount > 1) или возврат к обычному кадру.
func zoom_to(amount: float) -> void:
	_zoom_goal = amount


## Тряска копится: несколько ударов подряд трясут сильнее одного.
## Трясут только крупные события, поэтому здесь же и вибрация телефона; обе выключаются в настройках по отдельности.
func shake(amount: float) -> void:
	Settings.buzz(int(amount * BUZZ_MS))
	if Settings.shake:
		trauma = minf(1.0, trauma + amount)


## Мир почти замирает на seconds реального времени.
func hitstop(seconds: float) -> void:
	_hitstop_left = maxf(_hitstop_left, seconds)


## Пауза, меню, новый дубль: время снова идёт как обычно.
func reset() -> void:
	trauma = 0.0
	focus_scale = 1.0
	_hitstop_left = 0.0
	offset = Vector2.ZERO
	Engine.time_scale = 1.0


func _process(delta: float) -> void:
	var real := delta / maxf(Engine.time_scale, 0.01)
	_hitstop_left = maxf(0.0, _hitstop_left - real)
	Engine.time_scale = focus_scale * (HITSTOP_SCALE if _hitstop_left > 0.0 else 1.0)
	Sound.tape_speed = focus_scale  # музыка тянется вместе с миром, хитстоп её не дёргает
	trauma = maxf(0.0, trauma - SHAKE_DECAY * real)
	var k := trauma * trauma * MAX_SHAKE
	offset = Vector2(randf_range(-k, k), randf_range(-k, k))
	# По реальному времени: в «Фокусе» и на хитстопе камера не должна отставать от героя.
	zoom = zoom.lerp(Vector2.ONE * BASE_ZOOM * _zoom_goal, 1.0 - exp(-real * ZOOM_SPEED))
	if is_instance_valid(target):
		position = position.lerp(_goal(), 1.0 - exp(-real * FOLLOW))


## Центр кадра над героем: у карты нет краёв, упираться не во что.
func _goal() -> Vector2:
	return target.global_position if is_instance_valid(target) else position
