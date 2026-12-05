extends RefCounted
## Проверки комнат меню: у каждой есть картинки и живой слой (assets/menu/baked), а живой слой помнит свои места.
## Нет файла или узла — значит, после правки моделей забыли заново снять комнаты (tools/menu_bake).

const View := preload("res://menu3d/diorama_view.gd")
const RoomScript := preload("res://menu3d/room_3d.gd")

var t


func _init(host) -> void:
	t = host


func run() -> void:
	for id in ["booth"] + RoomScript.ROOM_HEROES:
		var is_whole := true
		for path in View.baked_files(id):
			is_whole = is_whole and ResourceLoader.exists(path)
			t._expect(ResourceLoader.exists(path), "комната %s: нет файла %s" % [id, path])
		if is_whole:
			_check_live(id)


func _check_live(id: String) -> void:
	var live: Node3D = (load(View.BAKED_PATH % (id + ".scn")) as PackedScene).instantiate()
	t._expect(live.has_meta("live_area") and live.has_meta("depth_limits"), "комната %s: живой слой без разметки" % id)
	for spot in ["FeedReel", "TakeReel", "Lens", "ClockFace"] if id == "booth" else ["HeroSpot", "WeaponSpot"]:
		t._expect(View.find_prefixed(live, spot) != null, "комната %s: нет узла %s" % [id, spot])
	live.free()
