extends Node
## Автозагрузка «Sound»: звук всей игры. Короткие эффекты играют из пула голосов, у частых (попадания,
## осколки) есть минимальный интервал, чтобы толпа не превращалась в треск; высота слегка гуляет, чтобы
## повторы не звучали машинно. Музыка — петли с плавной сменой дорожек; её «плёнка» замедляется вместе
## с миром («Фокус», такт смерти), а на паузах и экранах выбора звук глохнет фильтром, как за стеной.
## Звуки и музыку собирает tools/audio/make_sounds.py.

const SFX_DIR := "res://assets/audio/sfx/"
const MUSIC_DIR := "res://assets/audio/music/"
const TRACKS := ["menu", "battle_horror", "battle_action", "battle_western", "battle_cyber", "boss"]
const VOICES := 16
# Имя: [громкость, дБ; минимальный интервал между повторами, с; разброс высоты].
const SOUNDS := {
	"click": [-8.0, 0.03, 0.03],
	"switch": [-10.0, 0.05, 0.05],
	"start": [-6.0, 0.2, 0.0],
	"shot_cassette": [-14.0, 0.06, 0.08],
	"shot_bat": [-11.0, 0.08, 0.08],
	"shot_remote": [-15.0, 0.06, 0.08],
	"shot_flash": [-10.0, 0.1, 0.05],
	"shot_flashlight": [-13.0, 0.1, 0.05],
	"shot_popgun": [-12.0, 0.05, 0.1],
	"shot_pricetags": [-12.0, 0.06, 0.08],
	"hit": [-16.0, 0.035, 0.15],
	"enemy_die": [-13.0, 0.04, 0.15],
	"explosion": [-9.0, 0.07, 0.1],
	"pickup": [-20.0, 0.06, 0.0],
	"token": [-6.0, 0.1, 0.0],
	"level_up": [-6.0, 0.2, 0.0],
	"card": [-12.0, 0.04, 0.1],
	"pick": [-7.0, 0.1, 0.0],
	"focus_on": [-7.0, 0.2, 0.0],
	"focus_off": [-9.0, 0.2, 0.0],
	"death": [-4.0, 0.3, 0.0],
	"burn": [-6.0, 0.3, 0.0],
	"rewind": [-6.0, 0.3, 0.0],
	"wave": [-12.0, 0.5, 0.0],
	"boss": [-8.0, 1.0, 0.0],
	"armor": [-6.0, 0.2, 0.0],
	"clap": [-2.0, 0.2, 0.0],
	"stamp": [-3.0, 0.2, 0.0],
	"thunder": [-11.0, 2.0, 0.08],
	"intro": [-3.0, 1.0, 0.0],
	"snip": [-4.0, 0.3, 0.0],
	"grenade_throw": [-9.0, 0.15, 0.08],
	"grenade_boom": [-10.0, 0.12, 0.1],
	"gun_aim": [-9.0, 0.2, 0.04],
	"gun_shot": [-6.0, 0.12, 0.08],
	"scan_mark": [-8.0, 0.15, 0.05],
	"scan_strike": [-6.0, 0.12, 0.08],
	"dash": [-9.0, 0.18, 0.12],
	"glitch": [-8.0, 0.15, 0.1],
	"drone_call": [-7.0, 0.2, 0.06],
}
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
var _streams := {}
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
		_streams[sound_name] = load(SFX_DIR + sound_name + ".wav")
	for track_name in TRACKS:  # load, а не preload: автозагрузка не должна зависеть от порядка импорта
		_tracks[track_name] = load(MUSIC_DIR + track_name + ".ogg")
	for i in VOICES:
		var p := AudioStreamPlayer.new()
		p.bus = "Sfx"
		add_child(p)
		_voices.append(p)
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
	var p: AudioStreamPlayer = _voices[_next]
	_next = (_next + 1) % VOICES  # голоса по кругу: самый старый звук уступает новому
	p.stream = _streams[sound_name]
	p.volume_db = def[0] + volume
	p.pitch_scale = pitch * (1.0 + randf_range(-def[2], def[2]))
	p.play()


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
