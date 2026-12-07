extends CanvasLayer
## Экран «ВИДЕОПРОКАТ»: выбор кассеты для забега. На полке стоят коробки с афишами, их листают пальцем: средняя — та,
## что пойдёт в забег. Внизу видеомагнитофон: табло показывает кассету, круглая кнопка вставляет её и закрывает экран.
## Коробка, на которой ещё не снято ни дубля, стоит без афиши. Последняя в ряду — случайная кассета.
## Открывается из главного меню поверх него (слой 25, меню 20, реклама 30).

signal closed

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const CassettesScript := preload("res://core/cassettes.gd")
const Box := preload("res://ui/shelf_box.gd")
const InsertScript := preload("res://ui/shelf_insert.gd")
const CutScript := preload("res://ui/shelf_cut.gd")

const PLACE := "res://assets/covers/%s.webp"
const RANDOM_COLOR := Color("ffd23a")
const LILAC := Color("b69cff")
const PLATE := Color("1f0f3a")
const FLOOR := 838.0  # на этой высоте коробки стоят на доске
const SIDE_STEP := 268.0  # насколько соседняя коробка отстоит от средней
const FAR_STEP := 170.0
const SIDE_SCALE := 0.66
const SLIDE_SPEED := 11.0
const SWIPE := 48.0  # короче — касание, а не листание
const SWIPE_ZONE := Vector2(120.0, 940.0)
const PLAYER_AT := Vector2(20, 1064)
const SLOT := Vector2(214, 68)  # середина щели магнитофона

var cassettes  # объект cassettes.gd, передаётся из run_menu до вызова add_child
var root: Control
var details_title: Label  # ценник на рейке полки
var details_note: Label
var stat_values: Array[Label] = []  # дублей, Цензоров, убито, финалов
var cover_buttons: Array = []  # коробки жанров по порядку cassettes.COVERS
var random_box: Button
var random_button: Button
var back_button: Button
var play_button: Button
var display: Label
var _frame: Control
var _boxes: Array = []  # все коробки: жанры и случайная
var _tag: Panel
var _wall: TextureRect
var _board: TextureRect
var _player: TextureRect
var _deck: Control  # магнитофон целиком: вздрагивает, когда кассета встала на место
var _insertion: InsertScript  # полёт кассеты из коробки в щель
var _cut: CutScript  # афиша на весь экран: полка сменяется меню под ней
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
	# Вёрстка полки рассчитана на 1280 по высоте: на вытянутом экране она встаёт по центру, фон — на весь экран.
	_frame = Art.frame(root)
	_build_shelf()
	_build_header()
	_build_stats()
	_build_player()


## Открыть полку на той кассете, что выбрана. Картинки большие, поэтому живут в памяти, только пока экран открыт.
func open() -> void:
	_wall.texture = load(PLACE % "wall")
	_board.texture = load(PLACE % "board")
	_player.texture = load(PLACE % "player")
	for i in _boxes.size():
		var name_id: String = CassettesScript.COVERS[i]["cover"] if i < cover_buttons.size() else "random"
		_boxes[i].picture = load(PLACE % name_id)
	_inserting = false
	_insertion.stop()
	_deck.position = PLAYER_AT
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
	for picture in [_wall, _board, _player]:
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
	play_button.disabled = not is_ready
	display.text = "НАУГАД" if is_random else "КАССЕТА ГОТОВА" if is_ready else "НЕТ КАССЕТЫ"
	display.add_theme_color_override("font_color", Art.CYAN if is_ready else Color("5a7a94"))
	var has_stats := not is_random and is_ready
	var row: Dictionary = cassettes.stats(i) if has_stats else {}
	for k in stat_values.size():
		stat_values[k].get_parent().visible = has_stats
		if has_stats:
			stat_values[k].text = str(int(row[["takes", "censors", "kills", "finals"][k]]))
	details_note.position.y = 1022.0 if has_stats else 978.0
	if is_random:
		details_note.text = "Жанр выпадает перед забегом"
	elif is_ready:
		details_note.text = str(CassettesScript.COVERS[i]["note"])
	else:
		details_note.text = "Откроется, когда попадёшь в этот жанр"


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
		var x := signf(off) * (SIDE_STEP * near + FAR_STEP * maxf(0.0, far - 1.0))
		box.scale = Vector2.ONE * (lerpf(1.0, SIDE_SCALE, near) - 0.12 * maxf(0.0, far - 1.0))
		box.position = Vector2(360.0 + x - Box.SIZE.x / 2.0, FLOOR - Box.SIZE.y - 10.0 * near)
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
	if _inserting or play_button.disabled:
		return
	_inserting = true
	_spot = _goal
	_arrange()
	var i := _current()
	var is_random := i == cover_buttons.size()
	var id: String = "random" if is_random else CassettesScript.COVERS[i]["cover"]
	display.text = ""
	_insertion.play(
		load("res://assets/covers/tape_%s.webp" % id), _boxes[i].color, FLOOR - Box.SIZE.y, PLAYER_AT + SLOT
	)


## Кассета щёлкнула на место.
func _on_tape_seated() -> void:
	display.text = "PLAY"
	display.add_theme_color_override("font_color", Art.CYAN)


func _on_tape_loaded() -> void:
	var box: Box = _boxes[_current()]
	_cut.play(box.picture, box.get_global_rect())


## Нажатие во время показа проматывает его.
func _skip() -> void:
	_insertion.stop()
	_cut.stop()
	close()


## Коробка пружинит, когда из неё выскакивает кассета, а магнитофон — когда та встаёт на место.
func _follow_insertion() -> void:
	var box: Box = _boxes[_current()]
	box.scale = _insertion.box_scale()
	box.rotation = _insertion.box_tilt()
	_deck.position = PLAYER_AT + _insertion.deck_shake()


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
			_press_x = at.x if at.y > SWIPE_ZONE.x and at.y < SWIPE_ZONE.y else INF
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
	var light := Control.new()  # свет цвета выбранной афиши за коробкой
	light.mouse_filter = Control.MOUSE_FILTER_IGNORE
	light.material = FxKit.additive()
	light.draw.connect(_draw_light.bind(light))
	_frame.add_child(light)
	_board = _picture(Vector2(0, 822), Vector2(720, 115))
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
	_tag.position = Vector2(210, 866)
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
		_frame.add_child(title)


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


func _build_stats() -> void:
	var names := ["дублей", "Цензоров", "убито", "финалов"]
	for i in names.size():
		var cell := Control.new()
		cell.position = Vector2(40.0 + i * 160.0, 944)
		cell.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_frame.add_child(cell)
		var value := _label("", Vector2.ZERO, Vector2(160, 44), 36, Art.WHITE)
		value.add_theme_font_override("font", Art.BOLD_FONT)
		cell.add_child(value)
		cell.add_child(_label(names[i], Vector2(0, 42), Vector2(160, 26), 20, LILAC))
		stat_values.append(value)
	details_note = _label("", Vector2(30, 1022), Vector2(660, 30), 20, Art.YELLOW)
	_frame.add_child(details_note)


func _build_player() -> void:
	_deck = Control.new()
	_deck.position = PLAYER_AT
	_deck.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.add_child(_deck)
	_player = _picture(Vector2.ZERO, Vector2(680, 200))
	_deck.add_child(_player)
	display = _label("", Vector2(48, 110), Vector2(440, 54), 24, Art.CYAN, HORIZONTAL_ALIGNMENT_LEFT)
	display.add_theme_font_override("font", Art.OSD_FONT)
	_deck.add_child(display)
	_insertion = InsertScript.new()
	_insertion.seated.connect(_on_tape_seated)
	_insertion.loaded.connect(_on_tape_loaded)
	_frame.add_child(_insertion)
	_cut = CutScript.new()
	_cut.covered.connect(close)
	add_child(_cut)
	play_button = Button.new()
	play_button.position = Vector2(533, 49)
	play_button.size = Vector2(113, 113)
	play_button.focus_mode = Control.FOCUS_NONE
	play_button.tooltip_text = "Вставить кассету"
	for state_name: String in ["normal", "hover", "pressed", "disabled"]:
		var style := _style(Art.PINK, Color("ff7ab8"), 4)
		style.set_corner_radius_all(57)
		if state_name == "disabled":
			style.bg_color = Color("3a2a5c")
			style.border_color = Color("6b5a8e")
		elif state_name == "pressed":
			style.bg_color = Color("d61e6f")
		else:
			style.shadow_color = Color(Art.PINK, 0.4)
			style.shadow_size = 12
		play_button.add_theme_stylebox_override(state_name, style)
	play_button.pressed.connect(_insert)
	play_button.draw.connect(
		func():
			var tint := Color("6b5a8e") if play_button.disabled else Art.WHITE
			play_button.draw_colored_polygon([Vector2(44, 34), Vector2(44, 80), Vector2(82, 57)], tint)
	)
	_deck.add_child(play_button)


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
	_frame.add_child(button)
	return button


func _style(bg: Color, border: Color, width: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(width)
	sb.set_corner_radius_all(14)
	return sb
