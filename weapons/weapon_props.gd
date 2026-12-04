extends RefCounted
## Вспышки реквизита и ручное оружие вокруг героя или копии: рисуются в _draw() без дочерних узлов.

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const UpgradesScript := preload("res://weapons/upgrades.gd")
const IconAtlas := preload("res://assets/upgrade_icons.svg")

const MAX_SLOTS := 6
const ATLAS_CELL := 128
const ATLAS_COLS := 6
const FLASH_SIZE := 36.0
const FLASH_DIST := 40.0
const FLASH_DRIFT := 12.0
const FLASH_GLOW_R := 30.0
const POP_TIME := 0.08
const HOLD_TIME := 0.06
const FADE_TIME := 0.25
const TOTAL_TIME := POP_TIME + HOLD_TIME + FADE_TIME
const OVERLAP_RAD := 0.35  # 20°: разводим вспышки, если два оружия выстрелили в один сектор
const HELD_SIZE := 40.0
const HELD_DIST := 26.0
const HELD_GLOW_R := 26.0
const HELD_TURN_SPEED := 18.0
const CHEST_OFS := Vector2(0.0, -6.0)

# Заранее выделенные слоты под вспышки, чтобы не делать append во время боя.
var _ids: Array[String] = []
var _dirs := PackedVector2Array()
var _times := PackedFloat32Array()
var _held_id := ""
var _held_dir := Vector2.RIGHT
var _held_angle := 0.0


func _init() -> void:
	_ids.resize(MAX_SLOTS)
	_dirs.resize(MAX_SLOTS)
	_times.resize(MAX_SLOTS)
	clear()


func clear() -> void:
	for i in MAX_SLOTS:
		_ids[i] = ""
		_dirs[i] = Vector2.RIGHT
		_times[i] = 0.0
	_held_id = ""


func trigger(id: String, dir: Vector2) -> void:
	var base_dir := dir.normalized() if dir != Vector2.ZERO else Vector2.RIGHT
	var slot := _pick_slot(id)
	_ids[slot] = id
	_dirs[slot] = _spread_dir(slot, base_dir)
	_times[slot] = TOTAL_TIME


func set_held(id: String, dir: Vector2, delta: float) -> void:
	if id.is_empty():
		_held_id = ""
		return
	var target := dir.angle() if dir != Vector2.ZERO else 0.0
	if _held_id != id:
		_held_id = id
		_held_angle = target
	else:
		_held_angle = lerp_angle(_held_angle, target, minf(1.0, HELD_TURN_SPEED * delta))
	_held_dir = Vector2.from_angle(_held_angle)


func tick(delta: float) -> void:
	for i in MAX_SLOTS:
		if _times[i] > 0.0:
			_times[i] = maxf(0.0, _times[i] - delta)
			if _times[i] <= 0.0:
				_ids[i] = ""


func draw(ci: CanvasItem, alpha: float = 1.0, hand_ofs: Vector2 = Vector2.ZERO) -> void:
	if not _held_id.is_empty():
		_draw_held(ci, alpha, hand_ofs)
	for i in MAX_SLOTS:
		if _times[i] > 0.0 and not _ids[i].is_empty():
			_draw_flash(ci, i, alpha)


func _pick_slot(id: String) -> int:
	var empty := -1
	var oldest := 0
	for i in MAX_SLOTS:
		if _ids[i] == id:
			return i
		if _times[i] <= 0.0 and empty == -1:
			empty = i
		if _times[i] < _times[oldest]:
			oldest = i
	return empty if empty != -1 else oldest


func _spread_dir(slot: int, base_dir: Vector2) -> Vector2:
	if not _has_conflict(slot, base_dir):
		return base_dir
	var first := base_dir.rotated(OVERLAP_RAD)
	if not _has_conflict(slot, first):
		return first
	var second := base_dir.rotated(-OVERLAP_RAD)
	if not _has_conflict(slot, second):
		return second
	return base_dir.rotated(OVERLAP_RAD if slot % 2 == 0 else -OVERLAP_RAD)


func _has_conflict(slot: int, dir: Vector2) -> bool:
	for i in MAX_SLOTS:
		if i != slot and _times[i] > 0.0 and absf(_dirs[i].angle_to(dir)) < OVERLAP_RAD:
			return true
	return false


func _draw_held(ci: CanvasItem, alpha: float, hand_ofs: Vector2) -> void:
	var pos := CHEST_OFS + hand_ofs + _held_dir * HELD_DIST
	var col := _weapon_color(_held_id)
	FxKit.glow(ci, pos, HELD_GLOW_R, Color(col, 0.4 * alpha))
	var sy := -1.0 if cos(_held_angle) < 0.0 else 1.0
	ci.draw_set_transform(pos, _held_angle, Vector2(1.0, sy))
	var rect := Rect2(-HELD_SIZE * 0.5, -HELD_SIZE * 0.5, HELD_SIZE, HELD_SIZE)
	ci.draw_texture_rect_region(IconAtlas, rect, _icon_region(_held_id), Color(1.0, 1.0, 1.0, alpha))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_flash(ci: CanvasItem, slot: int, alpha: float) -> void:
	var elapsed := TOTAL_TIME - _times[slot]
	var scale := 1.0
	var fade := 1.0
	var dist := FLASH_DIST
	if elapsed < POP_TIME:
		scale = lerpf(0.6, 1.15, elapsed / POP_TIME)
	elif elapsed < POP_TIME + HOLD_TIME:
		scale = lerpf(1.15, 1.0, (elapsed - POP_TIME) / HOLD_TIME)
	else:
		var k := (elapsed - POP_TIME - HOLD_TIME) / FADE_TIME
		fade = 1.0 - k
		dist = FLASH_DIST + FLASH_DRIFT * k
	var pos := _dirs[slot] * dist
	var col := _weapon_color(_ids[slot])
	FxKit.glow(ci, pos, FLASH_GLOW_R * scale, Color(col, 0.55 * fade * alpha))
	var side := FLASH_SIZE * scale
	var rect := Rect2(pos - Vector2(side * 0.5, side * 0.5), Vector2(side, side))
	ci.draw_texture_rect_region(IconAtlas, rect, _icon_region(_ids[slot]), Color(1.0, 1.0, 1.0, fade * alpha))


func _icon_region(id: String) -> Rect2:
	var def: Dictionary = UpgradesScript.CATALOG.get(id, {})
	var icon_index := int(def.get("icon", 21))
	var col := icon_index % ATLAS_COLS
	var row := floori(float(icon_index) / float(ATLAS_COLS))
	return Rect2(col * ATLAS_CELL, row * ATLAS_CELL, ATLAS_CELL, ATLAS_CELL)


func _weapon_color(id: String) -> Color:
	var col := Art.CYAN
	match id:
		"bat", "flashlight", "rewind", "homerun", "stopframe", "clearance":
			col = Art.YELLOW
		"remote":
			col = Color("b69cff")
		"popgun":
			col = Color("ff8a00")
		"pricetags":
			col = Art.PINK
		"flash":
			col = Art.WHITE
	return col
