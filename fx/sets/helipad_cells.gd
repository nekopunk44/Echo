extends RefCounted
## Лист декораций: ячейка и точка опоры, в точках листа (две на единицу игры).
## Пишет tools/art/set_atlas.py, руками не правится.

const CELLS := {
	"aircon": [Rect2(867, 1685, 199, 212), Vector2(99.4, 146.6)],
	"antenna": [Rect2(593, 777, 212, 323), Vector2(106.0, 272.9)],
	"boxes": [Rect2(1072, 1685, 199, 209), Vector2(90.2, 142.7)],
	"chopper": [Rect2(359, 422, 346, 348), Vector2(197.2, 266.9)],
	"cushion": [Rect2(784, 1120, 348, 267), Vector2(174.8, 152.0)],
	"deal": [Rect2(177, 1685, 273, 237), Vector2(138.9, 168.4)],
	"duct": [Rect2(6, 1416, 308, 263), Vector2(154.2, 175.8)],
	"exit_booth": [Rect2(310, 6, 346, 382), Vector2(194.3, 295.7)],
	"film_camera": [Rect2(6, 1685, 165, 246), Vector2(97.5, 224.3)],
	"garden": [Rect2(641, 1685, 220, 213), Vector2(108.0, 149.5)],
	"laundry": [Rect2(294, 777, 293, 337), Vector2(146.4, 238.4)],
	"loft": [Rect2(811, 777, 296, 319), Vector2(148.1, 247.2)],
	"loft_open": [Rect2(6, 422, 347, 349), Vector2(199.2, 247.2)],
	"marquee": [Rect2(6, 777, 282, 337), Vector2(117.2, 267.7)],
	"pad_lamp": [Rect2(6, 1937, 78, 82), Vector2(38.9, 51.8)],
	"pad_mark": [Rect2(6, 1120, 469, 290), Vector2(234.6, 145.5)],
	"parapet": [Rect2(532, 1416, 300, 262), Vector2(150.0, 171.8)],
	"parapet_low": [Rect2(481, 1120, 297, 267), Vector2(149.1, 171.3)],
	"roof_lamp": [Rect2(1113, 777, 145, 299), Vector2(75.1, 256.7)],
	"skylight": [Rect2(838, 1416, 290, 247), Vector2(144.9, 153.2)],
	"skyline": [Rect2(662, 6, 305, 352), Vector2(133.8, 265.4)],
	"sunbed": [Rect2(711, 422, 324, 341), Vector2(127.9, 281.9)],
	"tank": [Rect2(6, 6, 298, 410), Vector2(148.9, 353.0)],
	"vents": [Rect2(456, 1685, 179, 233), Vector2(88.3, 180.3)],
	"wind_machine": [Rect2(320, 1416, 206, 263), Vector2(111.7, 208.1)],
}
