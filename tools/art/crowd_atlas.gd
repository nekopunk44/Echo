extends Node
## Общая картинка толпы: все враги, осколок опыта и тень на одном листе, чтобы actors/crowd.gd рисовал их разом.
## Запуск после правки спрайта врага или его высоты в игре:
## godot --headless --path . res://tools/art/crowd_atlas.tscn, затем godot --headless --path . --import
## Пишет assets/crowd/crowd.png и actors/crowd_cells.gd (где на листе чья ячейка).

const Enemy := preload("res://actors/enemy.gd")

const SHEET := Vector2i(1024, 1024)
const DETAIL := 2.0  # пикселей листа на единицу вёрстки: столько показывает телефон с экраном 1440
const GAP := 8  # уменьшенные копии листа не должны подмешивать соседа
const SHARD_H := 44
const SHADOW := 64
const OUT_PNG := "res://assets/crowd/crowd.png"
const OUT_CELLS := "res://actors/crowd_cells.gd"

var _sheet: Image
var _pen := Vector2i(GAP, GAP)
var _row := 0


func _ready() -> void:
	_sheet = Image.create(SHEET.x, SHEET.y, false, Image.FORMAT_RGBA8)
	var kinds := Enemy.SPRITE_NAME.keys()
	kinds.sort_custom(func(a, b): return Enemy.SPRITE_H[a] > Enemy.SPRITE_H[b])  # высокие вместе: меньше пустот
	var lines := {}
	for kind in kinds:
		var sprite := _load("res://assets/enemy_%s.png" % Enemy.SPRITE_NAME[kind])
		lines[kind] = _place(sprite, roundi(Enemy.SPRITE_H[kind] * DETAIL))
	var shard := _place(_load("res://assets/pickup_xp_film.png"), roundi(SHARD_H * DETAIL))
	var shadow := _place(_blob(), SHADOW)
	_sheet.fix_alpha_edges()
	_sheet.save_png(OUT_PNG)
	var text := "extends RefCounted\n"
	text += "## Ячейки листа assets/crowd/crowd.png в долях листа. Пишет tools/art/crowd_atlas.gd, руками не правится.\n\n"
	text += "const SHARD := %s\nconst SHADOW := %s\nconst ENEMIES := {\n" % [shard, shadow]
	kinds.sort()
	for kind in kinds:
		text += "\t%d: %s,\n" % [kind, lines[kind]]
	var file := FileAccess.open(OUT_CELLS, FileAccess.WRITE)
	file.store_string(text + "}\n")
	file.close()
	get_tree().quit()


func _load(path: String) -> Image:
	var image := Image.load_from_file(ProjectSettings.globalize_path(path))
	image.convert(Image.FORMAT_RGBA8)
	return image


func _place(image: Image, height: int) -> String:
	image.resize(roundi(float(height) * image.get_width() / image.get_height()), height, Image.INTERPOLATE_LANCZOS)
	var size := image.get_size()
	if _pen.x + size.x + GAP > SHEET.x:
		_pen = Vector2i(GAP, _pen.y + _row + GAP)
		_row = 0
	assert(_pen.y + size.y + GAP <= SHEET.y, "лист мал: увеличьте SHEET")
	_sheet.blit_rect(image, Rect2i(Vector2i.ZERO, size), _pen)
	var cell := Rect2(Vector2(_pen) / Vector2(SHEET), Vector2(size) / Vector2(SHEET))
	_pen.x += size.x + GAP
	_row = maxi(_row, size.y)
	return "Rect2(%.6f, %.6f, %.6f, %.6f)" % [cell.position.x, cell.position.y, cell.size.x, cell.size.y]


## Тень: ровное пятно с мягким краем.
func _blob() -> Image:
	var image := Image.create(SHADOW, SHADOW, false, Image.FORMAT_RGBA8)
	for y in SHADOW:
		for x in SHADOW:
			var d := Vector2(x + 0.5, y + 0.5).distance_to(Vector2.ONE * SHADOW / 2.0) / (SHADOW / 2.0)
			image.set_pixel(x, y, Color(0, 0, 0, 0.34 * smoothstep(1.0, 0.72, d)))
	return image
