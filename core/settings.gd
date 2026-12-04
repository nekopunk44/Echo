extends Node
## Настройки игрока (автозагрузка Settings): громкость музыки и звуков, сила VHS-помех, тряска экрана,
## вибрация, цифры урона. Хранятся отдельно от прогресса, чтобы сброс прогресса не трогал удобство, и наоборот.
## Громкость ставится на шины Music и Sfx, их создаёт Sound — поэтому Settings грузится после него.

signal changed

const VHS_LEVELS := ["ПОЛНЫЕ", "МЯГКИЕ", "СЛАБЫЕ"]
const VHS_STRENGTH := [1.0, 0.55, 0.2]  # «слабые» не ноль: без строк развёртки игра теряет свой вид
const VOLUME_STEPS := 4  # громкость ступенями: 0 — выключено, 4 — полная
const SECTION := "settings"

var path := "user://settings.cfg"
var vhs_level := 0
var shake := true
var vibration := true
var damage_numbers := true
var music_volume := VOLUME_STEPS
var sfx_volume := VOLUME_STEPS


func _ready() -> void:
	load_from(path)


## Перечитать настройки из файла; дымовой тест подменяет путь, чтобы не трогать настройки игрока.
func load_from(file_path: String) -> void:
	path = file_path
	var cfg := ConfigFile.new()
	var ok := cfg.load(path) == OK
	vhs_level = clampi(int(cfg.get_value(SECTION, "vhs_level", 0)) if ok else 0, 0, VHS_LEVELS.size() - 1)
	shake = bool(cfg.get_value(SECTION, "shake", true)) if ok else true
	vibration = bool(cfg.get_value(SECTION, "vibration", true)) if ok else true
	damage_numbers = bool(cfg.get_value(SECTION, "damage_numbers", true)) if ok else true
	music_volume = clampi(int(cfg.get_value(SECTION, "music", VOLUME_STEPS)) if ok else VOLUME_STEPS, 0, VOLUME_STEPS)
	sfx_volume = clampi(int(cfg.get_value(SECTION, "sfx", VOLUME_STEPS)) if ok else VOLUME_STEPS, 0, VOLUME_STEPS)
	_apply_volume()
	changed.emit()


func vhs_strength() -> float:
	return VHS_STRENGTH[vhs_level]


func cycle_vhs() -> void:
	vhs_level = (vhs_level + 1) % VHS_LEVELS.size()
	_save()


func toggle_shake() -> void:
	shake = not shake
	_save()


func toggle_vibration() -> void:
	vibration = not vibration
	_save()
	buzz(40)  # сразу дать почувствовать, что включилось


func toggle_damage_numbers() -> void:
	damage_numbers = not damage_numbers
	_save()


## Громкость по кругу: полная → тише → … → выключено → полная.
func cycle_music() -> void:
	music_volume = (music_volume + VOLUME_STEPS) % (VOLUME_STEPS + 1)
	_save()


func cycle_sfx() -> void:
	sfx_volume = (sfx_volume + VOLUME_STEPS) % (VOLUME_STEPS + 1)
	_save()
	Sound.play("click")  # сразу слышно, какая громкость


## Короткая вибрация телефона; на ПК и с выключенной настройкой ничего не делает.
func buzz(ms: int) -> void:
	if vibration and OS.has_feature("mobile") and ms > 0:
		Input.vibrate_handheld(ms)


func _apply_volume() -> void:
	for pair in [["Music", music_volume], ["Sfx", sfx_volume]]:
		var bus := AudioServer.get_bus_index(pair[0])
		if bus == -1:
			continue
		var level: float = float(pair[1]) / VOLUME_STEPS
		AudioServer.set_bus_mute(bus, level <= 0.0)
		AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(level, 0.001)))


func _save() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value(SECTION, "vhs_level", vhs_level)
	cfg.set_value(SECTION, "shake", shake)
	cfg.set_value(SECTION, "vibration", vibration)
	cfg.set_value(SECTION, "damage_numbers", damage_numbers)
	cfg.set_value(SECTION, "music", music_volume)
	cfg.set_value(SECTION, "sfx", sfx_volume)
	cfg.save(path)
	_apply_volume()
	changed.emit()
