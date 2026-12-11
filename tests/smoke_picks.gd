extends RefCounted
## Проверки выбора плёнки для дымового прогона: кого предлагают, как нажимаются билеты, влезают ли подписи.

const Upgrades := preload("res://weapons/upgrades.gd")
const Loadout := preload("res://weapons/loadout.gd")

var t


func _init(host) -> void:
	t = host


func run() -> void:
	_roll_rules()
	await _tickets()


## Правила тройки: переброс приносит другие карточки, оружие, ушедшее в Монтаж, больше не предлагают.
func _roll_rules() -> void:
	var kit := Loadout.new()
	kit.levels = {"cassette": 1}
	for i in 60:
		var first: Array = Upgrades.roll(kit, "rules%d" % i, 3)
		var second: Array = Upgrades.roll(kit, "rules%d_r1" % i, 3, false, false, false, first)
		t._expect(second.size() == 3, "переброс дал %d карточек" % second.size())
		for id in second:
			t._expect(not first.has(id), "переброс вернул ту же карточку: %s" % id)
	kit.levels = {"rewind": 1}
	for i in 60:
		t._expect(not Upgrades.roll(kit, "eaten%d" % i, 3).has("cassette"), "снова предложена кассета из Монтажа")


## Билеты: пока выезжают, не нажимаются; выбор срабатывает один раз; любая подпись влезает на бумагу.
func _tickets() -> void:
	t.main.run_menu.campaign_requested.emit("clerk")
	await t._frames(10)
	await t._open_picker_raw()
	var picker = t.main.picker
	var id: String = t.main.choices[1]
	picker._choose(1)
	t._expect(not picker.cards[1]._punch >= 0.0, "билет нажался, пока выезжал")
	var guard := 0
	while picker.is_locked() and guard < 60:
		await t.get_tree().process_frame
		guard += 1
	picker._choose(1)
	picker._choose(0)
	guard = 0
	while t.main.state == t.main.State.PICK and guard < 60:
		await t.get_tree().process_frame
		guard += 1
	t._expect(t.main.state == t.main.State.PLAY and t.main.loadout.level(id) > 0, "билет %s не выбрался" % id)
	var kit := Loadout.new()
	picker.root.visible = true
	for item: String in Upgrades.CATALOG:
		for level in mini(int(Upgrades.CATALOG[item].get("max", 1)), 5):
			kit.levels = {item: level} if level > 0 else {}
			picker.cards[0].show_item(item, kit)
			var room := 3 if Upgrades.card_value(item, kit).is_empty() else 2
			var lines: int = picker.cards[0]._text.get_line_count()
			t._expect(lines <= room, "билет %s, уровень %d: %d строк, место на %d" % [item, level + 1, lines, room])
	picker.root.visible = false
	t.main._on_menu_requested()
