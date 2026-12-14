extends RefCounted
## «Боевик», место второе: подземная парковка, на которой снимают погоню. Поля описаны в horror.gd. Через кадр
## проносится машина без водителя (HAZARD), из багажников выскакивают Статисты (AMBUSH), среди врагов появляется
## Каскадёр (GUESTS).

const Cells := preload("res://fx/sets/parking_cells.gd")

const FOLDER := "res://assets/biomes/parking/"
const FILM := "action"
const HAZARD := preload("res://fx/runaway_car.gd")
const AMBUSH := {"item": "trunk", "kind": 4, "left": "trunk_open", "step": 84.0, "burst": Color("ffb04a")}
const GUESTS := [18, 18]
const LOOK := {
	"light": Color(1.20, 1.14, 1.02),
	"shade": Color(0.62, 0.67, 0.74),
	"fog": Color(0.24, 0.27, 0.27),
	"block": 128.0,
	"paved": 0.5,
}
# Пыль в свете ламп.
const MOTES := {
	"color": Color(1.0, 0.86, 0.60, 0.34),
	"amount": 26,
	"life": 5.0,
	"velocity": Vector2(14, -10),
	"spread": 60.0,
	"size": Vector2(0.03, 0.07),
	"streak": false,
}
const THUNDER := false
const SCENES := [
	# ряд машин на местах
	[
		["bay", 300, 190],
		["sedan", 170, 110],
		["trunk", 420, 250],
		["pillar", 600, 150],
		["car_cover", 190, 420],
		["arrow", 400, 440],
		["pillar", 90, 560],
		["meter", 600, 400],
		["cones", 420, 560],
		["tyres", 600, 620],
	],
	# въезд: ворота, будка, шлагбаум
	[
		["wall", 90, 96],
		["gate", 218, 176],
		["wall", 352, 250],
		["wall", 486, 330],
		["fire_barrel", 620, 260],
		["booth", 540, 520],
		["barrier", 340, 430],
		["arrow", 200, 330],
		["cones", 130, 470],
		["trunk", 200, 620],
	],
	# съёмка прыжка: трамплин, маты, камера
	[
		["ramp", 190, 230],
		["arrow", 340, 320],
		["mats", 500, 420],
		["film_camera", 480, 190],
		["work_lamp", 330, 130],
		["work_lamp", 640, 300],
		["cones", 150, 400],
		["van", 220, 570],
		["pillar", 610, 600],
	],
	# реквизит: фанерная машина, тележка, бочка
	[
		["car_flat", 220, 170],
		["pillar", 420, 110],
		["cart", 380, 290],
		["work_lamp", 560, 220],
		["fire_barrel", 250, 400],
		["trunk", 540, 420],
		["mats", 170, 580],
		["tyres", 420, 560],
		["meter", 640, 590],
	],
	# разборка: машина на кирпичах
	[
		["car_jack", 210, 190],
		["tyres", 390, 190],
		["pillar", 560, 130],
		["cart", 120, 380],
		["fire_barrel", 400, 380],
		["sedan", 560, 400],
		["car_cover", 240, 580],
		["cones", 620, 590],
		["bay", 500, 300],
	],
	# пробитая стена
	[
		["wall", 110, 150],
		["wall_low", 244, 231],
		["wall", 500, 384],
		["car_jack", 460, 190],
		["pillar", 640, 220],
		["trunk", 190, 430],
		["work_lamp", 380, 480],
		["barrier", 570, 590],
		["cones", 330, 620],
		["arrow", 130, 600],
	],
]
const LIGHTS := {
	"pillar": [Vector2(-26, -115), Color(0.80, 0.92, 1.0), 210.0],
	"van": [Vector2(66, 6), Color(1.0, 0.84, 0.50), 170.0],
	"gate": [Vector2(-14, -106), Color(0.28, 0.90, 0.55), 180.0],
	"booth": [Vector2(-21, -53), Color(1.0, 0.76, 0.40), 210.0],
	"work_lamp": [Vector2(-4, -88), Color(1.0, 0.94, 0.80), 240.0],
	"fire_barrel": [Vector2(0, -50), Color(1.0, 0.55, 0.18), 210.0],
	"meter": [Vector2(-10, -50), Color(0.28, 0.90, 0.55), 90.0],
	"barrier": [Vector2(-49, -82), Color(1.0, 0.22, 0.26), 100.0],
	"trunk": [Vector2(-55, 6), Color(1.0, 0.22, 0.26), 100.0],
	"trunk_open": [Vector2(-55, 6), Color(1.0, 0.22, 0.26), 100.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.9, 1.0), 70.0],
}
const WORDS := ["pillar", "van", "gate", "booth", "ramp", "trunk", "trunk_open"]
const FLAT := ["bay", "arrow"]
const STRIPS := {
	"wall": [8, Vector2(48, 40)],
	"wall_low": [7, Vector2(49, 38)],
	"gate": [4, Vector2(40, 37)],
	"sedan": [5, Vector2(32, 50)],
	"car_cover": [5, Vector2(31, 55)],
	"car_jack": [5, Vector2(32, 50)],
	"car_flat": [5, Vector2(56, 37)],
	"runaway": [5, Vector2(32, 50)],
	"trunk": [5, Vector2(-32, 50)],
	"trunk_open": [5, Vector2(-32, 50)],
	"van": [6, Vector2(37, 57)],
	"booth": [5, Vector2(6, 34)],
	"barrier": [5, Vector2(52, 40)],
	"ramp": [5, Vector2(21, 46)],
	"mats": [4, Vector2(17, 43)],
}
const SOLID := {
	"pillar": [[[Vector2.ZERO], 26.0]],
	"wall": [[[Vector2(-56, -34), Vector2(56, 34)], 14.0]],
	"wall_low": [[[Vector2(-56, -34), Vector2(28, 17)], 12.0]],
	"gate": [[[Vector2(-41, -25)], 18.0], [[Vector2(41, 25)], 18.0]],
	"sedan": [[[Vector2(-78, -19), Vector2(32, 47), Vector2(78, 19), Vector2(-32, -47)], 6.0]],
	"car_cover": [[[Vector2(-84, -18), Vector2(31, 51), Vector2(84, 18), Vector2(-31, -51)], 6.0]],
	"car_jack": [[[Vector2(-78, -19), Vector2(32, 47), Vector2(78, 19), Vector2(-32, -47)], 6.0]],
	"runaway": [[[Vector2(-78, -19), Vector2(32, 47), Vector2(78, 19), Vector2(-32, -47)], 6.0]],
	"trunk": [[[Vector2(-78, 19), Vector2(-32, 47), Vector2(78, -19), Vector2(32, -47)], 6.0]],
	"trunk_open": [[[Vector2(-78, 19), Vector2(-32, 47), Vector2(78, -19), Vector2(32, -47)], 6.0]],
	"van": [[[Vector2(-92, -21), Vector2(35, 54), Vector2(92, 21), Vector2(-35, -54)], 5.0]],
	"car_flat": [[[Vector2(-57, -34), Vector2(54, 33)], 9.0], [[Vector2(-10, -32), Vector2(48, 4)], 12.0]],
	"booth": [[[Vector2(-55, -4), Vector2(6, 33), Vector2(55, 4), Vector2(-6, -33)], 3.0]],
	"barrier": [[[Vector2(-64, -32), Vector2(51, 37)], 9.0]],
	"ramp": [[[Vector2(-74, -13), Vector2(21, 45), Vector2(74, 13), Vector2(-21, -45)], 3.0]],
	"mats": [[[Vector2(-70, -10), Vector2(17, 42), Vector2(70, 10), Vector2(-17, -42)], 3.0]],
	"meter": [[[Vector2.ZERO], 20.0]],
	"cart": [[[Vector2(-18, -11), Vector2(18, 11)], 18.0]],
	"work_lamp": [[[Vector2.ZERO], 19.0]],
	"cones": [[[Vector2.ZERO], 24.0]],
	"fire_barrel": [[[Vector2.ZERO], 23.0]],
	"tyres": [[[Vector2.ZERO], 24.0], [[Vector2(39, 3)], 20.0], [[Vector2(19, 20)], 20.0]],
	"film_camera": [[[Vector2.ZERO], 20.0]],
}
