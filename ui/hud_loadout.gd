extends Control
## Сборка героя внизу экрана: четыре ячейки оружия и четыре ячейки плёнок. Занятая ячейка — иконка в рамке
## цвета вида (оружие голубое, плёнка розовая, эхо-плёнка сиреневая, монтаж золотой) и засечки уровня под ней;
## пустая — тусклый контур, по нему видно, сколько места осталось. Без подписей и цифр.
## Перерисовывается, только когда сборка изменилась.

const Upgrades := preload("res://weapons/upgrades.gd")
const Art := preload("res://core/art.gd")
const IconAtlas := preload("res://assets/upgrade_icons.svg")

const TILE := 58.0
const GAP := 8.0
const DIVIDER := 22.0  # между оружием и плёнками
const ICON := 40.0
const BG := Color(0.06, 0.03, 0.12, 0.85)
const LILAC := Color("b69cff")

var _weapons: Array = []  # [id, уровень]
var _films: Array = []
var _sb := StyleBoxFlat.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(Upgrades.MAX_WEAPON_SLOTS + Upgrades.MAX_FILM_SLOTS, 1) * (TILE + GAP) + Vector2(DIVIDER, TILE)
	_sb.set_corner_radius_all(10)


func set_loadout(loadout) -> void:
	_weapons.clear()
	_films.clear()
	var ids: Array = loadout.levels.keys()
	ids.sort()
	for id in ids:
		var kind: String = Upgrades.CATALOG[id]["kind"]
		if kind == "weapon":
			_weapons.append([id, loadout.level(id)])
		elif kind == "film":
			_films.append([id, loadout.level(id)])
	queue_redraw()


func _draw() -> void:
	var x := 0.0
	for i in Upgrades.MAX_WEAPON_SLOTS:
		_draw_slot(Vector2(x, 0), _weapons[i] if i < _weapons.size() else [])
		x += TILE + GAP
	x += DIVIDER - GAP
	draw_line(
		Vector2(x - DIVIDER / 2.0 + GAP / 2.0, 10),
		Vector2(x - DIVIDER / 2.0 + GAP / 2.0, TILE - 10),
		Color(LILAC, 0.3),
		2.0
	)
	for i in Upgrades.MAX_FILM_SLOTS:
		_draw_slot(Vector2(x, 0), _films[i] if i < _films.size() else [])
		x += TILE + GAP


func _draw_slot(pos: Vector2, entry: Array) -> void:
	var rect := Rect2(pos, Vector2.ONE * TILE)
	if entry.is_empty():
		_sb.bg_color = Color(BG, 0.35)
		_sb.border_color = Color(LILAC, 0.18)
		_sb.set_border_width_all(2)
		draw_style_box(_sb, rect)
		return
	var id: String = entry[0]
	var level: int = entry[1]
	var def: Dictionary = Upgrades.CATALOG[id]
	var accent := _accent(def)
	_sb.bg_color = BG
	_sb.border_color = accent
	_sb.set_border_width_all(2)
	draw_style_box(_sb, rect)
	var icon_index := int(def.get("icon", 21))
	var region := Rect2((icon_index % 6) * 128, int(icon_index / 6) * 128, 128, 128)
	var icon_rect := Rect2(pos + Vector2((TILE - ICON) / 2.0, 5.0), Vector2.ONE * ICON)
	draw_texture_rect_region(IconAtlas, icon_rect, region)
	var max_level := int(def.get("max", 1))
	if max_level <= 1:
		return
	# Засечки уровня вдоль нижнего края: залитые — взятые уровни.
	var pip_w := minf(8.0, (TILE - 14.0 - (max_level - 1) * 3.0) / max_level)
	var row_w := max_level * pip_w + (max_level - 1) * 3.0
	var px := pos.x + (TILE - row_w) / 2.0
	for k in max_level:
		var pip := Rect2(px + k * (pip_w + 3.0), pos.y + TILE - 9.0, pip_w, 4.0)
		draw_rect(pip, accent if k < level else Color(accent, 0.22))


func _accent(def: Dictionary) -> Color:
	if def.has("parts"):
		return Art.YELLOW
	if def["kind"] == "weapon":
		return Art.CYAN
	return LILAC if def.get("echo", false) else Art.PINK
