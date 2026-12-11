extends RefCounted
## Проверки паузы, настроек (с громкостью), системной «Назад» и автопаузы при сворачивании для дымового прогона.

const SETTINGS_PATH := "user://smoke_settings.cfg"

var t


func _init(host) -> void:
	t = host


func run() -> void:
	t._expect(Settings.path == SETTINGS_PATH, "настройки: прогон пишет в настройки игрока")
	await _settings_from_menu()
	await _pause_in_play()
	await _pause_keeps_focus()
	await _app_paused()
	await _back_button()
	await _exit_to_menu()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SETTINGS_PATH))
	Settings.load_from(SETTINGS_PATH)  # дальше прогон идёт с настройками по умолчанию


func _settings_from_menu() -> void:
	var pause = t.main.pause_ui
	var ui = pause.settings_ui
	t._expect(t.main.state == t.main.State.MENU, "пауза: проверка ждёт главное меню")
	t._expect(not pause.pause_button.visible, "пауза: кнопка паузы видна в меню")
	var menu_button: Button = t.main.run_menu.settings_button
	t._expect(menu_button.visible, "настройки: нет кнопки в главном меню")
	_expect_big(menu_button, "настройки: кнопка в меню")
	menu_button.pressed.emit()
	t._expect(ui.is_open(), "настройки: кнопка меню не открыла экран")
	for id in ui.rows:
		_expect_big(ui.rows[id]["button"], "настройки: строка %s" % id)

	t._expect(Settings.vhs_level == 0 and Settings.shake and Settings.vibration, "настройки: не по умолчанию")
	t._expect(Settings.music_volume == Settings.VOLUME_STEPS, "настройки: музыка не на полной громкости")
	var fader: Button = ui.rows["music"]["button"]
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = Vector2(fader._mark(Settings.VOLUME_STEPS - 1) + 9.0, fader.SLOT_Y)  # мимо отметки, но ближе к ней
	fader._gui_input(press)
	var music_bus := AudioServer.get_bus_index("Music")
	t._expect(Settings.music_volume == Settings.VOLUME_STEPS - 1, "настройки: громкость музыки не сменилась")
	t._expect(
		is_equal_approx(AudioServer.get_bus_volume_db(music_bus), linear_to_db(0.75)),
		"настройки: громкость музыки не дошла до шины"
	)
	ui.rows["sfx"]["button"].slide_to(0)
	t._expect(Settings.sfx_volume == 0, "настройки: звуки не выключились")
	t._expect(AudioServer.is_bus_mute(AudioServer.get_bus_index("Sfx")), "настройки: выключенные звуки не заглушены")
	ui.rows["vhs"]["button"].pressed.emit()
	t._expect(Settings.vhs_level == 1, "настройки: помехи не переключились")
	t.main.vhs._process(0.0)
	t._expect(
		is_equal_approx(t.main.vhs._mat.get_shader_parameter("strength"), Settings.VHS_STRENGTH[1]),
		"настройки: сила помех не дошла до шейдера"
	)
	ui.rows["shake"]["button"].pressed.emit()
	t.main.cam.reset()
	t.main.cam.shake(1.0)
	t._expect(is_zero_approx(t.main.cam.trauma), "настройки: выключенная тряска всё равно трясёт")
	ui.rows["vibration"]["button"].pressed.emit()
	ui.rows["numbers"]["button"].pressed.emit()
	t._expect(not Settings.damage_numbers, "настройки: цифры урона не выключились")
	var before: int = t.main.hit_fx.alive_numbers()
	t.main.hit_fx.add_number(Vector2(360, 640), 1.0, "player", false)
	t._expect(t.main.hit_fx.alive_numbers() == before, "настройки: цифра урона появилась при выключенных цифрах")

	Settings.load_from(SETTINGS_PATH)  # как после перезапуска игры
	t._expect(
		Settings.vhs_level == 1 and not Settings.shake and not Settings.vibration and not Settings.damage_numbers,
		"настройки: не сохранились между запусками"
	)
	t._expect(
		Settings.music_volume == Settings.VOLUME_STEPS - 1 and Settings.sfx_volume == 0,
		"настройки: громкость не сохранилась"
	)
	_back()
	t._expect(not ui.is_open(), "настройки: «Назад» не закрыла экран")
	t._expect(t.main.state == t.main.State.MENU, "настройки: «Назад» ушла дальше экрана настроек")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SETTINGS_PATH))
	Settings.load_from(SETTINGS_PATH)  # вернуть всё как было
	t._expect(Settings.vhs_level == 0 and Settings.shake and Settings.sfx_volume > 0, "настройки: не вернулись")
	await t.get_tree().process_frame


func _pause_in_play() -> void:
	var pause = t.main.pause_ui
	t.main.run_menu.campaign_requested.emit("clerk")
	await t._frames(30)
	t._expect(t.main.state == t.main.State.PLAY, "пауза: забег не начался")
	await t.get_tree().process_frame
	var button: Control = pause.pause_button
	t._expect(button.visible, "пауза: кнопка не показана в бою")
	_expect_big(button, "пауза: кнопка в бою")
	for other in [t.main.hud.focus_button, t.main.hud.fire_button]:
		t._expect(
			not button.get_global_rect().intersects(other.get_global_rect()), "пауза: кнопка налезает на кнопку боя"
		)
	var touch := InputEventScreenTouch.new()
	touch.index = 0
	touch.position = button.get_global_rect().get_center()
	touch.pressed = true
	t.main.player._input(touch)
	t._expect(not t.main.player.touching, "пауза: кнопка захватила виртуальный стик")

	pause._input(touch)
	t._expect(pause.is_open() and t.get_tree().paused, "пауза: кнопка не поставила игру на паузу")
	t._expect(t.main.state == t.main.State.PLAY, "пауза: пауза сменила состояние забега")
	var time0: float = t.main.take_time
	var rec0: int = Recorder.current.size()
	await t._frames(20)
	t._expect(is_equal_approx(t.main.take_time, time0), "пауза: время дубля идёт на паузе")
	t._expect(Recorder.current.size() == rec0, "пауза: запись копии идёт на паузе")
	await t.get_tree().process_frame
	t._expect(not button.visible, "пауза: кнопка паузы видна поверх экрана паузы")
	t._expect(not pause.open(), "пауза: повторная пауза поверх открытой")

	pause.settings_button.pressed.emit()
	t._expect(pause.settings_ui.is_open(), "пауза: настройки не открылись с паузы")
	pause.settings_ui.close()
	pause.resume_button.pressed.emit()
	t._expect(not pause.is_open() and not t.get_tree().paused, "пауза: «Продолжить» не сняла паузу")
	await t._frames(5)
	t._expect(t.main.take_time > time0, "пауза: время не пошло после паузы")

	var esc := InputEventKey.new()
	esc.keycode = KEY_ESCAPE
	esc.pressed = true
	pause._input(esc)
	t._expect(pause.is_open(), "пауза: Esc не поставил паузу")
	pause._input(esc)
	t._expect(not pause.is_open() and not t.get_tree().paused, "пауза: Esc не снял паузу")


func _pause_keeps_focus() -> void:
	var pause = t.main.pause_ui
	var focus = t.main.focus
	focus.cooldown_timer.stop()
	t._expect(focus.activate(), "пауза: фокус не включился")
	pause.open()
	var left: float = focus.remaining()
	await t._frames(30)
	t._expect(focus.active, "пауза: пауза сбросила «Фокус»")
	t._expect(is_equal_approx(focus.remaining(), left), "пауза: «Фокус» тратится на паузе")
	pause.resume()
	focus.cancel()
	focus.cooldown_timer.stop()
	t.main.cam.reset()


func _app_paused() -> void:
	var pause = t.main.pause_ui
	pause.autopause = true
	pause._notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	t._expect(pause.is_open() and t.get_tree().paused, "пауза: сворачивание приложения не поставило паузу")
	pause.resume()
	pause._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	t._expect(pause.is_open(), "пауза: потеря фокуса окна не поставила паузу")
	pause.resume()

	t.main.pending.append({"key": "pause_check", "title": "ПРОВЕРКА"})
	t.main._physics_process(0.0)  # открыть выбор напрямую: _step закрыл бы его в том же кадре
	t._expect(t.main.state == t.main.State.PICK, "пауза: выбор плёнки не открылся")
	pause._notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	t._expect(not pause.is_open(), "пауза: экран паузы открылся поверх выбора плёнки")
	await t._step()
	t._expect(t.main.state == t.main.State.PLAY, "пауза: выбор плёнки не закрылся")
	pause.autopause = false


func _back_button() -> void:
	var pause = t.main.pause_ui
	t._expect(not t.get_tree().quit_on_go_back, "назад: системная «Назад» закроет игру посреди забега")
	_back()
	t._expect(pause.is_open(), "назад: в бою не поставила паузу")
	pause.settings_button.pressed.emit()
	_back()
	t._expect(not pause.settings_ui.is_open() and pause.is_open(), "назад: не закрыла настройки на паузе")
	_back()
	t._expect(not pause.is_open() and not t.get_tree().paused, "назад: не сняла паузу")


func _exit_to_menu() -> void:
	var pause = t.main.pause_ui
	pause.open()
	pause.exit_button.pressed.emit()
	t._expect(t.main.state == t.main.State.PLAY, "пауза: забег закрылся с первого касания «В МЕНЮ»")
	t._expect(pause._exit_label.text == pause.EXIT_CONFIRM_TEXT, "пауза: нет вопроса перед выходом")
	pause._exit_armed_at -= pause.EXIT_CONFIRM_MS + 1  # подтверждение протухло
	pause._process(0.0)
	t._expect(pause._exit_label.text == pause.EXIT_TEXT, "пауза: подтверждение выхода не сбросилось")
	pause.exit_button.pressed.emit()
	pause.exit_button.pressed.emit()
	t._expect(t.main.state == t.main.State.MENU, "пауза: второе касание «В МЕНЮ» не вышло в меню")
	t._expect(not pause.is_open() and not t.get_tree().paused, "пауза: после выхода игра осталась на паузе")
	await t.get_tree().process_frame
	t._expect(not pause.pause_button.visible, "пауза: кнопка паузы осталась в меню")
	t.main.run_menu.open_select(false)
	t.main.run_menu.open_shelf()  # в меню «Назад» сначала закрывает полку, а не игру
	pause.go_back()
	t._expect(not t.main.run_menu.shelf.is_open(), "назад: не закрыла полку кассет")
	t._expect(t.main.run_menu.select_page.visible, "назад: после полки ушла с выбора героя")
	pause.go_back()  # с выбора героя — на стартовую сцену, а не из игры
	var limit := Time.get_ticks_msec() + 5000
	while t.main.run_menu.select_page.visible and Time.get_ticks_msec() < limit:  # страницы сменяются не сразу
		await t.get_tree().process_frame
	t._expect(
		t.main.run_menu.title_page.visible and not t.main.run_menu.select_page.visible,
		"назад: не вернула на стартовую сцену"
	)


func _back() -> void:
	t.main.pause_ui._notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)


func _expect_big(control: Control, what: String) -> void:
	t._expect(control.size.x >= 88.0 and control.size.y >= 88.0, "%s меньше 88 px" % what)
