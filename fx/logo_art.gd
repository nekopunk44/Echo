extends RefCounted
## Общие рисунки киноплёночных вещей: кассета ECHO (заставка при запуске, иконка, tools/branding)
## и хлопушка (конец дубля, финал). Всё рисуется в _draw() переданного CanvasItem.

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")

const BODY := Color("17121f")
const RIM := Color("3a3352")


## Кассета шириной width с центром center: корпус, жёлтая наклейка ECHO с розовой полосой, окошко с катушками,
## шурупы; за корпусом — голубая и розовая копии, как у сведённой VHS-плёнки.
static func cassette(ci: Control, center: Vector2, width: float) -> void:
	var size := Vector2(width, width * 0.63)
	var body := Rect2(center - size / 2.0, size)
	var r := width * 0.06
	FxKit.glow(ci, center, width * 0.75, Color(Art.PINK, 0.35))
	_rounded(ci, Rect2(body.position + Vector2(-width * 0.025, 0), body.size), r, Color(Art.CYAN, 0.85))
	_rounded(ci, Rect2(body.position + Vector2(width * 0.025, 0), body.size), r, Color(Art.PINK, 0.85))
	_rounded(ci, body, r, BODY)
	_rounded(ci, body.grow(-width * 0.018), r * 0.8, RIM, false, width * 0.012)
	var label := Rect2(body.position + size * Vector2(0.08, 0.1), size * Vector2(0.84, 0.42))
	_rounded(ci, label, r * 0.5, Art.YELLOW)
	ci.draw_rect(
		Rect2(label.position + Vector2(0, label.size.y * 0.66), Vector2(label.size.x, label.size.y * 0.16)), Art.PINK
	)
	var font: Font = Art.OSD_FONT
	var px := int(label.size.y * 0.42)
	var tw := font.get_string_size("ECHO", HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	var text_pos := Vector2(label.get_center().x - tw / 2.0, label.position.y + label.size.y * 0.5)
	ci.draw_string(font, text_pos, "ECHO", HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color("1a0b2e"))
	var window := Rect2(body.position + size * Vector2(0.27, 0.6), size * Vector2(0.46, 0.24))
	_rounded(ci, window, r * 0.4, Color("2c2440"))
	for k in 2:
		var hub := Vector2(window.position.x + window.size.x * (0.24 + 0.52 * k), window.get_center().y)
		var tape := window.size.y * (0.46 if k == 0 else 0.34)
		ci.draw_circle(hub, tape, Color("4a2a1a"))
		ci.draw_circle(hub, window.size.y * 0.26, Art.WHITE)
		for t in 6:
			var a := t * TAU / 6.0
			ci.draw_line(hub, hub + Vector2.from_angle(a) * window.size.y * 0.2, Color("1a0b2e"), width * 0.008)
	for corner in [Vector2(0.05, 0.08), Vector2(0.95, 0.08), Vector2(0.05, 0.92), Vector2(0.95, 0.92)]:
		ci.draw_circle(body.position + size * corner, width * 0.014, Color("8a84a8"))


static func _rounded(
	ci: Control, rect: Rect2, radius: float, color: Color, filled: bool = true, width: float = 0.0
) -> void:
	var sb := StyleBoxFlat.new()
	sb.set_corner_radius_all(int(radius))
	sb.anti_aliasing = true
	if filled:
		sb.bg_color = color
	else:
		sb.bg_color = Color.TRANSPARENT
		sb.border_color = color
		sb.set_border_width_all(int(width))
	ci.draw_style_box(sb, rect)


## Хлопушка 380×230 с центром верхней кромки в top_center: тёмная доска со строками и полосатая планка,
## повёрнутая на open (0 — закрыта). alpha гасит всю хлопушку целиком; base — сдвиг и наклон всей хлопушки
## (draw_set_transform не складывается, поэтому наклон передаётся сюда, а не ставится снаружи).
static func clapperboard(
	ci: CanvasItem, top_center: Vector2, open: float, lines: Array, alpha: float, base := Transform2D.IDENTITY
) -> void:
	ci.draw_set_transform_matrix(base)
	var body := Rect2(top_center - Vector2(190, 0), Vector2(380, 230))
	ci.draw_rect(body.grow(6.0), Color(Art.WHITE, 0.9 * alpha))
	ci.draw_rect(body, Color(0.08, 0.06, 0.1, alpha))
	var osd: Font = Art.OSD_FONT
	var bold: Font = Art.BOLD_FONT
	for i in lines.size():
		var y := 70.0 + i * 62.0
		ci.draw_line(body.position + Vector2(16, y), body.position + Vector2(364, y), Color(1, 1, 1, 0.3 * alpha), 2.0)
		var font: Font = osd if i == 0 else bold
		var pos := body.position + Vector2(24, y - 16)
		ci.draw_string(font, pos, str(lines[i]), HORIZONTAL_ALIGNMENT_LEFT, 330, 30, Color(Art.WHITE, alpha))
	var hinge := body.position + Vector2(0, -6)
	ci.draw_set_transform_matrix(base * Transform2D(open, hinge))
	ci.draw_rect(Rect2(0, -44, 380, 44), Color(0.08, 0.06, 0.1, alpha))
	for i in 6:  # косые полосы планки
		var x := 14.0 + i * 62.0
		ci.draw_colored_polygon(
			PackedVector2Array([Vector2(x, -44), Vector2(x + 30, -44), Vector2(x + 8, 0), Vector2(x - 22, 0)]),
			Color(Art.WHITE, alpha)
		)
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
