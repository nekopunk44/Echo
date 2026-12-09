extends "res://menu3d/diorama_view.gd"
## Стартовая сцена меню в 3D: изометрическая диорама проекционной (модель assets/menu/booth.glb, собирается
## скриптом tools/blender/menu_booth.py). Здесь — свет, луч проектора с пылью и всё, что движется:
## бобины крутятся, луч мерцает с частотой плёнки, на корпусе мигает лампочка, камера чуть плывёт. За большим окном зал:
## на экране идут трейлеры жанров, и комната светлеет и меняет цвет вслед за фильмом (booth_glow.webp, film_light.gd).

const Art := preload("res://core/art.gd")
const MODEL := "res://assets/menu/booth.glb"

const FilmShader := preload("res://menu3d/hall_film.gdshader")
const BulbShader := preload("res://menu3d/bulb.gdshader")
const FilmLight := preload("res://menu3d/film_light.gd")
const TRAILER := "res://assets/covers/trailer_%s.webp"
const POSTER := "res://assets/covers/%s.webp"
const GLOW := "booth_glow.webp"

const END_CARD := preload("res://assets/menu/props/end_card.webp")
const END_LIGHT := Color(0.98, 0.56, 0.36)
const POSTER_WINDOW := 0.385  # какая доля афиши помещается на экран
const GUEST := preload("res://assets/menu/props/guest.webp")
# Цензор в зале: первый раз приходит скоро, потом изредка. Секунды от выхода из-за занавеса.
const GUEST_FIRST := 8.0
const GUEST_PAUSE := Vector2(24.0, 40.0)
const GUEST_STOP := 2.6
const GUEST_LEAVE := 5.6
const GUEST_GONE := 8.0
const GUEST_SNIPS := [3.7, 4.25]  # когда щёлкают ножницы
const GUEST_SHADE := 0.45  # какую долю света экрана он загораживает
# Плёнку заело, секунды от второго щелчка ножниц: кадр дёргается, потом плавится. Чинит Лео (ui/booth_leo.gd).
const JAM_SLIPS := 0.7
const JAM_MELT := Vector2(0.55, 2.7)
const BARE_LAMP := Color(1.0, 0.92, 0.76)
const MEND_BLINKS := 0.6  # фильм пошёл: лампа ещё моргает

const REEL_SPEED := 0.9
const FILM_FPS := 12.0
const FILM_FRAMES := 36
const FILM_LOOPS := 2  # столько раз трейлер идёт подряд, потом афиша и следующий фильм
const POSTER_TIME := 2.4
const FADE := 0.22  # склейка: лампа гаснет и разгорается
const GLOW_POWER := 1.0
const FRAME_RATE := 24.0
const WARM := Color("ffb357")
const BEAM := Color("fff0cc")
# Афиши на стенах: место в модели и размер листа. Не меняются, поэтому остаются на картинке комнаты.
const PINNED := {
	"PosterText": ["western", Vector2(1.02, 1.76)],
	"Pinned_horror": ["horror", Vector2(0.60, 0.90)],
	"Pinned_action": ["action", Vector2(0.56, 0.84)],
	"Pinned_cyber": ["cyber", Vector2(0.56, 0.84)],
}
const BULBS: Array[Color] = [Color("ff2e88"), Color("ffd84a"), Color("00d8e8")]  # порядок — как в menu_booth.py
const BULB_SIZE := 0.62

var films: Array = ["horror"]  # афиши жанров, которые игрок уже видел
var film_colour := Color.BLACK  # чем экран светит в комнату прямо сейчас
var film_lamps: Array = []  # лампы за окном: нужны только съёмке
var _film := 0
var _film_time := 0.0
var _is_film_ready := false
var _is_end := false  # победа: на экране последний кадр «КОНЕЦ», Цензор больше не приходит
var _film_look: ShaderMaterial
var _guest_time := -GUEST_FIRST  # меньше нуля — ещё не пришёл
var _guest_cover := 0.0
var _guest_waits := false  # пора бы прийти, но ждёт знака от Лео: щелчок должен попасть в страшное место фильма
var _visits := 0
var _will_jam := false  # в этот приход плёнку заест: в первый, потом через раз
var _jam_time := -1.0
var _mend_time := 100.0
var _fault := 0  # до чего довели выключатели (fault в hall_film.gdshader); 0 — кадр просто плавится
var _is_stuttering := false  # проектор чихает за спиной у Лео
var _reel_turn := 0.0
var _model: Node3D
var _reels: Array = []  # [узел, скорость]
var _beam_materials: Array = []
var _beam_alpha: Array = []
var _bulb: OmniLight3D
var _indicator: StandardMaterial3D
var _clock: Label3D
var _garland: MultiMesh
var _flicker := 1.0
var _frame_clock := 0.0


func _init() -> void:
	view_size = 7.5  # окно в зал слева, проектор справа, на переднем плане место для Лео
	view_target = Vector3(-0.784, 2.16, -0.077)
	sway = 0.035


func _build() -> void:
	_model = (load(MODEL) as PackedScene).instantiate() if from_models else open_baked("booth")
	world.add_child(_model)
	_build_lights()
	_build_beam()
	_build_labels()
	_build_film()
	_build_garland()
	for reel_def in [["FeedReel", 1.0], ["TakeReel", -1.6]]:
		var node := _find(reel_def[0])
		if node != null:
			_reels.append([node, reel_def[1]])
	var indicator := _find("Indicator") as MeshInstance3D
	if indicator != null and indicator.get_active_material(0) is StandardMaterial3D:
		_indicator = indicator.get_active_material(0).duplicate()
		indicator.set_surface_override_material(0, _indicator)


func _tick(delta: float) -> void:
	_run_guest(delta)
	_run_film(delta)
	_reel_turn += delta * _reel_drive()
	var tug := 0.025 * sin(time * 47.0) if is_jammed() or _is_stuttering else 0.0  # мотор тянет, а лента не идёт
	for reel in _reels:
		reel[0].rotation.z = -_reel_turn * REEL_SPEED * reel[1] + tug
	_frame_clock += delta
	if _frame_clock >= 1.0 / FRAME_RATE:
		_frame_clock = 0.0
		_flicker = _rng.randf_range(0.8, 1.0)
		for i in _beam_materials.size():
			_beam_materials[i].albedo_color.a = _beam_alpha[i] * _flicker
	_twinkle()
	if _bulb != null:
		_bulb.light_energy = 2.4 + 0.15 * sin(time * 7.0) * sin(time * 2.3)
	if _indicator != null:
		var beat := 0.4 if is_jammed() or _is_stuttering else 1.6
		_indicator.emission_energy_multiplier = 6.0 if fposmod(time, beat) < beat * 0.5 else 0.4
	if _clock != null:
		_clock.text = "23:58" if fposmod(time, 1.0) < 0.5 else "23 58"


func _build_lights() -> void:
	_bulb = _omni("LampBulb", WARM, 2.4, 4.5, true)
	_omni("LampHouse", Color("ff8a3c"), 1.6, 3.0, false)
	_omni("PosterLight", Color("ffd0a0"), 1.6, 2.2, false)
	var lens := _find("Lens")
	var port := _find("PortWindow")
	if lens != null and port != null:
		var spot := SpotLight3D.new()
		spot.light_color = BEAM
		spot.light_energy = 4.0
		spot.spot_range = 4.0
		spot.spot_angle = 14.0
		world.add_child(spot)
		spot.look_at_from_position(lens.global_position, port.global_position)


func _omni(anchor: String, color: Color, energy: float, light_range: float, shadow: bool) -> OmniLight3D:
	var node := _find(anchor)
	if node == null:
		return null
	var light := OmniLight3D.new()
	light.light_color = color
	light.light_energy = energy
	light.omni_range = light_range
	light.shadow_enabled = shadow
	world.add_child(light)
	light.global_position = node.global_position
	return light


## Экран в зале. На съёмке вместо фильма за окном две белые лампы: прямой свет рисует на полу окно, второй — отсвет.
func _build_film() -> void:
	var screen := _find("HallFilm") as MeshInstance3D
	if screen == null:
		return
	_film_look = ShaderMaterial.new()
	_film_look.shader = FilmShader
	_film_look.set_shader_parameter("centre", screen.global_position)
	_film_look.set_shader_parameter("guest", GUEST)
	screen.set_surface_override_material(0, _film_look)
	if not from_models:
		(_picture.material as ShaderMaterial).set_shader_parameter("room_glow", load(BAKED_PATH % GLOW))
		_start_film()
		return
	var through := SpotLight3D.new()
	through.light_energy = 14.0
	through.spot_range = 10.0
	through.spot_angle = 40.0
	through.spot_attenuation = 0.6
	through.shadow_enabled = true
	world.add_child(through)
	through.look_at_from_position(Vector3(-5.0, 3.7, -0.7), Vector3(-0.9, 0.0, -0.1))
	var around := _omni("HallLight", Color.WHITE, 1.6, 4.6, false)
	film_lamps = [through, around]
	for lamp in film_lamps:
		lamp.visible = false


## Какие фильмы крутить: игрок видит только те жанры, что уже открыл.
func show_films(ids: Array) -> void:
	if ids == films or ids.is_empty():
		return
	films = ids
	_film = 0
	if _film_look != null and not from_models:
		_start_film()


## Победа: фильм досмотрен, на экране «КОНЕЦ».
func show_end(is_end: bool) -> void:
	if is_end == _is_end or _film_look == null or from_models:
		return
	_is_end = is_end
	mend()
	_will_jam = false
	_guest_waits = false
	_guest_time = -GUEST_FIRST
	_film_look.set_shader_parameter("window", 1.0 if is_end else POSTER_WINDOW)
	if is_end:
		_film_time = 0.0
		_film_look.set_shader_parameter("poster", END_CARD)
	else:
		_start_film()


## Палец по экрану в зале: механик меняет фильм.
func next_film() -> bool:
	if _is_end or is_jammed() or _guest_time >= 0.0 or not _is_film_ready:
		return false
	_film = (_film + 1) % films.size()
	_start_film()
	return true


func _start_film() -> void:
	_is_film_ready = false
	_film_time = 0.0
	_film_look.set_shader_parameter("film", null)
	_film_look.set_shader_parameter("poster", load(POSTER % films[_film]))
	ResourceLoader.load_threaded_request(TRAILER % films[_film])


## Трейлер, афиша, следующий фильм. Пока лист трейлера читается с диска, на экране афиша.
func _run_film(delta: float) -> void:
	if _film_look == null or from_models:
		return
	var id: String = films[_film]
	if not _is_film_ready:
		var path := TRAILER % id
		if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_LOADED:
			_film_look.set_shader_parameter("film", ResourceLoader.load_threaded_get(path))
			_is_film_ready = true
			_film_time = 0.0
	_film_time += 0.0 if is_jammed() else delta
	if _is_end:
		_light_end(delta)
		return
	var action := FILM_LOOPS * FILM_FRAMES / FILM_FPS
	var is_poster := not _is_film_ready or _film_time >= action
	if _is_film_ready and _film_time >= action + POSTER_TIME:
		if films.size() > 1:
			_film = (_film + 1) % films.size()
			_start_film()
		else:
			_film_time = 0.0
		is_poster = films.size() > 1
	var edge := minf(absf(_film_time - action), minf(_film_time, absf(action + POSTER_TIME - _film_time)))
	var lamp := 1.0 if is_jammed() else smoothstep(0.0, FADE, edge) * (0.93 + 0.07 * _flicker)
	if _mend_time < MEND_BLINKS:
		lamp *= 0.05 if fposmod(_mend_time * 9.0, 1.0) < 0.45 else 1.1
	if _is_stuttering:
		lamp *= 0.62 + 0.30 * sin(time * 13.0)
	var shown := _film_time * FILM_FPS if _fault == 0 else -_jam_time * FILM_FPS * 2.5  # испорченный идёт задом наперёд
	var frame := posmod(floori(shown), FILM_FRAMES)
	_film_look.set_shader_parameter("frame", frame)
	_film_look.set_shader_parameter("still", 1.0 if is_poster else 0.0)
	_film_look.set_shader_parameter("pan", 0.12 + 0.4 * clampf((_film_time - action) / POSTER_TIME, 0.0, 1.0))
	_film_look.set_shader_parameter("shown", lamp)
	var light: Color = FilmLight.POSTERS[id] if is_poster else FilmLight.TRAILERS[id][frame]
	light = _fault_light(light, _run_jam(delta))
	lamp *= 1.0 - GUEST_SHADE * _guest_cover
	_light_room(light * lamp)


func _light_end(delta: float) -> void:
	var lamp := smoothstep(0.0, 0.9, _film_time) * (0.95 + 0.05 * _flicker)
	_run_jam(delta)
	_film_look.set_shader_parameter("still", 1.0)
	_film_look.set_shader_parameter("shown", lamp)
	_light_room(END_LIGHT * lamp)


func _light_room(light: Color) -> void:
	film_colour = film_colour.lerp(light, 0.45)  # глаз и пыль в луче чуть смягчают скачки
	var power := film_colour * GLOW_POWER
	(_picture.material as ShaderMaterial).set_shader_parameter("glow", Vector3(power.r, power.g, power.b))


func is_jammed() -> bool:
	return _jam_time >= 0.0


## Фильм снова пошёл.
func mend() -> void:
	_is_stuttering = false
	if is_jammed():
		_jam_time = -1.0
		_mend_time = 0.0
	_fault = 0


## Лео щёлкнул выключателем: каждый раз ломается по-новому.
func worsen(fault: int) -> void:
	if is_jammed():
		_fault = fault


## Проектор снова начинает барахлить — и тут же работает ровно, стоит Лео обернуться.
func stutter(is_on: bool) -> void:
	_is_stuttering = is_on and not is_jammed()


## Сколько дыма валит из проектора, от 0 до 1.
func smoke() -> float:
	if is_jammed():
		return 0.25 + 0.15 * _fault if _jam_time > JAM_MELT.x else 0.0
	return 0.35 if _is_stuttering else 0.0


## Скорость бобин: заело — стоят, после выключателей крутятся как попало.
func _reel_drive() -> float:
	if is_jammed():
		return [0.0, -5.0, 11.0, -14.0, 7.0, 0.0][_fault]
	return 0.35 + 0.9 * maxf(sin(time * 9.0), 0.0) if _is_stuttering else 1.0


## Свет экрана при поломке; пока выключатели не трогали, это цвет голой лампы по мере прогара.
func _fault_light(light: Color, melt: float) -> Color:
	match _fault:
		1:
			return Color(1.0 - light.r, 0.75 - light.g * 0.6, 1.0 - light.b * 0.8)
		2:
			return Color(light.g * 1.2, light.r * 0.4, light.b * 1.2)
		3:
			return light
		4:
			return Color(0.75, 0.75, 0.75)
		5:
			return Color(0.10, 0.08, 0.16)
	return light.lerp(BARE_LAMP * (0.9 + 0.1 * _flicker), melt)


## Заевшая плёнка: возвращает, насколько прогорел кадр.
func _run_jam(delta: float) -> float:
	_mend_time += delta
	var melt := 0.0
	var slip := 0.0
	if is_jammed():
		_jam_time += delta
		melt = smoothstep(JAM_MELT.x, JAM_MELT.y, _jam_time)
		slip = _rng.randf_range(-0.3, 0.3) if _jam_time < JAM_SLIPS else _rng.randf_range(0.10, 0.12)
		if _fault > 0:
			melt = 0.0
			slip = fposmod(_jam_time * 1.7, 1.0) if _fault == 2 else 0.0
	elif _is_stuttering:
		slip = _rng.randf_range(-0.10, 0.10)
	elif _mend_time < MEND_BLINKS:
		slip = 0.4 * (1.0 - _mend_time / MEND_BLINKS)
	_film_look.set_shader_parameter("melt", melt)
	_film_look.set_shader_parameter("fault", _fault)
	_film_look.set_shader_parameter("slip", slip)
	return melt


func guest_waits() -> bool:
	return _guest_waits


## Знак от Лео: Цензору пора. Через сколько секунд после этого щёлкнут ножницы — GUEST_SNIPS.
func let_guest_in() -> void:
	_guest_waits = false
	_guest_time = 0.0
	_will_jam = _visits % 2 == 0
	_visits += 1


func will_jam() -> bool:
	return _will_jam


## Цензор проходит перед экраном, останавливается, смотрит прямо на нас, щёлкает ножницами и уходит.
func _run_guest(delta: float) -> void:
	if _film_look == null or from_models:
		return
	_guest_time += 0.0 if _is_end else delta
	if _guest_time >= 0.0 and _guest_time - delta < 0.0:
		_guest_waits = true
	if _guest_waits:
		_guest_time = -0.001
	if _will_jam and _guest_time >= GUEST_SNIPS[-1]:
		_will_jam = false
		_jam_time = 0.0
	if _guest_time >= GUEST_GONE:
		_guest_time = -_rng.randf_range(GUEST_PAUSE.x, GUEST_PAUSE.y)
	var place := -0.3
	var pose := 0
	var bob := 0.0
	if _guest_time >= 0.0:
		var is_walking := _guest_time < GUEST_STOP or _guest_time > GUEST_LEAVE
		if _guest_time < GUEST_STOP:
			place = lerpf(-0.3, 0.5, _guest_time / GUEST_STOP)
		elif is_walking:
			place = lerpf(0.5, 1.3, (_guest_time - GUEST_LEAVE) / (GUEST_GONE - GUEST_LEAVE))
		else:
			place = 0.5
			pose = 2
			for snip: float in GUEST_SNIPS:
				if absf(_guest_time - snip) < 0.12:
					pose = 3
					Sound.play("snip", 0.85, -10.0)  # глухо, из-за стекла
		if is_walking:
			pose = int(_guest_time * 3.2) % 2
			bob = 0.022 * absf(sin(_guest_time * 3.2 * PI))
	_guest_cover = clampf(1.0 - absf(place - 0.5) / 0.6, 0.0, 1.0)
	_film_look.set_shader_parameter("guest_pose", pose)
	_film_look.set_shader_parameter("guest_at", Vector2(place, bob))


## Луч проектора: два вложенных конуса от объектива к окошку и пыль внутри.
func _build_beam() -> void:
	var lens := _find("Lens")
	var port := _find("PortWindow")
	if lens == null or port == null:
		return
	var from := lens.global_position
	var to := port.global_position
	var length := from.distance_to(to)
	for def in [[0.07, 0.5, 0.055], [0.04, 0.3, 0.065]]:
		var cone := Node3D.new()
		world.add_child(cone)
		D.aim_y(cone, to, from)
		var material := D.light_beam(Color(BEAM, def[2]))
		_beam_materials.append(material)
		_beam_alpha.append(def[2])
		D.cylinder(cone, def[1], length, Vector3.ZERO, material, def[0])
	var holder := Node3D.new()
	world.add_child(holder)
	D.aim_y(holder, to, from)
	holder.add_child(D.dust(Vector3(0.2, length * 0.45, 0.2), BEAM, 46))


## Надписи на стене: часы смены и текст афиши ночного сеанса.
func _build_labels() -> void:
	var face := _find("ClockFace")
	if face != null:
		_clock = D.label(world, "23:58", face.global_position + Vector3(0, 0, 0.03), Art.OSD_FONT, 34, Color("ff4d4d"))
	if not from_models:
		return
	for spot: String in PINNED:
		var place := _find(spot)
		if place == null:
			continue
		var paper := MeshInstance3D.new()
		var sheet := QuadMesh.new()
		sheet.size = PINNED[spot][1]
		var print_look := StandardMaterial3D.new()
		print_look.albedo_texture = load(POSTER % PINNED[spot][0])
		print_look.roughness = 0.9
		paper.mesh = sheet
		paper.material_override = print_look
		_model.add_child(paper)
		paper.global_transform = place.global_transform
		if spot != "PosterText":  # эти висят на левой стене: лист смотрит вдоль неё
			paper.rotate_object_local(Vector3.UP, PI / 2.0)


## Огоньки гирлянды: ореолы одной сеткой поверх стеклянных лампочек с картинки.
func _build_garland() -> void:
	var spots := _model.find_children("Garland_*", "", true, false)
	if spots.is_empty():
		return
	spots.sort_custom(func(a: Node, b: Node): return _number(a) < _number(b))
	var material := ShaderMaterial.new()
	material.shader = BulbShader
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * BULB_SIZE
	quad.material = material
	_garland = MultiMesh.new()
	_garland.transform_format = MultiMesh.TRANSFORM_3D
	_garland.use_colors = true
	_garland.mesh = quad
	_garland.instance_count = spots.size()
	for i in spots.size():
		_garland.set_instance_transform(i, Transform3D(Basis.IDENTITY, (spots[i] as Node3D).global_position))
	var holder := MultiMeshInstance3D.new()
	holder.multimesh = _garland
	world.add_child(holder)
	_twinkle()


static func _number(spot: Node) -> int:
	return String(spot.name).get_slice("_", 1).to_int()


## По гирлянде бежит волна, а одна лампочка с плохим контактом то гаснет, то вспыхивает.
func _twinkle() -> void:
	if _garland == null:
		return
	for i in _garland.instance_count:
		var power := 0.12 + 0.88 * pow(0.5 + 0.5 * sin(time * 1.9 - i * TAU / 3.0), 2.0)
		if i % 11 == 4:
			power = 1.0 if sin(time * 23.0) * sin(time * 3.1) > 0.35 else 0.06
		_garland.set_instance_color(i, Color(BULBS[i % 3], power))


func _find(node_name: String) -> Node3D:
	return _model.find_child(node_name, true, false) as Node3D
