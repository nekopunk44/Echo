extends Button
## Карточка выбора — билет в кино. На цветном корешке вещь (голубой — оружие, розовый — плёнка, сиреневый —
## эхо-плёнка, золотой — монтаж и награды), на бумаге — что она даст. Уровни — кружки под компостер: пробитые уже
## взяты, мигает тот, что пробьют сейчас. Билеты выезжают по очереди; у выбранного щёлкает компостер, остальные улетают.
## При перебросе билет рвётся по линии отрыва — корешок и бумага падают врозь, — а новый вылетает из рулона.

const Upgrades := preload("res://weapons/upgrades.gd")
const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const SIZE := Vector2(672, 250)
const PICTURE := Rect2(20, 32, 172, 172)
const STUB := 214.0  # линия отрыва
const PIXELS := 1.5  # точек картинки на единицу
const TEXT_X := 240.0
const TEXT_W := 372.0
const HOLES := Vector2(254, 208)
const HOLE_STEP := 33.0
const INK := Color("1c1030")
const FAINT := Color("cdb48c")
const LOOKS := {  # корешок и чернила этого цвета на бумаге
	"weapon": [preload("res://assets/menu/props/ticket_weapon.webp"), Color("0a7f96")],
	"film": [preload("res://assets/menu/props/ticket_film.webp"), Color("d0125f")],
	"echo": [preload("res://assets/menu/props/ticket_echo.webp"), Color("6a42cc")],
	"gold": [preload("res://assets/menu/props/ticket_gold.webp"), Color("b8620a")],
}
const ARRIVE := 0.30
const LEAVE := 0.24
const RIP := 0.36
const FEED := 0.36

var id := ""
var rest := Vector2.ZERO  # место на экране
var tilt := 0.0
var _look := "film"
var _level := 0
var _max := 1
var _has_levels := false
var _is_montage := false
var _partner := ""
var _has_partner := false  # пара к этой вещи уже на руках
var _value: Array = []
var _name: Label
var _kind: Label
var _text: Label
var _enter := 0.0  # отрицательное — ещё ждёт очереди
var _leave := -1.0
var _punch := -1.0
var _time := 0.0
var _is_heard := false
var _index := 0
var _rip := -INF  # отрицательное — ждёт очереди
var _from := Vector2.INF  # откуда вылетает билет; INF — выезжает слева
var _stub: Control


func _init(index: int) -> void:
	_index = index
	tilt = [-0.012, 0.010, -0.008][index % 3]
	size = SIZE
	pivot_offset = SIZE / 2.0
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	_stub = Control.new()
	_stub.size = Vector2(STUB, SIZE.y)
	_stub.pivot_offset = _stub.size / 2.0
	_stub.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stub.draw.connect(_draw_stub)
	add_child(_stub)
	_name = _line(Vector2(TEXT_X, 14), Vector2(TEXT_W, 46), 34, INK, true)
	_kind = _line(Vector2(TEXT_X, 64), Vector2(TEXT_W, 26), 18, INK, true)
	_text = _line(Vector2(TEXT_X, 92), Vector2(TEXT_W, 88), 23, INK, false)
	_text.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.add_theme_constant_override("line_spacing", -3)


func _line(at: Vector2, area: Vector2, font_size: int, color: Color, is_bold: bool) -> Label:
	var line := Label.new()
	line.position = at
	line.size = area
	line.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if is_bold:
		line.add_theme_font_override("font", Art.BOLD_FONT)
	line.add_theme_font_size_override("font_size", font_size)
	line.add_theme_color_override("font_color", color)
	add_child(line)
	return line


func show_item(item: String, loadout) -> void:
	id = item
	var def: Dictionary = Upgrades.CATALOG[id]
	_level = loadout.level(id)
	_max = int(def.get("max", 1))
	_is_montage = def.has("parts") and _level == 0
	_has_levels = def["kind"] != "special" and not _is_montage
	_partner = Upgrades.partner(id, loadout)
	_has_partner = _partner != "" and loadout.level(_partner) > 0
	_value = Upgrades.card_value(id, loadout)
	_look = "film"
	if def.has("parts") or def["kind"] == "special":
		_look = "gold"
	elif def["kind"] == "weapon":
		_look = "weapon"
	elif def.get("echo", false):
		_look = "echo"
	_name.text = def["name"]
	_name.add_theme_font_size_override("font_size", 34 if _name.text.length() < 17 else 29)
	_kind.text = _kind_line(def)
	_kind.add_theme_color_override("font_color", LOOKS[_look][1])
	_text.text = Upgrades.card_text(id, _level)


func _kind_line(def: Dictionary) -> String:
	if def["kind"] == "special":
		return "НАГРАДА"
	if _is_montage:
		return "МОНТАЖ: ДВЕ ВЕЩИ СТАНУТ ОДНОЙ"
	var is_new := _level == 0
	if def["kind"] == "weapon":
		return "НОВОЕ ОРУЖИЕ" if is_new else "ОРУЖИЕ"
	if def.get("echo", false):
		return "НОВАЯ ЭХО-ПЛЁНКА" if is_new else "ЭХО-ПЛЁНКА"
	return "НОВАЯ ПЛЁНКА" if is_new else "ПЛЁНКА"


func enter(delay: float) -> void:
	_from = Vector2.INF
	_start(delay)


## Вылететь из рулона: roll — его середина в координатах вёрстки.
func feed(delay: float, roll: Vector2) -> void:
	_from = roll - SIZE / 2.0
	_start(delay)


func _start(delay: float) -> void:
	_enter = -delay
	_leave = -1.0
	_punch = -1.0
	_rip = -INF
	_is_heard = false
	modulate.a = 1.0
	_stub.position = Vector2.ZERO
	_stub.rotation = 0.0
	tick(0.0)


## Билет не взяли: порвать.
func rip(delay: float) -> void:
	_rip = -delay


## Компостер пробил следующий кружок.
func punch() -> void:
	_punch = 0.0


func fly_away() -> void:
	_leave = 0.0


func tick(delta: float) -> void:
	_time += delta
	_enter += delta
	if not _is_heard and _enter >= 0.0:
		_is_heard = true
		Sound.play("card", 1.0 + 0.08 * _index)
	scale = Vector2.ONE * (0.975 if is_pressed() else 1.0)
	if _from == Vector2.INF:
		var k := clampf(_enter / ARRIVE, 0.0, 1.0)
		var eased := 1.0 + 2.4 * pow(k - 1.0, 3.0) + 1.4 * pow(k - 1.0, 2.0)
		position = rest + Vector2(-780.0 * (1.0 - eased), 0)
		rotation = tilt - 0.10 * (1.0 - eased)
	else:
		_tick_feed()
	if _leave >= 0.0:
		_leave += delta
		var gone := clampf(_leave / LEAVE, 0.0, 1.0)
		position += Vector2(120.0 * gone, 260.0 * gone * gone)
		rotation += 0.25 * gone * (1.0 if _index % 2 == 0 else -1.0)
		modulate.a = 1.0 - gone
	if _punch >= 0.0:
		_punch += delta
		var hit := clampf(1.0 - _punch / 0.16, 0.0, 1.0)
		scale = Vector2(1.0 + 0.05 * hit, 1.0 - 0.07 * hit)
	if _rip > -INF:
		_tick_rip(delta)
	queue_redraw()
	_stub.queue_redraw()


## Из рулона билет вылетает свёрнутым, по дуге, и разворачивается на лету.
func _tick_feed() -> void:
	var k := clampf(_enter / FEED, 0.0, 1.0)
	visible = _enter > 0.0
	var eased := 1.0 - pow(1.0 - k, 3.0)
	var side := 1.0 if _index % 2 == 0 else -1.0
	position = _from.lerp(rest, eased) + Vector2(side * 210.0 * sin(eased * PI), 0)
	rotation = tilt + side * 2.6 * (1.0 - eased)
	var landed := clampf((_enter - FEED) / 0.14, 0.0, 1.0)
	var settle := 0.05 * sin(landed * PI)
	scale *= Vector2(
		lerpf(0.12, 1.0, eased) + settle,
		lerpf(0.30, 1.0, eased) * (1.0 - 0.5 * sin(eased * PI * 2.0) * (1.0 - eased)) - settle
	)


## Сначала билет надрывается и дрожит, потом половины разлетаются: корешок влево, бумага вправо.
func _tick_rip(delta: float) -> void:
	var was := _rip
	_rip += delta
	if was < 0.0 and _rip >= 0.0:
		Sound.play("snip", 1.25 + 0.12 * _index)
	if _rip < 0.0:
		return
	var k := clampf(_rip / RIP, 0.0, 1.0)
	var tear := clampf(k / 0.25, 0.0, 1.0)
	var fly := clampf((k - 0.18) / 0.82, 0.0, 1.0)
	var turn := 1.0 if _index % 2 == 0 else -1.0
	position += Vector2(8.0 * tear + 170.0 * fly, -36.0 * sin(fly * PI * 0.6) + 330.0 * fly * fly)
	rotation += (0.02 * tear + 0.42 * fly) * turn
	_stub.position = Vector2(-16.0 * tear - 330.0 * fly, 14.0 * tear - 70.0 * sin(fly * PI) + 60.0 * fly * fly)
	_stub.rotation = -0.06 * tear - 1.5 * fly
	modulate.a = 1.0 - clampf((k - 0.62) / 0.38, 0.0, 1.0)


func _draw() -> void:
	if _rip < 0.0:
		draw_rect(Rect2(14, 20, SIZE.x - 20, SIZE.y - 12), Color(0.02, 0.0, 0.05, 0.35))
	if _look == "gold" and _rip < 0.0:
		draw_set_transform(SIZE / 2.0, 0.0, Vector2(1.0, 0.42))
		FxKit.glow(self, Vector2.ZERO, 440.0, Color(1.0, 0.76, 0.25, 0.42 + 0.14 * sin(_time * 3.2)))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var paper := Rect2(STUB, 0, SIZE.x - STUB, SIZE.y)
	draw_texture_rect_region(LOOKS[_look][0], paper, Rect2(paper.position * PIXELS, paper.size * PIXELS))
	if _is_montage:
		_draw_parts()
	if _has_levels:
		_draw_holes()
	if not _value.is_empty():
		_draw_value()
	if _partner != "" and _has_levels:
		_draw_partner()
	if _look == "gold":  # блик бежит по золотому билету
		var x := fposmod(_time * 0.5, 1.6) * SIZE.x * 1.2 - 60.0
		if x > STUB + 40.0 and x < SIZE.x - 70.0:
			draw_colored_polygon(
				PackedVector2Array([Vector2(x, 12), Vector2(x + 44, 12), Vector2(x + 14, 234), Vector2(x - 30, 234)]),
				Color(1, 1, 1, 0.20)
			)
	if _rip >= 0.0:
		_draw_scraps()


## Корешок с картинкой — отдельный кусок: при перебросе он отрывается.
func _draw_stub() -> void:
	var area := Rect2(0, 0, STUB, SIZE.y)
	_stub.draw_texture_rect_region(LOOKS[_look][0], area, Rect2(Vector2.ZERO, area.size * PIXELS))
	var middle := PICTURE.get_center()
	FxKit.glow(_stub, middle, 98.0, Color(1, 1, 1, 0.42 + 0.08 * sin(_time * 2.4 + _index)))
	var bob := Vector2(0, 2.5 * sin(_time * 2.0 + _index * 1.3))
	var side := PICTURE.size * (1.0 + 0.12 * maxf(0.0, 1.0 - absf(_enter - ARRIVE - 0.06) / 0.10))
	_stub.draw_texture_rect_region(Upgrades.SHEET, Rect2(middle - side / 2.0 + bob, side), Upgrades.icon_of(id))


## Клочки бумаги с линии отрыва.
func _draw_scraps() -> void:
	var k := clampf(_rip / RIP, 0.0, 1.0)
	for i in 9:
		var way := Vector2(sin(i * 2.7) * 120.0, -90.0 - 30.0 * cos(i * 1.7))
		var at := Vector2(STUB, 26.0 + i * 24.0) + way * k + Vector2(0, 230.0 * k * k)
		draw_set_transform(at, i + k * 9.0, Vector2.ONE * (1.0 - 0.5 * k))
		draw_rect(Rect2(-8, -5, 16, 10), INK)
		draw_rect(Rect2(-6, -3, 12, 6), Color("fdf0d8"))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _picture(item: String, area: Rect2, tint: Color = Color.WHITE) -> void:
	draw_texture_rect_region(Upgrades.SHEET, area, Upgrades.icon_of(item), tint)


func _draw_holes() -> void:
	var accent: Color = LOOKS[_look][1]
	for i in _max:
		var at := HOLES + Vector2(HOLE_STEP * i, 0)
		var is_punched := i < _level or (i == _level and _punch >= 0.0)
		if is_punched:
			draw_circle(at + Vector2(0, 2), 11.5, Color("fffaf0"))
			draw_circle(at, 11.0, Color("120a26"))
		elif i == _level:
			var beat := 0.5 + 0.5 * sin(_time * 6.5)
			draw_circle(at, 11.0, Color(accent, 0.25 + 0.6 * beat))
			draw_arc(at, 13.0, 0.0, TAU, 28, accent, 3.5, true)
		else:
			draw_arc(at, 10.0, 0.0, TAU, 24, FAINT, 3.0, true)
	if _punch >= 0.0 and _punch < 0.3:  # выбитый кружок бумаги
		var fall := _punch / 0.3
		var chip := HOLES + Vector2(HOLE_STEP * _level + 26.0 * fall, -46.0 * fall + 150.0 * fall * fall)
		draw_circle(chip, 10.0 * (1.0 - 0.4 * fall), Color(accent, 1.0 - fall))


## Было и станет: крупно, стрелка нарисована — в шрифте телефона её может не быть.
func _draw_value() -> void:
	var accent: Color = LOOKS[_look][1]
	var x := TEXT_X
	var base := 178.0 if _has_levels else 214.0
	if _value[0] != "":
		draw_string(Art.BOLD_FONT, Vector2(x, base), _value[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 30, Color(INK, 0.55))
		x += Art.BOLD_FONT.get_string_size(_value[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 30).x + 14.0
		draw_line(Vector2(x, base - 11), Vector2(x + 18, base - 11), accent, 5.0)
		draw_colored_polygon(
			PackedVector2Array([Vector2(x + 16, base - 21), Vector2(x + 32, base - 11), Vector2(x + 16, base - 1)]),
			accent
		)
		x += 44.0
	draw_string(Art.BOLD_FONT, Vector2(x, base), _value[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 36, accent)


## Из чего монтаж: обе вещи уйдут, взамен останется одна.
func _draw_parts() -> void:
	var parts: Array = Upgrades.CATALOG[id]["parts"]
	_picture(parts[0], Rect2(TEXT_X - 4, 158, 72, 72))
	_plus(Vector2(TEXT_X + 86, 194), LOOKS["gold"][1])
	_picture(parts[1], Rect2(TEXT_X + 104, 158, 72, 72))
	var x := TEXT_X + 196.0
	draw_line(Vector2(x, 194), Vector2(x + 20, 194), LOOKS["gold"][1], 6.0)
	draw_colored_polygon(
		PackedVector2Array([Vector2(x + 18, 181), Vector2(x + 38, 194), Vector2(x + 18, 207)]), LOOKS["gold"][1]
	)
	_picture(id, Rect2(TEXT_X + 246, 156, 76, 76))


## Пара для монтажа: цветная — уже на руках, бледная — её ещё искать.
func _draw_partner() -> void:
	var area := Rect2(TEXT_X + 312, 180, 58, 58)
	_plus(area.position + Vector2(-16, 29), LOOKS["gold"][1] if _has_partner else FAINT)
	if _has_partner:
		FxKit.glow(self, area.get_center(), 46.0, Color(1.0, 0.72, 0.2, 0.75))
	_picture(_partner, area, Color.WHITE if _has_partner else Color(1, 1, 1, 0.38))


func _plus(at: Vector2, color: Color) -> void:
	draw_line(at - Vector2(10, 0), at + Vector2(10, 0), color, 5.0)
	draw_line(at - Vector2(0, 10), at + Vector2(0, 10), color, 5.0)
