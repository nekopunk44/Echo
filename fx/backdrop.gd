extends Node2D
## Арена под жанр кассеты: выбирает декорации биома (fx/sets) и отдаёт их arena_set.gd, который всё и рисует.

const ArenaSetScript := preload("res://fx/arena_set.gd")
const ARENA := Vector2(2160, 3840)  # стартовая область: герой появляется в её центре, за край можно уйти
const BIOMES := ["horror", "action", "western", "cyber"]
const SETS := {
	"horror": preload("res://fx/sets/horror.gd"),
	"action": preload("res://fx/sets/action.gd"),
	"western": preload("res://fx/sets/western.gd"),
	"cyber": preload("res://fx/sets/cyber.gd"),
}

var genre := -1
var cam: Camera2D
var arena_set  # arena_set.gd: земля, предметы, свет, погода и препятствия


func _init() -> void:
	arena_set = ArenaSetScript.new()


func _ready() -> void:
	add_child(arena_set)


func set_genre(value: int) -> void:
	if value == genre:
		return
	genre = value
	arena_set.cam = cam
	arena_set.open(SETS[BIOMES[genre % BIOMES.size()]] if genre >= 0 else null)
