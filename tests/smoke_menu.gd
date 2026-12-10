extends RefCounted
## Проверки комнат меню: у каждой есть картинки и живой слой (assets/menu/baked), а живой слой помнит свои места.
## Нет файла или узла — значит, после правки моделей забыли заново снять комнаты (tools/menu_bake).

const View := preload("res://menu3d/diorama_view.gd")
const RoomScript := preload("res://menu3d/room_3d.gd")
const Shows := preload("res://ui/hero_shows.gd")
const FilmLight := preload("res://menu3d/film_light.gd")
const BoothLeo := preload("res://ui/booth_leo.gd")
const PullCells := preload("res://ui/pull_cells.gd")
const PullScenes := preload("res://ui/pull_scenes.gd")
const HeroLamps := preload("res://ui/hero_lamps.gd")
const JamCells := preload("res://ui/booth_jam_cells.gd")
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
	_check_portal()
	await _check_clapper()
	_check_booth()
	await _check_jam()
	await _check_punch()
	await _check_results()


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
	var sizes: Array = []
	for path: String in menu.HeroStageScript.SHOW_PATHS:
		if ResourceLoader.exists(path % hero):
			sizes.append((load(path % hero) as Texture2D).get_size())
			t._expect(
				maxf(sizes[-1].x, sizes[-1].y) <= SHEET_LIMIT, "сценка %s: лист %s больше предела" % [hero, sizes]
			)
	var beats := 0
	for row: Array in Shows.SHOWS[hero]:
		beats += 1 if row[6] > 1 else 0
		var size: Vector2 = sizes[row[8] if row.size() > 8 else 0]
		var is_inside := Rect2(Vector2.ZERO, size).encloses(Rect2(row[0], row[1], row[2], row[3]))
		t._expect(is_inside, "сценка %s: кадр %s вне листа" % [hero, row])
	t._expect(beats <= 9, "сценка %s дёргается: по два кадра стоят %d раз" % [hero, beats])
	menu.show_menu(hero)
	menu.open_select(false)
	var seen := {}
	var limit := Time.get_ticks_msec() + 30000  # лист читают фоновые потоки, а кадры без экрана летят быстро
	while seen.size() <= 20 and Time.get_ticks_msec() < limit:
		await t.get_tree().process_frame
		seen[menu.hero_stage.frame] = true
	t._expect(seen.size() > 20, "сценка %s: показано кадров %d" % [hero, seen.size()])
	if hero == "projectionist":
		var rows: Array = menu.hero_stage._show
		var back: int = menu.hero_stage.rewind_start(rows)
		t._expect(back > 20 and back < rows.size(), "сценка Кронида: нет отмотки")
	menu.back_to_title()


## Портал: у каждого жанра свой цвет, кадры героев и Цензора лежат внутри листов.
func _check_portal() -> void:
	var portal = t.main.run_menu.portal
	for cover: Dictionary in t.main.cassettes.COVERS:
		t._expect(portal.FILMS.has(cover["cover"]), "портал: нет цвета фильма %s" % cover["cover"])
	for who: String in PullCells.CELLS:
		var played := {}
		for step in PullScenes.of(who)["length"]:
			played[PullScenes.cell_of(PullScenes.of(who), step)] = true
		t._expect(played.size() == PullCells.CELLS[who].size(), "портал: у героя %s не все кадры" % who)
		var split: int = PullScenes.of(who).get("split", 999)
		for i in PullCells.CELLS[who].size():
			var sheet: Texture2D = load((portal.SHEET if i < split else portal.SHEET_TWO) % who)
			var row: Array = PullCells.CELLS[who][i]
			var is_inside := Rect2(Vector2.ZERO, sheet.get_size()).encloses(Rect2(row[0], row[1], row[2], row[3]))
			t._expect(is_inside, "портал: кадр %s героя %s вне листа" % [row, who])
	for who: String in PullScenes.SCENES:
		var scene: Dictionary = PullScenes.SCENES[who]
		var last: int = scene["length"] - 1
		for cue: Array in scene["sounds"] + scene["hits"]:
			t._expect(cue[0] <= last, "портал: у %s звук или удар после конца сцены" % who)
		var lamps: Array = HeroLamps.LAMPS.get(who + "_pull", [])
		t._expect(lamps.is_empty() or lamps.size() == last + 1, "портал: луч %s не на все кадры" % who)


## Хлопушка: забег начинается после хлопка и портала, где не пропущено ни кадра; бобина закрыта, пока режим не открыт.
func _check_clapper() -> void:
	var menu = t.main.run_menu
	menu.show_menu("clerk", false)
	menu.open_select(false)
	t._expect(menu.endless_button.disabled, "меню: закрытый бесконечный режим нажимается")
	menu.show_menu("clerk", true)
	t._expect(not menu.endless_button.disabled, "меню: открытый бесконечный режим не нажимается")
	menu.campaign_button.pressed.emit()
	t._expect(menu.root.visible, "меню: забег начался раньше хлопка")
	var limit := Time.get_ticks_msec() + 20000
	var shown := {}
	while menu.root.visible and Time.get_ticks_msec() < limit:
		await t.get_tree().process_frame
		if menu.portal.is_playing:
			shown[menu.portal._frame] = true
	var whole: int = PullScenes.of("clerk")["length"]
	t._expect(shown.size() == whole, "портал: показано кадров %d из %d" % [shown.size(), whole])
	t._expect(t.main.state == t.main.State.PLAY, "меню: после хлопка нет забега")
	t._expect(not menu.portal.is_playing, "портал: не отпустил экран")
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


## Заевшая плёнка: Цензор щёлкнул ножницами — кадр встал, от выключателей хуже, от кулака фильм пошёл, за спиной у Лео
## проектор чихнул, под взглядом работает ровно, Лео снова в кресле.
func _check_jam() -> void:
	var size: Vector2 = (load(BoothLeo.JAM_SHOW) as Texture2D).get_size()
	t._expect(maxf(size.x, size.y) <= SHEET_LIMIT, "заевшая плёнка: лист %s больше предела" % size)
	for row: Array in JamCells.CELLS["clerk"]:
		var is_inside := Rect2(Vector2.ZERO, size).encloses(Rect2(row[0], row[1], row[2], row[3]))
		t._expect(is_inside, "заевшая плёнка: кадр %s вне листа" % [row])
	var menu = t.main.run_menu
	menu.show_menu("clerk")
	menu.back_to_title()
	menu.booth._guest_time = -0.1
	var steps := [
		["плёнку не заело", func(): return menu.booth.is_jammed()],
		["Лео не встал", func(): return menu.booth_leo._jam_time >= 0.0],
		["выключатели ничего не испортили", func(): return menu.booth._fault > 0],
		["кулак не помог", func(): return not menu.booth.is_jammed()],
		["проектор не чихнул", func(): return menu.booth._is_stuttering],
		["проектор не притворился исправным", func(): return not menu.booth._is_stuttering],
		["Лео не вернулся в кресло", func(): return menu.booth_leo._jam_time < 0.0],
	]
	var limit := Time.get_ticks_msec() + 60000
	for step: Array in steps:
		while not step[1].call() and Time.get_ticks_msec() < limit:
			await t.get_tree().process_frame
		t._expect(step[1].call(), "заевшая плёнка: " + step[0])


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


## Экран победы: на экране в зале «КОНЕЦ», на карточке итоги, а часы продолжают забег в бесконечном режиме.
func _check_results() -> void:
	var menu = t.main.run_menu
	menu.show_victory(5, 3)
	t._expect(menu.menu_button.visible and menu.start_button._results == [12, 5, 3], "победа: на карточке нет итогов")
	t._expect(not menu.booth.next_film(), "победа: последний кадр сменился фильмом")
	menu.start_button.pressed.emit()
	var limit := Time.get_ticks_msec() + 10000
	while menu.root.visible and Time.get_ticks_msec() < limit:
		await t.get_tree().process_frame
	t._expect(t.main.run_mode == "endless", "победа: «Продолжить» не ведёт в бесконечный режим")
	t.main._on_menu_requested()
	t._expect(not menu.menu_button.visible and menu.start_button._results.is_empty(), "победа: итоги остались в меню")
