extends Node2D
## Арена под жанр кассеты: выбирает декорации биома (fx/sets) и отдаёт их arena_set.gd, который всё и рисует.

const ArenaSetScript := preload("res://fx/arena_set.gd")
const ARENA := Vector2(2160, 3840)  # стартовая область: герой появляется в её центре, за край можно уйти
const BIOMES := ["horror", "action", "western", "cyber"]
const SETS := {
	"horror": preload("res://fx/sets/horror.gd"),
	"castle": preload("res://fx/sets/castle.gd"),
	"crypt": preload("res://fx/sets/crypt.gd"),
	"lab": preload("res://fx/sets/lab.gd"),
	"action": preload("res://fx/sets/action.gd"),
	"parking": preload("res://fx/sets/parking.gd"),
	"port": preload("res://fx/sets/port.gd"),
	"helipad": preload("res://fx/sets/helipad.gd"),
	"western": preload("res://fx/sets/western.gd"),
	"cyber": preload("res://fx/sets/cyber.gd"),
}

# Места фильма: забег идёт в одном фильме, с каждым актом место меняется. Пока у фильма место одно, забег по-прежнему
# листает жанры (main.gd).
const PLACES := {
	"horror": ["horror", "castle", "crypt", "lab"],
	"action": ["action", "parking", "port", "helipad"],
	"western": ["western"],
	"cyber": ["cyber"],
}

var genre := -1
var place := ""
var cam: Camera2D
var arena_set  # arena_set.gd: земля, предметы, свет, погода и препятствия


func _init() -> void:
	arena_set = ArenaSetScript.new()


func _ready() -> void:
	add_child(arena_set)


func set_genre(value: int, act: int = 0) -> void:
	var next := place_of(value, act) if value >= 0 else ""
	if value == genre and next == place:
		return
	genre = value
	place = next
	arena_set.cam = cam
	arena_set.open(SETS[place] if place != "" else null)


static func places(value: int) -> Array:
	return PLACES[BIOMES[value % BIOMES.size()]]


## Место фильма в этом акте; мест меньше, чем актов, — они идут по кругу.
static func place_of(value: int, act: int) -> String:
	return places(value)[act % places(value).size()]
