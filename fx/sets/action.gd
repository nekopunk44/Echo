extends RefCounted
## «Боевик»: ночная улица под дождём, на которой снимают погоню.
## Данные для arena_set.gd, порядок полей описан в horror.gd.

const Cells := preload("res://fx/sets/action_cells.gd")

const FOLDER := "res://assets/biomes/action/"
const LOOK := {
	"light": Color(1.00, 1.10, 1.25),
	"shade": Color(0.56, 0.55, 0.78),
	"fog": Color(0.20, 0.26, 0.46),
	"block": 128.0,
	"paved": 0.5,
}
const MOTES := {
	"color": Color(0.62, 0.76, 1.0, 0.42),
	"amount": 90,
	"life": 0.9,
	"velocity": Vector2(-150, 1050),
	"spread": 1.5,
	"size": Vector2(0.7, 1.2),
	"streak": true,
}
const THUNDER := true

const SCENES := [
	# погоня: такси, полиция и сгоревшая машина в одном ряду
	[
		["taxi", 130, 150],
		["police", 300, 252],
		["wreck", 470, 354],
		["zebra", 590, 170],
		["street_lamp", 80, 330],
		["cone", 240, 360],
		["cone", 400, 450],
		["hydrant", 640, 520],
		["trash", 120, 570],
		["manhole", 340, 560],
		["road_block", 560, 620],
	],
	# видеопрокат на углу
	[
		["kiosk", 390, 290],
		["phone_booth", 150, 300],
		["street_lamp", 620, 410],
		["bench", 230, 450],
		["trash", 620, 190],
		["taxi", 440, 610],
		["hydrant", 120, 560],
		["manhole", 620, 560],
	],
	# баррикада
	[
		["jersey", 110, 170],
		["sandbags", 240, 262],
		["jersey", 372, 330],
		["jersey", 490, 400],
		["oil", 330, 190],
		["oil", 384, 212],
		["ammo", 250, 390],
		["police", 560, 590, true],
		["tyres", 140, 500],
		["cone", 430, 520],
		["traffic_light", 620, 230],
		["street_lamp", 350, 640],
	],
	# тупик между контейнерами
	[
		["container", 170, 170],
		["container", 560, 170, true],
		["dumpster", 160, 420],
		["tyres", 330, 350],
		["street_lamp", 380, 220],
		["trash", 560, 400],
		["oil", 640, 470],
		["jersey", 340, 610],
		["manhole", 560, 560],
	],
	# съёмочная площадка: горящая машина и камера
	[
		["wreck", 250, 300],
		["film_camera", 490, 290],
		["street_lamp", 600, 180],
		["cone", 110, 230],
		["cone", 390, 430],
		["cone", 120, 400],
		["cone", 250, 460],
		["road_block", 580, 500],
		["ammo", 620, 330],
		["trash", 110, 610],
		["manhole", 400, 600],
	],
	# перекрёсток
	[
		["zebra", 190, 350],
		["zebra", 520, 350, true],
		["traffic_light", 70, 220],
		["traffic_light", 650, 510, true],
		["street_lamp", 600, 130],
		["police", 380, 130],
		["hydrant", 110, 560],
		["bench", 400, 590],
		["phone_booth", 560, 640],
		["trash", 250, 620],
	],
]
const LIGHTS := {
	"street_lamp": [Vector2(48, -140), Color(1.0, 0.82, 0.5), 230.0],
	"police": [Vector2(-5, -64), Color(0.35, 0.5, 1.0), 170.0],
	"taxi": [Vector2(60, 14), Color(1.0, 0.85, 0.5), 120.0],
	"wreck": [Vector2(32, -26), Color(1.0, 0.5, 0.15), 190.0],
	"kiosk": [Vector2(-34, -108), Color(1.0, 0.18, 0.6), 240.0],
	"phone_booth": [Vector2(-20, -90), Color(1.0, 0.85, 0.6), 110.0],
	"traffic_light": [Vector2(-6, -116), Color(1.0, 0.2, 0.25), 80.0],
	"road_block": [Vector2(0, -52), Color(1.0, 0.6, 0.15), 120.0],
	"container": [Vector2(-20, -36), Color(1.0, 0.18, 0.6), 130.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.85, 1.0), 70.0],
}
const WORDS := ["kiosk", "container", "phone_booth", "police", "taxi"]
const FLAT := ["zebra", "manhole"]
const STRIPS := {
	"taxi": [5, Vector2(32, 50)],
	"police": [5, Vector2(32, 50)],
	"wreck": [5, Vector2(31, 48)],
	"container": [8, Vector2(42, 63)],
	"dumpster": [4, Vector2(16, 34)],
	"jersey": [5, Vector2(33, 36)],
	"road_block": [5, Vector2(31, 33)],
	"phone_booth": [3, Vector2(0, 25)],
	"bench": [4, Vector2(23, 29)],
	"kiosk": [8, Vector2(13, 71)],
}
const SOLID := {
	"taxi": [[[Vector2(-78, -19), Vector2(32, 47), Vector2(78, 19), Vector2(-32, -47)], 6.0]],
	"police": [[[Vector2(-78, -19), Vector2(32, 47), Vector2(78, 19), Vector2(-32, -47)], 6.0]],
	"wreck": [[[Vector2(-75, -18), Vector2(31, 45), Vector2(75, 18), Vector2(-31, -45)], 6.0]],
	"container": [[[Vector2(-104, -25), Vector2(42, 62), Vector2(104, 25), Vector2(-42, -62)], 2.0]],
	"kiosk": [[[Vector2(-115, -8), Vector2(13, 69), Vector2(115, 8), Vector2(-13, -69)], 2.0]],
	"dumpster": [[[Vector2(-52, -9), Vector2(16, 31), Vector2(52, 9), Vector2(-16, -31)], 4.0]],
	"jersey": [[[Vector2(-42, -25), Vector2(42, 25)], 17.0]],
	"road_block": [[[Vector2(-38, -23), Vector2(38, 23)], 14.0]],
	"phone_booth": [[[Vector2(-41, 0), Vector2(0, 24), Vector2(41, 0), Vector2(0, -24)], 2.0]],
	"bench": [[[Vector2(-31, -18), Vector2(31, 18)], 18.0]],
	"hydrant": [[[Vector2(0, 0)], 14.0]],
	"street_lamp": [[[Vector2(0, 0)], 12.0]],
	"traffic_light": [[[Vector2(0, 0)], 12.0]],
	"tyres": [[[Vector2(0, 0)], 24.0], [[Vector2(39, 3)], 20.0], [[Vector2(19, 20)], 20.0]],
	"trash": [[[Vector2(7, 3)], 26.0], [[Vector2(31, 1)], 20.0]],
	"film_camera": [[[Vector2(0, 0)], 20.0]],
	"oil": [[[Vector2(0, 0)], 22.0]],
	"sandbags": [[[Vector2(-34, -14), Vector2(34, 6)], 16.0]],
	"ammo": [[[Vector2(-14, -10), Vector2(16, -4)], 18.0]],
	"cone": [[[Vector2(0, 0)], 13.0]],
}
