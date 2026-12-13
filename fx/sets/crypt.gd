extends RefCounted
## «Ужасы», третье место: склеп под замком, в котором снимают кино. Поля описаны в horror.gd. Здесь почти темно (DARK):
## видно только вокруг героя и огней, см. darkness.gdshader. Из пола хватают костяные руки (HAZARD), а из саркофагов
## поднимаются мумии (AMBUSH).

const Cells := preload("res://fx/sets/crypt_cells.gd")

const FOLDER := "res://assets/biomes/crypt/"
const FILM := "horror"
const HAZARD := preload("res://fx/grave_hands.gd")
const AMBUSH := {"item": "sarcophagus", "kind": 16, "left": "sarcophagus_open", "step": 104.0, "limit": 2}
const DARK := 0.80  # насколько темно там, куда не достаёт свет
const LOOK := {
	"light": Color(1.18, 1.26, 1.22),
	"shade": Color(0.66, 0.74, 0.78),
	"fog": Color(0.12, 0.26, 0.25),
	"block": 128.0,
	"paved": 0.55,
}
# Зеленоватые огоньки поднимаются из щелей.
const MOTES := {
	"color": Color(0.45, 1.0, 0.72, 0.45),
	"amount": 22,
	"life": 6.0,
	"velocity": Vector2(0, -14),
	"spread": 60.0,
	"size": Vector2(0.04, 0.11),
	"streak": false,
}
const THUNDER := false
const SCENES := [
	# галерея: ниши с костями и арка из черепов
	[
		["niches", 86, 88],
		["niches", 220, 168],
		["arch", 346, 244],
		["niches", 478, 322],
		["wall_low", 612, 402],
		["torch", 262, 286],
		["torch", 430, 384],
		["sarcophagus", 140, 330],
		["brazier", 600, 170],
		["bones_flat", 330, 470],
		["sarcophagus", 470, 590],
		["urns", 120, 590],
	],
	# алтарь и четыре саркофага вокруг
	[
		["altar", 380, 210],
		["grave_slab", 290, 300, true],
		["brazier", 240, 190],
		["brazier", 520, 340],
		["sarcophagus", 120, 340],
		["sarcophagus", 420, 500],
		["ossuary", 610, 180],
		["bone_heap", 620, 560],
		["torch", 230, 560],
		["puddle", 260, 450],
	],
	# фамильный ряд: саркофаги стоят ступенькой
	[
		["sarcophagus", 150, 160],
		["sarcophagus", 330, 268],
		["sarcophagus", 510, 376],
		["torch", 250, 190],
		["torch", 440, 300],
		["coffins", 600, 180],
		["angel", 130, 440],
		["grave_slab", 330, 480],
		["bones_flat", 560, 560],
		["urns", 250, 620],
	],
	# съёмочная площадка: плачущий ангел и камера
	[
		["angel", 400, 210],
		["film_camera", 590, 330],
		["brazier", 260, 240],
		["coffins", 130, 180],
		["urns", 500, 130],
		["puddle", 390, 360],
		["torch", 600, 520],
		["sarcophagus", 190, 500],
		["bone_heap", 420, 610],
		["bones_flat", 90, 350],
	],
	# ротонда: четыре колонны из черепов вокруг зелёного огня
	[
		["brazier", 360, 300],
		["ossuary", 150, 190],
		["ossuary", 570, 190],
		["ossuary", 150, 430],
		["ossuary", 570, 430],
		["angel", 360, 100],
		["grave_slab", 250, 360],
		["grave_slab", 470, 360, true],
		["sarcophagus", 330, 600],
		["torch", 620, 620],
	],
	# решётка в углу
	[
		["grate", 120, 170],
		["grate", 256, 251],
		["niches", 440, 251, true],
		["niches", 576, 170, true],
		["torch", 348, 190],
		["sarcophagus", 400, 420],
		["torch", 200, 400],
		["urns", 560, 380],
		["bone_heap", 600, 570],
		["puddle", 200, 570],
		["altar", 380, 640],
	],
]
const LIGHTS := {
	"torch": [Vector2(0, -94), Color(1.0, 0.52, 0.16), 250.0],
	"brazier": [Vector2(0, -62), Color(0.25, 1.0, 0.60), 230.0],
	"altar": [Vector2(-30, -74), Color(1.0, 0.58, 0.22), 180.0],
	"ossuary": [Vector2(0, -148), Color(1.0, 0.58, 0.22), 130.0],
	"niches": [Vector2(-42, -92), Color(1.0, 0.55, 0.20), 130.0],
	"coffins": [Vector2(18, -92), Color(1.0, 0.58, 0.22), 110.0],
	"sarcophagus_open": [Vector2(-24, -36), Color(0.20, 0.90, 0.52), 140.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.9, 1.0), 80.0],
}
const WORDS := []
const FLAT := ["grave_slab", "puddle", "bones_flat"]
const STRIPS := {
	"niches": [8, Vector2(55, 48)],
	"wall_low": [8, Vector2(55, 48)],
	"grate": [8, Vector2(63, 46)],
	"arch": [4, Vector2(45, 45)],
	"sarcophagus": [6, Vector2(-23, 46)],
	"sarcophagus_open": [6, Vector2(-23, 46)],
	"coffins": [4, Vector2(-20, 34)],
	"altar": [5, Vector2(15, 39)],
}
const SOLID := {
	"niches": [[[Vector2(-60, -36), Vector2(60, 36)], 17.0]],
	"wall_low": [[[Vector2(-60, -36), Vector2(60, 36)], 14.0]],
	"grate": [[[Vector2(-62, -37), Vector2(62, 37)], 10.0]],
	"arch": [[[Vector2(-45, -27)], 21.0], [[Vector2(45, 27)], 21.0]],
	"sarcophagus": [[[Vector2(-76, 14), Vector2(23, -46), Vector2(76, -14), Vector2(-23, 46)], 2.0]],
	"sarcophagus_open": [[[Vector2(-76, 14), Vector2(23, -46), Vector2(76, -14), Vector2(-23, 46)], 2.0]],
	"coffins": [[[Vector2(-26, 16), Vector2(26, -16)], 24.0]],
	"altar": [[[Vector2(-65, -9), Vector2(-15, -39), Vector2(65, 9), Vector2(15, 39)], 2.0]],
	"angel": [[[Vector2.ZERO], 31.0]],
	"ossuary": [[[Vector2.ZERO], 30.0]],
	"torch": [[[Vector2.ZERO], 14.0]],
	"brazier": [[[Vector2.ZERO], 24.0]],
	"urns": [[[Vector2(-12, 0), Vector2(18, -4)], 20.0]],
	"bone_heap": [[[Vector2(-16, 0), Vector2(16, 0)], 26.0]],
	"film_camera": [[[Vector2.ZERO], 20.0]],
}
