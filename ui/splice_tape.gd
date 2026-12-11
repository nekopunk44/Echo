extends Button
## «Вернуться» на экране смерти — кусок липкой ленты. На нём то, чем платят: жетон или знак ролика. При возврате за
## жетон лента сама прыгает на разрыв и склеивает кадр.

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const TokenTexture := preload("res://assets/pickup_rewind_token.png")
const TAPE := preload("res://assets/menu/props/death_tape.webp")
const TAPE_OFF := preload("res://assets/menu/props/death_tape_off.webp")

const SIZE := Vector2(612, 138)
const TILT := -0.045
const BADGE := Vector2(524, 68)
const INK := Color("120a26")
const LAND := 0.22  # столько летит до разрыва

var tokens := 0
var can_revive := true
var is_for_ad := false
var is_ad_running := false
var _time := 0.0
var _flight := -1.0
var _label: Label


func _init() -> void:
	size = SIZE
	pivot_offset = SIZE / 2.0
	rotation = TILT
	focus_mode = Control.FOCUS_NONE
	for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
	_label = Label.new()
	_label.position = Vector2(118, 0)
	_label.size = Vector2(352, 136)
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_label.add_theme_font_override("font", Art.BOLD_FONT)
	add_child(_label)


func reset() -> void:
	_time = 0.0
	_flight = -1.0


func fly() -> void:
	_flight = 0.0


## rest — середина ленты в покое, tear — середина разрыва, turn — его наклон.
func tick(delta: float, rest: Vector2, tear: Vector2, turn: float) -> void:
	_time += delta
	_label.text = "ВЕРНУТЬСЯ" if can_revive else "НЕТ ЖЕТОНОВ"
	_label.add_theme_font_size_override("font_size", 50 if can_revive else 42)
	_label.add_theme_color_override("font_color", INK if can_revive else Color("2a1d4a"))
	var at := rest
	rotation = TILT
	scale = Vector2.ONE * (0.96 if is_pressed() else 1.0)
	modulate.a = 1.0
	_label.modulate.a = 1.0
	if _flight >= 0.0:
		_flight += delta
		var k := smoothstep(0.0, LAND, _flight)
		at = rest.lerp(tear, k) - Vector2(0, 50.0 * sin(k * PI))
		rotation = lerpf(TILT, turn, k)
		var press := clampf(1.0 - (_flight - LAND) / 0.12, 0.0, 1.0) if _flight >= LAND else 0.0
		scale = Vector2(1.0 + 0.16 * sin(k * PI) + 0.05 * press, 1.0 + 0.16 * sin(k * PI) - 0.10 * press)
		_label.modulate.a = 1.0 - k
		if _flight >= LAND:
			modulate.a = 0.52  # прозрачная: под ней видно, что герой цел
	position = at - SIZE / 2.0
	queue_redraw()


func _draw() -> void:
	if can_revive and _flight < 0.0:  # манит: главный выбор на экране
		draw_set_transform(SIZE / 2.0, 0.0, Vector2(1.0, 0.36))
		FxKit.glow(self, Vector2.ZERO, 390.0, Color(1.0, 0.8, 0.3, 0.26 + 0.12 * sin(_time * 3.4)))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	draw_texture_rect(TAPE if can_revive else TAPE_OFF, Rect2(Vector2.ZERO, SIZE), false)
	if _flight >= LAND:
		return
	var ink := INK if can_revive else Color("2a1d4a")
	for shift: float in [-15.0, 15.0]:
		var tip := Vector2(82.0 + shift - (4.0 * sin(_time * 3.4) if can_revive else 0.0), 68)
		draw_colored_polygon(
			PackedVector2Array([tip + Vector2(-15, 0), tip + Vector2(15, -25), tip + Vector2(15, 25)]), ink
		)
	if is_ad_running:
		draw_arc(BADGE, 27.0, _time * 6.0, _time * 6.0 + PI * 1.4, 24, INK, 8.0, true)
	elif is_for_ad and can_revive:
		draw_rect(Rect2(BADGE - Vector2(41, 31), Vector2(82, 62)), INK)
		draw_rect(Rect2(BADGE - Vector2(35, 25), Vector2(70, 50)), Art.PINK)
		draw_colored_polygon(
			PackedVector2Array([BADGE + Vector2(-10, -15), BADGE + Vector2(-10, 15), BADGE + Vector2(16, 0)]), Art.WHITE
		)
	elif can_revive:
		for i in range(mini(tokens, 2) - 1, -1, -1):  # второй жетон выглядывает из-за первого
			var at := BADGE + Vector2(-9 + 24 * i if tokens > 1 else 0, -7 * i)
			draw_circle(at + Vector2(3, 5), 38.0, Color(INK, 0.35))
			draw_texture_rect(TokenTexture, Rect2(at - Vector2(40, 40), Vector2(80, 80)), false)
