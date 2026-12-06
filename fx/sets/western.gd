extends RefCounted
## «Вестерн»: городок на закате, построенный для съёмок.
## Данные для arena_set.gd, порядок полей описан в horror.gd.

const Cells := preload("res://fx/sets/western_cells.gd")

const FOLDER := "res://assets/biomes/western/"
const LOOK := {
	"light": Color(1.12, 0.96, 0.81),
	"shade": Color(0.66, 0.50, 0.68),
	"fog": Color(0.52, 0.28, 0.36),
	"block": 0.0,
	"paved": 0.55,
}
const MOTES := {
	"color": Color(1.0, 0.74, 0.5, 0.30),
	"amount": 34,
	"life": 5.0,
	"velocity": Vector2(95, -6),
	"spread": 14.0,
	"size": Vector2(0.06, 0.22),
	"streak": false,
}
const THUNDER := false

const SCENES := [
	# главная улица: салун
	[
		["saloon", 400, 290],
		["trough", 150, 340],
		["lantern_post", 620, 430],
		["barrel", 240, 470],
		["wanted", 120, 170],
		["sign", 600, 600],
		["crate", 130, 580],
		["wagon", 400, 640],
	],
	# ранчо
	[
		["rail_fence", 90, 110],
		["rail_fence", 226, 191],
		["rail_fence", 362, 272],
		["hay", 420, 120],
		["hay", 570, 220],
		["well", 530, 470],
		["cactus", 110, 440],
		["wheel", 250, 380],
		["skull", 360, 560],
		["lantern_post", 120, 640],
	],
	# водонапорная башня
	[
		["water_tower", 360, 280],
		["barrel", 220, 360],
		["crate", 490, 370],
		["crate", 560, 330],
		["trough", 560, 540],
		["cactus", 100, 200],
		["cactus", 640, 140],
		["rock", 170, 580],
		["skull", 410, 610],
	],
	# кладбище стрелков
	[
		["boot_hill", 150, 180],
		["boot_hill", 262, 247],
		["boot_hill", 374, 314],
		["boot_hill", 486, 381],
		["rail_fence", 540, 160, true],
		["rock", 120, 430],
		["cactus", 600, 570],
		["lantern_post", 330, 480],
		["skull", 230, 600],
		["sign", 640, 370],
	],
	# привал съёмочной группы
	[
		["campfire", 360, 310],
		["wagon", 160, 240],
		["crate", 540, 260],
		["barrel", 560, 390],
		["film_camera", 240, 470],
		["hay", 580, 570],
		["rock", 110, 600],
		["wheel", 440, 170],
		["cactus", 650, 120],
	],
	# каньон
	[
		["rock", 140, 170],
		["rock", 590, 240, true],
		["rock", 190, 560, true],
		["rock", 520, 620],
		["cactus", 320, 170],
		["cactus", 480, 430],
		["cactus", 80, 380],
		["skull", 350, 370],
		["wheel", 620, 470],
		["wanted", 410, 90],
		["campfire", 330, 560],
	],
]
const LIGHTS := {
	"saloon": [Vector2(-38, -34), Color(1.0, 0.62, 0.25), 260.0],
	"lantern_post": [Vector2(34, -78), Color(1.0, 0.62, 0.25), 220.0],
	"campfire": [Vector2(0, -24), Color(1.0, 0.5, 0.15), 240.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.85, 1.0), 70.0],
}
const WORDS := ["saloon", "water_tower", "wanted", "sign"]
const FLAT := ["skull"]
const STRIPS := {
	"saloon": [8, Vector2(15, 85)],
	"wagon": [6, Vector2(21, 48)],
	"rail_fence": [6, Vector2(61, 43)],
	"trough": [4, Vector2(25, 36)],
	"wanted": [4, Vector2(29, 23)],
	"hay": [4, Vector2(28, 34)],
	"water_tower": [3, Vector2(0, 41)],
	"boot_hill": [2, Vector2(-21, 33)],
}
const SOLID := {
	"saloon": [[[Vector2(-139, -9), Vector2(15, 83), Vector2(139, 9), Vector2(-15, -83)], 2.0]],
	"wagon": [[[Vector2(-75, -13), Vector2(22, 45), Vector2(75, 13), Vector2(-22, -45)], 6.0]],
	"rail_fence": [[[Vector2(-64, -38), Vector2(64, 38)], 9.0]],
	"trough": [[[Vector2(-55, -10), Vector2(17, 33), Vector2(55, 10), Vector2(-17, -33)], 6.0]],
	"wanted": [[[Vector2(-28, -17), Vector2(28, 17)], 9.0]],
	"hay": [[[Vector2(-38, -8), Vector2(47, 43), Vector2(72, 28), Vector2(-13, -23)], 4.0]],
	"water_tower": [[[Vector2(-64, 0), Vector2(0, 39), Vector2(64, 0), Vector2(0, -39)], 4.0]],
	"well": [[[Vector2(0, 0)], 44.0]],
	"barrel": [[[Vector2(0, 0)], 22.0], [[Vector2(39, 6)], 20.0]],
	"rock": [[[Vector2(0, 0)], 42.0], [[Vector2(51, 8)], 24.0]],
	"lantern_post": [[[Vector2(0, 0)], 13.0]],
	"campfire": [[[Vector2(0, 0)], 38.0]],
	"boot_hill": [[[Vector2(-38, 8), Vector2(-13, 23), Vector2(38, -8), Vector2(13, -23)], 4.0]],
	"sign": [[[Vector2(0, 0)], 12.0]],
	"film_camera": [[[Vector2(0, 0)], 20.0]],
	"cactus": [[[Vector2(0, 0)], 18.0]],
	"wheel": [[[Vector2(-16, -4), Vector2(16, -4)], 14.0]],
	"crate": [[[Vector2(0, -10)], 30.0]],
}
