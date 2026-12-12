extends CanvasLayer
## Экран «ВИДЕОПРОКАТ»: выбор кассеты для забега. На полке стоят коробки с афишами, их листают пальцем: средняя — та,
## что пойдёт в забег. Внизу видеодвойка (shelf_tv.gd): на экране трейлер кассеты, кнопка пуска вставляет её.
## Коробка, на которой ещё не снято ни дубля, стоит без афиши. Последняя в ряду — случайная кассета.
## Открывается из главного меню поверх него (слой 25, меню 20, реклама 30).

signal closed

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const CassettesScript := preload("res://core/cassettes.gd")
const Box := preload("res://ui/shelf_box.gd")
const InsertScript := preload("res://ui/shelf_insert.gd")
const CutScript := preload("res://ui/shelf_cut.gd")
const TvScript := preload("res://ui/shelf_tv.gd")

const PLACE := "res://assets/covers/%s.webp"
const RANDOM_COLOR := Color("ffd23a")
const PLATE := Color("1f0f3a")
const FLOOR := 838.0  # на этой высоте коробки стоят на доске
const SIDE_STEP := 268.0  # насколько соседняя коробка отстоит от средней
const FAR_STEP := 170.0
const SIDE_SCALE := 0.66
const SLIDE_SPEED := 11.0
const SWIPE := 48.0  # короче — касание, а не листание
const SWIPE_ZONE := Vector2(120.0, 940.0)
const TV_AT := Vector2(10, 944)
const TAG_AT := Vector2(210, 866)
const BOARD_AT := Vector2(0, 822)
const GROW := 0.22  # на сколько коробки крупнее на самом вытянутом телефоне
const SPARE_FULL := 280.0  # лишняя высота, при которой они вырастают до конца

var cassettes  # объект cassettes.gd, передаётся из run_menu до вызова add_child
var root: Control
var details_title: Label  # ценник на рейке полки
var tv: TvScript
var cover_buttons: Array = []  # коробки жанров по порядку cassettes.COVERS
var random_box: Button
var random_button: Button
var back_button: Button
var _frame: Control
var _boxes: Array = []  # все коробки: жанры и случайная
var _tag: Panel
var _wall: TextureRect
var _board: TextureRect
var _insertion: InsertScript  # полёт кассеты из коробки в щель
var _cut: CutScript  # афиша на весь экран: полка сменяется меню под ней
var _down := 0.0  # на вытянутом экране полка и телевизор съезжают к низу, шапка — к верху
var _grown := 1.0
var _head: Control
var _light: Control
var _spot := 0.0  # где сейчас стоит ряд; к _goal подъезжает плавно
var _goal := 0
var _inserting := false
var _press_x := INF
var _was_swipe := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 25
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP  # меню под полкой не ловит случайные касания
	root.visible = false
	add_child(root)
	_wall = _picture(Vector2.ZERO, Vector2.ZERO)
	_wall.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_wall.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(_wall)
	# Вёрстка рассчитана на 1280 по высоте. На вытянутом экране середину растягивает _spread(), фон — на весь экран.
	_frame = Art.frame(root)
	_head = Control.new()
	_head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_shelf()
	_build_header()
	_build_tv()
	_frame.add_child(_head)
	root.resized.connect(_spread)


## Занять всю высоту экрана: шапка вверх, полка с телевизором вниз, коробки крупнее.
func _spread() -> void:
	var spare := maxf(root.size.y - 1280.0, 0.0)
	_down = spare / 2.0
	_grown = 1.0 + GROW * minf(spare / SPARE_FULL, 1.0)
	_head.position.y = -_down
	_board.position = BOARD_AT + Vector2(0, _down)
	_tag.position = TAG_AT + Vector2(0, _down)
	_light.position.y = _down * 0.4
	tv.position = TV_AT + Vector2(0, _down)
	_arrange()


## Открыть полку на той кассете, что выбрана. Картинки большие, поэтому живут в памяти, только пока экран открыт.
func open() -> void:
	_wall.texture = load(PLACE % "wall")
	_board.texture = load(PLACE % "board")
	tv.turn_on()
	for i in _boxes.size():
		_boxes[i].picture = load(PLACE % _cover_id(i))
	_inserting = false
	_insertion.stop()
	_spread()
	root.visible = true
	_goal = cassettes.selected if cassettes != null and cassettes.selected != cassettes.RANDOM else cover_buttons.size()
	_spot = _goal
	refresh()
	_arrange()


## Закрыть полку и уведомить главное меню для обновления подписи на кнопке.
func close() -> void:
	if not root.visible:
		return
	root.visible = false
	_inserting = false
	_insertion.stop()
	tv.turn_off()
	for picture: TextureRect in [_wall, _board]:
		picture.texture = null
	for box in _boxes:
		box.picture = null
	closed.emit()


func is_open() -> bool:
	return root != null and root.visible


## Надписи и коробки по нынешнему состоянию коллекции.
func refresh() -> void:
	if cassettes == null:
		return
	for i in cover_buttons.size():
		var is_seen: bool = cassettes.is_seen(i)
		cover_buttons[i].disabled = not is_seen
		cover_buttons[i].is_locked = not is_seen
		cover_buttons[i].queue_redraw()
	var i := _current()
	var is_random := i == cover_buttons.size()
	var is_ready: bool = is_random or cassettes.is_seen(i)
	var color: Color = RANDOM_COLOR if is_random else CassettesScript.COVERS[i]["color"]
	details_title.text = "СЛУЧАЙНАЯ" if is_random else str(CassettesScript.COVERS[i]["name"]) if is_ready else "???"
	var tag_style := _style(color if is_ready else Color("6b5a8e"), Color("120a26"), 4)
	tag_style.set_corner_radius_all(6)
	_tag.add_theme_stylebox_override("panel", tag_style)
	var stats := {}
	if is_random:  # у случайной — счёт всех кассет вместе
		stats = CassettesScript.EMPTY_STATS.duplicate()
		for k in cover_buttons.size():
			for id: String in ["takes", "censors", "kills"]:
				stats[id] += int(cassettes.stats(k)[id])
	elif is_ready:
		stats = cassettes.stats(i)
	var note := "Жанр выпадет перед забегом" if is_random else str(CassettesScript.COVERS[i]["note"])
	tv.show_tape(_cover_id(i), color, stats, note if is_ready else "Откроется, когда попадёшь в этот жанр")


## Имя афиши у коробки i.
func _cover_id(i: int) -> String:
	return "random" if i == cover_buttons.size() else CassettesScript.COVERS[i]["cover"]


func _process(delta: float) -> void:
	if not is_open():
		return
	if _inserting:
		_follow_insertion()
	elif absf(_spot - _goal) > 0.001:
		_spot = lerpf(_spot, _goal, 1.0 - exp(-SLIDE_SPEED * delta))
		_arrange()


## Коробки по местам: средняя крупная, соседние меньше, дальше и в тени, остальные за краем.
func _arrange() -> void:
	var n := _boxes.size()
	for i in n:
		var off := fposmod(i - _spot + n / 2.0, n) - n / 2.0
		var far := absf(off)
		var box: Box = _boxes[i]
		var near := minf(far, 1.0)
		var x := _grown * signf(off) * (SIDE_STEP * near + FAR_STEP * maxf(0.0, far - 1.0))
		box.scale = _grown * Vector2.ONE * (lerpf(1.0, SIDE_SCALE, near) - 0.12 * maxf(0.0, far - 1.0))
		box.position = Vector2(360.0 + x - Box.SIZE.x / 2.0, FLOOR + _down - Box.SIZE.y - 10.0 * near)
		box.z_index = 8 - roundi(far * 4.0)
		box.visible = far < 1.7
		var light := lerpf(1.0, 0.42, near)
		box.modulate = Color(light, light, lerpf(1.0, 0.55, near), clampf((1.7 - far) * 2.5, 0.0, 1.0))
		box.turned = off
		box.rotation = 0.0


func _current() -> int:
	return posmod(_goal, _boxes.size())


## Подвинуть ряд. Кассета в середине сразу выбрана; у закрытой выбирать нечего — в забег пойдёт прежняя.
func _move_to(goal: int) -> void:
	if _inserting or goal == _goal:
		return
	_goal = goal
	Sound.play("switch")
	var i := _current()
	cassettes.select(cassettes.RANDOM if i == cover_buttons.size() else i)
	refresh()


## К коробке i — в ту сторону, где она ближе.
func _go_to(i: int) -> void:
	var n := _boxes.size()
	_move_to(_goal + posmod(i - _goal + n / 2, n) - n / 2)


func _on_box_pressed(i: int) -> void:
	if cassettes == null or _was_swipe:
		return
	if i == _current():
		cassettes.select(cassettes.RANDOM if i == cover_buttons.size() else i)
		refresh()
	else:
		_go_to(i)


## Вставить кассету: она вылетает из коробки в щель, потом афиша разворачивается на весь экран и закрывает собой полку.
func _insert() -> void:
	if _inserting or tv.play_button.disabled:
		return
	_inserting = true
	_spot = _goal
	_arrange()
	var i := _current()
	var tape: Texture2D = load("res://assets/covers/tape_%s.webp" % _cover_id(i))
	_insertion.play(tape, _boxes[i].color, FLOOR + _down - Box.SIZE.y * _grown, tv.position + TvScript.SLOT)


func _on_tape_loaded() -> void:
	var box: Box = _boxes[_current()]
	_cut.play(box.picture, tv.glass_rect())


## Нажатие во время показа проматывает его.
func _skip() -> void:
	_insertion.stop()
	_cut.stop()
	close()


## Коробка пружинит, когда из неё выскакивает кассета, а магнитофон — когда та встаёт на место.
func _follow_insertion() -> void:
	var box: Box = _boxes[_current()]
	box.scale = _grown * _insertion.box_scale()
	box.rotation = _insertion.box_tilt()
	tv.position = TV_AT + Vector2(0, _down) + _insertion.deck_shake()


func _input(event: InputEvent) -> void:
	if not is_open():
		return
	var button := event as InputEventMouseButton  # касания приходят сюда же: проект превращает их в мышь
	if button != null and button.button_index == MOUSE_BUTTON_LEFT:
		if _inserting:
			if button.pressed:
				_skip()
				get_viewport().set_input_as_handled()
			return
		var at := _frame.get_global_transform().affine_inverse() * button.position
		if button.pressed:
			_was_swipe = false
			_press_x = at.x if at.y > SWIPE_ZONE.x and at.y < SWIPE_ZONE.y + _down else INF
		elif _press_x != INF:
			var way := at.x - _press_x
			_press_x = INF
			if absf(way) > SWIPE:
				_was_swipe = true
				_move_to(_goal - int(signf(way)))
		return
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	match key.keycode:
		KEY_ESCAPE:
			_skip()
		KEY_LEFT, KEY_A:
			_move_to(_goal - 1)
		KEY_RIGHT, KEY_D:
			_move_to(_goal + 1)
		KEY_ENTER, KEY_SPACE:
			_insert()
		_:
			return
	get_viewport().set_input_as_handled()


func _build_shelf() -> void:
	_light = Control.new()  # свет цвета выбранной афиши за коробкой
	_light.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_light.material = FxKit.additive()
	_light.draw.connect(_draw_light.bind(_light))
	_frame.add_child(_light)
	_board = _picture(BOARD_AT, Vector2(720, 115))
	_frame.add_child(_board)
	for i in CassettesScript.COVERS.size() + 1:
		var box := Box.new()
		var is_random := i == CassettesScript.COVERS.size()
		box.color = RANDOM_COLOR if is_random else CassettesScript.COVERS[i]["color"]
		box.pressed.connect(_on_box_pressed.bind(i))
		_frame.add_child(box)
		_boxes.append(box)
		if is_random:
			random_box = box
		else:
			cover_buttons.append(box)
	_tag = Panel.new()
	_tag.position = TAG_AT
	_tag.size = Vector2(300, 60)
	_tag.rotation = -0.02
	_tag.z_index = 10
	_tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.add_child(_tag)
	details_title = _label("", Vector2.ZERO, Vector2(300, 58), 32, Color("120a26"))
	details_title.add_theme_font_override("font", Art.BOLD_FONT)
	_tag.add_child(details_title)


func _draw_light(light: Control) -> void:
	var i := _current()
	var color: Color = RANDOM_COLOR if i == cover_buttons.size() else CassettesScript.COVERS[i]["color"]
	FxKit.glow(light, Vector2(360, 520), 470.0, Color(color, 0.42))


func _build_header() -> void:
	back_button = _button(Vector2(24, 24))
	back_button.tooltip_text = "Назад"
	back_button.pressed.connect(close)
	back_button.draw.connect(
		func(): back_button.draw_polyline([Vector2(52, 28), Vector2(34, 44), Vector2(52, 60)], Art.WHITE, 7.0, true)
	)
	random_button = _button(Vector2(608, 24))
	random_button.tooltip_text = "Случайная кассета"
	random_button.pressed.connect(func(): _go_to(cover_buttons.size()))
	random_button.draw.connect(_draw_shuffle)
	for shift: Array in [[Vector2(-4, 0), Art.CYAN], [Vector2(4, 0), Art.PINK], [Vector2.ZERO, Art.WHITE]]:
		var title := _label("ВИДЕОПРОКАТ", Vector2(112, 40) + shift[0], Vector2(496, 56), 46, shift[1])
		title.add_theme_font_override("font", Art.BOLD_FONT)
		_head.add_child(title)


## Две перекрещенные стрелки: в шрифтах игры такого значка нет.
func _draw_shuffle() -> void:
	for up: float in [1.0, -1.0]:
		var line := PackedVector2Array()
		for i in 13:
			var k := i / 12.0
			line.append(Vector2(22.0 + 36.0 * k, 44.0 + up * 13.0 * cos(PI * smoothstep(0.15, 0.85, k))))
		random_button.draw_polyline(line, RANDOM_COLOR, 6.0, true)
		var tip := Vector2(68, 44.0 - up * 13.0)
		random_button.draw_colored_polygon([tip, tip + Vector2(-14, -10), tip + Vector2(-14, 10)], RANDOM_COLOR)


func _build_tv() -> void:
	tv = TvScript.new()
	tv.position = TV_AT
	tv.play_pressed.connect(_insert)
	tv.step_pressed.connect(func(way: int): _move_to(_goal + way))
	_frame.add_child(tv)
	_insertion = InsertScript.new()
	_insertion.seated.connect(tv.start_film)
	_insertion.loaded.connect(_on_tape_loaded)
	_frame.add_child(_insertion)
	_cut = CutScript.new()
	_cut.covered.connect(close)
	add_child(_cut)


func _picture(at: Vector2, area: Vector2) -> TextureRect:
	var rect := TextureRect.new()
	# Режим растяжения — до размера: иначе размер упрётся в исходник картинки.
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.stretch_mode = TextureRect.STRETCH_SCALE
	rect.position = at
	rect.size = area
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return rect


func _label(
	text: String,
	at: Vector2,
	area: Vector2,
	font_size: int,
	color: Color,
	align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_CENTER
) -> Label:
	var label := Label.new()
	label.text = text
	label.position = at
	label.size = area
	label.horizontal_alignment = align
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label


## Квадратная кнопка в углу, как на остальных экранах меню.
func _button(at: Vector2) -> Button:
	var button := Button.new()
	button.position = at
	button.size = Vector2(88, 88)
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(Sound.play.bind("click"))
	var normal := _style(PLATE, Color("6b4fa8"), 3)
	var hover := _style(Color("3d1d75"), Color("6b4fa8"), 3)
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", hover)
	button.add_theme_stylebox_override("pressed", hover)
	_head.add_child(button)
	return button


func _style(bg: Color, border: Color, width: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(width)
	sb.set_corner_radius_all(14)
	return sb
