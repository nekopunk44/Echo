extends CanvasLayer
## Конец дубля как на съёмочной площадке (слой 12, над HUD). Время дубля вышло — сверху падает хлопушка
## с номером дубля, щёлкает и уезжает, пока осколки летят к герою. Потом перемотка: по экрану сверху вниз
## проносится плёнка, в её кадрах — номер следующего дубля, и за ней начинается новый дубль.
## Без надписей поверх боя: всё, что надо знать, написано на хлопушке и на кадрах плёнки.

const Art := preload("res://core/art.gd")
const Logo := preload("res://fx/logo_art.gd")

const CLAP_TIME := 1.7
const CLAP_DROP := 0.22
const CLAP_AT := 0.4  # с начала: планка закрывается
const CLAP_LEAVE := 1.25
const WIPE_TIME := 1.0
const FRAME_H := 300.0  # кадр плёнки
const STRIP_W := 560.0
const LILAC := Color("b69cff")

var root: Control
var _clap := -1.0  # с начала хлопушки; меньше нуля — хлопушки нет
var _clap_take := 1
var _wipe := -1.0
var _wipe_take := 2
var _clapped := false


func _ready() -> void:
	layer = 12
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.draw.connect(_draw)
	add_child(root)


## Время дубля вышло: хлопушка с номером снятого дубля.
func clap(take: int) -> void:
	_clap = 0.0
	_clap_take = take
	_clapped = false


## Перемотка к следующему дублю: плёнка с его номером проносится по экрану.
func wipe(next_take: int) -> void:
	_wipe = 0.0
	_wipe_take = next_take


## Хлопушка или плёнка перемотки ещё на экране: выбор плёнки подождёт, иначе пауза заморозит их
## поверх карточек.
func busy() -> bool:
	return _clap >= 0.0 or _wipe >= 0.0


func clear() -> void:
	_clap = -1.0
	_wipe = -1.0
	root.queue_redraw()


func _process(delta: float) -> void:
	if _clap < 0.0 and _wipe < 0.0:
		return
	if _clap >= 0.0:
		_clap += delta
		if not _clapped and _clap >= CLAP_AT:
			_clapped = true
			Sound.play("clap")
		if _clap > CLAP_TIME:
			_clap = -1.0
	if _wipe >= 0.0:
		_wipe += delta
		if _wipe > WIPE_TIME:
			_wipe = -1.0
	root.queue_redraw()


func _draw() -> void:
	if _clap >= 0.0:
		_draw_clap()
	if _wipe >= 0.0:
		_draw_wipe()


func _draw_clap() -> void:
	var drop := clampf(_clap / CLAP_DROP, 0.0, 1.0)
	var leave := clampf((_clap - CLAP_LEAVE) / (CLAP_TIME - CLAP_LEAVE), 0.0, 1.0)
	var rest := root.size.y * 0.3
	var y := lerpf(-300.0, rest, 1.0 - pow(1.0 - drop, 3.0)) - leave * leave * (rest + 400.0)
	var open := 0.0 if _clap >= CLAP_AT else lerpf(-0.6, -0.4, _clap / CLAP_AT)
	var tilt := 0.06 * sin(_clap * 9.0) * (1.0 - drop)
	var lines := ["ECHO", "ДУБЛЬ %02d" % _clap_take, "СНЯТО"]
	Logo.clapperboard(root, Vector2.ZERO, open, lines, 1.0 - leave, Transform2D(tilt, Vector2(360, y)))
	if _clapped and _clap < CLAP_AT + 0.14:  # щелчок: вспышка у шарнира
		var k := (_clap - CLAP_AT) / 0.14
		root.draw_circle(Vector2(170, y - 6), 70.0 * (1.0 - k), Color(Art.YELLOW, 0.8 * (1.0 - k)))


## Плёнка сверху вниз: сначала закрывает экран, потом уходит вниз и открывает новый дубль.
func _draw_wipe() -> void:
	var h := root.size.y
	var k := _wipe / WIPE_TIME
	var length := FRAME_H * 8.0  # длиннее любого экрана: в середине пути закрывает его целиком
	var top := -length + (h + length) * (k * k * (3.0 - 2.0 * k))  # плавный разгон и торможение
	var x0 := (720.0 - STRIP_W) / 2.0
	root.draw_rect(Rect2(x0, top, STRIP_W, length), Color(0.03, 0.02, 0.05, 0.97))
	var y := top
	var osd: Font = Art.OSD_FONT
	var digits := "%02d" % _wipe_take
	var dw := osd.get_string_size(digits, HORIZONTAL_ALIGNMENT_LEFT, -1, 120).x
	while y < top + length:
		var frame := Rect2(x0 + 56, y + 16, STRIP_W - 112, FRAME_H - 32)
		root.draw_rect(frame, Color(LILAC, 0.12))
		root.draw_rect(frame, Color(LILAC, 0.5), false, 3.0)
		root.draw_string(
			osd,
			Vector2(360 - dw / 2.0, frame.get_center().y + 50),
			digits,
			HORIZONTAL_ALIGNMENT_LEFT,
			-1,
			120,
			Art.WHITE
		)
		for side in 2:  # перфорация по краям
			var hx := x0 + 14 if side == 0 else x0 + STRIP_W - 38
			var hy := y + 10.0
			while hy < y + FRAME_H - 20:
				root.draw_rect(Rect2(hx, hy, 24, 30), Color(LILAC, 0.45))
				hy += 50.0
		y += FRAME_H
	root.draw_rect(Rect2(0, top, x0, length), Color(0, 0, 0, 0.6))
	root.draw_rect(Rect2(x0 + STRIP_W, top, x0, length), Color(0, 0, 0, 0.6))
