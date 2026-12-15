extends RefCounted
## «Боевик», место четвёртое: крыша небоскрёба перед рассветом, где снимают погоню. Поля описаны в horror.gd. Героя ищет
## прожектором вертолёт (HAZARD), из голубятни вылетают дроны (AMBUSH), а среди врагов есть Ракетчик (GUESTS).

const Cells := preload("res://fx/sets/helipad_cells.gd")

const FOLDER := "res://assets/biomes/helipad/"
const FILM := "action"
const HAZARD := preload("res://fx/chopper.gd")
const AMBUSH := {"item": "loft", "kind": 2, "left": "loft_open", "step": 92.0, "limit": 3, "burst": Color("c8c0d4")}
const GUESTS := [20, 20]
const LOOK := {
	"light": Color(1.22, 1.10, 1.12),
	"shade": Color(0.60, 0.54, 0.80),
	"fog": Color(0.46, 0.30, 0.44),
	"block": 128.0,
	"paved": 0.58,
}
# Ветер на высоте: несёт пыль и обрывки сценария.
const MOTES := {
	"color": Color(1.0, 0.86, 0.80, 0.34),
	"amount": 30,
	"life": 3.0,
	"velocity": Vector2(150, -14),
	"spread": 16.0,
	"size": Vector2(0.03, 0.09),
	"streak": false,
}
const THUNDER := false
const SCENES := [
	# посадочная площадка
	[
		["pad_mark", 350, 300],
		["pad_lamp", 236, 218],
		["pad_lamp", 466, 220],
		["pad_lamp", 236, 384],
		["pad_lamp", 468, 386],
		["film_camera", 590, 330],
		["roof_lamp", 130, 190],
		["boxes", 120, 430],
		["aircon", 600, 560],
		["deal", 330, 580],
	],
	# край: за парапетом фанерный город
	[
		["skyline", 130, 110],
		["skyline", 264, 190],
		["parapet", 430, 262],
		["parapet_low", 566, 344],
		["wind_machine", 560, 130],
		["cushion", 250, 420],
		["roof_lamp", 430, 470],
		["boxes", 600, 560],
		["vents", 120, 590],
	],
	# голубятня и бельё
	[
		["loft", 200, 190],
		["laundry", 480, 180],
		["garden", 350, 360],
		["sunbed", 570, 430],
		["antenna", 120, 390],
		["vents", 240, 560],
		["parapet", 480, 610],
	],
	# техника: трубы, бочка, короб
	[
		["tank", 170, 190],
		["duct", 430, 180],
		["aircon", 600, 340],
		["aircon", 480, 400],
		["vents", 290, 370],
		["antenna", 620, 550],
		["loft", 250, 570],
		["pad_lamp", 420, 590],
	],
	# выход и стеклянный фонарь
	[
		["exit_booth", 220, 220],
		["skylight", 500, 220],
		["deal", 360, 410],
		["film_camera", 560, 430],
		["garden", 130, 450],
		["roof_lamp", 240, 580],
		["parapet_low", 500, 610],
	],
	# вывеска
	[
		["marquee", 220, 200],
		["boxes", 420, 330],
		["tank", 590, 220],
		["loft", 190, 440],
		["wind_machine", 400, 540],
		["sunbed", 590, 500],
		["pad_lamp", 300, 640],
	],
]
const LIGHTS := {
	"exit_booth": [Vector2(-30, -19), Color(1.0, 0.66, 0.32), 200.0],
	"skylight": [Vector2(-14, -14), Color(1.0, 0.64, 0.32), 220.0],
	"marquee": [Vector2(0, -62), Color(1.0, 0.78, 0.46), 240.0],
	"skyline": [Vector2(0, -50), Color(0.80, 0.80, 1.0), 200.0],
	"roof_lamp": [Vector2(-5, -101), Color(1.0, 0.92, 0.76), 260.0],
	"pad_lamp": [Vector2(0, -8), Color(0.44, 0.66, 1.0), 110.0],
	"loft": [Vector2(-14, -42), Color(1.0, 0.20, 0.28), 130.0],
	"antenna": [Vector2(0, -123), Color(1.0, 0.22, 0.28), 90.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.9, 1.0), 70.0],
}
const WORDS := ["exit_booth", "loft", "loft_open", "marquee", "boxes"]
const FLAT := ["pad_mark"]
const STRIPS := {
	"parapet": [8, Vector2(47, 41)],
	"parapet_low": [7, Vector2(47, 40)],
	"exit_booth": [5, Vector2(4, 36)],
	"loft": [5, Vector2(14, 34)],
	"loft_open": [5, Vector2(14, 34)],
	"tank": [3, Vector2(0, 30)],
	"duct": [8, Vector2(46, 42)],
	"skylight": [6, Vector2(13, 39)],
	"marquee": [6, Vector2(49, 33)],
	"skyline": [7, Vector2(54, 36)],
	"cushion": [6, Vector2(8, 48)],
	"laundry": [6, Vector2(50, 34)],
	"sunbed": [5, Vector2(25, 30)],
	"chopper": [3, Vector2(20, 45)],
}
const SOLID := {
	"parapet": [[[Vector2(-54, -33), Vector2(54, 33)], 15.0]],
	"parapet_low": [[[Vector2(-54, -33), Vector2(54, 33)], 12.0]],
	"exit_booth": [[[Vector2(-59, -3), Vector2(4, 36), Vector2(59, 3), Vector2(-4, -36)], 3.0]],
	"loft": [[[Vector2(-55, -8), Vector2(13, 33), Vector2(55, 8), Vector2(-13, -33)], 3.0]],
	"loft_open": [[[Vector2(-55, -8), Vector2(13, 33), Vector2(55, 8), Vector2(-13, -33)], 3.0]],
	"tank": [[[Vector2.ZERO], 40.0]],
	"duct": [[[Vector2(-54, -33), Vector2(54, 33)], 17.0]],
	"skylight": [[[Vector2(-65, -8), Vector2(13, 39), Vector2(65, 8), Vector2(-13, -39)], 3.0]],
	"marquee": [[[Vector2(-44, -30), Vector2(52, 28)], 13.0]],
	"skyline": [[[Vector2(-56, -35), Vector2(56, 35)], 11.0]],
	"cushion": [[[Vector2(-78, -4), Vector2(7, 47), Vector2(78, 4), Vector2(-7, -47)], 2.0]],
	"laundry": [[[Vector2(-51, -31), Vector2(51, 31)], 8.0], [[Vector2(0, 26)], 15.0]],
	"sunbed": [[[Vector2(-33, -20), Vector2(36, 22)], 16.0]],
	"aircon": [[[Vector2.ZERO], 34.0]],
	"vents": [[[Vector2.ZERO], 32.0]],
	"wind_machine": [[[Vector2.ZERO], 32.0]],
	"antenna": [[[Vector2.ZERO], 18.0]],
	"deal": [[[Vector2.ZERO], 42.0]],
	"garden": [[[Vector2.ZERO], 36.0]],
	"boxes": [[[Vector2.ZERO], 36.0]],
	"roof_lamp": [[[Vector2.ZERO], 18.0]],
	"pad_lamp": [[[Vector2.ZERO], 10.0]],
	"chopper": [[[Vector2(-34, -20), Vector2(36, 22)], 20.0]],  # на пол не садится, но мог бы
	"film_camera": [[[Vector2.ZERO], 20.0]],
}
