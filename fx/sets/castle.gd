extends RefCounted
## «Ужасы», второе место: зал старого замка, в котором снимают кино. Поля описаны в horror.gd. Враги те же, что на
## кладбище (FILM), а опасность своя (HAZARD): с потолка срываются люстры.

const Cells := preload("res://fx/sets/castle_cells.gd")

const FOLDER := "res://assets/biomes/castle/"
const FILM := "horror"
const HAZARD := preload("res://fx/chandelier.gd")
const AMBUSH := {"item": "armor", "kind": 15, "left": "pedestal"}  # доспехи оживают: actors/ambush.gd
const LOOK := {
	"light": Color(1.22, 1.08, 1.20),
	"shade": Color(0.55, 0.47, 0.68),
	"fog": Color(0.30, 0.21, 0.42),
	"block": 128.0,
	"paved": 0.54,
}
# Пыль в свете свечей.
const MOTES := {
	"color": Color(1.0, 0.74, 0.42, 0.42),
	"amount": 30,
	"life": 7.0,
	"velocity": Vector2(5, -10),
	"spread": 180.0,
	"size": Vector2(0.04, 0.10),
	"streak": false,
}
const THUNDER := true
const SCENES := [
	# парадный проём: стена с окнами, арка и дорожка сквозь неё
	[
		["wall", 86, 88],
		["wall_low", 220, 168],
		["arch", 346, 244],
		["wall", 478, 322],
		["wall", 612, 402],
		["carpet", 276, 286, true],
		["carpet", 126, 376, true],
		["armor", 356, 340],
		["armor", 190, 236],
		["candelabra", 212, 424],
		["candelabra", 46, 326],
		["pillar", 590, 130],
		["rubble_flat", 540, 590],
		["chest", 630, 560],
		["banner", 330, 560],
	],
	# тронный зал: дорожка к трону, по сторонам свечи и колонны
	[
		["throne", 420, 220],
		["carpet", 296, 300, true],
		["carpet", 146, 390, true],
		["candelabra", 536, 310],
		["candelabra", 300, 158],
		["pillar", 396, 440],
		["pillar", 120, 214],
		["gargoyle", 610, 470],
		["armor_pile", 540, 620],
		["banner", 640, 160],
		["rubble_flat", 230, 610],
		["candles", 90, 560],
	],
	# пир, который прервали: стол, стулья, упавшая люстра
	[
		["table", 320, 230],
		["chair", 330, 156],
		["chair", 440, 222],
		["chair", 170, 300],
		["chandelier_down", 520, 480],
		["pillar_broken", 300, 590],
		["mirror", 600, 200],
		["candles", 130, 470],
		["banner", 90, 150],
		["chest", 620, 640],
		["rubble_flat", 400, 420],
	],
	# съёмочная площадка у камина
	[
		["fireplace", 440, 190],
		["carpet", 336, 296],
		["film_camera", 190, 372, true],
		["spotlight", 130, 236, true],
		["armor", 640, 330],
		["bookshelf", 640, 110],
		["chair", 330, 430],
		["candles", 540, 440],
		["pillar", 120, 580],
		["rubble_flat", 330, 600],
		["candelabra", 560, 610],
	],
	# рыцари стоят кругом и сторожат свечи
	[
		["candles", 360, 330],
		["armor", 210, 226],
		["armor", 510, 226, true],
		["armor", 180, 420],
		["armor_pile", 540, 424, true],
		["gargoyle", 360, 116],
		["candelabra", 280, 520],
		["candelabra", 440, 520],
		["pillar", 90, 610],
		["pillar_broken", 580, 600],
	],
	# библиотека в углу зала
	[
		["wall", 120, 170],
		["wall_low", 256, 251],
		["wall", 440, 251, true],
		["wall", 576, 170, true],
		["candles", 348, 170],
		["bookshelf", 150, 420],
		["bookshelf", 230, 468],
		["mirror", 600, 420],
		["chair", 370, 440],
		["table", 470, 600],
		["candelabra", 340, 610],
		["rubble_flat", 120, 610],
	],
]
const LIGHTS := {
	"candelabra": [Vector2(0, -88), Color(1.0, 0.60, 0.22), 230.0],
	"candles": [Vector2(0, -30), Color(1.0, 0.56, 0.20), 170.0],
	"pillar": [Vector2(-20, -66), Color(1.0, 0.58, 0.22), 130.0],
	"fireplace": [Vector2(-14, -20), Color(1.0, 0.44, 0.12), 300.0],
	"table": [Vector2(-6, -62), Color(1.0, 0.58, 0.22), 180.0],
	"wall": [Vector2(-10, -66), Color(0.30, 0.58, 1.0), 190.0],
	"mirror": [Vector2(-6, -60), Color(0.20, 0.66, 0.95), 110.0],
	"spotlight": [Vector2(-14, -82), Color(0.35, 0.90, 1.0), 130.0],
	"film_camera": [Vector2(-36, -86), Color(0.0, 0.9, 1.0), 70.0],
	"chandelier_down": [Vector2(0, -20), Color(1.0, 0.52, 0.18), 130.0],
}
const WORDS := []
const FLAT := ["carpet", "rubble_flat"]
const STRIPS := {
	"wall": [8, Vector2(56, 48)],
	"wall_low": [8, Vector2(56, 48)],
	"arch": [4, Vector2(45, 45)],
	"fireplace": [8, Vector2(25, 48)],
	"bookshelf": [4, Vector2(26, 28)],
	"table": [6, Vector2(42, 51)],
	"throne": [6, Vector2(4, 46)],
}
const SOLID := {
	"wall": [[[Vector2(-60, -36), Vector2(60, 36)], 17.0]],
	"wall_low": [[[Vector2(-60, -36), Vector2(60, 36)], 14.0]],
	"arch": [[[Vector2(-45, -27)], 21.0], [[Vector2(45, 27)], 21.0]],
	"fireplace": [[[Vector2(-81, -15), Vector2(-25, -48), Vector2(81, 15), Vector2(25, 48)], 2.0]],
	"throne": [[[Vector2(-76, -3), Vector2(-4, -46), Vector2(76, 3), Vector2(4, 46)], 2.0]],
	"bookshelf": [[[Vector2(-30, -18), Vector2(30, 18)], 14.0]],
	"table": [[[Vector2(-46, -28), Vector2(46, 28)], 26.0]],
	"pillar": [[[Vector2.ZERO], 32.0]],
	"pillar_broken": [[[Vector2.ZERO], 32.0], [[Vector2(28, 35)], 18.0], [[Vector2(80, 34)], 18.0]],
	"armor": [[[Vector2.ZERO], 30.0]],
	"pedestal": [[[Vector2.ZERO], 28.0]],
	"armor_pile": [[[Vector2.ZERO], 28.0]],
	"candelabra": [[[Vector2.ZERO], 14.0]],
	"candles": [[[Vector2.ZERO], 24.0]],
	"chair": [[[Vector2.ZERO], 17.0]],
	"chandelier_down": [[[Vector2.ZERO], 46.0]],
	"gargoyle": [[[Vector2.ZERO], 28.0]],
	"banner": [[[Vector2.ZERO], 13.0]],
	"chest": [[[Vector2(-15, -9), Vector2(15, 9)], 18.0]],
	"mirror": [[[Vector2(-17, -10), Vector2(17, 10)], 14.0]],
	"spotlight": [[[Vector2.ZERO], 22.0]],
	"film_camera": [[[Vector2.ZERO], 20.0]],
}
