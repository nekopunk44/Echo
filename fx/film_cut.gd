extends CanvasLayer
## «Заново»: рука Цензора отрезает от рвущейся ленты обгоревший конец, лента срывается назад — мимо летят кадры
## снятых дублей, счётчик бежит к нулю — и тормозит на первом кадре. Камера ныряет в него, а там уже новый забег.
## Начинается с того же места, где лента висела на экране смерти (torn_film.gd). Касание пропускает перемотку.

signal covered  # экран белый: пора подменить картинку под ним

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const TornFilm := preload("res://ui/torn_film.gd")
const FILM := "res://assets/menu/props/death_film.webp"
const ARM := "res://assets/cut/censor_arm_%d.webp"  # от раскрытых ножниц до сомкнутых: пальцы едут вместе с кольцами
const ARM_COUNT := 7

const SETTLE := 0.30  # лента отъезжает, рука подъезжает
const OPEN_AT := 0.06
const CLOSE_AT := 0.34
const CUT_AT := 0.42
const LEAVE_AT := 0.52
const LEAVE_TIME := 0.24
const RUN_AT := 0.56  # лента пошла назад
const RUN_TIME := 1.05
const DIVE_AT := 1.74
const END := 2.06  # экран белый, под ним начинается новый забег
const REVEAL := 0.35
const SKIP_AFTER := 0.25  # раньше касание не считается: это ещё то, которым нажали «Заново»

const CUT_SCALE := 0.80  # пока режут, лента чуть меньше и левее: справа видна рука
const CUT_ASIDE := -98.0
const RUN_SCALE := 0.95  # на перемотке — почти во всю ширину экрана
const DIVE_SCALE := 3.4
const PITCH := 660.0
const CUT_Y := -118.0  # разрез выше обгоревшего края
const ARM_PIVOT := Vector2(564.0, 245.0)  # винт ножниц в кадрах руки (px исходника)
const ARM_SCALE := 0.76
const ARM_X := 208.0  # винт правее середины ленты: лезвия накрывают её целиком
const FRAMES_PER_TAKE := 3
const FRAMES_MIN := 7
const FRAMES_MAX := 18
const SHOT_SHARE := 0.6  # какая доля ширины экрана попадает на снимок дубля
const SHOT_W := 240
const SHOTS_MAX := 30  # в бесконечном режиме дублей сколько угодно, память — нет
const PORTRAIT_SHARE := 0.38  # какую долю ширины экрана занимает крупный кадр
const ASPECT := 628.0 / 480.0  # как у окна кадра (WINDOW в torn_film.gd)
const NIGHT := Color("0b0416")
const INK := Color("120a26")
const CREAM := Color("fff4e0")
const LINE := Color("cdb48c")
const BLANK := Color("6b3a4c")

var root: Control
var portrait: Texture2D  # мир в миг смерти: последний кадр ленты
var shots: Array = []  # по снимку с каждого снятого дубля: они мелькают при перемотке
var _t := -1.0
var _take := 1
var _seconds := 0.0
var _frames := FRAMES_MIN
var _is_cut := false
var _is_running := false
var _is_covered := false
var _start := Vector2.ZERO
var _sparks: Array = []
var _film: Texture2D
var _arm: Array = []  # кадры руки: в памяти, только пока идёт показ
var _torn := TornFilm.new()  # только ради формы разрыва, на экран не выводится


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 11
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	root.visible = false
	root.draw.connect(_draw)
	root.gui_input.connect(_on_input)
	add_child(root)


func _exit_tree() -> void:
	_torn.free()


func new_run() -> void:
	shots.clear()


## take — на каком дубле оборвалось, seconds — сколько шёл забег: столько счётчик и отмотает.
func play(take: int, seconds: float) -> void:
	_take = take
	_seconds = seconds
	_frames = clampi(take * FRAMES_PER_TAKE, FRAMES_MIN, FRAMES_MAX)
	_film = load(FILM)
	_arm.clear()
	for i in ARM_COUNT:
		_arm.append(load(ARM % i))
	_t = 0.0
	_is_cut = false
	_is_running = false
	_is_covered = false
	_sparks = FxKit.spray(16, 90.0, 240.0)
	var spare := maxf(0.0, root.size.y - 1280.0)
	_start = Vector2(root.size.x / 2.0, 556.0 + spare * 0.68)  # как на экране смерти (rewind_ui.gd)
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	root.visible = true
	root.queue_redraw()
	Sound.play("clap")


## Мир в миг смерти (main зовёт из player_died). Без экрана (дымовой прогон) снимать нечего.
func snapshot() -> void:
	if DisplayServer.get_name() == "headless":  # видеосервер без экрана путается, если картинки грузит поток
		return
	for i in ARM_COUNT:  # пока игрок смотрит на экран смерти, рука успеет загрузиться
		ResourceLoader.load_threaded_request(ARM % i)
	portrait = _shoot(PORTRAIT_SHARE, 0)


## Снимок на память о снятом дубле: под хлопушкой, поэтому заминки от него не видно.
func remember_take() -> void:
	if shots.size() >= SHOTS_MAX:
		return
	var shot := _shoot(SHOT_SHARE, SHOT_W)
	if shot != null:
		shots.append(shot)


func _shoot(share: float, width: int) -> Texture2D:
	if DisplayServer.get_name() == "headless":
		return null
	var image := get_viewport().get_texture().get_image()
	if image == null or image.is_empty():
		return null
	var w := int(image.get_width() * share)
	var h := mini(int(w * ASPECT), image.get_height())
	var corner := Vector2i((image.get_width() - w) / 2, (image.get_height() - h) / 2)
	var part := image.get_region(Rect2i(corner, Vector2i(w, h)))
	if width > 0:
		part.resize(width, int(width * ASPECT), Image.INTERPOLATE_BILINEAR)
	return ImageTexture.create_from_image(part)


func is_playing() -> bool:
	return _t >= 0.0


func stop() -> void:
	_t = -1.0
	root.visible = false
	_film = null
	_arm = []


func _on_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click != null and click.pressed and _t > SKIP_AFTER and _t < DIVE_AT:
		_is_cut = true
		_is_running = true
		_t = DIVE_AT


func _process(delta: float) -> void:
	if _t < 0.0:
		return
	_t += minf(delta, 0.05)
	if not _is_cut and _t >= CUT_AT:
		_is_cut = true
		Sound.play("snip")
		Settings.buzz(40)
	if not _is_running and _t >= RUN_AT:
		_is_running = true
		Sound.play("rewind")
	if not _is_covered and _t >= END:
		_is_covered = true
		root.mouse_filter = Control.MOUSE_FILTER_IGNORE  # забег уже идёт: касания — игре
		Sound.play("start")
		covered.emit()
	if _t >= END + REVEAL:
		stop()
		return
	root.queue_redraw()


func _draw() -> void:
	var s := root.size
	if _t >= END:
		var left := 1.0 - clampf((_t - END) / REVEAL, 0.0, 1.0)
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(1.0, 0.98, 0.92, left * left))
		return
	root.draw_rect(Rect2(Vector2.ZERO, s), NIGHT)
	var settle := smoothstep(0.0, SETTLE, _t)
	var dive := clampf((_t - DIVE_AT) / (END - DIVE_AT), 0.0, 1.0)
	var run := smoothstep(RUN_AT, RUN_AT + 0.24, _t)
	var grown := lerpf(lerpf(1.0, CUT_SCALE, settle), RUN_SCALE, run)
	grown += (DIVE_SCALE - RUN_SCALE) * dive * dive * dive
	var middle := _start.lerp(s / 2.0 + Vector2(CUT_ASIDE, 0), settle) - Vector2(CUT_ASIDE * run, 0)
	var hold := Transform2D(-0.035 * (1.0 - settle), Vector2.ONE * grown, 0.0, middle)
	FxKit.glow(root, middle, s.y * 0.55, Color(1.0, 0.72, 0.42, 0.20))
	if _t < RUN_AT:
		_draw_torn(hold, settle)
	else:
		_draw_run(hold)
	root.draw_set_transform_matrix(Transform2D.IDENTITY)
	if _t < LEAVE_AT + LEAVE_TIME:
		_draw_arm(s, middle + Vector2(0, CUT_Y * CUT_SCALE))
	_draw_snap(middle + Vector2(0, CUT_Y * CUT_SCALE))
	if _t >= RUN_AT and dive <= 0.0:
		_draw_counter(s)
	if dive > 0.4:
		root.draw_rect(Rect2(Vector2.ZERO, s), Color(1.0, 0.98, 0.92, smoothstep(0.4, 1.0, dive)))


# ---------------------------------------------------------------- разрез


## Нижняя половина падает сразу, обгоревший край верхней — после щелчка.
func _draw_torn(hold: Transform2D, settle: float) -> void:
	var fall := clampf(_t / 0.5, 0.0, 1.0)
	var lower := TornFilm.half_place(1.0, hold, 1.0)
	_draw_part(_torn.halves[1], _dropped(lower, fall, 0.35), Rect2(-400, -200, 800, 1400))
	var upper := TornFilm.half_place(-1.0, hold, 1.0 - settle)
	_draw_part(_torn.halves[0], upper, Rect2(-400, -1200, 800, 1200 + CUT_Y))
	for i in range(2, 6):  # половина кончается за краем экрана смерти, а здесь лента мельче — продолжить её вверх
		var middle := Vector2(0, -i * PITCH)
		_draw_shot(Rect2(middle + TornFilm.WINDOW.position, TornFilm.WINDOW.size), portrait, 1.0)
		var tile := Vector2(TornFilm.FILM_W, PITCH)
		root.draw_texture_rect(_film, Rect2(middle - tile / 2.0, tile), false)
	var off := clampf((_t - CUT_AT) / 0.34, 0.0, 1.0)
	_draw_part(_torn.halves[0], _dropped(upper, off, -0.7), Rect2(-400, CUT_Y, 800, 400))


func _dropped(place: Transform2D, k: float, turn: float) -> Transform2D:
	var down := Transform2D(0.0, Vector2(turn * 160.0 * k, 1500.0 * k * k))
	return down * place * Transform2D(turn * k, Vector2.ZERO)


## Кусок половины ленты, попавший в прямоугольник only.
func _draw_part(half: Dictionary, place: Transform2D, only: Rect2) -> void:
	root.draw_set_transform_matrix(place)
	var corners := PackedVector2Array(
		[only.position, Vector2(only.end.x, only.position.y), only.end, Vector2(only.position.x, only.end.y)]
	)
	for piece: Array in half["pieces"]:
		var area: Rect2 = piece[3]
		for part: PackedVector2Array in Geometry2D.intersect_polygons(piece[0], corners):
			var spots := PackedVector2Array()
			for point: Vector2 in part:
				spots.append((point - area.position) / area.size)
			if piece[2] == "film":
				root.draw_colored_polygon(part, Color.WHITE, spots, _film)
			elif piece[2] == "photo" and portrait != null:
				root.draw_colored_polygon(part, Color.WHITE, spots, portrait)
			else:
				root.draw_colored_polygon(part, BLANK)
	if only.has_point(Vector2(0, -20)) or half["way"] > 0.0:  # обгоревший край ещё тлеет
		var edge: PackedVector2Array = half["edge"]
		root.draw_polyline(edge, Color("1c0a10"), 18.0)
		root.draw_polyline(edge, Color("ff8a2a"), 7.0)
		root.draw_polyline(edge, Color(1.0, 0.93, 0.62), 3.0)


## Насколько раскрыты ножницы, 0..1: рука раскрывает их на подъезде, медлит, щёлкает, и они чуть отскакивают.
func _gape() -> float:
	if _t < CLOSE_AT:
		return smoothstep(OPEN_AT, OPEN_AT + 0.18, _t) - 0.08 * smoothstep(CLOSE_AT - 0.08, CLOSE_AT, _t)
	if _t < CUT_AT:
		var k := (_t - CLOSE_AT) / (CUT_AT - CLOSE_AT)
		return 0.92 * (1.0 - k * k)
	var since := _t - CUT_AT
	return 0.34 * smoothstep(0.05, 0.13, since) * (1.0 - smoothstep(0.16, 0.30, since))


## Рука в белом рукаве: подъехала, раскрыла ножницы, щёлкнула и отдёрнулась.
func _draw_arm(s: Vector2, cut: Vector2) -> void:
	var frame := clampi(roundi((1.0 - _gape()) * (ARM_COUNT - 1)), 0, ARM_COUNT - 1)
	var come := 1.0 - _back_out(clampf(_t / SETTLE, 0.0, 1.0))
	var leave := clampf((_t - LEAVE_AT) / LEAVE_TIME, 0.0, 1.0)
	var shift := (s.x * 0.5 + 460.0) * come + (s.x * 0.5 + 560.0) * leave * leave
	# Замах: перед щелчком рука приподнимает ножницы и подаётся вперёд.
	var wind := smoothstep(0.20, CLOSE_AT, _t) * (1.0 - smoothstep(CLOSE_AT, CUT_AT, _t))
	shift += 20.0 * wind
	var tilt := -0.05 * wind + 0.12 * come
	if _is_cut:  # отдача от щелчка
		var k := clampf((_t - CUT_AT) / 0.18, 0.0, 1.0)
		shift -= 22.0 * sin(k * PI)
		tilt += 0.07 * sin(k * PI)
	root.draw_set_transform(cut + Vector2(ARM_X + shift, 0), tilt, Vector2.ONE * ARM_SCALE)
	root.draw_texture(_arm[frame], -ARM_PIVOT)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_snap(at: Vector2) -> void:
	if not _is_cut or _t > CUT_AT + 0.35:
		return
	var k := clampf((_t - CUT_AT) / 0.35, 0.0, 1.0)
	if k < 0.25:
		root.draw_rect(Rect2(Vector2.ZERO, root.size), Color(1, 1, 1, 0.35 * (1.0 - k / 0.25)))
	FxKit.glow(root, at, 60.0 + 180.0 * (1.0 - k), Color(Art.YELLOW, 0.7 * (1.0 - k)))
	root.draw_set_transform(at, 0.0, Vector2.ONE)
	FxKit.streaks(root, _sparks, k, Art.YELLOW, 5.0)
	root.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


# ---------------------------------------------------------------- перемотка


## Сколько ленты отмотано, 0..1: рывок, разгон, мягкий тормоз с маленьким перелётом.
func _wound() -> float:
	var u := clampf((_t - RUN_AT) / RUN_TIME, 0.0, 1.0)
	var eased := u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
	return eased + 0.006 * sin(clampf((u - 0.86) / 0.14, 0.0, 1.0) * PI)


func _draw_run(hold: Transform2D) -> void:
	var scroll := _wound() * _frames * PITCH
	var u := clampf((_t - RUN_AT) / RUN_TIME, 0.0, 1.0)
	var speed := 30.0 * u * u * (1.0 - u) * (1.0 - u) / 1.875  # 0 на месте, 1 на полном ходу
	var shake := Vector2(sin(_t * 91.0) * 5.0, 0) * speed
	var place := hold * Transform2D(0.0, shake)
	# На ходу каждый кадр тянет за собой бледные копии — глаз видит полосы, а не мигание.
	var tail := 1 + roundi(3.0 * speed)
	for copy in range(tail - 1, -1, -1):
		var clear := 1.0 if copy == 0 else 0.30 / copy
		_draw_tiles(place, scroll - copy * 120.0 * speed, clear)
	root.draw_set_transform_matrix(place)
	if speed > 0.05:
		for i in 9:
			var x := -270.0 + 67.0 * i + 14.0 * sin(i * 5.1)
			var y := fposmod(_t * 5200.0 + i * 611.0, 3000.0) - 1500.0
			root.draw_line(
				Vector2(x, y), Vector2(x, y + 620.0), Color(1, 0.96, 0.86, 0.30 * speed), 3.0 + 3.0 * (i % 3)
			)


func _draw_tiles(place: Transform2D, scroll: float, clear: float) -> void:
	root.draw_set_transform_matrix(place)
	var reach := root.size.y / 2.0 / place.get_scale().y + PITCH
	var first := floori((-reach - scroll) / PITCH)
	for i in range(first, 1):
		var y := i * PITCH + scroll
		if y > reach:
			break
		var window := Rect2(TornFilm.WINDOW.position + Vector2(0, y), TornFilm.WINDOW.size)
		var tile := Rect2(-TornFilm.FILM_W / 2.0, y - PITCH / 2.0, TornFilm.FILM_W, PITCH)
		if i == 0:  # от последнего кадра остался кусок выше разреза
			var share := (CUT_Y + PITCH / 2.0) / PITCH
			var inner := (CUT_Y - TornFilm.WINDOW.position.y) / TornFilm.WINDOW.size.y
			_draw_shot(Rect2(window.position, Vector2(window.size.x, window.size.y * inner)), portrait, clear, inner)
			var size := _film.get_size()
			root.draw_texture_rect_region(
				_film,
				Rect2(tile.position, Vector2(tile.size.x, tile.size.y * share)),
				Rect2(0, 0, size.x, size.y * share),
				Color(1, 1, 1, clear)
			)
			continue
		if -i < _frames:
			_draw_shot(window, _shot_at(-i), clear)
		elif -i == _frames:
			_draw_first(window, clear)
		else:
			root.draw_rect(window, Color(BLANK, clear))
		root.draw_texture_rect(_film, tile, false, Color(1, 1, 1, clear))


## Кадр номер n от конца: снимок того дубля, на который он приходится.
func _shot_at(n: int) -> Texture2D:
	var take := _take - 1 - int(float(n) * _take / _frames)
	if take >= 0 and take < shots.size():
		return shots[take]
	return portrait


func _draw_shot(area: Rect2, shot: Texture2D, clear: float, share: float = 1.0) -> void:
	if shot == null:
		root.draw_rect(area, Color(BLANK, clear))
		return
	var size := shot.get_size()
	root.draw_texture_rect_region(shot, area, Rect2(0, 0, size.x, size.y * share), Color(1, 1, 1, clear))


## Первый кадр: ракорд с цифрой 1, стрелка обегает круг, пока лента встаёт.
func _draw_first(area: Rect2, clear: float) -> void:
	var c := area.get_center()
	root.draw_rect(area, Color(CREAM, clear))
	root.draw_rect(Rect2(area.position.x, c.y - 2, area.size.x, 4), Color(LINE, clear))
	root.draw_rect(Rect2(c.x - 2, area.position.y, 4, area.size.y), Color(LINE, clear))
	var turn := clampf((_t - RUN_AT - RUN_TIME * 0.8) / (DIVE_AT - RUN_AT - RUN_TIME * 0.8), 0.0, 1.0)
	if turn > 0.03 and turn < 0.99:
		var wedge := PackedVector2Array([c])
		for i in 33:
			wedge.append(c + Vector2.from_angle(-PI / 2.0 + TAU * turn * i / 32.0) * 188.0)
		root.draw_colored_polygon(wedge, Color("e8a51e", 0.55 * clear))
	for radius: float in [188.0, 160.0]:
		root.draw_arc(c, radius, 0.0, TAU, 72, Color(INK, clear), 7.0, true)
	root.draw_string(
		Art.BOLD_FONT, c + Vector2(-150, 82), "1", HORIZONTAL_ALIGNMENT_CENTER, 300, 230, Color(INK, clear)
	)
	root.draw_string(
		Art.BOLD_FONT, c + Vector2(-240, 268), "ДУБЛЬ", HORIZONTAL_ALIGNMENT_CENTER, 480, 60, Color(INK, clear)
	)


## Счётчик магнитофона бежит к нулю.
func _draw_counter(s: Vector2) -> void:
	var left := ceili(_seconds * (1.0 - clampf(_wound(), 0.0, 1.0)))
	var line := "%02d:%02d" % [int(left / 60.0), left % 60]
	var base := Vector2(s.x / 2.0 - 70.0, s.y * 0.5 - 500.0)
	root.draw_rect(Rect2(base + Vector2(-156, -62), Vector2(396, 84)), Color("ff2e88"))
	root.draw_rect(Rect2(base + Vector2(-151, -57), Vector2(386, 74)), INK)
	for shift: float in [-128.0, -92.0]:
		var tip := base + Vector2(shift, -20)
		root.draw_colored_polygon(
			PackedVector2Array([tip, tip + Vector2(32, -20), tip + Vector2(32, 20)]), Color("6af4ff")
		)
	root.draw_string_outline(Art.OSD_FONT, base, line, HORIZONTAL_ALIGNMENT_LEFT, -1, 44, 12, INK)
	root.draw_string(Art.OSD_FONT, base, line, HORIZONTAL_ALIGNMENT_LEFT, -1, 44, Color("6af4ff"))


## Выход с перелётом: рука подъезжает с разгону и тормозит.
static func _back_out(x: float) -> float:
	var c := 1.6
	return 1.0 + (c + 1.0) * pow(x - 1.0, 3.0) + c * pow(x - 1.0, 2.0)
