extends RefCounted
## Лист декораций: ячейка и точка опоры, в точках листа (две на единицу игры).
## Пишет tools/art/set_atlas.py, руками не правится.

const CELLS := {
	"anchor": [Rect2(6, 1598, 183, 273), Vector2(91.7, 215.2)],
	"barrels": [Rect2(754, 1877, 205, 233), Vector2(96.4, 142.5)],
	"boat": [Rect2(314, 1288, 351, 293), Vector2(175.8, 214.7)],
	"bollard": [Rect2(368, 2129, 176, 143), Vector2(114.7, 99.0)],
	"cargo": [Rect2(6, 935, 346, 347), Vector2(172.9, 236.7)],
	"container": [Rect2(317, 545, 414, 376), Vector2(206.8, 245.7)],
	"container_open": [Rect2(684, 6, 473, 426), Vector2(297.0, 244.7)],
	"container_stack": [Rect2(261, 6, 417, 495), Vector2(210.2, 364.9)],
	"crane": [Rect2(6, 6, 249, 533), Vector2(124.5, 452.2)],
	"crates": [Rect2(524, 1877, 224, 239), Vector2(110.9, 165.1)],
	"customs": [Rect2(6, 545, 305, 384), Vector2(152.5, 296.7)],
	"film_camera": [Rect2(353, 1877, 165, 246), Vector2(97.5, 224.3)],
	"fish_boxes": [Rect2(6, 2129, 204, 166), Vector2(95.3, 114.7)],
	"forklift": [Rect2(684, 935, 309, 315), Vector2(130.4, 243.6)],
	"hatch": [Rect2(608, 1598, 341, 246), Vector2(170.3, 137.4)],
	"hatch_open": [Rect2(6, 1877, 341, 246), Vector2(170.3, 137.4)],
	"nets": [Rect2(962, 1288, 259, 288), Vector2(129.7, 206.5)],
	"pallets": [Rect2(965, 1877, 216, 220), Vector2(107.8, 156.2)],
	"port_lamp": [Rect2(996, 545, 163, 368), Vector2(84.1, 330.8)],
	"quay": [Rect2(6, 1288, 302, 304), Vector2(150.8, 214.0)],
	"quay_low": [Rect2(671, 1288, 285, 290), Vector2(140.8, 193.4)],
	"rails": [Rect2(195, 1598, 407, 253), Vector2(203.3, 127.0)],
	"rain_rig": [Rect2(737, 545, 253, 374), Vector2(123.8, 297.0)],
	"rope_coil": [Rect2(216, 2129, 146, 144), Vector2(73.0, 93.9)],
	"shark": [Rect2(358, 935, 320, 328), Vector2(160.9, 242.4)],
}
