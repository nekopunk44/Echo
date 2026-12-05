extends RefCounted
## «Ужасы»: ночное кладбище, на котором снимают кино. Данные для arena_set.gd: чем застелена земля, какие сценки
## стоят на карте и что в них светится. Сценка — квадрат 720×720: [предмет, x, y ступни, зеркально]; половина карты
## зеркальна целиком. Ракурс как в Hades: стены и ряды идут по диагонали, на 10 шагов вбок — 6 вниз.

const Cells := preload("res://fx/sets/horror_cells.gd")

const SHEET := "res://assets/biomes/horror/set.png"
const GROUND := ["res://assets/biomes/horror/grass.png", "res://assets/biomes/horror/stones.png"]
const NOISE := "res://assets/biomes/horror/mist.png"
const MOTES := Color(0.45, 1.0, 0.85, 0.5)  # блуждающие огоньки
const THUNDER := true

const TUFTS := "res://assets/biomes/horror/tufts.png"
const SCENES := [
	# ворота кладбища: ограда по диагонали, арка и ряды могил по обе стороны
	[
		["fence", 86, 88],
		["fence", 220, 168],
		["arch", 346, 244],
		["fence", 478, 322],
		["fence", 612, 402],
		["grave_cross", 430, 92],
		["grave_round", 540, 158],
		["grave_broken", 650, 224],
		["grave_round", 100, 300],
		["grave_cross", 212, 367],
		["grave_round", 324, 434],
		["grave_broken", 436, 501],
		["pumpkin", 262, 262],
		["candle", 160, 372],
		["bones", 590, 610],
		["lantern", 120, 610],
	],
	# склеп: из-за двери светит
	[
		["crypt", 400, 300],
		["lantern", 170, 372],
		["pumpkin", 330, 440],
		["reaper", 110, 200],
		["grave_cross", 630, 470],
		["grave_round", 520, 536],
		["tree", 130, 650],
		["bones", 330, 590],
	],
	# свежая могила
	[
		["open_grave", 320, 300],
		["lantern", 140, 260],
		["coffin", 560, 320],
		["column", 600, 130],
		["grave_round", 180, 470],
		["grave_cross", 292, 537],
		["grave_round", 404, 604],
		["candle", 450, 420],
		["bones", 590, 560],
		["stump", 90, 100],
	],
	# съёмочная площадка: стена-декорация, кресла и камера
	[
		["wall", 470, 150, true],
		["wall", 334, 231, true],
		["seat", 150, 330],
		["seat", 250, 392],
		["film_camera", 560, 400],
		["lantern", 620, 270],
		["reel", 480, 520],
		["candle", 330, 330],
		["ticket", 250, 520],
		["ticket", 600, 610],
		["pumpkin", 130, 590],
	],
	# каменная смерть в круге свечей и разбитых колонн
	[
		["reaper", 360, 310],
		["column", 130, 200],
		["column", 590, 200, true],
		["column", 590, 510, true],
		["grave_broken", 130, 500],
		["candle", 268, 356],
		["candle", 452, 356],
		["candle", 300, 416],
		["candle", 420, 416],
		["pumpkin", 360, 600],
		["obelisk", 360, 90],
	],
	# угол разрушенной часовни
	[
		["wall", 120, 170],
		["wall", 256, 251],
		["wall", 440, 251, true],
		["wall", 576, 170, true],
		["obelisk", 348, 150],
		["candle", 300, 190],
		["pumpkin", 348, 380],
		["tree", 590, 560],
		["bones", 170, 480],
		["lantern", 110, 620],
		["grave_cross", 380, 610],
	],
]
# Свет: [где огонь относительно ступни, цвет, радиус пятна на земле].
const LIGHTS := {
	"lantern": [Vector2(28, -84), Color(1.0, 0.56, 0.18), 230.0],
	"pumpkin": [Vector2(0, -16), Color(1.0, 0.42, 0.1), 150.0],
	"candle": [Vector2(-4, -56), Color(0.35, 0.75, 1.0), 120.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.9, 1.0), 70.0],
	"crypt": [Vector2(-40, -40), Color(0.0, 0.85, 1.0), 250.0],
	"reaper": [Vector2(-8, -100), Color(0.0, 0.9, 1.0), 60.0],
}
const FLAT := ["open_grave", "bones", "ticket"]  # лежат на земле: их рисует сама арена, под всеми
# Длинное нарезано на полосы, чтобы заслонять по глубине: [сколько полос, сдвиг линии земли вниз, уклон вправо,
# уклон в обе стороны от переднего угла].
const STRIPS := {
	"fence": [8, 6.0, 0.6, 0.0],
	"wall": [8, 10.0, 0.6, 0.0],
	"arch": [4, 12.0, 0.6, 0.0],
	"crypt": [10, 72.0, 0.0, 0.6],
	"coffin": [4, 26.0, 0.3, 0.0],
}
# Сквозь что не пройти: [[контур от ступни], толщина]. Точка — столб, две — стена, четыре — здание.
# Кости и билеты лежат на земле, через них переступают.
const SOLID := {
	"crypt": [[[Vector2(-121, -4), Vector2(-7, -72), Vector2(121, 4), Vector2(7, 72)], 2.0]],
	"wall": [[[Vector2(-60, -36), Vector2(60, 36)], 14.0]],
	"fence": [[[Vector2(-64, -38), Vector2(64, 38)], 8.0]],
	"arch": [[[Vector2(-45, -27)], 21.0], [[Vector2(45, 27)], 21.0]],
	"open_grave":
	[[[Vector2(-49, 6), Vector2(8, -40), Vector2(49, -6), Vector2(-8, 40)], 4.0], [[Vector2(66, 14)], 36.0]],
	"coffin": [[[Vector2(-24, -16), Vector2(28, 16)], 24.0]],
	"reaper": [[[Vector2.ZERO], 40.0]],
	"obelisk": [[[Vector2.ZERO], 32.0]],
	"column": [[[Vector2.ZERO], 32.0], [[Vector2(56, 18)], 16.0]],
	"tree": [[[Vector2.ZERO], 24.0]],
	"stump": [[[Vector2.ZERO], 24.0]],
	"grave_round": [[[Vector2(-17, -10), Vector2(17, 10)], 12.0]],
	"grave_cross": [[[Vector2(-13, -8), Vector2(13, 8)], 14.0]],
	"grave_broken": [[[Vector2(-15, -9), Vector2(24, 14)], 14.0]],
	"lantern": [[[Vector2.ZERO], 10.0]],
	"pumpkin": [[[Vector2(0, -4)], 22.0]],
	"candle": [[[Vector2(0, -6)], 14.0]],
	"seat": [[[Vector2(-10, -8), Vector2(14, 0)], 20.0]],
	"film_camera": [[[Vector2.ZERO], 20.0]],
	"reel": [[[Vector2(-12, -6), Vector2(20, -4)], 14.0]],
}
