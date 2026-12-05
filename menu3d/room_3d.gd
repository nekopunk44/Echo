extends "res://menu3d/diorama_view.gd"
## Комната героя на экране выбора в 3D: у каждого своё рабочее место в кинотеатре (модели
## assets/menu/room_<герой>.glb, собирает tools/blender/menu_rooms.py). Сам герой — плоский спрайт поверх
## сцены (menu_hero.gd); здесь — светящийся круг и тень-пятно под ним. Справа над подставкой
## покачивается стартовое оружие под прожектором. Смена комнаты идёт через VHS-помеху.

const Art := preload("res://core/art.gd")

## Комнаты не грузятся вместе с игрой (6 МБ моделей — секунды на телефоне): прелоад их заставлял ждать
## ещё до первой картинки. Их грузят фоновые потоки, пока игрок смотрит на стартовую сцену (warm_up()).
const ROOM_PATH := "res://assets/menu/room_%s.glb"
const ROOM_HEROES := ["clerk", "courier", "guard", "projectionist", "popcorn", "critic"]
const TITLES := {
	"clerk": "КАССА И ПРОКАТ",
	"courier": "СЛУЖЕБНЫЙ ВХОД",
	"guard": "ПОСТ ОХРАНЫ",
	"projectionist": "ПРОЕКЦИОННАЯ",
	"popcorn": "БУФЕТ",
	"critic": "ЗРИТЕЛЬНЫЙ ЗАЛ",
}
const SWITCH_TIME := 0.34
const HERO_FALLBACK := Vector2(214, 856)  # где стоит герой, пока комната не загружена
const FLOOR_LIFT := 0.07  # пол собран из плиток толщиной 4–6 см, круг кладётся поверх
const WEAPON_SWING := 0.55  # рад: оружие поворачивается к камере то одним, то другим боком
const WEAPON_BOB := 0.035
const SPOT_COLOR := Color("fff0d8")


## Помеха при смене комнаты: кадр гаснет и рвётся цветными полосами, на пике меняется обстановка.
class Glitch:
	extends Control
	var room

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	func _draw() -> void:
		room.draw_switch(self)


static var _scenes := {}  # путь -> PackedScene загруженных комнат
var hero := ""
var _pending := ""
var _switch := 1.0
var _model: Node3D
var _hero_spot: Node3D
var _weapon: Node3D
var _weapon_basis := Basis.IDENTITY
var _weapon_y := 0.0
var _hero_mark: Node3D
var _ring_material: StandardMaterial3D
var _weapon_light: SpotLight3D
var _overlay: Glitch


func _init() -> void:
	view_size = 6.2  # ближе, чем на стартовой сцене: герой и оружие крупные
	view_target = Vector3(0.5, 1.8, 0.5)  # те же числа стоят в menu_rooms.py
	sway = 0.035
	bottom_anchor = true  # лента героев и кнопки внизу экрана: герой и оружие держатся рядом с ними
	# Ламп в комнатах больше, чем в проекционной: свечение подхватывает только самое яркое.
	glow_threshold = 1.15
	glow_intensity = 0.7


## Название рабочего места для подписи над именем героя.
## Запросить фоновую загрузку всех комнат: к выбору героя они уже в памяти.
static func warm_up() -> void:
	for hero in ROOM_HEROES:
		var path := ROOM_PATH % hero
		if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			ResourceLoader.load_threaded_request(path)


## Сцена комнаты: из фоновой загрузки (дождаться, если ещё идёт) или обычной, если фон не запрашивали.
static func _room_scene(hero_id: String) -> PackedScene:
	var path := ROOM_PATH % (hero_id if hero_id in ROOM_HEROES else "clerk")
	if not _scenes.has(path):  # держим загруженное: иначе при повторном выборе комната читалась бы с диска заново
		if ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			_scenes[path] = ResourceLoader.load_threaded_get(path)
		else:
			_scenes[path] = load(path)
	return _scenes[path]


static func title_of(hero_id: String) -> String:
	return TITLES.get(hero_id, "")


func _build() -> void:
	_hero_mark = Node3D.new()
	world.add_child(_hero_mark)
	var blob := StandardMaterial3D.new()
	blob.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	blob.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	blob.albedo_color = Color(0, 0, 0, 0.4)
	D.cylinder(_hero_mark, 0.62, 0.005, Vector3.ZERO, blob)
	_ring_material = D.glow(Art.CYAN, 2.0)
	D.ring(_hero_mark, 0.5, 0.56, Vector3(0, 0.004, 0), _ring_material).rotation.x = 0.0
	_weapon_light = SpotLight3D.new()
	_weapon_light.light_color = SPOT_COLOR
	_weapon_light.light_energy = 2.2
	_weapon_light.spot_range = 4.5
	_weapon_light.spot_angle = 17.0
	_weapon_light.shadow_enabled = true
	world.add_child(_weapon_light)
	_overlay = Glitch.new()
	_overlay.room = self
	add_child(_overlay)


## Показать комнату героя; animate = false — сразу, без помехи.
func show_room(hero_id: String, animate: bool = true) -> void:
	if not animate or _model == null:
		_pending = ""
		_switch = 1.0
		# Та же комната не пересобирается: модель, только что созданная и сразу удалённая, роняет в лог
		# ошибки рендера о материалах, которые успели освободиться раньше неё.
		if hero_id != hero or _model == null:
			_load(hero_id)
		return
	if hero_id == hero and _pending == "":
		return
	_pending = hero_id
	_switch = 0.0


## Где на экране стоят ступни героя: камера покачивается, и спрайт идёт за полом.
func hero_feet() -> Vector2:
	if _hero_spot == null or camera == null:
		return HERO_FALLBACK
	return camera.unproject_position(_hero_spot.global_position)


func _tick(delta: float) -> void:
	if _switch < 1.0:
		_switch = minf(_switch + delta / SWITCH_TIME, 1.0)
		# Обстановка меняется на пике помехи, когда кадр почти не виден.
		if _switch >= 0.5 and _pending != "":
			_load(_pending)
			_pending = ""
	_overlay.queue_redraw()
	_ring_material.emission_energy_multiplier = 1.6 + 0.9 * sin(time * 3.0)
	if _weapon != null:
		_weapon.basis = _weapon_basis * Basis(Vector3.UP, sin(time * 0.7) * WEAPON_SWING)
		_weapon.position.y = _weapon_y + sin(time * 1.6) * WEAPON_BOB


func _load(hero_id: String) -> void:
	hero = hero_id
	if _model != null:
		world.remove_child(_model)
		_model.queue_free()
	_model = _room_scene(hero_id).instantiate()
	world.add_child(_model)
	prepare(_model)
	_hero_spot = find_prefixed(_model, "HeroSpot")
	_weapon = find_prefixed(_model, "WeaponSpot")
	if _hero_spot != null:
		_hero_mark.position = _hero_spot.global_position + Vector3(0, FLOOR_LIFT, 0)
	if _weapon != null:
		_weapon_basis = _weapon.basis
		_weapon_y = _weapon.position.y
		_weapon_light.look_at_from_position(_weapon.global_position + Vector3(0.3, 2.6, 0.3), _weapon.global_position)
		var beam := find_prefixed(_model, "WeaponBeam")
		if beam != null:
			_add_flashlight_beam(beam)


## Луч фонаря: прожектор и светящийся конус вдоль фонаря; поворачивается вместе с оружием.
func _add_flashlight_beam(anchor: Node3D) -> void:
	var light := SpotLight3D.new()
	light.light_color = Color("fff4d0")
	light.light_energy = 2.5
	light.spot_range = 5.0
	light.spot_angle = 18.0
	anchor.add_child(light)
	var cone := D.cylinder(anchor, 0.06, 2.0, Vector3(0, 0, -1.0), D.light_beam(Color("fff4d0", 0.12)), 0.5)
	cone.rotation.x = -PI / 2.0
	cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func draw_switch(ci: Control) -> void:
	if _switch >= 1.0:
		return
	var strength := sin(PI * _switch)
	ci.draw_rect(Rect2(Vector2.ZERO, ci.size), Color(Color("0b0416"), 0.75 * strength))
	for i in 9:
		var y := _rng.randf_range(0, 900)
		var h := _rng.randf_range(4, 26)
		var color: Color = [Art.CYAN, Art.PINK, Art.WHITE][i % 3]
		ci.draw_rect(
			Rect2(_rng.randf_range(-200, 100), y, _rng.randf_range(300, 820), h), Color(color, 0.22 * strength)
		)
