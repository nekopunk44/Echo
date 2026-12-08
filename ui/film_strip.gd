extends Control
## Герои на киноплёнке: в кадре не лицо (оно уже есть на бейдже, а сам герой стоит в комнате), а вещь, по которой его
## узнают. Выбранный кадр светится, будто за ним лампа проектора, вещь в нём покачивается; остальные в тени. При выборе
## плёнка протягивается в его сторону.

signal picked(hero: String)

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const DOTS := preload("res://assets/menu/props/frame_dots.webp")

const HEIGHT := 142.0
const FRAME := Vector2(158, 106)
const GAP := 12.0
const HOLE_EVERY := 28.0
const COLORS := {
	"clerk": [Color("7a4ae0"), Color("00d8f0")],
	"courier": [Color("0a8fa8"), Color("9af07a")],
	"guard": [Color("2a5ac8"), Color("6ae0ff")],
	"projectionist": [Color("c8283c"), Color("ffb04a")],
}
const THING := "res://assets/heroes/thing_%s.webp"

var cards: Array = []
var _heroes: Array = []
var _chosen := ""
var _pull := 0.0  # на сколько плёнка сдвинута: дотягивается до нуля
var _roll := 0.0  # пройденный путь: по нему едет перфорация
var _time := 0.0


func _init(heroes: Array, names: Array) -> void:
	size = Vector2(720, HEIGHT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_heroes = heroes
	var width := heroes.size() * FRAME.x + (heroes.size() - 1) * GAP
	for i in heroes.size():
		var card := Button.new()
		card.position = Vector2((720.0 - width) / 2.0 + i * (FRAME.x + GAP), 18)
		card.size = FRAME
		card.pivot_offset = FRAME / 2.0
		card.focus_mode = Control.FOCUS_NONE
		card.clip_contents = true  # вещь покачивается, но из кадра не вылезает
		card.tooltip_text = names[i]
		for state_name: String in ["normal", "hover", "pressed", "disabled", "focus"]:
			card.add_theme_stylebox_override(state_name, StyleBoxEmpty.new())
		card.pressed.connect(func(): picked.emit(heroes[i]))
		card.draw.connect(_draw_card.bind(card, heroes[i], load(THING % heroes[i])))
		add_child(card)
		cards.append(card)


func choose(hero: String, animate: bool) -> void:
	if animate and _chosen != "" and hero != _chosen:
		_pull = signf(_heroes.find(hero) - _heroes.find(_chosen)) * 26.0
	_chosen = hero
	for i in cards.size():
		var is_chosen: bool = _heroes[i] == hero
		cards[i].z_index = 1 if is_chosen else 0
		if animate:
			var tween := create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tween.tween_property(cards[i], "scale", Vector2.ONE * (1.09 if is_chosen else 1.0), 0.22)
		else:
			cards[i].scale = Vector2.ONE * (1.09 if is_chosen else 1.0)
		cards[i].queue_redraw()


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	if absf(_pull) > 0.1:
		var step := _pull * (1.0 - exp(-9.0 * delta))
		_pull -= step
		_roll += step
	queue_redraw()  # лампа за кадром дрожит
	cards[_heroes.find(_chosen)].queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(0, 0, 720, HEIGHT), Color("0a0418"))
	for y: float in [0.0, HEIGHT - 3.0]:
		draw_rect(Rect2(0, y, 720, 3), Color("6b4fa8"))
	var shift := fposmod(-_roll, HOLE_EVERY)
	for i in range(-1, 27):
		for y: float in [5.0, HEIGHT - 14.0]:
			draw_rect(Rect2(i * HOLE_EVERY + shift, y, 15, 9), Color("4a3278"))
	var lamp := Color(Art.YELLOW, 0.30 + 0.05 * sin(_time * 23.0) * sin(_time * 7.0))
	FxKit.glow(self, cards[_heroes.find(_chosen)].position + FRAME / 2.0, 150.0, lamp)


func _draw_card(card: Button, hero: String, thing: Texture2D) -> void:
	var is_chosen := hero == _chosen
	var colors: Array = COLORS[hero]
	var place := Rect2(Vector2.ZERO, FRAME)
	card.draw_rect(place, colors[0])
	card.draw_texture_rect(DOTS, place, false, Color(colors[1], 0.85))
	var sway := sin(_time * 2.2) if is_chosen else 0.0
	card.draw_set_transform(
		FRAME / 2.0 + Vector2(0, 2.0 * sway), 0.035 * sway, Vector2.ONE * (1.04 if is_chosen else 0.96)
	)
	card.draw_texture_rect(thing, Rect2(-FRAME / 2.0, FRAME), false)
	card.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if not is_chosen:
		card.draw_rect(place, Color(0.04, 0.02, 0.12, 0.52))
	card.draw_rect(place, Art.YELLOW if is_chosen else Color("0a0418"), false, 6.0 if is_chosen else 3.0)
