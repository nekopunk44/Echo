extends Node
## Снимки экрана для проверки внешнего вида. Нужен настоящий рендер, поэтому без --headless:
## godot --path . --resolution 720x1280 res://tests/shots.tscn -- <папка для PNG>
## Снимает меню (проекционную, комнату каждого героя, смену героя и экран победы),
## бой с цифрами урона, «Фокусом» и зажатым огнём, выбор плёнки
## (и переброс за рекламу, учебный ролик), всплеск VHS,
## перемотку между дублями, арену каждого жанра, экран смерти (в середине показа и готовый, без жетона —
## за рекламу и с погашенным «вернуться»), кадр после отката, анимацию смерти героя и жетон на земле.

const MainScene := preload("res://main.tscn")
const RewindScript := preload("res://core/rewind.gd")
const HeroDeathScript := preload("res://fx/hero_death_fx.gd")

var main
var out_dir := ""


func _ready() -> void:
	# Окно открывается поверх чужой работы: клики мимо него, иначе они выбирают карточки вместо скрипта.
	get_window().mouse_passthrough = true
	get_window().unfocusable = true
	Ads.enabled = false  # старые проверки ждут прежний поток без рекламы; рекламные включают её сами
	var args := OS.get_cmdline_user_args()
	out_dir = args[0] if args.size() > 0 else OS.get_user_data_dir().path_join("shots")
	DirAccess.make_dir_recursive_absolute(out_dir)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://shots_progress.cfg"))
	main = MainScene.instantiate()
	main.progress_path = "user://shots_progress.cfg"
	main.auto_fire = true
	main.play_intro = false
	add_child(main)
	main.pause_ui.autopause = false  # окно снимков теряет фокус, если на ПК переключиться в другое окно
	_run.call_deferred()


func _run() -> void:
	await _wait(0.5)
	await _shot("01_menu")
	main.run_menu.settings_button.pressed.emit()
	await _wait(0.8)  # строки выезжают по очереди
	await _shot("15_settings")
	main.pause_ui.settings_ui.close()
	# Выбор героя: комната каждого героя и кадр посреди VHS-помехи при смене.
	main.run_menu.open_select(false)
	await _wait(0.3)
	await _shot("01e_room_clerk")
	main.run_menu.hero_cards[1].pressed.emit()
	await _wait(0.14)
	await _shot("01d_menu_switch")
	for i in range(1, main.run_menu.hero_cards.size()):
		main.run_menu.hero_cards[i].pressed.emit()
		await _wait(0.6)
		await _shot("01e_room_%s" % main.run_menu.selected_hero)
	main.run_menu.show_victory(512, 23)
	await _wait(0.3)
	await _shot("01c_victory")
	main.run_menu.show_menu("clerk", false)
	main.run_menu.open_shelf()
	await _wait(0.2)
	await _shot("13a_shelf_empty")
	main.cassettes.on_take_started(0)
	main.cassettes.add_take(0)
	main.cassettes.add_take(0)
	main.cassettes.add_censor(0)
	main.cassettes.new_run()
	main.cassettes.sync_kills(0, 42)
	main.cassettes.on_take_started(2)
	main.cassettes.add_take(2)
	main.cassettes.add_take(2)
	main.cassettes.add_take(2)
	main.cassettes.add_censor(2)
	main.cassettes.add_final(2)
	main.cassettes.new_run()
	main.cassettes.sync_kills(2, 128)
	main.cassettes.select(2)
	main.run_menu.shelf.refresh()
	await _wait(0.2)
	await _shot("13_shelf")
	main.run_menu.shelf.close()
	main.run_menu.show_menu("clerk", false)
	await _wait(0.2)
	await _shot("01b_menu_cassette")
	main.cassettes.select(main.cassettes.RANDOM)
	main.run_menu._refresh_shelf_button()
	main.run_menu.campaign_requested.emit("clerk")
	await _play(6.0)
	await _shot("02_play")
	main.focus.activate()
	await _wait(0.2)
	await _shot("02d_focus")
	main.focus.cancel()
	main.pause_ui.open()
	await _wait(0.5)
	await _shot("16_pause")
	main.pause_ui.exit_button.pressed.emit()
	await _wait(0.1)
	await _shot("16b_pause_exit_confirm")
	main.pause_ui.resume()
	main.hud.fire_button.held = true
	await _wait(0.2)
	await _shot("02e_fire_held")
	main.hud.fire_button.release()
	await get_tree().process_frame
	await _play(0.3)
	await _shot("02b_hits")
	# Кадр после сохранения снимка длинный: искры (0.12 с) и вспышка сгорели бы за него. Пропускаем его
	await get_tree().process_frame
	await get_tree().process_frame
	for e in get_tree().get_nodes_in_group("enemies"):
		e.hit(0.5, "player")
	await get_tree().physics_frame  # враг перерисовывается в физике: без её тика вспышки на снимке нет
	await _shot("02c_hits_direct")
	main.add_xp(main.xp_need(main.level))
	await _wait(1.3)  # карточки выезжают по очереди
	await _shot("03_pick")
	Ads.enabled = true  # бесплатные перебросы кончились: та же кнопка предлагает переброс за рекламу
	main.rerolls_left = 0
	main.bonus_rerolls = 0
	main._refresh_reroll()
	await _wait(0.2)
	await _shot("03b_pick_ad_reroll")
	main.picker.ad_reroll_requested.emit()
	await _wait(1.0)
	await _shot("12_fake_ad")
	Ads._fake.skip()
	Ads.enabled = false
	await _play(2.0)
	main.spawn_boss()
	await _wait(1.2)
	main.vhs.pulse(0.8)
	await _wait(0.05)
	await _shot("04_glitch")
	main.finish_take()
	await _wait(0.7)
	await _shot("05a_take_clap")
	while main.state != main.State.REWIND:
		await get_tree().process_frame
		if main.state == main.State.PICK:  # перемотка ждёт выбора плёнки
			main.picker.picked.emit(main.choices[0])
	await _wait(0.15)
	await _shot("05_rewind")
	for g in main.GENRES.size():
		main.forced_genre = g
		main.restart_run()
		await _play(4.0)
		await _shot("06_genre_%d" % g)
	await _last_chance_shots()
	await _censor_frame_shots()
	await _finale_shots()
	await _intro_shots()
	get_tree().quit(0)


## Смерть с жетоном: экран выбора (кнопки погашены, затем включены), REWIND, затем EJECT и жетон за Цензора.
func _last_chance_shots() -> void:
	main.forced_genre = 0
	main.restart_run()
	await _play(9.0)  # герой набирает запись и толпу врагов вокруг
	main.invuln = 0.0
	main.armor_charges = 0
	main.player_died()
	while main.state != main.State.LAST_CHANCE:
		await get_tree().process_frame
	await _wait(0.25)
	await _shot("07a_death_reveal")
	while main.rewind_ui.is_locked():  # блокировка идёт по игровому времени, а оно отстаёт от настенного на снимках
		await get_tree().process_frame
	await _wait(0.3)
	await _shot("07_last_chance")
	main.rewind_ui.rewind_requested.emit()
	await _wait(0.15)
	await _shot("08_after_rewind")
	await _wait(0.5)  # вспышка и кольцо погасли, герой мигает неуязвимостью
	while fmod(main.invuln, 0.2) >= 0.1:  # фаза мигания с голубым оттенком
		await get_tree().process_frame
	await _shot("08b_after_rewind_blink")
	while fmod(main.invuln, 0.2) < 0.1:  # фаза мигания без оттенка: ободок под ногами виден в обеих
		await get_tree().process_frame
	await _shot("08c_after_rewind_plain")
	await _wait(0.6)
	main.invuln = 0.0
	main.player_died()  # жетонов больше нет, реклама выключена: «вернуться» погашено
	while not main.rewind_ui.is_open() or main.rewind_ui.is_locked():
		await get_tree().process_frame
	await _wait(0.2)
	await _shot("09_death_no_revive")
	await _death_fx_shots()
	await _ad_panel_shots()
	main.restart_run()
	await _play(2.0)
	main.spawn_boss()
	await _wait(0.3)
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.kind == 6:
			main.rewind_tokens = 0
			e.position = main.player.position + Vector2(0, -260)  # в кадре, а не за краем арены
			e.hit(1e9, "player")
	await _wait(0.8)
	await _shot("10_token_drop")
	main.rewind_tokens = 2  # оба слота жетонов в HUD полные
	await _wait(0.2)
	await _shot("10b_tokens_full")


## Снимки анимации смерти «плёнку зажевало»: фаза срыва трекинга и фаза выключения кинескопа.
## Анимация идёт в игровом времени — _wait() (настенное) не подходит; используем process_frame и счётчик.
func _death_fx_shots() -> void:
	main.restart_run()
	await _play(3.0)  # немного записи для достоверности кадра
	main.invuln = 0.0
	main.armor_charges = 0
	main.player_died()
	# Снимок 11a: середина фазы TEAR ≈ 0.25 с игрового времени (≈ 0.50 × DEATH_BEAT).
	# Из-за хитстопа 0.12 с первые кадры почти заморожены; ждём process_frame, а не _wait().
	var t_target_a := RewindScript.DEATH_BEAT * 0.50
	var t_target_b := RewindScript.DEATH_BEAT * 0.84
	# Ищем узел эффекта, чтобы читать его внутренний таймер
	var dfx = null
	for n in get_tree().get_nodes_in_group("fx"):
		if n.get_script() == HeroDeathScript:
			dfx = n
			break
	# Ждём момента ≈ 0.25 с (фаза TEAR, RGB-расслоение + полосы)
	while dfx != null and is_instance_valid(dfx) and dfx._t < t_target_a:
		await get_tree().process_frame
	await _shot("11a_death_tear")
	# Ждём момента ≈ 0.42 с (фаза CRT-OFF, белая линия гаснет)
	while dfx != null and is_instance_valid(dfx) and dfx._t < t_target_b:
		await get_tree().process_frame
	await _shot("11b_death_line")


## Экран выбора без жетона: REWIND за рекламу (плашка на кнопке) и та же панель, пока идёт ролик.
func _ad_panel_shots() -> void:
	Ads.enabled = true
	main.restart_run()
	await _play(3.0)
	main.rewind_tokens = 0
	main.invuln = 0.0
	main.armor_charges = 0
	main.player_died()
	while main.state != main.State.LAST_CHANCE:
		await get_tree().process_frame
	while main.rewind_ui.is_locked():
		await get_tree().process_frame
	await _wait(0.3)
	await _shot("07c_last_chance_ad")
	main.rewind_ui.rewind_requested.emit()
	Ads._fake.skip()  # закрыт без награды: панель говорит, что можно ещё раз
	await _wait(0.3)
	await _shot("07d_last_chance_ad_declined")
	Ads.enabled = false
	main.rewind_ui.restart_requested.emit()
	await _film_cut_shots()


## «Заново»: герой подносит ножницы к метке, щелчок, половины плёнки падают, под темнотой — выбор героя.
## Ножницы идут по своему времени (_t), поэтому ждём по нему, а не по настенным часам.
func _film_cut_shots() -> void:
	for pair in [[0.35, "18a_cut_walk"], [0.72, "18b_cut_aim"], [0.9, "18c_cut_snap"], [1.25, "18d_cut_fall"]]:
		while main.film_cut.is_playing() and main.film_cut._t < pair[0]:
			await get_tree().process_frame
		await _shot(pair[1])
	while main.film_cut.is_playing():
		await get_tree().process_frame
	await _shot("18e_cut_select")


## Цензура кадра: рамка в начале, контур следующей, сжатый кадр и полосы, уезжающие после гибели Цензора.
func _censor_frame_shots() -> void:
	main.forced_genre = 1
	main.restart_run()
	await _play(5.0)
	main.take = main.BOSS_EVERY
	main.spawn_boss()
	var boss = null
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.kind == 6:
			boss = e
	boss.hp = 1e6
	main.take_time = main.ROUND_TIME
	await _play(0.6)
	await _shot("19a_censor_start")
	for pair in [[3.7, "19b_censor_warn"], [13.0, "19c_censor_half"], [26.0, "19d_censor_last"]]:
		main.take_time = main.ROUND_TIME + pair[0] - 0.2
		await _play(0.2)
		await _shot(pair[1])
	boss.hit(1e9, "player")
	await get_tree().process_frame
	await get_tree().process_frame
	await _shot("19e_censor_retract")


## Финал «СНЯТО!»: взрывы в замедлении, штамп на стоп-кадре и титры.
func _finale_shots() -> void:
	main.forced_genre = 3
	main.restart_run()
	await _play(2.0)
	main.take = main.CAMPAIGN_TAKES
	main.spawn_boss()
	await _wait(0.2)
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.kind == 6:
			e.position = main.player.position + Vector2(0, -220)
			e.hit(1e9, "player")
	await _wait(0.8)
	await _shot("14a_finale_blast")
	while main.finale._t < main.finale.STAMP_AT + 1.2:
		await get_tree().process_frame
	await _shot("14b_finale_stamp")
	while main.finale._scroll < 700.0:
		await get_tree().process_frame
	await _shot("14c_finale_credits")
	while main.finale._scroll < 1900.0:
		await get_tree().process_frame
	await _shot("14d_finale_cast")
	main.finale._finish()
	await _wait(0.4)
	await _shot("14e_finale_victory")


## Заставка при запуске: снег с кассетой, логотип из помех и раскрытие экрана.
func _intro_shots() -> void:
	main.go_to_menu()
	var intro = load("res://fx/intro.gd").new()
	add_child(intro)
	for pair in [[0.9, "17a_intro_cassette"], [2.0, "17b_intro_logo"], [2.95, "17c_intro_open"]]:
		while is_instance_valid(intro) and intro._t < pair[0]:
			await get_tree().process_frame
		await _shot(pair[1])


## Играет seconds секунд: выбор плёнки закрывается сразу, игрок неуязвим.
func _play(seconds: float) -> void:
	var left := seconds
	while left > 0.0:
		await get_tree().process_frame
		left -= get_process_delta_time()
		if main.state == main.State.PICK:
			main.picker.picked.emit(main.choices[0])
		elif main.state == main.State.PLAY:
			main.invuln = maxf(main.invuln, 1.0)


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, false, true).timeout


func _shot(shot_name: String) -> void:
	await RenderingServer.frame_post_draw
	var path := out_dir.path_join(shot_name + ".png")
	get_viewport().get_texture().get_image().save_png(path)
	print("снимок: ", path)
