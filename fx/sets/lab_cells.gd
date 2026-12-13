extends RefCounted
## Лист декораций: ячейка и точка опоры, в точках листа (две на единицу игры).
## Пишет tools/art/set_atlas.py, руками не правится.

const CELLS := {
	"arch": [Rect2(6, 6, 325, 484), Vector2(162.7, 379.8)],
	"bench": [Rect2(532, 861, 322, 311), Vector2(161.0, 216.2)],
	"blackboard": [Rect2(312, 861, 214, 313), Vector2(106.8, 242.4)],
	"brain": [Rect2(337, 1186, 170, 255), Vector2(89.8, 199.1)],
	"cabinet": [Rect2(291, 496, 229, 355), Vector2(112.6, 288.2)],
	"cables": [Rect2(381, 1459, 292, 195), Vector2(140.3, 95.6)],
	"cage": [Rect2(177, 1459, 198, 244), Vector2(99.0, 178.2)],
	"chair": [Rect2(860, 861, 197, 292), Vector2(97.4, 227.0)],
	"console": [Rect2(6, 496, 279, 359), Vector2(145.0, 276.3)],
	"drums": [Rect2(803, 1186, 319, 246), Vector2(197.5, 145.0)],
	"film_camera": [Rect2(6, 1459, 165, 246), Vector2(97.5, 224.3)],
	"generator": [Rect2(6, 861, 300, 319), Vector2(150.0, 222.8)],
	"grate_floor": [Rect2(679, 1459, 264, 172), Vector2(132.0, 87.2)],
	"operating": [Rect2(513, 1186, 284, 248), Vector2(141.5, 174.8)],
	"surgical": [Rect2(1063, 861, 195, 281), Vector2(130.3, 236.1)],
	"tank": [Rect2(808, 496, 240, 337), Vector2(108.5, 265.9)],
	"tank_broken": [Rect2(6, 1186, 325, 267), Vector2(193.0, 147.2)],
	"tesla": [Rect2(526, 496, 276, 349), Vector2(135.0, 289.0)],
	"wall": [Rect2(337, 6, 352, 472), Vector2(176.7, 361.3)],
	"wall_low": [Rect2(695, 6, 349, 410), Vector2(174.6, 290.7)],
}
