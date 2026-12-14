extends RefCounted
## «Боевик», место третье: ночной порт, в котором снимают разборку контрабандистов. Поля описаны в horror.gd. Кран
## роняет контейнер (HAZARD), из люков всплывают Водолазы (AMBUSH).

const Cells := preload("res://fx/sets/port_cells.gd")

const FOLDER := "res://assets/biomes/port/"
const FILM := "action"
const HAZARD := preload("res://fx/falling_cargo.gd")
const AMBUSH := {"item": "hatch", "kind": 19, "left": "hatch_open", "step": 100.0, "limit": 2, "burst": Color("8fc4d0")}
const LOOK := {
	"light": Color(1.08, 1.16, 1.22),
	"shade": Color(0.56, 0.64, 0.80),
	"fog": Color(0.24, 0.36, 0.46),
	"block": 128.0,
	"paved": 0.52,
}
# Морская сырость: капли тумана несёт с воды.
const MOTES := {
	"color": Color(0.70, 0.86, 1.0, 0.30),
	"amount": 34,
	"life": 4.0,
	"velocity": Vector2(46, -8),
	"spread": 24.0,
	"size": Vector2(0.03, 0.10),
	"streak": false,
}
const THUNDER := false
const SCENES := [
	# контейнерный ряд
	[
		["container_stack", 170, 150],
		["container", 350, 262],
		["crates", 560, 180],
		["port_lamp", 620, 330],
		["barrels", 130, 380],
		["hatch", 380, 470],
		["bollard", 600, 560],
		["rope_coil", 180, 600],
		["pallets", 480, 640],
	],
	# причал: стенка, лодка, сети
	[
		["quay", 100, 100],
		["quay", 232, 180],
		["quay_low", 364, 260],
		["bollard", 540, 320],
		["boat", 540, 150],
		["nets", 180, 400],
		["fish_boxes", 340, 440],
		["port_lamp", 480, 500],
		["hatch", 190, 600],
		["anchor", 610, 610],
	],
	# кран и погрузчик
	[
		["rails", 300, 190],
		["crane", 300, 190],
		["forklift", 520, 290],
		["pallets", 150, 330],
		["crates", 360, 430],
		["container", 560, 540],
		["barrels", 130, 520],
		["hatch", 320, 620],
	],
	# съёмка с акулой
	[
		["shark", 300, 260],
		["film_camera", 480, 190],
		["rain_rig", 520, 380],
		["port_lamp", 130, 190],
		["hatch", 190, 450],
		["fish_boxes", 420, 540],
		["rope_coil", 610, 560],
		["boat", 200, 630],
	],
	# таможня
	[
		["customs", 210, 210],
		["container_open", 480, 200],
		["barrels", 350, 360],
		["anchor", 120, 420],
		["port_lamp", 600, 420],
		["hatch", 440, 520],
		["crates", 180, 580],
		["bollard", 620, 630],
	],
	# свалка на краю
	[
		["quay_low", 120, 130],
		["container_open", 330, 230],
		["forklift", 590, 200],
		["nets", 560, 410],
		["pallets", 180, 380],
		["hatch", 330, 430],
		["shark", 250, 600],
		["rope_coil", 480, 600],
		["barrels", 630, 590],
	],
]
const LIGHTS := {
	"crane": [Vector2(-17, -167), Color(1.0, 0.82, 0.52), 260.0],
	"port_lamp": [Vector2(-4, -140), Color(0.80, 0.92, 1.0), 260.0],
	"customs": [Vector2(-30, -49), Color(1.0, 0.78, 0.44), 210.0],
	"container_open": [Vector2(-8, -53), Color(1.0, 0.78, 0.44), 190.0],
	"container_stack": [Vector2(24, -80), Color(1.0, 0.22, 0.28), 110.0],
	"forklift": [Vector2(-13, -99), Color(1.0, 0.72, 0.30), 140.0],
	"hatch": [Vector2(-16, -3), Color(1.0, 0.80, 0.44), 130.0],
	"hatch_open": [Vector2(0, 0), Color(0.24, 0.70, 0.80), 100.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.9, 1.0), 70.0],
}
const WORDS := ["container", "container_stack", "customs", "boat", "rain_rig", "cargo"]
const FLAT := ["rails"]
const STRIPS := {
	"container": [7, Vector2(36, 55)],
	"container_stack": [7, Vector2(36, 55)],
	"container_open": [7, Vector2(23, 47)],
	"crane": [3, Vector2(0, 33)],
	"quay": [8, Vector2(47, 41)],
	"quay_low": [7, Vector2(47, 40)],
	"customs": [5, Vector2(8, 36)],
	"boat": [5, Vector2(34, 46)],
	"shark": [6, Vector2(30, 46)],
	"forklift": [5, Vector2(30, 48)],
	"nets": [5, Vector2(32, 37)],
	"rain_rig": [5, Vector2(30, 33)],
	"cargo": [5, Vector2(19, 45)],
}
const SOLID := {
	"container": [[[Vector2(-89, -21), Vector2(36, 53), Vector2(89, 21), Vector2(-36, -53)], 3.0]],
	"container_stack": [[[Vector2(-89, -21), Vector2(36, 53), Vector2(89, 21), Vector2(-36, -53)], 3.0]],
	"container_open":
	[
		[[Vector2(-76, -14), Vector2(23, 45), Vector2(76, 14), Vector2(-23, -45)], 3.0],
		[[Vector2(-138, -14), Vector2(-76, -14)], 6.0],
		[[Vector2(23, 46), Vector2(23, 82)], 6.0],
	],
	"crane": [[[Vector2(-53, 0), Vector2(0, 32), Vector2(53, 0), Vector2(0, -32)], 2.0]],
	"quay": [[[Vector2(-54, -33), Vector2(54, 33)], 15.0]],
	"quay_low": [[[Vector2(-54, -33), Vector2(40, 24)], 13.0]],
	"customs": [[[Vector2(-58, -5), Vector2(7, 34), Vector2(58, 5), Vector2(-7, -34)], 3.0]],
	"boat": [[[Vector2(-44, -26), Vector2(44, 26)], 30.0]],
	"shark": [[[Vector2(-50, -30), Vector2(56, 34)], 24.0]],
	"forklift": [[[Vector2(-32, -19), Vector2(46, 28)], 31.0]],
	"nets": [[[Vector2(-42, -25), Vector2(42, 25)], 16.0]],
	"rain_rig": [[[Vector2(-40, -24)], 15.0], [[Vector2(40, 24)], 15.0], [[Vector2(32, 1)], 19.0]],
	"cargo": [[[Vector2(-72, -11), Vector2(19, 43), Vector2(72, 11), Vector2(-19, -43)], 3.0]],
	"hatch": [[[Vector2(-76, 0), Vector2(0, 45), Vector2(76, 0), Vector2(0, -45)], 2.0]],
	"hatch_open": [[[Vector2(-76, 0), Vector2(0, 45), Vector2(76, 0), Vector2(0, -45)], 2.0]],
	"crates": [[[Vector2.ZERO], 37.0]],
	"fish_boxes": [[[Vector2.ZERO], 32.0]],
	"barrels": [[[Vector2.ZERO], 34.0]],
	"pallets": [[[Vector2.ZERO], 36.0]],
	"anchor": [[[Vector2.ZERO], 26.0]],
	"bollard": [[[Vector2.ZERO], 20.0]],
	"rope_coil": [[[Vector2.ZERO], 22.0]],
	"port_lamp": [[[Vector2.ZERO], 16.0]],
	"film_camera": [[[Vector2.ZERO], 20.0]],
}
