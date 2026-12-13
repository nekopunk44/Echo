extends RefCounted
## «Ужасы», последнее место: лаборатория безумного учёного, в которой снимают кино. Поля описаны в horror.gd. По полу
## бегут разряды (HAZARD), из баков выскакивают питомцы (AMBUSH), а среди врагов появляется Лаборант (GUESTS).

const Cells := preload("res://fx/sets/lab_cells.gd")

const FOLDER := "res://assets/biomes/lab/"
const FILM := "horror"
const HAZARD := preload("res://fx/floor_arc.gd")
const AMBUSH := {"item": "tank", "kind": 7, "left": "tank_broken", "step": 70.0, "limit": 4}
const GUESTS := [17, 17]  # эти враги добавляются к врагам фильма
const LOOK := {
	"light": Color(1.12, 1.16, 1.20),
	"shade": Color(0.52, 0.56, 0.70),
	"fog": Color(0.20, 0.28, 0.30),
	"block": 128.0,
	"paved": 0.56,
}
# Искры от катушек.
const MOTES := {
	"color": Color(0.66, 0.60, 1.0, 0.6),
	"amount": 20,
	"life": 2.6,
	"velocity": Vector2(0, -46),
	"spread": 70.0,
	"size": Vector2(0.03, 0.08),
	"streak": false,
}
const THUNDER := false
const SCENES := [
	# вход: кафельная стена, шлюз, кабели
	[
		["wall", 86, 88],
		["wall_low", 220, 168],
		["arch", 346, 244],
		["wall", 478, 322],
		["wall", 612, 402],
		["grate_floor", 250, 306, true],
		["surgical", 540, 250],
		["tesla", 130, 330],
		["drums", 350, 470],
		["cables", 200, 480],
		["console", 600, 620],
	],
	# операционная: стол под лампой, генератор, кресло
	[
		["operating", 350, 260],
		["surgical", 440, 220],
		["generator", 150, 150],
		["cables", 250, 200],
		["chair", 560, 380],
		["tank", 610, 170],
		["bench", 200, 470],
		["brain", 420, 480],
		["cage", 120, 630],
	],
	# питомник: баки в ряд и клетки
	[
		["tank", 150, 140],
		["tank", 270, 212],
		["tank", 390, 284],
		["tank", 510, 356],
		["console", 560, 150],
		["grate_floor", 300, 340],
		["cage", 130, 360],
		["cage", 220, 420],
		["drums", 440, 520],
		["tesla", 620, 590],
		["blackboard", 230, 620],
	],
	# съёмочная площадка: доска, камера, столы
	[
		["blackboard", 400, 170],
		["film_camera", 230, 330, true],
		["surgical", 130, 220],
		["bench", 560, 300],
		["cabinet", 620, 130],
		["brain", 320, 420],
		["chair", 480, 470],
		["cables", 180, 480],
		["tank", 610, 580],
		["generator", 260, 630],
	],
	# катушки стоят квадратом, между ними решётка
	[
		["tesla", 180, 180],
		["tesla", 540, 180],
		["tesla", 180, 450],
		["tesla", 540, 450],
		["grate_floor", 360, 320],
		["cables", 360, 210],
		["brain", 360, 110],
		["drums", 380, 590],
		["cage", 620, 620],
	],
	# угол: кафель, шкафы с банками, стол
	[
		["wall", 120, 170],
		["wall", 256, 251],
		["wall_low", 440, 251, true],
		["wall", 576, 170, true],
		["surgical", 348, 200],
		["cabinet", 140, 390],
		["cabinet", 220, 438],
		["bench", 470, 440],
		["operating", 590, 600],
		["tank", 130, 620],
	],
]
const LIGHTS := {
	"tesla": [Vector2(0, -112), Color(0.52, 0.44, 1.0), 220.0],
	"tank": [Vector2(-8, -56), Color(0.48, 0.95, 0.25), 180.0],
	"tank_broken": [Vector2(-10, -18), Color(0.48, 0.95, 0.25), 120.0],
	"surgical": [Vector2(-26, -84), Color(0.72, 0.86, 1.0), 230.0],
	"brain": [Vector2(0, -60), Color(1.0, 0.28, 0.58), 150.0],
	"generator": [Vector2(-8, -84), Color(0.52, 0.44, 1.0), 150.0],
	"console": [Vector2(-22, -48), Color(1.0, 0.66, 0.26), 120.0],
	"bench": [Vector2(-40, -66), Color(0.55, 0.95, 0.30), 120.0],
	"cabinet": [Vector2(-14, -50), Color(0.70, 0.50, 0.90), 100.0],
	"drums": [Vector2(-34, 24), Color(0.48, 0.95, 0.25), 110.0],
	"arch": [Vector2(-14, -140), Color(1.0, 0.20, 0.36), 130.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.9, 1.0), 70.0],
}
const WORDS := ["arch", "blackboard"]
const FLAT := ["grate_floor", "cables"]
const STRIPS := {
	"wall": [8, Vector2(55, 48)],
	"wall_low": [8, Vector2(55, 48)],
	"arch": [4, Vector2(45, 45)],
	"bench": [6, Vector2(37, 44)],
	"console": [5, Vector2(25, 34)],
	"cabinet": [4, Vector2(24, 27)],
	"generator": [6, Vector2(21, 41)],
	"operating": [6, Vector2(-25, 38)],
}
const SOLID := {
	"wall": [[[Vector2(-60, -36), Vector2(60, 36)], 17.0]],
	"wall_low": [[[Vector2(-60, -36), Vector2(60, 36)], 14.0]],
	"arch": [[[Vector2(-45, -27)], 21.0], [[Vector2(45, 27)], 21.0]],
	"bench": [[[Vector2(-40, -24), Vector2(40, 24)], 24.0]],
	"console": [[[Vector2(-26, -14), Vector2(28, 18)], 24.0]],
	"cabinet": [[[Vector2(-28, -17), Vector2(28, 17)], 15.0]],
	"generator": [[[Vector2(-68, -13), Vector2(-21, -41), Vector2(68, 13), Vector2(21, 41)], 2.0]],
	"operating": [[[Vector2(-28, 17), Vector2(28, -17)], 27.0]],
	"tesla": [[[Vector2.ZERO], 32.0]],
	"tank": [[[Vector2.ZERO], 35.0]],
	"tank_broken": [[[Vector2.ZERO], 33.0]],
	"drums": [[[Vector2(-12, -8), Vector2(22, -14)], 20.0], [[Vector2(-8, 24)], 22.0]],
	"cage": [[[Vector2.ZERO], 33.0]],
	"blackboard": [[[Vector2(-31, -18), Vector2(31, 18)], 10.0]],
	"surgical": [[[Vector2.ZERO], 20.0]],
	"brain": [[[Vector2.ZERO], 27.0]],
	"chair": [[[Vector2.ZERO], 29.0]],
	"film_camera": [[[Vector2.ZERO], 20.0]],
}
