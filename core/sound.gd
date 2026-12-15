extends Node
## Автозагрузка «Sound»: звук всей игры. Короткие эффекты играют из пула голосов, у частых (попадания,
## осколки) есть минимальный интервал, чтобы толпа не превращалась в треск; высота слегка гуляет, чтобы
## повторы не звучали машинно. Музыка — петли с плавной сменой дорожек; её «плёнка» замедляется вместе
## с миром («Фокус», такт смерти), а на паузах и экранах выбора звук глохнет фильтром, как за стеной.
## Эффекты собирает tools/audio/make_sfx.py, музыку — make_sounds.py.

const SFX_DIR := "res://assets/audio/sfx/"
const MUSIC_DIR := "res://assets/audio/music/"
const TRACKS := ["menu", "battle_horror", "battle_action", "battle_western", "battle_cyber", "boss"]
const VOICES := 20
# Имя: [громкость, дБ; минимальный интервал между повторами, с; разброс высоты; сколько вариантов].
# Файлы сведены к одной громкости (tools/audio/make_sfx.py), поэтому весь баланс — в первом числе.
const SOUNDS := {
	"click": [-13.0, 0.03, 0.03, 2],
	"switch": [-11.0, 0.05, 0.04, 2],
	"start": [-6.0, 0.2, 0.0, 1],
	"shot_cassette": [-7.0, 0.06, 0.05, 3],
	"shot_bat": [-6.0, 0.08, 0.05, 3],
	"shot_remote": [-8.0, 0.06, 0.05, 3],
	"shot_flash": [-7.0, 0.1, 0.04, 2],
	"shot_flashlight": [-9.0, 0.1, 0.04, 2],
	"shot_popgun": [-8.0, 0.05, 0.07, 3],
	"shot_pricetags": [-10.0, 0.06, 0.05, 3],
	"hit": [-14.0, 0.035, 0.10, 4],
	"enemy_die": [-11.0, 0.04, 0.09, 4],
	"explosion": [-4.0, 0.07, 0.07, 2],
	"pickup": [-20.0, 0.06, 0.0, 2],
	"token": [-7.0, 0.1, 0.0, 1],
	"level_up": [-4.0, 0.2, 0.0, 1],
	"card": [-11.0, 0.04, 0.05, 4],
	"pick": [-6.0, 0.1, 0.0, 1],
	"focus_on": [-6.0, 0.2, 0.0, 1],
	"focus_off": [-8.0, 0.2, 0.0, 1],
	"death": [-1.0, 0.3, 0.0, 1],
	"burn": [-8.0, 0.3, 0.0, 1],
	"rewind": [-7.0, 0.3, 0.0, 1],
	"wave": [-7.0, 0.5, 0.0, 1],
	"boss": [-3.0, 1.0, 0.0, 1],
	"armor": [-4.0, 0.2, 0.03, 1],
	"clap": [-4.0, 0.2, 0.0, 1],
	"stamp": [-5.0, 0.2, 0.02, 1],
	"thunder": [-10.0, 2.0, 0.08, 1],
	"intro": [-3.0, 1.0, 0.0, 1],
	"snip": [-6.0, 0.05, 0.02, 1],
	"grenade_throw": [-11.0, 0.15, 0.06, 1],
	"grenade_boom": [-7.0, 0.12, 0.06, 2],
	"gun_aim": [-10.0, 0.2, 0.03, 1],
	"gun_shot": [-5.0, 0.12, 0.05, 2],
	"scan_mark": [-11.0, 0.15, 0.03, 1],
	"scan_strike": [-7.0, 0.12, 0.05, 1],
	"dash": [-11.0, 0.18, 0.08, 2],
	"glitch": [-10.0, 0.15, 0.08, 3],
	"drone_call": [-10.0, 0.2, 0.05, 1],
	"rotor": [-9.0, 0.3, 0.0, 1],
	"burst": [-6.0, 0.15, 0.05, 2],
	"jet": [-9.0, 0.15, 0.06, 1],
}
# Эти голоса не отбирает следующий выстрел: иначе в толпе обрывались бы смерть героя и выход Цензора.
const VITAL := ["death", "boss", "wave", "level_up", "token", "armor", "rewind", "intro", "start", "focus_on"]
const CROWD_MS := 90  # окно, в котором одинаковые звуки складываются
const CROWD_DB := 2.5  # на сколько тише каждый следующий в этом окне
const MUSIC_DB := -9.0
const CROSSFADE := 0.8
const SILENT_DB := -60.0
const MUFFLED_HZ := 900.0
const OPEN_HZ := 20000.0
const PICKUP_COMBO := 0.6  # с: осколки подряд звучат всё выше, как набор очков
const AMBIENCE_DB := -20.0

var tape_speed := 1.0  # скорость «плёнки»: музыка и шум проектора тянутся вместе с миром
var muffled := false  # заглушить и без паузы; на паузе дерева (выбор плёнки, смерть, пауза) глохнет само
var track := ""
var counts := {}  # сколько раз прозвучал каждый эффект: дымовой прогон проверяет, что звук вообще идёт
var _streams := {}  # имя → варианты
var _said := {}  # какой вариант звучал последним: подряд он не повторится
var _crowd := {}  # имя → [когда был прошлый, сколько подряд]
var _is_vital: Array[bool] = []
var _tracks := {}
var _voices: Array = []
var _next := 0
var _last := {}
var _music: Array = []  # два плеера: один затихает, другой нарастает
var _current := 0
var _ambience: AudioStreamPlayer
var _ambience_on := false
var _lowpass: AudioEffectLowPassFilter
var _combo := 0
var _combo_time := -10.0
var _fades: Array = [null, null]
# Без окна (дымовой прогон в CI) звук только считается: аудиосервер-пустышка не доигрывает потоки,
# и на выходе движок ругался бы на занятые ресурсы.
var _silent := DisplayServer.get_name() == "headless"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_buses()
	for sound_name in SOUNDS:
		var count: int = SOUNDS[sound_name][3]
		var takes: Array = []
		for i in count:
			takes.append(load(SFX_DIR + sound_name + ("_%d" % (i + 1) if count > 1 else "") + ".wav"))
		_streams[sound_name] = takes
	for track_name in TRACKS:  # load, а не preload: автозагрузка не должна зависеть от порядка импорта
		_tracks[track_name] = load(MUSIC_DIR + track_name + ".ogg")
	for i in VOICES:
		var p := AudioStreamPlayer.new()
		p.bus = "Sfx"
		add_child(p)
		_voices.append(p)
		_is_vital.append(false)
	for i in 2:
		var m := AudioStreamPlayer.new()
		m.bus = "Music"
		m.volume_db = SILENT_DB
		add_child(m)
		_music.append(m)
	_ambience = AudioStreamPlayer.new()
	_ambience.stream = load(SFX_DIR + "projector.wav")  # петля включена в настройках импорта
	_ambience.bus = "Sfx"
	_ambience.volume_db = SILENT_DB
	add_child(_ambience)


## Короткий эффект. pitch — дополнительный сдвиг высоты, volume — поправка громкости в дБ.
func play(sound_name: String, pitch: float = 1.0, volume: float = 0.0) -> void:
	if not _streams.has(sound_name):
		return
	var def: Array = SOUNDS[sound_name]
	var now := Time.get_ticks_msec() / 1000.0
	if now - float(_last.get(sound_name, -10.0)) < def[1]:
		return
	_last[sound_name] = now
	counts[sound_name] = int(counts.get(sound_name, 0)) + 1
	if _silent:
		return
	var slot := _free_voice()
	var p: AudioStreamPlayer = _voices[slot]
	_is_vital[slot] = VITAL.has(sound_name)
	p.stream = _pick_take(sound_name)
	p.volume_db = def[0] + volume - _crowd_cut(sound_name)
	p.pitch_scale = pitch * (1.0 + randf_range(-def[2], def[2]))
	p.play()


## Свободный голос; все заняты — самый старый, но не важный.
func _free_voice() -> int:
	for i in VOICES:
		if not _voices[i].playing:
			return i
	for i in VOICES:
		_next = (_next + 1) % VOICES
		if not _is_vital[_next]:
			break
	return _next


func _pick_take(sound_name: String) -> AudioStream:
	var takes: Array = _streams[sound_name]
	if takes.size() == 1:
		return takes[0]
	var index := randi() % takes.size()
	if index == int(_said.get(sound_name, -1)):
		index = (index + 1) % takes.size()
	_said[sound_name] = index
	return takes[index]


## Десяток попаданий разом не должен звучать вдесятеро громче одного.
func _crowd_cut(sound_name: String) -> float:
	var now := Time.get_ticks_msec()
	var row: Array = _crowd.get(sound_name, [-1000, 0])
	var count: int = mini(row[1] + 1, 4) if now - row[0] < CROWD_MS else 0
	_crowd[sound_name] = [now, count]
	return count * CROWD_DB


## Осколок опыта: подряд идущие звучат чуть выше, но не дальше квинты — иначе сбор осколков превращался в писк.
func pickup() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	_combo = mini(_combo + 1, 7) if now - _combo_time < PICKUP_COMBO else 0
	_combo_time = now
	play("pickup", pow(2.0, _combo / 12.0))


## Сменить музыку: прежняя дорожка затихает, новая нарастает. Та же дорожка не перезапускается.
func music(track_name: String) -> void:
	if track_name == track or not _tracks.has(track_name):
		return
	track = track_name
	if _silent:
		return
	var old: AudioStreamPlayer = _music[_current]
	_current = 1 - _current
	var fresh: AudioStreamPlayer = _music[_current]
	var stream: AudioStreamOggVorbis = _tracks[track_name]
	stream.loop = true
	fresh.stream = stream
	fresh.volume_db = SILENT_DB
	fresh.play()
	_fade(old, SILENT_DB, true)
	_fade(fresh, MUSIC_DB, false)


## Гул проектора на стартовой сцене меню.
func ambience(on: bool) -> void:
	if on == _ambience_on or _silent:
		return
	_ambience_on = on
	if on and not _ambience.playing:
		_ambience.play()
	var tween := create_tween()
	tween.tween_property(_ambience, "volume_db", AMBIENCE_DB if on else SILENT_DB, 0.6)
	if not on:
		tween.tween_callback(_ambience.stop)


func _fade(player: AudioStreamPlayer, target_db: float, stop_after: bool) -> void:
	var slot := _music.find(player)
	if _fades[slot] != null:
		_fades[slot].kill()
	var tween := create_tween()
	tween.tween_property(player, "volume_db", target_db, CROSSFADE)
	if stop_after:
		tween.tween_callback(player.stop)
	_fades[slot] = tween


func _process(delta: float) -> void:
	var real := delta / maxf(Engine.time_scale, 0.01)
	var k := 1.0 - exp(-real * 6.0)
	for m in _music:
		m.pitch_scale = lerpf(m.pitch_scale, clampf(tape_speed, 0.3, 1.5), k)
	_ambience.pitch_scale = _music[_current].pitch_scale
	var target := MUFFLED_HZ if muffled or get_tree().paused else OPEN_HZ
	# Частота среза меняется по логарифму: на слух это ровное «заглушение», а не скачок в конце.
	_lowpass.cutoff_hz = exp(lerpf(log(_lowpass.cutoff_hz), log(target), k))


## Шины Music и Sfx: громкость каждой потом можно будет вынести в настройки.
func _setup_buses() -> void:
	for bus_name in ["Music", "Sfx"]:
		if AudioServer.get_bus_index(bus_name) == -1:
			AudioServer.add_bus()
			var index := AudioServer.bus_count - 1
			AudioServer.set_bus_name(index, bus_name)
			AudioServer.set_bus_send(index, "Master")
	_lowpass = AudioEffectLowPassFilter.new()
	_lowpass.cutoff_hz = OPEN_HZ
	AudioServer.add_bus_effect(AudioServer.get_bus_index("Music"), _lowpass)
	# Эффекты собраны в плотный бой без перегруза, музыка на громких местах чуть отступает и возвращается.
	var glue := AudioEffectCompressor.new()
	glue.threshold = -12.0
	glue.ratio = 3.0
	glue.attack_us = 3000.0
	glue.release_ms = 140.0
	var roof := AudioEffectHardLimiter.new()
	roof.ceiling_db = -1.0
	for effect: AudioEffect in [glue, roof]:
		AudioServer.add_bus_effect(AudioServer.get_bus_index("Sfx"), effect)
	var duck := AudioEffectCompressor.new()
	duck.threshold = -24.0
	duck.ratio = 2.5
	duck.attack_us = 8000.0
	duck.release_ms = 320.0
	duck.sidechain = "Sfx"
	AudioServer.add_bus_effect(AudioServer.get_bus_index("Music"), duck)
