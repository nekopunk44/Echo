extends RefCounted
## «Киберпанк»: крыша небоскрёба с серверами, вывесками и голограммами.
## Данные для arena_set.gd, порядок полей описан в horror.gd.

const Cells := preload("res://fx/sets/cyber_cells.gd")

const FOLDER := "res://assets/biomes/cyber/"
const LOOK := {
	"light": Color(0.98, 1.03, 1.20),
	"shade": Color(0.58, 0.55, 0.82),
	"fog": Color(0.24, 0.22, 0.52),
	"block": 128.0,
	"paved": 0.53,
}
const MOTES := {
	"color": Color(0.35, 0.95, 1.0, 0.6),
	"amount": 34,
	"life": 5.0,
	"velocity": Vector2(0, -34),
	"spread": 25.0,
	"size": Vector2(0.04, 0.10),
	"streak": false,
}
const THUNDER := false

const SCENES := [
	# серверная
	[
		["server_rack", 120, 150],
		["server_rack", 226, 213],
		["server_rack", 332, 276],
		["terminal", 480, 330],
		["cables", 250, 340],
		["server_small", 590, 240],
		["bolt", 620, 100],
		["monitor", 620, 470],
		["neon_rail", 130, 520],
		["neon_rail", 268, 602],
		["spool", 480, 600],
	],
	# реактор
	[
		["reactor", 370, 290],
		["pipes", 130, 190],
		["pipes", 590, 430],
		["toxic", 190, 430],
		["toxic", 570, 200, true],
		["ac_unit", 130, 600],
		["grate", 430, 560],
		["cables", 300, 440],
		["tech_crate", 620, 620],
	],
	# рекламный щит
	[
		["neon_sign", 360, 170],
		["vending", 140, 330],
		["holo", 530, 380],
		["neon_rail", 100, 540],
		["neon_rail", 238, 622],
		["antenna", 640, 190],
		["monitor", 330, 400],
		["tech_crate", 600, 590],
		["grate", 420, 560],
	],
	# посадочная площадка
	[
		["pad", 360, 330],
		["neon_rail", 130, 150],
		["neon_rail", 590, 150, true],
		["antenna", 360, 90],
		["tech_crate", 590, 430],
		["spool", 130, 420],
		["ac_unit", 580, 610],
		["cables", 240, 560],
		["terminal", 120, 640],
	],
	# съёмочная площадка: голограмма и камера
	[
		["holo", 280, 290],
		["film_camera", 490, 300],
		["vending", 620, 160],
		["dish", 120, 190],
		["terminal", 160, 460],
		["server_small", 600, 460],
		["bolt", 400, 470],
		["cables", 480, 590],
		["grate", 150, 620],
	],
	# связь
	[
		["dish", 360, 250],
		["antenna", 140, 170],
		["antenna", 620, 330],
		["ac_unit", 170, 400],
		["ac_unit", 500, 550, true],
		["pipes", 340, 430],
		["server_rack", 590, 120],
		["toxic", 110, 610],
		["monitor", 400, 640],
	],
]
const LIGHTS := {
	"server_rack": [Vector2(-14, -44), Color(0.0, 0.85, 1.0), 150.0],
	"vending": [Vector2(-18, -64), Color(1.0, 0.18, 0.6), 150.0],
	"neon_sign": [Vector2(-10, -94), Color(1.0, 0.18, 0.6), 230.0],
	"reactor": [Vector2(0, -62), Color(0.1, 1.0, 0.75), 250.0],
	"toxic": [Vector2(8, -10), Color(0.3, 1.0, 0.5), 130.0],
	"neon_rail": [Vector2(0, -30), Color(0.0, 0.85, 1.0), 120.0],
	"terminal": [Vector2(-16, -58), Color(0.0, 0.85, 1.0), 110.0],
	"holo": [Vector2(0, -50), Color(0.0, 0.85, 1.0), 190.0],
	"antenna": [Vector2(0, -180), Color(1.0, 0.18, 0.6), 60.0],
	"bolt": [Vector2(0, -46), Color(1.0, 0.18, 0.6), 120.0],
	"grate": [Vector2(0, 0), Color(0.6, 0.3, 1.0), 130.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.85, 1.0), 70.0],
}
const WORDS := ["neon_sign", "vending"]
const FLAT := ["pad", "grate", "cables"]
const STRIPS := {
	"server_rack": [5, Vector2(24, 39)],
	"vending": [3, Vector2(5, 27)],
	"ac_unit": [4, Vector2(11, 32)],
	"pipes": [6, Vector2(59, 46)],
	"neon_sign": [6, Vector2(59, 41)],
	"reactor": [5, Vector2(0, 46)],
	"neon_rail": [6, Vector2(61, 43)],
	"terminal": [4, Vector2(6, 27)],
	"tech_crate": [3, Vector2(21, 33)],
	"dish": [2, Vector2(0, 20)],
}
const SOLID := {
	"server_rack": [[[Vector2(-63, -14), Vector2(24, 38), Vector2(63, 14), Vector2(-24, -38)], 4.0]],
	"vending": [[[Vector2(-42, -4), Vector2(6, 25), Vector2(42, 4), Vector2(-6, -25)], 3.0]],
	"antenna": [[[Vector2(-23, 14), Vector2(23, 14), Vector2(23, -14), Vector2(-23, -14)], 3.0]],
	"ac_unit": [[[Vector2(-51, -6), Vector2(10, 31), Vector2(51, 6), Vector2(-10, -31)], 4.0]],
	"pipes": [[[Vector2(-68, -41), Vector2(68, 41)], 14.0]],
	"neon_sign": [[[Vector2(-55, -33), Vector2(55, 33)], 12.0]],
	"reactor": [[[Vector2(0, 0)], 68.0]],
	"toxic": [[[Vector2(0, 0)], 22.0], [[Vector2(37, 7)], 22.0]],
	"spool": [[[Vector2(-14, -8), Vector2(14, 8)], 26.0]],
	"tech_crate": [[[Vector2(0, 0)], 30.0], [[Vector2(27, 22)], 24.0]],
	"neon_rail": [[[Vector2(-64, -38), Vector2(64, 38)], 10.0]],
	"dish": [[[Vector2(-31, -1), Vector2(2, 18), Vector2(31, 1), Vector2(-2, -18)], 4.0]],
	"terminal": [[[Vector2(-40, -6), Vector2(9, 24), Vector2(40, 6), Vector2(-9, -24)], 4.0]],
	"holo": [[[Vector2(0, 0)], 44.0]],
	"film_camera": [[[Vector2(0, 0)], 20.0]],
	"monitor": [[[Vector2(0, 0)], 22.0]],
	"server_small": [[[Vector2(0, -10)], 28.0]],
	"bolt": [[[Vector2(0, 0)], 18.0]],
}
