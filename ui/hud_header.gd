extends Control
## Шапка боя в духе экранного меню видеокамеры: тёмная подложка сверху, мигающий REC и тайм-код,
## счётчик дублей делениями (дубли с Цензором помечены), уровень в кружке и полоса опыта с бегущим бликом.
## Подписей нет. Правило этапа (со второго этапа) выезжает плашкой в начале дубля и уходит.

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const SHADE_H := 190.0
const ROW_Y := 56.0  # базовая линия верхней строки
const TICK_W := 20.0
const TICK_GAP := 4.0
const TICKS_RIGHT := 604.0  # правее — кнопка паузы
const BADGE := Vector2(52, 112)
const BAR := Rect2(88, 105, 602, 14)
const BANNER_Y := 176.0
const BANNER_TIME := 3.2
const REDRAW_EVERY := 1.0 / 30.0
const LILAC := Color("b69cff")
const RED := Color("ff2e2e")
const PANEL := Color(0.06, 0.03, 0.12, 0.85)

var take := 1
var total := 12
var endless := false
var recording := false
var seconds := 0
var overtime := false  # время дубля вышло, а Цензор жив: тайм-код краснеет и мигает
var level := 1
var xp_ratio := 0.0
var cassette := ""
var cassette_color := Art.CYAN
var act := 1
var boss := false
var boss_every := 3
var _shown_ratio := 0.0
var _banner_title := ""
var _banner_text := ""
var _banner_left := 0.0
var _time := 0.0
var _since_draw := 0.0
var _sb := StyleBoxFlat.new()  # одна на все плашки: рисуется сразу, поэтому её можно перекрашивать


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(720, 300)


## Новый дубль: кассета, этап, Цензор ли в нём; правило этапа выезжает плашкой.
func show_cassette(cassette_name: String, color: Color, act_no: int, boss_take: bool, rule: String) -> void:
	cassette = cassette_name
	cassette_color = color
	act = act_no
	boss = boss_take
	var parts := rule.split("·", false)
	_banner_title = parts[0].strip_edges()
	_banner_text = parts[1].strip_edges() if parts.size() > 1 else ""
	_banner_left = BANNER_TIME if act_no > 1 else 0.0  # у первого этапа особых правил нет: и плашки нет


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	_banner_left = maxf(0.0, _banner_left - delta)
	_shown_ratio = lerpf(_shown_ratio, xp_ratio, minf(1.0, delta * 8.0)) if xp_ratio >= _shown_ratio else xp_ratio
	_since_draw += delta
	if _since_draw >= REDRAW_EVERY:  # мигание и полоса опыта плавны и так, а шапка — десятки фигур
		_since_draw = 0.0
		queue_redraw()


func _draw() -> void:
	var clear := Color(PANEL, 0.0)
	draw_polygon(
		PackedVector2Array([Vector2.ZERO, Vector2(720, 0), Vector2(720, SHADE_H), Vector2(0, SHADE_H)]),
		PackedColorArray([PANEL, PANEL, clear, clear])
	)
	_draw_rec()
	_draw_takes()
	_draw_level()
	if _banner_left > 0.0:
		_draw_banner()


func _draw_rec() -> void:
	var osd: Font = Art.OSD_FONT
	var code := Art.WHITE
	if overtime:
		code = RED.lerp(Art.WHITE, 0.75) if fposmod(_time, 0.5) < 0.25 else RED
	if recording and fposmod(_time, 1.0) < 0.5:
		FxKit.glow(self, Vector2(40, 46), 22.0, Color(RED, 0.5))
		draw_circle(Vector2(40, 46), 9.0, RED)
	draw_string(osd, Vector2(58, ROW_Y), "REC", HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Art.WHITE)
	draw_string(
		osd, Vector2(150, ROW_Y), "%02d:%02d" % [seconds / 60, seconds % 60], HORIZONTAL_ALIGNMENT_LEFT, -1, 22, code
	)


## Счётчик дублей: цифры справа и деления под ними — пройденные залиты, текущий мигает, дубли
## с Цензором отмечены розовым. В бесконечном режиме делений нет, только номер.
func _draw_takes() -> void:
	var osd: Font = Art.OSD_FONT
	var digits := "%02d ∞" % take if endless else "%02d/%d" % [take, total]
	draw_string(osd, Vector2(TICKS_RIGHT - 260, ROW_Y - 6), digits, HORIZONTAL_ALIGNMENT_RIGHT, 260, 18, LILAC)
	if endless:
		return
	var x0 := TICKS_RIGHT - total * (TICK_W + TICK_GAP) + TICK_GAP
	var blink := 0.5 + 0.5 * sin(_time * 6.0)
	for i in total:
		var r := Rect2(x0 + i * (TICK_W + TICK_GAP), ROW_Y + 2, TICK_W, 8)
		var boss_tick := (i + 1) % boss_every == 0
		var accent := Art.PINK if boss_tick else LILAC
		if i < take - 1:
			draw_rect(r, accent)
		elif i == take - 1:
			draw_rect(r, Color(Art.CYAN, 0.45 + 0.55 * blink))
		else:
			draw_rect(r, Color(accent, 0.55), false, 2.0)


## Уровень в кружке и полоса опыта: заливка подтягивается плавно, у края светится, по ней бежит блик.
func _draw_level() -> void:
	draw_circle(BADGE, 26.0, Color(0.06, 0.03, 0.12, 0.95))
	draw_arc(BADGE, 24.0, 0.0, TAU, 40, Art.CYAN, 3.0, true)
	draw_arc(BADGE, 24.0, -PI / 2.0, -PI / 2.0 + TAU * _shown_ratio, 40, Art.YELLOW, 3.0, true)
	var osd: Font = Art.OSD_FONT
	var text := str(level)
	var size_px := 18 if level < 100 else 14
	var tw := osd.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px).x
	draw_string(osd, BADGE + Vector2(-tw / 2.0, size_px / 2.0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, Art.WHITE)
	_chip(BAR.grow(3.0), Color(0, 0, 0, 0.55), Color(LILAC, 0.35))
	var fill := Rect2(BAR.position, Vector2(BAR.size.x * _shown_ratio, BAR.size.y))
	if fill.size.x > 1.0:
		draw_rect(fill, Art.CYAN)
		draw_rect(Rect2(fill.position, Vector2(fill.size.x, 4)), Color(1, 1, 1, 0.35))
		var sweep := fposmod(_time * 0.45, 1.4) * BAR.size.x - 60.0
		if sweep > 0.0 and sweep < fill.size.x - 20.0:
			draw_rect(Rect2(BAR.position.x + sweep, BAR.position.y, 20, BAR.size.y), Color(1, 1, 1, 0.3))
		FxKit.glow(self, Vector2(fill.end.x, BAR.get_center().y), 18.0, Color(Art.CYAN, 0.7))
	for i in range(1, 10):  # деления по десятым: видно, сколько осталось до уровня
		var x := BAR.position.x + BAR.size.x * i / 10.0
		draw_line(Vector2(x, BAR.position.y + 3), Vector2(x, BAR.end.y - 3), Color(0, 0, 0, 0.45), 2.0)


## Плашка правила этапа в начале дубля: выезжает сверху, держится, гаснет.
func _draw_banner() -> void:
	var shown := BANNER_TIME - _banner_left
	var k := clampf(shown / 0.25, 0.0, 1.0) * clampf(_banner_left / 0.4, 0.0, 1.0)
	var y := BANNER_Y - 20.0 * (1.0 - clampf(shown / 0.25, 0.0, 1.0))
	var bold: Font = Art.BOLD_FONT
	var tw := maxf(
		bold.get_string_size(_banner_title, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x,
		bold.get_string_size(_banner_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x
	)
	var h := 64.0 if _banner_text != "" else 42.0
	var plate := Rect2(360.0 - tw / 2.0 - 24.0, y, tw + 48.0, h)
	_chip(plate, Color(PANEL, 0.9 * k), Color(cassette_color, k))
	draw_string(
		bold,
		Vector2(plate.position.x, y + 30),
		_banner_title,
		HORIZONTAL_ALIGNMENT_CENTER,
		plate.size.x,
		24,
		Color(Art.WHITE, k)
	)
	if _banner_text != "":
		draw_string(
			bold,
			Vector2(plate.position.x, y + 54),
			_banner_text,
			HORIZONTAL_ALIGNMENT_CENTER,
			plate.size.x,
			18,
			Color(LILAC, k)
		)


func _chip(rect: Rect2, bg: Color, border: Color) -> void:
	_sb.bg_color = bg
	_sb.border_color = border
	_sb.set_border_width_all(2)
	_sb.set_corner_radius_all(8)
	draw_style_box(_sb, rect)
