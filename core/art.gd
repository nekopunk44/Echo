extends RefCounted
## Процедурные силуэты. Все функции рисуют в _draw() переданного CanvasItem.
## Палитра из дизайн-дока: тёмно-фиолетовый фон, розовый / голубой / жёлтый акценты.

const PINK := Color("ff2e88")
const CYAN := Color("00f0ff")
const YELLOW := Color("fff44f")
const DARK := Color("1a0b2e")
const WHITE := Color("f4f0ff")

# Шрифты: Exo 2 — основной (задан в настройках проекта), Press Start 2P — экранное меню плеера (OSD).
const OSD_FONT := preload("res://assets/fonts/PressStart2P.ttf")
const BOLD_FONT := preload("res://assets/fonts/ui_bold.tres")


## Рамка вёрстки 720×1280 внутри экрана. На вытянутых телефонах экран выше 1280 (ширина всегда 720, высота
## растёт), а вёрстка рассчитана на 1280: рамка ставит её по центру (anchor 0.5) или прижимает к низу (1.0),
## фон при этом растягивается на весь экран сам.
static func frame(parent: Node, anchor: float = 0.5) -> Control:
	var f := Control.new()
	f.mouse_filter = Control.MOUSE_FILTER_IGNORE
	f.anchor_right = 1.0
	f.anchor_top = anchor
	f.anchor_bottom = anchor
	f.offset_top = -1280.0 * anchor
	f.offset_bottom = 1280.0 * (1.0 - anchor)
	parent.add_child(f)
	return f


## Герой в полный рост: новый рисунок из assets/heroes, пока его нет — прежний спрайт.
static func hero_texture(hero: String) -> Texture2D:
	var drawn := "res://assets/heroes/%s.png" % hero
	if ResourceLoader.exists(drawn):
		return load(drawn)
	return load("res://assets/hero_%s.png" % hero)


## Телефон ли это (Android, iOS). DisplayServer.is_touchscreen_available() не годится: проект включает эмуляцию
## касаний мышью, и на ПК он тоже даёт true, а подсказки про клавиши нужны именно там.
static func is_phone() -> bool:
	return OS.has_feature("mobile")


static func shadow(ci: CanvasItem, r: float, alpha: float = 0.35, y: float = 8.0) -> void:
	ci.draw_set_transform(Vector2(0, y), 0.0, Vector2(1.0, 0.45))
	ci.draw_circle(Vector2.ZERO, r, Color(0, 0, 0, alpha))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Спрайт по центру узла (смотрит вправо в исходнике). flip = зеркалить влево.
## bob (-1..1) даёт шаг, lean (-1..1) — наклон вокруг ступней, breathe (-1..1) — дыхание от ступней.
static func sprite(
	ci: CanvasItem,
	tex: Texture2D,
	h: float,
	flip: bool,
	bob: float,
	tint: Color,
	ofs: Vector2,
	lean: float = 0.0,
	breathe: float = 0.0
) -> void:
	var w := h * tex.get_width() / tex.get_height()
	var ab := absf(bob)
	# Опора на ступни (y = h / 2), чтобы при наклоне и дыхании ноги не уезжали от тени.
	var step_d := 0.04 * ab  # вытягивается в шаге; в покое (bob = 0) рост прежний, без сжатия
	var sx := (-1.0 if flip else 1.0) * (1.0 - step_d * 0.5) * (1.0 - breathe * 0.015)
	var sy := (1.0 + step_d) * (1.0 + breathe * 0.025)
	var rot := bob * 0.05 + lean * 0.12
	ci.draw_set_transform(ofs + Vector2(0.0, h * 0.5 - ab * 4.0), rot, Vector2(sx, sy))
	ci.draw_texture_rect(tex, Rect2(-w * 0.5, -h, w, h), false, tint)
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
