extends Node
## Настройки игрока (автозагрузка Settings): сила VHS-помех, тряска экрана, вибрация, цифры урона.
## Хранятся отдельно от прогресса, чтобы сброс прогресса не трогал удобство, и наоборот.

signal changed

const VHS_LEVELS := ["ПОЛНЫЕ", "МЯГКИЕ", "СЛАБЫЕ"]
const VHS_STRENGTH := [1.0, 0.55, 0.2]  # «слабые» не ноль: без строк развёртки игра теряет свой вид
const SECTION := "settings"

var path := "user://settings.cfg"
var vhs_level := 0
var shake := true
var vibration := true
var damage_numbers := true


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


## Короткая вибрация телефона; на ПК и с выключенной настройкой ничего не делает.
func buzz(ms: int) -> void:
	if vibration and OS.has_feature("mobile"):
		Input.vibrate_handheld(ms)


func toggle_damage_numbers() -> void:
	damage_numbers = not damage_numbers
	_save()


func _save() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value(SECTION, "vhs_level", vhs_level)
	cfg.set_value(SECTION, "shake", shake)
	cfg.set_value(SECTION, "vibration", vibration)
	cfg.set_value(SECTION, "damage_numbers", damage_numbers)
	cfg.save(path)
	changed.emit()
