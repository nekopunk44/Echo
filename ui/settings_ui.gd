extends CanvasLayer
## Экран настроек (слой 26, над полкой кассет) в духе меню видеомагнитофона: сквозь затемнение видно то, что под ним
## (проекционную или застывший бой), по краям ползёт перфорация, строки выезжают по очереди. Каждая строка —
## крупная кнопка под палец со значком слева и значением справа рисунком, без подписей: громкость — столбики
## индикатора (у музыки они пляшут в такт), помехи — экранчик с рябью, переключатели — ползунок со свечением.

signal closed

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const ROW_X := 50.0
const ROW_W := 620.0
const ROW_H := 104.0
const ROW_TOP := 300.0
const ROW_STEP := 120.0
const ICON_W := 92.0
const VALUE_W := 190.0
const LILAC := Color("b69cff")
const OFF := Color("6b5a8e")
const BG := Color(0.05, 0.02, 0.10, 0.88)
const ROW_BG := Color(0.10, 0.05, 0.18, 0.95)
const SLIDE := 0.32
const STEP := 0.05
const FILM_SPEED := 70.0
# Строка: id, название, цвет значка.
const ROWS := [
	["music", "МУЗЫКА", Art.CYAN],
	["sfx", "ЗВУКИ", Art.CYAN],
	["vhs", "ПОМЕХИ VHS", Art.PINK],
	["shake", "ТРЯСКА", Art.YELLOW],
	["vibration", "ВИБРАЦИЯ", Art.YELLOW],
	["numbers", "ЦИФРЫ УРОНА", LILAC],
]

var root: Control
var frame: Control  # вёрстка 720×1280 посреди экрана
var rows := {}  # id → {"button", "value", "icon"}
var title_labels: Array = []
var done_button: Button
var _frame: Control
var _t := 0.0
var _flash := {}  # id → вспышка после нажатия
var _knob := {}  # id → положение шарика ползунка 0..1, едет к значению


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS  # открывается и на паузе
	layer = 26
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	add_child(root)
	var dim := ColorRect.new()
	dim.color = BG  # не сплошной: под экраном видно меню или застывший бой
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)
	_frame = Control.new()
	_frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_frame.draw.connect(_draw_frame)
	root.add_child(_frame)
	frame = Art.frame(root)
	for color in [Art.CYAN, Art.PINK, Art.WHITE]:
		var l := _label("НАСТРОЙКИ", Vector2(0, 150), Vector2(720, 100), 60, color)
		frame.add_child(l)
		title_labels.append(l)
	var actions := {
		"music": Settings.cycle_music,
		"sfx": Settings.cycle_sfx,
		"vhs": Settings.cycle_vhs,
		"shake": Settings.toggle_shake,
		"vibration": Settings.toggle_vibration,
		"numbers": Settings.toggle_damage_numbers,
	}
	for i in ROWS.size():
		_add_row(i, actions[ROWS[i][0]])
	done_button = Button.new()
	done_button.position = Vector2(160, 1070)
	done_button.size = Vector2(400, 100)
	done_button.focus_mode = Control.FOCUS_NONE
	for state_name in ["normal", "hover", "pressed"]:
		var sb := _box(Art.PINK if state_name != "pressed" else Color("d61e6f"), Color("ff7ab8"), 2, 22)
		sb.shadow_color = Color(Art.PINK, 0.45)
		sb.shadow_size = 18
		done_button.add_theme_stylebox_override(state_name, sb)
	var done_label := _label("ГОТОВО", Vector2.ZERO, done_button.size, 34, Art.WHITE)
	done_button.add_child(done_label)
	done_button.pressed.connect(close)
	frame.add_child(done_button)
	rows["done"] = {"button": done_button}
	Settings.changed.connect(refresh)


func open() -> void:
	root.visible = true
	_t = 0.0
	for row in ROWS:
		_knob[row[0]] = 1.0 if _switch_on(row[0]) else 0.0
	refresh()
	_layout()


func close() -> void:
	if not root.visible:
		return
	Sound.play("click")
	root.visible = false
	closed.emit()


func is_open() -> bool:
	return root != null and root.visible


func refresh() -> void:
	for id in rows:
		if rows[id].has("value"):
			rows[id]["value"].queue_redraw()
			rows[id]["icon"].queue_redraw()


func _process(delta: float) -> void:
	if not root.visible:
		return
	_t += delta
	for id in _flash:
		_flash[id] = maxf(0.0, _flash[id] - delta * 3.0)
	for row in ROWS:
		var target := 1.0 if _switch_on(row[0]) else 0.0
		_knob[row[0]] = move_toward(float(_knob.get(row[0], target)), target, delta * 6.0)
	_layout()
	_frame.queue_redraw()
	refresh()


## Строки выезжают справа по очереди с перелётом; заголовок сводит цветные копии.
func _layout() -> void:
	var spread := 4.0 + 1.5 * sin(_t * 3.0)
	title_labels[0].position.x = -spread
	title_labels[1].position.x = spread
	for i in ROWS.size():
		var b: Button = rows[ROWS[i][0]]["button"]
		var k := clampf((_t - i * STEP) / SLIDE, 0.0, 1.0)
		b.position.x = lerpf(ROW_X + 760.0, ROW_X, _ease_back(k))
	var dk := clampf((_t - ROWS.size() * STEP) / SLIDE, 0.0, 1.0)
	done_button.position.y = lerpf(1300.0, 1070.0, _ease_back(dk))


func _on_row(id: String, action: Callable) -> void:
	action.call()
	_flash[id] = 1.0
	if id != "sfx":  # у звуков свой щелчок — на новой громкости
		Sound.play("click")


func _add_row(index: int, action: Callable) -> void:
	var id: String = ROWS[index][0]
	var color: Color = ROWS[index][2]
	var button := Button.new()
	button.position = Vector2(ROW_X, ROW_TOP + index * ROW_STEP)
	button.size = Vector2(ROW_W, ROW_H)
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_stylebox_override("normal", _box(ROW_BG, Color(color, 0.55), 2, 18))
	button.add_theme_stylebox_override("hover", _box(ROW_BG.lightened(0.05), color, 3, 18))
	button.add_theme_stylebox_override("pressed", _box(ROW_BG.lightened(0.1), Art.WHITE, 3, 18))
	button.pressed.connect(_on_row.bind(id, action))
	frame.add_child(button)
	var icon := Control.new()
	icon.size = Vector2(ICON_W, ROW_H)
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	icon.draw.connect(_draw_icon.bind(icon, id, color))
	button.add_child(icon)
	var name_label := _label(ROWS[index][1], Vector2(ICON_W + 8, 0), Vector2(300, ROW_H), 28, Art.WHITE)
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	button.add_child(name_label)
	var value := Control.new()
	value.position = Vector2(ROW_W - VALUE_W - 24, 0)
	value.size = Vector2(VALUE_W, ROW_H)
	value.mouse_filter = Control.MOUSE_FILTER_IGNORE
	value.draw.connect(_draw_value.bind(value, id))
	button.add_child(value)
	rows[id] = {"button": button, "value": value, "icon": icon}


# ---------- рисунки ----------


## Рамка экрана: перфорация по краям ползёт, как плёнка, по фону бегут редкие строки развёртки.
func _draw_frame() -> void:
	var scroll := fposmod(_t * FILM_SPEED, 56.0)
	for side in 2:
		var x := 0.0 if side == 0 else 676.0
		var h := _frame.size.y
		_frame.draw_rect(Rect2(x, 0, 44, h), Color(0.02, 0.01, 0.04, 0.9))
		var y := -56.0 + (scroll if side == 0 else -scroll)
		while y < h + 56.0:
			_frame.draw_rect(Rect2(x + 12, y, 20, 30), Color(LILAC, 0.3))
			y += 56.0
	var band := fposmod(_t * 0.18, 1.3) * _frame.size.y - 100.0  # медленная полоса трекинга
	_frame.draw_rect(Rect2(44, band, 632, 40), Color(1, 1, 1, 0.035))
	FxKit.glow(_frame, Vector2(360, 200), 260.0, Color(Art.PINK, 0.12))


## Значок строки в цветном квадрате; после нажатия квадрат вспыхивает.
func _draw_icon(icon: Control, id: String, color: Color) -> void:
	var c := Vector2(ICON_W / 2.0 + 6.0, ROW_H / 2.0)
	var flash: float = _flash.get(id, 0.0)
	icon.draw_style_box(
		_box(Color(color, 0.14 + 0.3 * flash), Color(color, 0.7), 2, 14), Rect2(c - Vector2(32, 32), Vector2(64, 64))
	)
	match id:
		"music":  # нота
			icon.draw_circle(c + Vector2(-8, 12), 9.0, color)
			icon.draw_rect(Rect2(c + Vector2(-1, -18), Vector2(4, 30)), color)
			icon.draw_colored_polygon(
				PackedVector2Array([c + Vector2(3, -18), c + Vector2(16, -10), c + Vector2(3, -6)]), color
			)
		"sfx":  # динамик и волны по громкости
			icon.draw_rect(Rect2(c + Vector2(-18, -7), Vector2(9, 14)), color)
			icon.draw_colored_polygon(
				PackedVector2Array([c + Vector2(-9, -7), c + Vector2(3, -16), c + Vector2(3, 16), c + Vector2(-9, 7)]),
				color
			)
			for w in mini(Settings.sfx_volume, 3):
				icon.draw_arc(c + Vector2(4, 0), 8.0 + w * 6.0, -0.8, 0.8, 12, color, 3.0, true)
		"vhs":  # телевизор с антенной и рябью
			icon.draw_rect(Rect2(c + Vector2(-18, -10), Vector2(36, 26)), color, false, 3.0)
			icon.draw_line(c + Vector2(-6, -10), c + Vector2(-12, -20), color, 3.0)
			icon.draw_line(c + Vector2(6, -10), c + Vector2(12, -20), color, 3.0)
			for k in 3:
				var y := -4.0 + k * 7.0 + fposmod(_t * 20.0, 7.0)
				if y < 14.0:
					icon.draw_line(c + Vector2(-14, y), c + Vector2(14, y), Color(color, 0.6), 2.0)
		"shake":  # кадр с линиями движения
			var jitter := Vector2(sin(_t * 40.0), cos(_t * 33.0)) * (2.0 if Settings.shake else 0.0)
			icon.draw_rect(Rect2(c + Vector2(-12, -12) + jitter, Vector2(24, 24)), color, false, 3.0)
			for k in 3:
				icon.draw_line(c + Vector2(-22, -8 + k * 8), c + Vector2(-16, -8 + k * 8), Color(color, 0.7), 2.0)
		"vibration":  # телефон с зигзагами
			icon.draw_rect(Rect2(c + Vector2(-8, -16), Vector2(16, 32)), color, false, 3.0)
			for side in [-1.0, 1.0]:
				var x: float = side * 16.0
				icon.draw_polyline(
					PackedVector2Array(
						[
							c + Vector2(x, -10),
							c + Vector2(x + side * 4, -4),
							c + Vector2(x, 2),
							c + Vector2(x + side * 4, 8)
						]
					),
					color,
					2.0
				)
		_:  # цифры урона
			var font: Font = Art.OSD_FONT
			icon.draw_string(font, c + Vector2(-20, 9), "12", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, color)


func _draw_value(value: Control, id: String) -> void:
	match id:
		"music":
			_draw_meter(value, Settings.music_volume, Settings.VOLUME_STEPS, Art.CYAN, true)
		"sfx":
			_draw_meter(value, Settings.sfx_volume, Settings.VOLUME_STEPS, Art.CYAN, false)
		"vhs":
			_draw_meter(
				value, Settings.VHS_LEVELS.size() - Settings.vhs_level, Settings.VHS_LEVELS.size(), Art.PINK, false
			)
		_:
			_draw_switch(value, id)


## Индикатор из столбиков растущей высоты; у музыки включённые столбики пляшут, как стрелки магнитофона.
func _draw_meter(value: Control, level: int, steps: int, color: Color, dance: bool) -> void:
	var bar_w := 26.0
	var gap := 10.0
	var x0 := value.size.x - steps * (bar_w + gap) + gap
	for i in steps:
		var h := 18.0 + 40.0 * float(i + 1) / steps
		if dance and i < level:
			h *= 0.75 + 0.25 * absf(sin(_t * (5.0 + i * 1.7) + i))
		var r := Rect2(x0 + i * (bar_w + gap), value.size.y / 2.0 + 30.0 - h, bar_w, h)
		if i < level:
			FxKit.glow(value, r.get_center(), 30.0, Color(color, 0.25))
			value.draw_rect(r, color)
			value.draw_rect(Rect2(r.position, Vector2(bar_w, 4)), Color(1, 1, 1, 0.5))
		else:
			value.draw_rect(r, Color(OFF, 0.8), false, 3.0)
	if level == 0:  # выключено: косая черта поверх столбиков
		value.draw_line(
			Vector2(x0 - 6, value.size.y / 2.0 + 34), Vector2(value.size.x + 4, value.size.y / 2.0 - 34), Art.PINK, 5.0
		)


## Ползунок: шарик едет к новому положению, включённый светится.
func _draw_switch(value: Control, id: String) -> void:
	var k: float = _knob.get(id, 1.0)
	var track := Rect2(value.size.x - 110, value.size.y / 2.0 - 24, 110, 48)
	var on_color := Art.CYAN
	value.draw_style_box(_box(Color(OFF, 0.3).lerp(Color(on_color, 0.35), k), OFF.lerp(on_color, k), 3, 24), track)
	var knob := Vector2(lerpf(track.position.x + 24, track.end.x - 24, k), track.get_center().y)
	if k > 0.5:
		FxKit.glow(value, knob, 34.0, Color(on_color, 0.45 * k))
	value.draw_circle(knob, 17.0, LILAC.lerp(Art.WHITE, k))


func _switch_on(id: String) -> bool:
	match id:
		"shake":
			return Settings.shake
		"vibration":
			return Settings.vibration
		"numbers":
			return Settings.damage_numbers
	return false


func _label(text: String, pos: Vector2, sz: Vector2, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.position = pos
	label.size = sz
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_override("font", Art.BOLD_FONT)
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	return label


func _box(bg: Color, border: Color, width: int, radius: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(width)
	sb.set_corner_radius_all(radius)
	sb.anti_aliasing = true
	return sb


static func _ease_back(x: float) -> float:
	var c1 := 1.70158
	return 1.0 + (c1 + 1.0) * pow(x - 1.0, 3.0) + c1 * pow(x - 1.0, 2.0)


func _input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if is_open() and key != null and key.pressed and not key.echo and key.keycode == KEY_ESCAPE:
		close()
		get_viewport().set_input_as_handled()
