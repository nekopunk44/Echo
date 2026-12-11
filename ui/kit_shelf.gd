extends Control
## Что уже собрано — под билетами на экране выбора: четыре места под оружие, за чертой четыре под плёнки. Пустые места
## видны: понятно, сколько ещё влезет. Вещь, которую можно улучшить одним из билетов, подсвечена.

const Upgrades := preload("res://weapons/upgrades.gd")
const Art := preload("res://core/art.gd")

const TILE := 72.0
const GAP := 8.0
const DIVIDER := 26.0
const SIZE := Vector2(TILE * 8 + GAP * 6 + DIVIDER, 84)
const GOLD := Color("ffbe26")
const LILAC := Color("b69cff")

var _items: Array = [[], []]  # оружие и плёнки: [id, уровень]
var _offered: Array = []
var _time := 0.0


func _init() -> void:
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func show_kit(loadout, offered: Array) -> void:
	_offered = offered
	_items = [[], []]
	var ids: Array = loadout.levels.keys()
	ids.sort()
	for id: String in ids:
		var kind: String = Upgrades.CATALOG[id]["kind"]
		if kind != "special":
			_items[0 if kind == "weapon" else 1].append([id, loadout.level(id)])


func tick(delta: float) -> void:
	_time += delta
	queue_redraw()


func _draw() -> void:
	for group in 2:
		for i in 4:
			var at := Vector2(i * (TILE + GAP) + group * (4 * TILE + 3 * GAP + DIVIDER), 0)
			var items: Array = _items[group]
			if i < items.size():
				_draw_item(at, items[i][0], items[i][1])
			else:
				_draw_empty(at)
	var x := 4 * TILE + 3 * GAP + DIVIDER / 2.0
	draw_line(Vector2(x, 12), Vector2(x, TILE - 12), Color(LILAC, 0.45), 3.0)


func _draw_empty(at: Vector2) -> void:
	var box := _box(Color(1, 1, 1, 0.03), Color(LILAC, 0.22), 2)
	draw_style_box(box, Rect2(at, Vector2.ONE * TILE))


func _draw_item(at: Vector2, id: String, level: int) -> void:
	var def: Dictionary = Upgrades.CATALOG[id]
	var color := Art.PINK
	if def.has("parts"):
		color = GOLD
	elif def["kind"] == "weapon":
		color = Art.CYAN
	elif def.get("echo", false):
		color = LILAC
	var is_offered := _offered.has(id) or _is_part_offered(id)
	var beat := 0.5 + 0.5 * sin(_time * 5.0)
	if is_offered:
		draw_style_box(
			_box(Color(color, 0.20 + 0.20 * beat), Color.TRANSPARENT, 0), Rect2(at, Vector2.ONE * TILE).grow(6)
		)
	draw_style_box(_box(Color("24143f"), color, 4 if is_offered else 2), Rect2(at, Vector2.ONE * TILE))
	draw_texture_rect_region(Upgrades.SHEET, Rect2(at + Vector2(7, 1), Vector2(58, 58)), Upgrades.icon_of(id))
	var count := int(def.get("max", 1))
	var wide := (TILE - 16.0 - (count - 1) * 3.0) / count
	for k in count:
		var pip := Rect2(at + Vector2(8 + k * (wide + 3.0), TILE - 12), Vector2(wide, 6))
		draw_rect(pip, color if k < level else Color(color, 0.22))


## Вещь уйдёт в предложенный монтаж.
func _is_part_offered(id: String) -> bool:
	for offer: String in _offered:
		if Upgrades.CATALOG[offer].get("parts", []).has(id):
			return true
	return false


func _box(fill: Color, border: Color, width: int) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = border
	box.set_border_width_all(width)
	box.set_corner_radius_all(13)
	return box
