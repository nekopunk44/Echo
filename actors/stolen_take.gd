extends Node2D
## Украденный дубль: Цензор вырезал у героя одну из его копий, и она на несколько секунд дерётся за него. Розовая
## копия бежит по следам героя с отставанием, прикосновение смертельно; время от времени останавливает взгляд и
## стреляет — линия прицела видна заранее. Настоящая копия на это время исчезает, а потом возвращается.

const Art := preload("res://core/art.gd")
const HeroSprite := preload("res://actors/hero_sprite.gd")
const AttackScript := preload("res://actors/enemy_attack.gd")
const Ground := preload("res://fx/ground.gd")

const LIFE := 7.5
const BEHIND := 95  # тиков отставания от героя
const JOIN := 0.8  # с: за столько копия сбегает со своего места на след героя
const TOUCH := 20.0
const SHOT_EVERY := 1.9
const SHOT_AIM := 0.65

var main
var ghost
var t := 0.0
var _from := Vector2.ZERO
var _shot := SHOT_EVERY
var _look := Vector2.RIGHT
var _sprite: HeroSprite


static func can_take(game) -> bool:
	var tree: SceneTree = game.get_tree()
	return not tree.get_nodes_in_group("ghosts").is_empty() and tree.get_nodes_in_group("stolen").is_empty()


## Украсть ту копию, что ближе к герою.
static func take(game) -> void:
	if not can_take(game):
		return
	var best = null
	for g in game.get_tree().get_nodes_in_group("ghosts"):
		var far: float = g.position.distance_to(game.player.position)
		if best == null or far < best.position.distance_to(game.player.position):
			best = g
	var thief: Node2D = load("res://actors/stolen_take.gd").new()
	thief.main = game
	thief.ghost = best
	thief.position = best.position
	game.add_child(thief)
	game.move_child(thief, game.player.get_index())


func _ready() -> void:
	add_to_group("fx")
	add_to_group("stolen")
	_from = position
	_sprite = HeroSprite.new(Recorder.hero)
	ghost.set_physics_process(false)
	ghost.visible = false
	main.spawn_burst(position, Art.PINK)


func give_back() -> void:
	if is_queued_for_deletion():
		return
	if is_instance_valid(ghost):
		ghost.set_physics_process(true)
		ghost.visible = true
		ghost.seek(Recorder.current.size())
	main.spawn_burst(position, Art.CYAN)
	Sound.play("glitch", 1.2)
	queue_free()


func _physics_process(delta: float) -> void:
	if not main.is_playing():
		return
	t += delta
	if t >= LIFE:
		give_back()
		return
	var trail: PackedVector2Array = Recorder.current
	var spot: Vector2 = trail[maxi(0, trail.size() - BEHIND)] if not trail.is_empty() else position
	var before := position
	position = _from.lerp(spot, smoothstep(0.0, JOIN, t))
	var hero: Vector2 = main.player.position
	_shot -= delta
	if _shot > SHOT_AIM * 0.35:  # перед самым выстрелом прицел замирает
		_look = (hero - position).normalized() if hero != position else Vector2.RIGHT
	if _shot <= 0.0:
		_shot = SHOT_EVERY
		_fire()
	var step := position - before
	_sprite.tick(clampf(step.length() / delta / 340.0, 0.0, 1.0), _look, step.normalized(), delta)
	if t > JOIN and Ground.far(hero - position) < TOUCH:
		main.player_died()
	queue_redraw()


func _fire() -> void:
	var bullet := AttackScript.new()
	bullet.kind = AttackScript.Kind.BULLET
	bullet.main = main
	bullet.position = position
	bullet.dir = _look
	bullet.color = Art.PINK
	main.add_child(bullet)
	Sound.play("gun_shot", 1.2)


func _draw() -> void:
	var fade := clampf(minf(t / 0.2, (LIFE - t) / 0.4), 0.3, 1.0)
	draw_set_transform(Vector2(0.0, 36.0), 0.0, Vector2(1.0, 0.45))
	draw_circle(Vector2.ZERO, 26.0, Color(Art.PINK, 0.25))
	for i in 7:
		var from := i * TAU / 7.0 + t * 2.0
		draw_arc(Vector2.ZERO, 27.0, from, from + 0.5, 6, Color(Art.PINK, 0.9), 4.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if _shot < SHOT_AIM:
		var k := 1.0 - _shot / SHOT_AIM
		draw_line(_look * 24.0, _look * 420.0, Color(Art.PINK, 0.2 + 0.7 * k), 1.5 + 1.5 * k)
	var jump := Vector2(randf_range(-4.0, 4.0), 0.0) if randf() < 0.08 else Vector2.ZERO
	_sprite.draw_copy(self, jump, fade, t, true)
