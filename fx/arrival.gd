extends Node2D
## Прибытие в фильм: рядом с местом героя открывается портал цвета жанра, из него вырастает Цензор с героем за
## шиворот, разглядывает его, размахивается и вышвыривает. Герой кувырком приземляется — и с этого мига им управляет
## игрок (сигнал landed), а Цензор ещё щёлкает ножницами вслед и уходит вниз. Кадры снимает tools/blender/arrival.py.
## Первый раз за запуск сцена идёт целиком, дальше быстрее; касание проматывает её до приземления.

signal landed

const Cells := preload("res://fx/arrival_cells.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const PortalScript := preload("res://ui/portal_drag.gd")
const PortalShader := preload("res://ui/portal.gdshader")
const SHEET := "res://assets/heroes/%s_arrive.webp"

const METRE := 51.6  # единиц игры в метре, как у hero_sprite.gd
const SQUASH := 0.371
const LANDS := Vector2(1.80, 0.30 * SQUASH) * METRE  # где герой приземляется: от середины портала
const WIDTH := 0.80 * METRE
const HOLE_SCALE := 0.30  # портал рисуется крупнее и сжимается: растр мельче, под стать бою
const FPS := 12.0
const QUICK := 19.0
const DELAY := 0.30  # сначала видно пустой уровень
const OPEN := 3.0  # кадров на открытие
const THROW := 17
const DOWN := 22
const FREE := 25  # кадр, с которого героя рисует бой
const LENS := 1.75  # наезд камеры на время сцены
const SIGHT := Vector2(LANDS.x * 0.52, -46.0)  # куда она смотрит: между порталом и местом приземления
const CLOSE := 4.0  # кадров на закрытие
const SOUNDS := [
	[0, "focus_on", 1.25, -5.0],
	[5, "wave", 1.2, -6.0],
	[10, "switch", 0.8, 0.0],
	[12, "switch", 1.0, 0.0],
	[14, "switch", 0.7, 0.0],
	[16, "dash", 0.8, 5.0],
	[17, "hit", 0.6, 6.0],
	[22, "stamp", 1.1, 0.0],
	[22, "snip", 1.0, -3.0],
	[24, "snip", 1.1, -3.0],
	[30, "focus_off", 1.2, -8.0],
]

static var _seen := {}  # чьё прибытие уже показывали

var main
var is_landed := false
var _rows: Array = []
var _sheet: Texture2D
var _time := -DELAY
var _pace := FPS
var _heard := 0
var _lamp := Color.WHITE
var _hole := ColorRect.new()
var _look := ShaderMaterial.new()
var _motes: Array = []
var _sight := Node2D.new()


func _init(hero: String, film: String) -> void:
	z_index = 1
	_rows = Cells.CELLS[hero]
	_sheet = load(SHEET % hero)
	_pace = QUICK if _seen.has(hero) else FPS
	_seen[hero] = true
	_look.shader = PortalShader
	var tones: Array = PortalScript.FILMS[film]
	for i in 3:
		var tone: Color = tones[i]
		var row := PackedVector3Array()
		for k in 4:
			row.append(Vector3(tone.r, tone.g, tone.b))
		_look.set_shader_parameter(["deep", "middle", "bright"][i], row)
	_lamp = tones[2]
	_hole.size = Vector2(900, 560)
	_hole.scale = Vector2.ONE * HOLE_SCALE
	_hole.position = -_hole.size * HOLE_SCALE / 2.0
	_hole.material = _look
	_hole.show_behind_parent = true
	_hole.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_look.set_shader_parameter("centre", _hole.size / 2.0)
	_look.set_shader_parameter("squash", SQUASH)
	add_child(_hole)
	_sight.position = SIGHT
	add_child(_sight)
	_place()


func _ready() -> void:
	main.cam.close_up(_sight, LENS)


## Касание: сразу к приземлению.
func skip() -> void:
	if _time > 0.25 and _time * _pace < DOWN:
		_time = DOWN / _pace
		_heard = DOWN


func _process(delta: float) -> void:
	_time += minf(delta, 0.05)
	var step := floori(_time * _pace)
	while _heard <= step and _heard < _rows.size():
		_cue(_heard)
		_heard += 1
	if not is_landed and step >= FREE:
		is_landed = true
		landed.emit()
	if _time * _pace >= _rows.size() + CLOSE:
		queue_free()
		return
	_run_motes(delta)
	_place()
	queue_redraw()


func _cue(frame: int) -> void:
	for cue: Array in SOUNDS:
		if cue[0] == frame:
			Sound.play(cue[1], cue[2], cue[3])
	if frame == THROW:
		main.cam.shake(0.18)
	elif frame == DOWN:
		main.cam.shake(0.32)
		main.spawn_burst(position + LANDS, Color("fff4e0"))


## Портал распахивается с перелётом, дрожит, в конце схлопывается.
func _place() -> void:
	var now := _time * _pace
	var k := clampf(now / OPEN, 0.0, 1.0)
	var wide := 1.0 - pow(1.0 - k, 3.0) + 0.18 * sin(PI * k)
	wide *= 1.0 - smoothstep(0.0, 1.0, (now - _rows.size()) / CLOSE)
	wide *= 1.0 + 0.02 * sin(_time * 17.0)
	_hole.visible = wide > 0.02
	_look.set_shader_parameter("radius", maxf(WIDTH / HOLE_SCALE * wide, 1.0))
	_look.set_shader_parameter("clock", _time)


func _run_motes(delta: float) -> void:
	if _hole.visible and _motes.size() < 26 and _time > 0.0:
		var spot := Vector2(randf_range(-0.9, 0.9), randf_range(-0.6, 0.8) * SQUASH) * WIDTH
		_motes.append([spot, randf_range(45.0, 120.0), 0.0, randf_range(0.35, 0.8)])
	for mote: Array in _motes:
		mote[0].y -= mote[1] * delta
		mote[2] += delta
	_motes = _motes.filter(func(mote: Array) -> bool: return mote[2] < mote[3])


func _draw() -> void:
	if _hole.visible:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
		FxKit.glow(self, Vector2.ZERO, WIDTH * 2.6, Color(_lamp, 0.30))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var frame := floori(_time * _pace)
	if frame >= THROW and frame < FREE:  # тень ждёт героя на полу
		var near := clampf((frame - THROW) / float(DOWN - THROW), 0.2, 1.0)
		draw_set_transform(LANDS, 0.0, Vector2(1.0, 0.42))
		draw_circle(Vector2.ZERO, 21.0 * near, Color(0.04, 0.01, 0.08, 0.45 * near))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if frame >= 0 and frame < _rows.size():
		var row: Array = _rows[frame]
		var zoom := METRE / Cells.PX_PER_METER
		var place := Rect2(Vector2(row[4], row[5]) * zoom, Vector2(row[2], row[3]) * zoom)
		draw_texture_rect_region(_sheet, place, Rect2(row[0], row[1], row[2], row[3]))
	for mote: Array in _motes:
		var fade := clampf(1.0 - mote[2] / mote[3], 0.0, 1.0)
		draw_line(mote[0], mote[0] - Vector2(0.0, mote[1] * 0.07), Color(_lamp, 0.85 * fade), 1.6 * fade + 0.4)
	if frame == DOWN:  # удар о пол
		for i in 9:
			var way := Vector2.from_angle(i * TAU / 9.0 + 0.2) * Vector2(1.0, 0.45)
			draw_line(LANDS + way * 20.0, LANDS + way * 36.0, Color("fff4e0"), 3.0)
