extends RefCounted
## Лист декораций: ячейка и точка опоры, в точках листа (две на единицу игры).
## Пишет tools/art/set_atlas.py, руками не правится.

const CELLS := {
	"altar": [Rect2(771, 468, 291, 307), Vector2(145.7, 212.7)],
	"angel": [Rect2(570, 468, 195, 356), Vector2(97.4, 291.0)],
	"arch": [Rect2(365, 6, 332, 434), Vector2(166.1, 328.0)],
	"bone_heap": [Rect2(367, 1166, 258, 216), Vector2(136.1, 112.8)],
	"bones_flat": [Rect2(6, 1410, 157, 124), Vector2(83.5, 72.1)],
	"brazier": [Rect2(6, 1166, 164, 238), Vector2(82.1, 194.8)],
	"coffins": [Rect2(344, 876, 258, 277), Vector2(128.8, 192.9)],
	"film_camera": [Rect2(1047, 876, 165, 246), Vector2(97.5, 224.3)],
	"grate": [Rect2(703, 6, 359, 427), Vector2(179.7, 318.7)],
	"grave_slab": [Rect2(631, 1166, 269, 174), Vector2(134.5, 88.0)],
	"niches": [Rect2(6, 6, 353, 456), Vector2(176.3, 344.1)],
	"ossuary": [Rect2(373, 468, 191, 383), Vector2(95.7, 318.8)],
	"puddle": [Rect2(906, 1166, 305, 168), Vector2(117.4, 73.1)],
	"sarcophagus": [Rect2(6, 876, 332, 284), Vector2(166.1, 178.0)],
	"sarcophagus_open": [Rect2(608, 876, 332, 267), Vector2(166.1, 160.7)],
	"torch": [Rect2(946, 876, 95, 266), Vector2(42.4, 231.7)],
	"urns": [Rect2(176, 1166, 185, 234), Vector2(93.9, 150.1)],
	"wall_low": [Rect2(6, 468, 361, 402), Vector2(185.5, 290.8)],
}
