extends RefCounted
## Проверки звука для дымового прогона: за весь прогон прозвучали эффекты боя, смерти, выбора и финала,
## а музыка меняется с меню на бой и обратно. Сам звук в безоконном прогоне не слышен, считаются вызовы.

const HEARD := [
	"hit",
	"enemy_die",
	"explosion",
	"pickup",
	"token",
	"level_up",
	"card",
	"pick",
	"wave",
	"boss",
	"death",
	"burn",
	"rewind",
	"focus_on",
	"focus_off",
	"clap",
	"stamp",
]

var t


func _init(host) -> void:
	t = host


func run() -> void:
	var counts: Dictionary = Sound.counts
	for sound_name in HEARD:
		t._expect(int(counts.get(sound_name, 0)) > 0, "звук: «%s» ни разу не прозвучал" % sound_name)
	var shots := 0
	for sound_name in counts:
		if str(sound_name).begins_with("shot_"):
			shots += 1
	t._expect(shots >= 3, "звук: выстрелы звучат только у %d видов оружия" % shots)
	t.main.run_menu.campaign_requested.emit("clerk")
	t._expect(Sound.track.begins_with("battle_"), "звук: в бою играет «%s», а не боевая музыка" % Sound.track)
	t.main._on_menu_requested()
	t._expect(Sound.track == "menu", "звук: в меню играет «%s»" % Sound.track)
