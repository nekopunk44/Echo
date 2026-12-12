extends RefCounted
## Левая рука героя: ею он по очереди берёт всё оружие, кроме своего, — своё всегда в правой. Кадры жестов общие,
## предмет лежит отдельным листом и рисуется поверх: пальцы на нём уже вырезаны (tools/blender/left_hand.py).
## Оружие, которого здесь нет, пока срабатывает само рядом с героем (weapons/weapon_props.gd).

const Cells := preload("res://actors/left_cells.gd")
const OwnCells := preload("res://actors/own_cells.gd")

const ITEMS := {
	"flash": "camera",
	"popgun": "popcorn",
	"pricetags": "tags",
	"remote": "remote",
	"flashlight": "torch",
	"cassette": "tape",
	"bat": "bat",
	"rewind": "rewind",
	"homerun": "homerun",
	"stopframe": "stopframe",
	"clearance": "clearance",
}  # каким предметом бьёт оружие
# Что бросают и чем бьют, а не наводят: у этих жестов свой лист героя. Ряды: стоя, замах на бегу, удар на бегу.
const STROKES := {
	"tags": "throw", "tape": "throw", "rewind": "throw", "clearance": "throw", "bat": "hit", "homerun": "hit"
}
const LAMPS := ["torch", "stopframe"]  # этим светят: рука держит предмет, пока горит луч
# Чем становится своё оружие героя после монтажа. Оно лежит отдельным листом поверх правой руки, на каждый лист героя —
# свой: own_fight, own_between, own_left…
const OWN := {"clerk": "rewind", "courier": "homerun", "guard": "stopframe", "projectionist": "stopframe"}
const OWN_PARTS := ["own_fight", "own_between", "own_left", "own_throw", "own_hit"]
const ROWS := {"throw": ["throw", "winddash", "throwdash"], "hit": ["hit", "hitwind", "hitdash"]}
# Докуда ищет цель, если не по своему радиусу.
const REACH := {"popgun": 520.0, "pricetags": 520.0, "clearance": 520.0, "cassette": 600.0, "rewind": 600.0}
# Стоя: какие кадры идут, пока рука замахивается, с какого начинается сам бросок и какой последний.
const WINDS := {"throw": [7, 0, 1], "hit": [0, 1, 2, 3, 4]}
const BLOWS := {"throw": [2, 6], "hit": [5, 10]}
const LEGS := 16  # кадров в круге бега
const RAISE_TIME := 0.14  # с: за столько до выстрела рука поднимает предмет
const WAIT := 0.3  # с: столько оружие ждёт занятую руку, потом срабатывает само
const MOVES := ["raise", "aim", "gain"]

static var _asked := {}  # листы, которые грузятся в стороне, пока игрок выбирает плёнку
static var _sheets := {}  # листы нужны не каждому забегу: грузятся, когда оружие появилось, и живут до смены героя

var hero := ""
var item := ""
var is_worn := false  # своё оружие собрано монтажом: поверх правой руки рисуется новое


func _init(whose: String) -> void:
	hero = whose


## Какое оружие сейчас в наборе: собранное монтажом из своего выглядит иначе.
func wear(loadout: RefCounted) -> void:
	is_worn = loadout.level(OWN.get(hero, "")) > 0


## Нарисован ли у этого героя предмет для оружия id.
func owns(id: String) -> bool:
	return ITEMS.has(id) and Cells.CELLS.has("%s_%s" % [hero, ITEMS[id]])


func knows() -> bool:
	return Cells.CELLS.has(hero + "_left")


## Взять предмет для оружия id; без предмета рука поднимается пустой, и на его месте рисуют значок оружия.
func take(id: String) -> void:
	item = ITEMS[id] if owns(id) else ""
	sheet("left")
	if item != "":
		sheet(item)
	if STROKES.has(item):
		sheet(STROKES[item])


func sheet(part: String, is_mask: bool = false) -> Texture2D:
	var file := _file(hero, part, is_mask)
	if not _sheets.has(file):
		for old: String in _sheets.keys():
			if not old.get_file().begins_with(hero):
				_sheets.erase(old)
		_sheets[file] = _fetch(file)
	return _sheets[file]


static func _file(whose: String, part: String, is_mask: bool) -> String:
	return "res://assets/heroes/%s_%s%s" % [whose, part, "_mask.png" if is_mask else ".webp"]


## Заранее загрузить листы для оружия ids в стороне от игры: лист весит мегабайты, и посреди боя его загрузка — это
## остановка на полсекунды. with_masks — ещё и силуэты для копий.
static func prepare(whose: String, ids: Array, with_masks: bool) -> void:
	if DisplayServer.get_name() == "headless":  # видеосервер без экрана путается, если картинки грузит поток
		return
	for id: String in ids:
		var parts: Array = []
		if OWN.get(whose, "") == id:
			parts = OWN_PARTS.filter(func(part: String) -> bool: return OwnCells.CELLS.has("%s_%s" % [whose, part]))
		elif ITEMS.has(id) and Cells.CELLS.has("%s_%s" % [whose, ITEMS[id]]):
			parts = ["left", ITEMS[id], STROKES.get(ITEMS[id], "left")]
		for part: String in parts:
			for is_mask: bool in [false, true] if with_masks else [false]:
				var file := _file(whose, part, is_mask)
				if not _sheets.has(file) and not _asked.has(file):
					_asked[file] = true
					ResourceLoader.load_threaded_request(file)


static func _fetch(file: String) -> Texture2D:
	return ResourceLoader.load_threaded_get(file) if _asked.erase(file) else load(file)


## Ряд и номер кадра: move — движение, clock — сколько его долей прошло (на долю два кадра, а замах длится одну),
## leg — кадр бега или -1, если герой стоит.
func frame(move: String, clock: float, leg: int) -> Array:
	if move == "gain":
		return ["gain", mini(int(clock * 2.0), 2)]
	if STROKES.has(item):
		var stroke: String = STROKES[item]
		if leg >= 0:
			return [ROWS[stroke][1 if move == "raise" else 2], leg]
		if move == "raise":
			var wind: Array = WINDS[stroke]
			return [stroke, wind[mini(int(clock * wind.size()), wind.size() - 1)]]
		return [stroke, mini(BLOWS[stroke][0] + int((clock - 1.0) * 2.0), BLOWS[stroke][1])]
	return ["aim", mini(int(clock * 2.0), 1 if move == "raise" else 6)] if leg < 0 else ["aimdash", leg]


## Какой лист героя нужен этому ряду.
func body(place: Array) -> String:
	for part: String in ROWS:
		if place[0] in ROWS[part]:
			return part
	return "left"


func cell(place: Array, view: int) -> Array:
	return Cells.CELLS[hero + "_" + body(place)]["%s_v%d" % [place[0], view]][place[1]]


## Кадр предмета; пусто — его уже выпустили из руки.
func item_cell(place: Array, view: int, what: String = item) -> Array:
	var row: Array = Cells.CELLS[hero + "_" + what].get("%s_v%d" % [place[0], view], [])
	return row[place[1]] if place[1] < row.size() else []


## Кадр своего оружия после монтажа для листа part; пусто — в руке его нет или его не видно за героем.
func own_cell(part: String, row: String, number: int) -> Array:
	var cells: Array = OwnCells.CELLS.get("%s_%s" % [hero, part], {}).get(row, [])
	return cells[number] if number < cells.size() else []


## Откуда вылетает выстрел: у предмета, который наводят, — его дуло, у брошенного и у биты — ладонь.
func shot_spot(place: Array, view: int) -> Vector2:
	return spot("hand" if STROKES.has(item) else "muzzle", place, view)


## Точка на герое или предмете: muzzle — дуло или лампа, glass — стекло фонаря, hand — ладонь. От точки между ступнями.
func spot(mark: String, place: Array, view: int) -> Vector2:
	var rows: Dictionary = Cells.CELLS[hero + "_" + (item if mark == "muzzle" else body(place))]
	var at: Array = rows["%s_%s_v%d" % [mark, place[0], view]][place[1]]
	return Vector2(at[0], at[1])
