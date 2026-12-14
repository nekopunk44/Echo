extends Node2D
## Главная сцена: цикл дублей, спавн врагов, опыт и выбор плёнок, HUD в стиле VHS.

# LAST_CHANCE — экран выбора после смерти с жетоном (REWIND или EJECT); REWIND — пауза между дублями
enum State { MENU, PLAY, REWIND, DEAD, PICK, BANKING, VICTORY, LAST_CHANCE, ARRIVE }

const PlayerScript := preload("res://actors/player.gd")
const GhostScript := preload("res://actors/ghost.gd")
const EnemyScript := preload("res://actors/enemy.gd")
const CrowdScript := preload("res://actors/crowd.gd")
const FoeFallScript := preload("res://fx/foe_fall.gd")
const BoomScript := preload("res://fx/boom.gd")
const Ground := preload("res://fx/ground.gd")
const WeaponsScript := preload("res://weapons/weapons.gd")
const BurstScript := preload("res://fx/glitch_burst.gd")
const LeftHand := preload("res://actors/left_hand.gd")
const CassettesScript := preload("res://core/cassettes.gd")
const HitFxScript := preload("res://fx/hit_fx.gd")
const PickupScript := preload("res://actors/pickup.gd")
const LoadoutScript := preload("res://weapons/loadout.gd")
const UpgradesScript := preload("res://weapons/upgrades.gd")
const LevelUpScript := preload("res://ui/levelup_ui.gd")
const RunMenuScript := preload("res://ui/run_menu.gd")
const HudScript := preload("res://ui/hud.gd")
const VhsScript := preload("res://fx/vhs.gd")
const JuiceScript := preload("res://core/juice.gd")
const BackdropScript := preload("res://fx/backdrop.gd")
const DebugKeysScript := preload("res://core/debug_keys.gd")
const RewindScript := preload("res://core/rewind.gd")
const RewindUiScript := preload("res://ui/rewind_ui.gd")
const HeroDeathScript := preload("res://fx/hero_death_fx.gd")
const SpawnerScript := preload("res://actors/spawner.gd")
const WeaponFireScript := preload("res://weapons/weapon_fire.gd")
const FinaleScript := preload("res://fx/finale.gd")
const PauseScript := preload("res://ui/pause_ui.gd")
const TakeFxScript := preload("res://fx/take_fx.gd")
const ArrivalScript := preload("res://fx/arrival.gd")
const FilmCutScript := preload("res://fx/film_cut.gd")
const IntroScript := preload("res://fx/intro.gd")
const FocusScript := preload("res://core/focus.gd")
const AmbushScript := preload("res://actors/ambush.gd")
const HazardsScript := preload("res://fx/hazards.gd")
const SetChangeScript := preload("res://fx/set_change.gd")
const CensorFrameScript := preload("res://fx/censor_frame.gd")
const CensorBodyScript := preload("res://actors/censor_body.gd")
const CensorFallScript := preload("res://fx/censor_fall.gd")
const Art := preload("res://core/art.gd")

const BIOMES := ["horror", "action", "western", "cyber"]  # имена жанров в файлах: музыка, пол
const ROUND_TIME := 30.0  # для финальной версии: 90.0
const AD_REROLLS_PER_PICK := 1  # реклама добровольная, но барабан за роликами не должен крутиться без конца
const ARENA := BackdropScript.ARENA  # стартовая область: герой появляется в её центре, карта бесконечна
const VIEW := Vector2(720, 1280)  # кадр игры
const SHOT_SOUNDS := {  # звук выстрела по оружию; монтажи звучат, как оружие, из которого собраны
	"cassette": "shot_cassette",
	"rewind": "shot_cassette",
	"bat": "shot_bat",
	"homerun": "shot_bat",
	"remote": "shot_remote",
	"stopframe": "shot_remote",
	"flash": "shot_flash",
	"flashlight": "shot_flashlight",
	"popgun": "shot_popgun",
	"pricetags": "shot_pricetags",
	"clearance": "shot_pricetags",
}
const GHOST_DMG := 0.6  # урон копии относительно игрока
const CAMPAIGN_TAKES := 12
const BOSS_EVERY := 3
const FAREWELL := 1.5  # с: Цензор побеждён — дубль ждёт, пока он провалится в портал
const MAX_ACTIVE_GHOSTS := 5
# Сколько взрывов разом рисуется: у копий полных — столько, дальше упрощённые, потом только звёзды. Пять копий
# с попкорн-пушкой держали на экране сотню взрывов, и на третьей локации игра теряла половину кадров.
const BOOMS_COPY := 4
const BOOMS_FULL := 10
const BOOMS_MAX := 22

# Кассеты-жанры: какие враги идут в каком жанре (kind см. enemy.gd). Пока выбирается случайно на старте забега.
const GENRES := [
	{"name": "УЖАСЫ", "kinds": [0, 0, 1, 7, 8]},
	{"name": "БОЕВИК", "kinds": [2, 4, 4, 9, 10]},
	{"name": "ВЕСТЕРН", "kinds": [3, 3, 11, 12, 12]},
	{"name": "КИБЕРПАНК", "kinds": [5, 2, 13, 14]},
]
const ACT_RULES := [
	{"name": "ЧИСТЫЙ КАДР", "spawn": 1.0, "speed": 1.0, "health": 1.0},
	{"name": "ПЛОТНАЯ НАРЕЗКА · ВРАГОВ НА 14% ЧАЩЕ", "spawn": 0.88, "speed": 1.0, "health": 1.0},
	{"name": "ГОРЯЩАЯ ПЛЁНКА · ВРАГИ НА 15% БЫСТРЕЕ", "spawn": 1.0, "speed": 1.15, "health": 1.0},
	{"name": "СРЫВ СИГНАЛА · ВРАГИ КРЕПЧЕ И ЧАЩЕ", "spawn": 0.85, "speed": 1.0, "health": 1.15},
]

var state := State.MENU
var take := 1
var take_time := 0.0
var spawn_timer := 0.0
var wave_timer := 0.0
var rewind_timer := 0.0
var bank_timer := 0.0
var dead_time := 0.0
var kills := 0

# опыт и плёнки
var loadout
var crowd
var xp := 0
var level := 1
var pending: Array = []  # очередь выборов: {"key", "title"}
var cur_pick := {}
var choices: Array = []
var run_seed := 0
var reroll_idx := 0
var rerolls_left := 1
var ad_rerolls_this_pick := 0
var armor_charges := 0
var invuln := 0.0
var rewind_tokens := 0  # жетоны перемотки на руках (правила — в rewind.gd)
var rewinds_used := 0  # откатов за забег, для баланса: показывается на экране EJECT
var picks_no_weapon := 0
var bonus_rerolls := 0
var run_mode := "campaign"
var run_genre := 0
var endless_unlocked := false
var act_index := 0
var progress_path := "user://echo.cfg"  # дымовой тест подменяет, чтобы не трогать прогресс игрока

var player: CharacterBody2D
var picker
var run_menu
var rewind  # rewind.gd: жетоны и откат
var rewind_ui  # rewind_ui.gd: экран выбора после смерти
var focus  # focus.gd: активное замедление времени
var hud
var vhs
var cam
var spawner  # spawner.gd: где и какие враги появляются
var weapon_fire  # weapon_fire.gd: выстрелы каждого оружия
var finale  # finale.gd: «СНЯТО!» и титры после последнего Цензора
var pause_ui  # pause_ui.gd: пауза, настройки, «Назад» и автопауза на телефоне
var set_change  # set_change.gd: щиты со старым местом разъезжаются
var take_fx  # take_fx.gd: хлопушка в конце дубля и плёнка перемотки
var censor_frame  # censor_frame.gd: время вышло, а Цензор жив — кадр сжимается
var arrival  # arrival.gd: Цензор вышвыривает героя из портала; null — сцены нет
var film_cut  # film_cut.gd: «заново» — герой отрезает дубль ножницами
var play_intro := true  # заставка при запуске; дымовой прогон и снимки выключают
var backdrop
var hit_fx
var cassettes  # cassettes.gd: полка кассет и статистика по ним
var genre := 0
var forced_genre := -1
var boss_spawned := false
var boss_defeated := false
var auto_fire := false  # огонь без кнопки: для дымового прогона и снимков, в игре выключен

var _farewell := 0.0  # сколько ещё ждать, пока побеждённый Цензор уйдёт
var _rewind_after_pick := false  # дубль снят: после выбора плёнок начнётся перемотка
var _fresh_for := 0  # для какого дубля свежая плёнка уже выдана в конце прошлого


func _ready() -> void:
	randomize()
	RenderingServer.set_default_clear_color(Color("1a0b2e"))
	backdrop = BackdropScript.new()
	add_child(backdrop)
	cam = JuiceScript.new()
	add_child(cam)
	crowd = CrowdScript.new()
	crowd.cam = cam
	crowd.arena = backdrop.arena_set
	add_child(crowd)  # под героем и копиями: в гуще их видно всегда
	backdrop.cam = cam
	spawner = SpawnerScript.new()
	spawner.main = self
	weapon_fire = WeaponFireScript.new()
	weapon_fire.main = self
	hit_fx = HitFxScript.new()
	add_child(hit_fx)
	censor_frame = CensorFrameScript.new()
	censor_frame.main = self
	add_child(censor_frame)
	vhs = VhsScript.new()
	add_child(vhs)
	hud = HudScript.new()
	add_child(hud)
	focus = FocusScript.new()
	focus.main = self
	add_child(focus)
	hud.focus_requested.connect(focus.activate)
	picker = LevelUpScript.new()
	add_child(picker)
	picker.picked.connect(_on_picked)
	picker.reroll_requested.connect(_on_reroll)
	picker.ad_reroll_requested.connect(_on_ad_reroll)
	cassettes = CassettesScript.new(progress_path)
	run_menu = RunMenuScript.new()
	run_menu.cassettes = cassettes
	add_child(run_menu)
	run_menu.campaign_requested.connect(_on_campaign_requested)
	run_menu.landed.connect(_arrive)
	run_menu.endless_requested.connect(_on_endless_requested)
	run_menu.endless_continue_requested.connect(_on_endless_continue_requested)
	run_menu.menu_requested.connect(_on_menu_requested)
	rewind_ui = RewindUiScript.new()
	add_child(rewind_ui)
	rewind = RewindScript.new()
	rewind.main = self
	rewind.ui = rewind_ui
	rewind_ui.rewind_requested.connect(rewind.request_rewind)
	rewind_ui.restart_requested.connect(rewind.request_restart)
	finale = FinaleScript.new()
	finale.main = self
	add_child(finale)
	finale.finished.connect(func(): run_menu.show_victory(kills, level))
	pause_ui = PauseScript.new()
	pause_ui.main = self
	add_child(pause_ui)
	set_change = SetChangeScript.new()
	add_child(set_change)
	var hazards := HazardsScript.new()
	hazards.main = self
	add_child(hazards)
	var ambush := AmbushScript.new()
	ambush.main = self
	add_child(ambush)
	take_fx = TakeFxScript.new()
	add_child(take_fx)
	film_cut = FilmCutScript.new()
	add_child(film_cut)
	film_cut.covered.connect(_on_cut_covered)
	if play_intro:
		add_child(IntroScript.new())
	rewind_ui.menu_requested.connect(rewind.request_menu)
	var progress := ConfigFile.new()
	if progress.load(progress_path) == OK:
		endless_unlocked = bool(progress.get_value("progress", "endless_unlocked", false))
	run_menu.show_menu(Recorder.hero, endless_unlocked)
	run_menu.root.visibility_changed.connect(_sync_layers)
	_sync_layers()
	if OS.is_debug_build():
		var keys := DebugKeysScript.new()
		keys.main = self
		add_child(keys)


## Меню непрозрачное: под ним незачем считать помехи, пол и HUD.
func _sync_layers() -> void:
	for layer in [vhs, hud, backdrop]:
		layer.visible = not run_menu.root.visible


func is_playing() -> bool:
	return state == State.PLAY


func is_banking() -> bool:
	return state == State.BANKING


## Опыт до следующего уровня: растёт быстрее, чем раньше, — к середине кампании уровень стоит заметного боя.
func xp_need(l: int) -> int:
	return roundi(12.0 + 9.0 * l + 0.9 * l * l)


## Урон копии относительно игрока: базовые 60% плюс «Эхо-усилитель» из плёнок игрока.
func _dmg_scale(source: String) -> float:
	return 1.0 if source == "player" else GHOST_DMG * loadout.mult("ghost_dmg")


## Синхро-удар: окно (сек) и множитель урона, растут от «Синхро-режима».
func sync_window() -> float:
	return 0.3 + loadout.bonus("sync_window")


func sync_mult() -> float:
	return 2.0 + loadout.bonus("sync_mult")


## «Резонанс»: пока игрок и копия ближе 200 px, оба стреляют быстрее.
func _resonance_factor(actor: Node2D, source: String) -> float:
	var r: float = loadout.bonus("resonance")
	if r <= 0.0:
		return 1.0
	if source == "player":
		for g in get_tree().get_nodes_in_group("ghosts"):
			if actor.position.distance_to(g.position) < 200.0:
				return 1.0 + r
		return 1.0
	return 1.0 + r if actor.position.distance_to(player.position) < 200.0 else 1.0


func _armor_max() -> int:
	return int(round(loadout.bonus("armor")))


func magnet_radius() -> float:
	return 90.0 * loadout.mult("magnet")


# ---------- цикл забега ----------


## Забег начат из меню, портал утащил героя: на уровне Цензор вышвыривает его из другого портала. Пока сцена не
## дошла до приземления, время дубля стоит. «Заново» и следующие дубли обходятся без неё.
func _arrive() -> void:
	if state != State.PLAY or DisplayServer.get_name() == "headless":
		return
	state = State.ARRIVE
	player.active = false
	player.visible = false
	arrival = ArrivalScript.new(Recorder.hero, cassettes.COVERS[genre]["cover"])
	arrival.main = self
	arrival.position = player.position + Vector2(0.0, player.sprite.FEET) - ArrivalScript.LANDS
	arrival.landed.connect(_on_landed)
	add_child(arrival)


func _on_landed() -> void:
	if state != State.ARRIVE:
		return
	state = State.PLAY
	player.reset_input()
	player.active = true
	player.visible = true
	cam.target = player
	cam.zoom_to(1.0)


## start_genre — с какого фильма начать; меньше нуля — с выбранной кассеты.
func _start_run(mode: String = "campaign", start_genre: int = -1) -> void:
	finale.stop()
	take_fx.clear()
	set_change.stop()
	_rewind_after_pick = false
	_fresh_for = 0
	get_tree().paused = false
	run_menu.hide_panel()
	picker.close()
	rewind.new_run()
	rewind_tokens = RewindScript.REWIND_TOKENS_START  # только здесь: «Продолжить» после победы жетоны сохраняет
	rewinds_used = 0
	Recorder.reset()
	focus.reset()
	run_mode = mode
	loadout = LoadoutScript.new()
	loadout.set_hero(Recorder.hero)
	loadout.add(UpgradesScript.start_weapon(Recorder.hero))  # стартовое оружие героя
	hud.set_fire_icon(int(UpgradesScript.CATALOG[UpgradesScript.start_weapon(Recorder.hero)]["icon"]))
	picks_no_weapon = 0
	bonus_rerolls = int(loadout.trait_bonus.get("reroll", 0))
	xp = 0
	level = 1
	pending.clear()
	run_seed = randi()
	take = 1
	kills = 0
	run_genre = start_genre if start_genre >= 0 else cassettes.pick_genre()
	if forced_genre >= 0:
		run_genre = forced_genre
	film_cut.new_run()
	genre = run_genre
	cassettes.new_run()
	hud.reset_loadout()
	_start_take()


func _start_take() -> void:
	_clear_world()
	if is_instance_valid(player):
		player.queue_free()
	player = PlayerScript.new()
	player.position = ARENA / 2.0
	add_child(player)
	cam.follow(player)
	var first_ghost := maxi(0, Recorder.ghosts.size() - MAX_ACTIVE_GHOSTS)
	for i in range(first_ghost, Recorder.ghosts.size()):
		var d: Dictionary = Recorder.ghosts[i]
		var g := GhostScript.new()
		g.path = d["path"]
		g.start_levels = d["levels"]
		g.events = d["events"]
		g.age = Recorder.ghosts.size() - 1 - i  # 0 = самый свежий дубль
		add_child(g)
	move_child(player, -1)  # игрок рисуется поверх копий
	Recorder.start_take(loadout.levels)
	take_time = 0.0
	spawn_timer = 2.0  # пара секунд на то, чтобы осмотреться
	wave_timer = SpawnerScript.WAVE_FIRST
	boss_spawned = false
	boss_defeated = false
	_farewell = 0.0
	act_index = int((take - 1) / BOSS_EVERY) % ACT_RULES.size()
	cassettes.sync_kills(genre, kills)  # до смены жанра: убийства прошлого дубля принадлежат его кассете
	genre = _genre_of(take)
	cassettes.on_take_started(genre)
	if backdrop.place != "" and backdrop.place != _place_of(take) and take > 1:
		set_change.play()
	backdrop.set_genre(genre, int((take - 1) / BOSS_EVERY))
	var cover: Dictionary = cassettes.COVERS[genre]
	var rule: String = ACT_RULES[act_index]["name"]
	hud.show_cassette(GENRES[genre]["name"], cover["color"], act_index + 1, is_boss_take(), rule)
	state = State.PLAY
	if is_boss_take():
		CensorBodyScript.prepare()
	Sound.music("boss" if is_boss_take() else "battle_" + BIOMES[genre % BIOMES.size()])
	hud.show_focus(true, false, 0.0, focus.cooldown_remaining())
	armor_charges = _armor_max()
	invuln = 0.0
	rerolls_left = 1
	cam.reset()
	if take >= 2 and _fresh_for != take:  # бесплатная плёнка в начале дубля, если её не дали в конце прошлого
		pending.append({"key": "%d_t%d" % [run_seed, take], "title": "СВЕЖАЯ ПЛЁНКА"})


## Весь забег — один фильм, с актом меняется место. Фильмы, у которых место пока одно, по-прежнему сменяют друг друга.
func _genre_of(number: int) -> int:
	if BackdropScript.places(run_genre).size() > 1:
		return run_genre
	return (run_genre + int((number - 1) / BOSS_EVERY)) % GENRES.size()


func _place_of(number: int) -> String:
	return BackdropScript.place_of(_genre_of(number), int((number - 1) / BOSS_EVERY))


func _clear_world() -> void:
	if is_instance_valid(arrival):
		arrival.queue_free()
	for e in get_tree().get_nodes_in_group("enemies"):
		e.dead = true  # до конца кадра враг ещё в дереве: пусть уже никого не трогает
	for group in ["enemies", "bullets", "ghosts", "fx", "pickups"]:
		for n in get_tree().get_nodes_in_group(group):
			n.remove_from_group(group)
			n.set_physics_process(false)  # убранный огонь или снаряд не должен ударить ещё раз до конца кадра
			n.queue_free()
	if hit_fx:
		hit_fx.clear()
	if censor_frame:
		censor_frame.clear()


func finish_take() -> void:
	film_cut.remember_take()
	state = State.BANKING
	bank_timer = 3.0
	if _place_of(take + 1) != backdrop.place:
		set_change.remember()
	player.active = false
	vhs.pulse(0.4)
	take_fx.clap(take)  # хлопушка «снято», пока осколки летят к герою
	for p in get_tree().get_nodes_in_group("pickups"):
		p.target = player
		p.attracted = true


## Дубль снят: сначала выбор плёнок — уровни за собранные осколки и свежая плёнка следующего дубля,
## и только после последнего выбора перемотка. Плёнка перемотки не застывает поверх карточек.
func _end_take() -> void:
	for p in get_tree().get_nodes_in_group("pickups"):
		p.collect()  # недолетевшие осколки засчитываются до выбора, а не после
	_fresh_for = take + 1
	pending.append({"key": "%d_t%d" % [run_seed, take + 1], "title": "СВЕЖАЯ ПЛЁНКА"})
	_rewind_after_pick = true
	_open_picker()


func _complete_take() -> void:
	# Страховка на случай, если осколок или жетон не успел долететь за время перемотки.
	for p in get_tree().get_nodes_in_group("pickups"):
		p.collect()
	Recorder.finish_take()
	LeftHand.prepare(Recorder.hero, loadout.levels.keys(), true)  # этим же оружием в новом дубле бьёт копия
	cassettes.add_take(genre)
	take += 1
	state = State.REWIND
	Sound.play("rewind")
	rewind_timer = TakeFxScript.WIPE_TIME / 2.0  # новый дубль начнётся, когда плёнка закроет экран
	player.active = false
	_clear_world()
	take_fx.wipe(take)


func is_boss_take() -> bool:
	return take % BOSS_EVERY == 0


func boss_died(pos: Vector2 = Vector2.ZERO) -> void:
	boss_defeated = true
	_farewell = FAREWELL
	invuln = maxf(invuln, FAREWELL)  # победителя не добивают, пока он смотрит
	censor_frame.stop()
	cassettes.add_censor(genre)
	vhs.pulse(0.8)
	cam.shake(1.0)
	cam.hitstop(0.18)
	if run_mode == "campaign" and take == CAMPAIGN_TAKES:
		for p in get_tree().get_nodes_in_group("pickups"):
			p.collect()  # победная ветка гасит все осколки, жетон за Цензора засчитывается здесь, иначе он пропадёт
		state = State.VICTORY
		player.active = false
		endless_unlocked = true
		cassettes.sync_kills(genre, kills)
		cassettes.add_final(run_genre)
		cassettes.open_next()
		var progress := ConfigFile.new()
		progress.load(progress_path)  # в файле лежит и полка кассет: без чтения она бы стёрлась
		progress.set_value("progress", "endless_unlocked", true)
		progress.save(progress_path)
		var stats := {"kills": kills, "level": level, "rewinds": rewinds_used, "takes": CAMPAIGN_TAKES}
		finale.play(pos, Recorder.hero, stats)


func restart_run() -> void:
	_start_run(run_mode)


func spawn_boss() -> void:
	spawner.spawn_enemy(6)


func _on_campaign_requested(hero: String) -> void:
	Recorder.hero = hero
	_start_run("campaign")


func _on_endless_requested(hero: String) -> void:
	Recorder.hero = hero
	_start_run("endless")


func _on_endless_continue_requested() -> void:
	finale.stop()
	run_mode = "endless"
	take = 13
	run_menu.hide_panel()
	rewind.reset()  # такт смерти мог начаться до победы: флаг не должен пережить её
	_start_take()


func _on_menu_requested() -> void:
	finale.stop()
	take_fx.clear()
	set_change.stop()
	_rewind_after_pick = false
	get_tree().paused = false
	rewind.reset()
	_clear_world()
	if is_instance_valid(player):
		player.queue_free()
	Recorder.reset()
	cam.reset()
	state = State.MENU
	focus.cancel()  # замедление и кнопки боя гаснут сразу, а не на следующем кадре
	hud.show_focus(false, false, 0.0, focus.cooldown_remaining())
	pause_ui.sync_button()
	run_menu.show_menu(Recorder.hero, endless_unlocked)


## Выход в главное меню с экрана смерти.
func go_to_menu() -> void:
	_on_menu_requested()


## «Заново» с экрана смерти: лента отматывается к первому кадру (film_cut.gd), и забег сразу идёт сначала —
## тем же героем, на той же кассете.
func cut_take() -> void:
	film_cut.play(take, (take - 1) * ROUND_TIME + take_time)


func _on_cut_covered() -> void:
	_start_run(run_mode, run_genre)


func player_died() -> void:
	if state != State.PLAY or invuln > 0.0:
		return
	if armor_charges > 0:  # бронежилет: отбрасываем врагов и даём секунду-другую неуязвимости
		armor_charges -= 1
		player.hurt()
		Sound.play("armor")
		invuln = 1.5
		_shockwave(player.position, 240.0)
		var burst := BoomScript.new()
		burst.kind = BoomScript.Kind.ARMOR
		burst.position = player.position
		burst.radius = 105.0
		burst.reach = 240.0
		add_child(burst)
		vhs.pulse(0.7)
		cam.shake(0.5)
		cam.hitstop(0.06)
		return
	film_cut.snapshot()  # кадр мира до вспышки смерти: он станет кадром на ленте
	state = State.DEAD
	dead_time = 0.0
	Sound.play("death")
	player.active = false
	spawn_burst(player.position, Color("f4f0ff"))
	player.visible = false
	player.reset_input()  # стик пропадает с экрана: по этому видно, что управление потеряно
	# Анимация «плёнку зажевало»: узел живёт ровно такт смерти, потом queue_free() сам
	var dfd: Dictionary = player.death_frame_data()
	var dfx := HeroDeathScript.new()
	dfx.position = player.position + dfd["middle"]
	dfx.hero_tex = dfd["tex"]
	dfx.hero_flip = dfd["flip"]
	dfx.hero_h = dfd["h"]
	add_child(dfx)
	vhs.pulse(1.0)
	cam.shake(0.8)
	cam.hitstop(0.12)
	rewind.on_death()  # такт смерти, потом экран выбора: вернуться, заново, в меню


func _shockwave(center: Vector2, radius: float) -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		var d: Vector2 = e.position - center
		if Ground.far(d) < radius:
			var k := 0.4 if e.kind == 6 else 1.0
			e.position += d.normalized() * 180.0 * k


# ---------- опыт и выбор плёнки ----------


## Опыт в копилку. За раз — не больше одного уровня: пока выбор плёнки не сделан, опыт сверх порога
## не копится, и пачка осколков (перемотка в конце дубля) не даёт три-четыре уровня подряд.
func add_xp(v: int) -> void:
	if _level_pending():
		xp = mini(xp + v, xp_need(level) - 1)
		return
	xp += v
	if xp >= xp_need(level):
		xp = mini(xp - xp_need(level), xp_need(level + 1) / 4)
		level += 1
		Sound.play("level_up")
		pending.append({"key": "%d_lv%d" % [run_seed, level], "title": "УРОВЕНЬ %d" % level})


func _level_pending() -> bool:
	for p in pending:
		if str(p["key"]).contains("_lv"):
			return true
	return false


func _open_picker() -> void:
	cur_pick = pending.pop_front()
	reroll_idx = 0
	state = State.PICK
	cam.reset()  # на паузе время идёт обычным ходом, тряска не застывает
	player.reset_input()
	get_tree().paused = true
	_roll_choices()
	ad_rerolls_this_pick = 0
	picker.open(cur_pick["title"], choices, loadout, rerolls_left + bonus_rerolls)
	_refresh_reroll()


func _roll_choices() -> void:
	var key: String = cur_pick["key"]
	if reroll_idx > 0:
		key += "_r%d" % reroll_idx
	choices = UpgradesScript.roll(
		loadout,
		key,
		3,
		picks_no_weapon >= 3,
		Recorder.ghosts.size() > 0,
		run_mode == "endless",
		choices if reroll_idx > 0 else []
	)
	if choices.is_empty():
		choices = ["intermission"]
	LeftHand.prepare(Recorder.hero, choices, false)  # пока игрок читает карточки, листы успеют загрузиться


func _on_picked(id: String) -> void:
	Sound.play("pick")
	_apply_pick(id)
	picker.close()
	if _rewind_after_pick and not pending.is_empty():
		_open_picker()  # следующий выбор сразу: между ними дубль не идёт
		return
	get_tree().paused = false
	player.reset_input()
	if _rewind_after_pick:
		_rewind_after_pick = false
		_complete_take()
		return
	state = State.PLAY


func _on_reroll() -> void:
	if rerolls_left > 0:
		rerolls_left -= 1  # один переброс доступен в каждом дубле
	elif bonus_rerolls > 0:
		bonus_rerolls -= 1  # черта клерка: один бесплатный пересброс за забег
	else:
		return
	reroll_idx += 1
	_roll_choices()
	picker.set_choices(choices, loadout)
	_refresh_reroll()


func _refresh_reroll() -> void:
	var ad_ok := ad_rerolls_this_pick < AD_REROLLS_PER_PICK and Ads.is_available(Ads.PLACEMENT_REROLL)
	picker.set_reroll_state(rerolls_left + bonus_rerolls, ad_ok)


## Переброс за рекламу: только когда бесплатные кончились. Пока идёт ролик, кнопки нет.
func _on_ad_reroll() -> void:
	if state != State.PICK or rerolls_left + bonus_rerolls > 0 or ad_rerolls_this_pick >= AD_REROLLS_PER_PICK:
		return
	Ads.show_rewarded(Ads.PLACEMENT_REROLL, _on_ad_reroll_done)
	_refresh_reroll()


func _on_ad_reroll_done(rewarded: bool) -> void:
	if rewarded and state == State.PICK:
		ad_rerolls_this_pick += 1
		reroll_idx += 1
		_roll_choices()
		picker.set_choices(choices, loadout)
	_refresh_reroll()


func _apply_pick(id: String) -> void:
	if id == "intermission":
		armor_charges = _armor_max()
		return
	loadout.add(id)
	Recorder.record_event(id)  # копии повторят этот выбор в тот же момент
	if UpgradesScript.CATALOG[id]["kind"] == "weapon":
		picks_no_weapon = 0
		if loadout.level(id) == 1:
			weapon_fire.show_gain(player, id)
	else:
		picks_no_weapon += 1
	if id == "armor":
		armor_charges += 1


# ---------- игровой цикл ----------


func _physics_process(delta: float) -> void:
	match state:
		State.MENU, State.VICTORY:
			pass
		State.PLAY:
			if pending.size() > 0 and not take_fx.busy():  # выбор ждёт, пока плёнка перемотки не уйдёт
				_open_picker()
				return
			take_time += delta
			invuln = maxf(0.0, invuln - delta)
			_farewell -= delta
			Recorder.record(player.position)
			if not censor_frame.active:  # в сжатом кадре — поединок с Цензором: новых врагов нет
				_tick_spawns(delta)
			if take_time >= ROUND_TIME:
				if not is_boss_take() or boss_defeated:
					if _farewell <= 0.0:
						finish_take()
				elif boss_spawned and not censor_frame.active:
					censor_frame.start(player.position)
		State.REWIND:
			rewind_timer -= delta
			if rewind_timer <= 0.0:
				_start_take()
		State.BANKING:
			bank_timer -= delta
			# Выбор плёнок ставит игру на паузу, а хлопушка живёт в игровом времени: откроешь выбор раньше,
			# чем она уехала, — и она застынет поверх карточек. Поэтому ждём её до конца.
			var collected := bank_timer <= 0.0 or get_tree().get_nodes_in_group("pickups").is_empty()
			if collected and not take_fx.busy():
				_end_take()
		State.DEAD:
			dead_time += delta
			if rewind.beat and dead_time >= rewind.DEATH_BEAT:
				rewind.open_panel()
		State.PICK, State.LAST_CHANCE:
			pass


func _tick_spawns(delta: float) -> void:
	spawn_timer -= delta
	if spawn_timer <= 0.0:
		spawn_timer = spawner.next_interval()
		spawner.spawn_enemy()
	wave_timer -= delta
	if wave_timer <= 0.0:
		wave_timer = SpawnerScript.WAVE_EVERY
		spawner.spawn_wave()


# ---------- оружие ----------


## Общий цикл оружия для игрока и копий. cds — перезарядки владельца (id -> секунды).
## Возвращает направление последней атаки (ZERO, если никто не атаковал).
func tick_weapons(actor: Node2D, source: String, lo, cds: Dictionary, delta: float) -> Vector2:
	var aim := Vector2.ZERO
	var dmg_scale := _dmg_scale(source)
	for id in lo.levels:
		if UpgradesScript.CATALOG[id]["kind"] != "weapon":
			continue
		cds[id] = float(cds.get(id, 0.0)) - delta
		if source == "player" and not actor.firing and _manual_weapon(id):
			cds[id] = maxf(cds[id], 0.0)  # первый выстрел — сразу, как только палец лёг на кнопку
			continue
		var prm: Dictionary = WeaponsScript.params(id, lo.level(id))
		if weapon_fire.left_waits(actor, id, prm, lo.mult("size"), cds[id]):
			continue
		if cds[id] > 0.0:
			continue
		var dmg: float = float(prm["dmg"]) * lo.mult("damage") * dmg_scale
		var size: float = lo.mult("size")
		var dir := Vector2.ZERO
		match id:
			"cassette":
				dir = weapon_fire.fire_cassette(prm, actor, source, dmg, size)
			"bat":
				dir = weapon_fire.fire_bat(prm, actor, source, dmg, size)
			"remote":
				dir = weapon_fire.fire_remote(prm, actor, source, dmg, size)
			"flash":
				dir = weapon_fire.fire_flash(prm, actor, source, dmg, size)
			"rewind":
				dir = weapon_fire.fire_cassette(prm, actor, source, dmg, size)
			"homerun":
				dir = weapon_fire.fire_bat(prm, actor, source, dmg, size)
			"stopframe":
				dir = weapon_fire.fire_stopframe(prm, actor, source, dmg, size)
			"clearance":
				dir = weapon_fire.fire_pricetags(prm, actor, source, dmg, size, lo)
			"flashlight":
				dir = weapon_fire.fire_flashlight(prm, actor, source, dmg, size)
			"popgun":
				dir = weapon_fire.fire_popgun(prm, actor, source, dmg, size)
			"pricetags":
				dir = weapon_fire.fire_pricetags(prm, actor, source, dmg, size, lo)
		if dir != Vector2.ZERO:
			if source == "player":  # копии стреляют молча: их выстрелы утонули бы в общем шуме
				var is_montage: bool = UpgradesScript.CATALOG[id].has("parts")  # собранное из двух звучит ниже и тяжелее
				Sound.play(
					SHOT_SOUNDS.get(id, "shot_cassette"), 0.82 if is_montage else 1.0, 1.5 if is_montage else 0.0
				)
			if actor.has_method("weapon_fired"):
				actor.weapon_fired(id, dir)
			var cd: float = float(prm["cd"]) / (lo.mult("fire_rate") * _resonance_factor(actor, source))
			if id == "flashlight":
				cd = maxf(cd, float(prm["dur"]) + 0.15)  # луч не накладывается сам на себя
			cds[id] = cd
			aim = dir
		else:
			cds[id] = 0.1  # целей нет — проверим чуть позже
	return aim


## Оружие, которое стреляет по кнопке огня: стартовое героя и монтажи, собранные из него. Копии стреляют сами.
func _manual_weapon(id: String) -> bool:
	var start := UpgradesScript.start_weapon(Recorder.hero)
	var def: Dictionary = UpgradesScript.CATALOG[id]
	return id == start or start in def.get("parts", [])


## Взрыв по области: урон всем живым врагам в радиусе + круг-эффект.
func explode_at(pos: Vector2, radius: float, dmg: float, source: String, kind: int = BoomScript.Kind.FIRE) -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.dead:
			continue
		if Ground.far(e.position - pos) <= radius + e.hit_r * 0.5:
			e.hit(dmg, source)
	Sound.play("explosion", 1.25 if radius < 90.0 else 1.0, -5.0 if radius < 90.0 else 0.0)
	var is_copy := source == "ghost"
	if BoomScript.alive >= (BOOMS_FULL if is_copy else BOOMS_MAX):  # взрывов целая каша: хватит звезды
		hit_fx.add_pow(pos, radius * 0.8, source)
		return
	var fx := BoomScript.new()
	fx.is_light = BoomScript.alive >= (BOOMS_COPY if is_copy else BOOMS_FULL)
	fx.kind = kind
	fx.position = pos
	fx.radius = radius
	if is_copy:
		fx.color = Art.CYAN
	add_child(fx)


func spawn_burst(pos: Vector2, col: Color) -> void:
	if BurstScript.alive >= BurstScript.CROWDED:
		return
	var b := BurstScript.new()
	b.position = pos
	b.col = col
	add_child(b)


## Убитый падает: только у врагов, нарисованных кадрами.
func drop_foe(e: Node2D) -> void:
	if e.brain != null:
		e.brain.stop()
		var beaten := CensorFallScript.new()
		beaten.is_last = run_mode == "campaign" and take == CAMPAIGN_TAKES
		beaten.film = cassettes.COVERS[genre]["cover"]
		beaten.is_flipped = e.flip
		beaten.position = e.brain.feet()
		add_child(beaten)
		return
	if not crowd.is_drawn(e.kind) or FoeFallScript.alive >= FoeFallScript.CROWDED:
		return
	var body := FoeFallScript.new()
	body.take(e, crowd.rows_for(e.kind), crowd.sheet_for(e.kind))
	add_child(body)


## Осколки опыта за убитого врага: малый 1, средний 5, крупный 25 (с босса).
func spawn_shards(pos: Vector2, kind: int) -> void:
	match kind:
		4, 5:
			_drop(pos, 5)
		6:
			for i in 4:
				_drop(pos + Vector2(randf_range(-50, 50), randf_range(-70, 70)), 25)
			rewind.drop_token(pos)
		_:
			_drop(pos, 1)


func _drop(pos: Vector2, value: int) -> void:
	var p := PickupScript.new()
	p.position = pos
	p.value = value
	p.main = self
	p.target = player
	add_child(p)


# ---------- кадр ----------


func _process(_delta: float) -> void:
	hud.show_take(take, take_time, CAMPAIGN_TAKES, run_mode == "endless", state == State.PLAY)
	hud.header.overtime = censor_frame.active
	hud.show_level(level, xp, xp_need(level))
	hud.show_tokens(rewind_tokens)
	hud.show_focus(state == State.PLAY, focus.active, focus.remaining(), focus.cooldown_remaining())
	hud.refresh_loadout(loadout, armor_charges)
	vhs.rewind_hold = state == State.REWIND
	if is_instance_valid(player):
		backdrop.arena_set.hero = player.position
		var blink := invuln > 0.0 and fmod(invuln, 0.2) < 0.1
		player.modulate = PlayerScript.INVULN_TINT if blink else Color.WHITE  # не прозрачность: героя видно всегда
	queue_redraw()


func _draw() -> void:
	if is_instance_valid(player) and player.touching:
		# Стик живёт в координатах экрана, а рисуется в мире, по которому едет камера.
		var to_world := get_canvas_transform().affine_inverse()
		var origin: Vector2 = to_world * player.stick_origin
		var k: float = 1.0 / cam.zoom.x
		draw_arc(origin, 100.0 * k, 0.0, TAU, 40, Color(1, 1, 1, 0.25), 3.0 * k)
		var pull: Vector2 = (player.stick_pos - player.stick_origin).limit_length(100.0)
		draw_circle(origin + pull * k, 34.0 * k, Color(1, 1, 1, 0.35))
	# «Резонанс»: связь между игроком и копией, пока они рядом
	if is_instance_valid(player) and loadout != null and state == State.PLAY and loadout.bonus("resonance") > 0.0:
		for g in get_tree().get_nodes_in_group("ghosts"):
			if player.position.distance_to(g.position) < 200.0:
				draw_line(player.position, g.position, Color(0.0, 0.94, 1.0, 0.35), 3.0)


# ---------- ввод ----------


## F — «Фокус» на ПК. Всё остальное после смерти принимает экран выбора (rewind_ui.gd).
func _input(event: InputEvent) -> void:
	var touch := event as InputEventMouseButton
	if state == State.ARRIVE and touch != null and touch.pressed:
		arrival.skip()
		get_viewport().set_input_as_handled()
		return
	if (
		state == State.PLAY
		and event is InputEventKey
		and event.keycode == KEY_F
		and event.is_pressed()
		and not event.is_echo()
	):
		focus.activate()
		get_viewport().set_input_as_handled()
