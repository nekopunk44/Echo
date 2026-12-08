extends RefCounted
## Проверки комнат меню: у каждой есть картинки и живой слой (assets/menu/baked), а живой слой помнит свои места.
## Нет файла или узла — значит, после правки моделей забыли заново снять комнаты (tools/menu_bake).

const View := preload("res://menu3d/diorama_view.gd")
const RoomScript := preload("res://menu3d/room_3d.gd")
const Shows := preload("res://ui/hero_shows.gd")
const FilmLight := preload("res://menu3d/film_light.gd")
const BoothLeo := preload("res://ui/booth_leo.gd")
const SHEET_LIMIT := 4096  # крупнее текстуры старые телефоны не берут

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
	for hero in Shows.SHOWS:
		await _check_show(hero)
	await _check_clapper()
	_check_booth()
	await _check_punch()


func _check_live(id: String) -> void:
	var live: Node3D = (load(View.BAKED_PATH % (id + ".scn")) as PackedScene).instantiate()
	t._expect(live.has_meta("live_area") and live.has_meta("depth_limits"), "комната %s: живой слой без разметки" % id)
	for spot in (
		["FeedReel", "TakeReel", "Lens", "ClockFace", "Garland_0"] if id == "booth" else ["HeroSpot", "WeaponSpot"]
	):
		t._expect(View.find_prefixed(live, spot) != null, "комната %s: нет узла %s" % [id, spot])
	live.free()


## Сценка героя: все кадры лежат внутри листа, и на открытом экране выбора она действительно идёт.
func _check_show(hero: String) -> void:
	var menu = t.main.run_menu
	var size: Vector2 = (load(menu.HeroStageScript.SHOW_PATH % hero) as Texture2D).get_size()
	t._expect(maxf(size.x, size.y) <= SHEET_LIMIT, "сценка %s: лист %s больше предела" % [hero, size])
	for row: Array in Shows.SHOWS[hero]:
		var is_inside := Rect2(Vector2.ZERO, size).encloses(Rect2(row[0], row[1], row[2], row[3]))
		t._expect(is_inside, "сценка %s: кадр %s вне листа" % [hero, row])
	menu.show_menu(hero)
	menu.open_select(false)
	var seen := {}
	var limit := Time.get_ticks_msec() + 30000  # лист читают фоновые потоки, а кадры без экрана летят быстро
	while seen.size() <= 20 and Time.get_ticks_msec() < limit:
		await t.get_tree().process_frame
		seen[menu.hero_stage.frame] = true
	t._expect(seen.size() > 20, "сценка %s: показано кадров %d" % [hero, seen.size()])
	menu.back_to_title()


## Хлопушка: нажатие начинает забег не сразу, а после хлопка; бобина закрыта, пока бесконечный режим не открыт.
func _check_clapper() -> void:
	var menu = t.main.run_menu
	menu.show_menu("clerk", false)
	menu.open_select(false)
	t._expect(menu.endless_button.disabled, "меню: закрытый бесконечный режим нажимается")
	menu.show_menu("clerk", true)
	t._expect(not menu.endless_button.disabled, "меню: открытый бесконечный режим не нажимается")
	menu.campaign_button.pressed.emit()
	t._expect(menu.root.visible, "меню: забег начался раньше хлопка")
	var limit := Time.get_ticks_msec() + 10000
	while menu.root.visible and Time.get_ticks_msec() < limit:
		await t.get_tree().process_frame
	t._expect(t.main.state == t.main.State.PLAY, "меню: после хлопка нет забега")
	t.main._on_menu_requested()


## Проекционная: у каждого жанра есть свет фильма, а кадры Лео лежат внутри своего листа.
func _check_booth() -> void:
	var booth = t.main.run_menu.booth
	for cover: Dictionary in t.main.cassettes.COVERS:
		var id: String = cover["cover"]
		var is_lit: bool = FilmLight.POSTERS.has(id) and FilmLight.TRAILERS.has(id)
		t._expect(
			is_lit and FilmLight.TRAILERS[id].size() == booth.FILM_FRAMES, "проекционная: нет света фильма %s" % id
		)
	var size: Vector2 = (load(BoothLeo.SHOW) as Texture2D).get_size()
	var rows := ceili(float(BoothLeo.BEATS.size()) / BoothLeo.COLUMNS)
	var need := (
		Vector2(BoothLeo.COLUMNS, rows) * (BoothLeo.CELL + Vector2.ONE * BoothLeo.GAP) - Vector2.ONE * BoothLeo.GAP
	)
	t._expect(size.x >= need.x and size.y >= need.y, "Лео в кресле: лист %s меньше кадров %s" % [size, need])
	t._expect(maxf(size.x, size.y) <= SHEET_LIMIT, "Лео в кресле: лист %s больше предела" % size)


## Табельные часы: смена начинается не сразу, а когда карточка пробита.
func _check_punch() -> void:
	var menu = t.main.run_menu
	menu.show_menu("clerk")
	menu.back_to_title()
	menu.start_button.pressed.emit()
	t._expect(menu.title_page.visible, "меню: смена началась раньше отметки")
	var limit := Time.get_ticks_msec() + 10000
	while menu.title_page.visible and Time.get_ticks_msec() < limit:
		await t.get_tree().process_frame
	t._expect(menu.select_page.visible, "меню: после отметки не открылся выбор героя")
	menu.back_to_title()
