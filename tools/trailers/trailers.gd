extends Node
## Снимает трейлеры жанров для телевизора в видеопрокате: настоящий бой без подсказок, по три секунды на жанр.
##     godot --path . --fixed-fps 60 --resolution 720x1280 res://tools/trailers/trailers.tscn -- <папка> [жанр ...]
## Листы потом собирает tools/art/trailers.py.

const MainScene := preload("res://main.tscn")
const FRAMES := 36
const EVERY := 5  # тиков между кадрами: 12 кадров в секунду
const WARM_UP := 150  # тиков боя до съёмки: толпа успевает подойти
const AREA := Vector2(390, 260)  # что видно на экране телевизора, в единицах игры: крупнее, чем в бою
const CLOSER := 1.6  # наезд на время съёмки: иначе крупный план был бы мыльным
const STORED := Vector2i(408, 272)
# Жанр: зерно арены, чем герой дерётся кроме кассеты.
const FILMS := {
	"horror": [5, ["flashlight", "flashlight", "cassette"]],
	"action": [8, ["flash", "flash", "cassette", "cassette"]],
	"western": [3, ["bat", "bat", "cassette"]],
	"cyber": [11, ["remote", "remote", "cassette", "cassette"]],
}

var main


func _ready() -> void:
	get_window().mouse_passthrough = true
	get_window().unfocusable = true
	get_window().content_scale_factor = CLOSER
	Ads.enabled = false
	var args := OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(args[0])
	main = MainScene.instantiate()
	main.progress_path = "user://trailers.cfg"
	main.play_intro = false
	add_child(main)
	main.pause_ui.autopause = false
	await get_tree().create_timer(0.5).timeout
	for id: String in FILMS:
		if args.size() == 1 or id in args:
			await _film(id, args[0])
	get_tree().quit()


func _film(id: String, folder: String) -> void:
	seed(FILMS[id][0])
	main.forced_genre = FILMS.keys().find(id)
	main.run_menu.campaign_requested.emit("clerk")
	for weapon: String in FILMS[id][1]:
		main.loadout.add(weapon)
	main.auto_fire = true
	var kinds: Array = main.GENRES[main.genre]["kinds"]
	for tick in WARM_UP + FRAMES * EVERY:
		main.pending.clear()  # выбор плёнки остановил бы съёмку
		main.hud.visible = false
		_steer(tick)
		if tick % 16 == 0 and get_tree().get_nodes_in_group("enemies").size() < 16:
			var side := Vector2.from_angle(tick * 0.77) * Vector2(270.0, 200.0)
			main.spawner.spawn_enemy(kinds[(tick / 16) % kinds.size()], main.player.position + side)
		_keep_away()
		await get_tree().physics_frame
		main.invuln = 0.15  # на время расчёта герой неуязвим, а к отрисовке уже нет: кольцо и мигание в кино не нужны
		await get_tree().process_frame
		main.invuln = 0.0
		main.player.touching = false  # и стик под пальцем тоже
		main.player.queue_redraw()
		var shot := tick - WARM_UP
		if shot >= 0 and shot % EVERY == 0:
			await RenderingServer.frame_post_draw
			var image := get_viewport().get_texture().get_image()
			var zoom := Vector2(image.get_size()) / get_viewport().get_visible_rect().size
			var at: Vector2 = main.player.get_global_transform_with_canvas().origin * zoom
			var area := Vector2i((AREA * zoom).min(Vector2(image.get_size())))
			var corner := Vector2i(at) - area / 2 - Vector2i(0, roundi(area.y * 0.04))
			image = image.get_region(Rect2i(corner.clamp(Vector2i.ZERO, image.get_size() - area), area))
			image.resize(STORED.x, STORED.y, Image.INTERPOLATE_LANCZOS)
			image.save_png("%s/%s_%02d.png" % [folder, id, shot / EVERY])
	print(id, " state ", main.state)


## Герой бегает восьмёркой: видно и лицо, и спину, и бег боком.
func _steer(tick: int) -> void:
	var t := tick / 60.0
	main.player.touching = true
	main.player.stick_origin = Vector2(360, 1000)
	main.player.stick_pos = main.player.stick_origin + Vector2(cos(t * 1.9), sin(t * 3.8) * 0.7).normalized() * 80.0


## Враги не подходят вплотную: герой не должен погибнуть посреди кадра.
func _keep_away() -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		var way: Vector2 = e.position - main.player.position
		if way.length() < 62.0:
			e.position = main.player.position + way.normalized() * 62.0
