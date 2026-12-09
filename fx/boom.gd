extends Node2D
## Взрыв в духе комикса: зубчатая звезда в туши (boom.gdshader), волна по земле, клубы дыма и обломки. Что разлетается,
## зависит от того, что взорвалось: попкорн, ценники, осколки бронежилета, плёнка. Обломки падают на землю и гаснут.
## Попкорн взрывается по-своему: раздувается облаком, пускает пар и соль, а зёрна подпрыгивают и лежат под ногами.
## Ценник — наклейка с процентом: рвётся клиньями, из неё разматывается чек и сыплется конфетти.
## Граната — огненный шар, он остывает в дымный гриб и оставляет на полу подпалину с тлеющими краями.
## Кадры идут рывками, как у героев.

enum Kind { FIRE, POPCORN, TAGS, ARMOR }

const Ground := preload("res://fx/ground.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const GroundWave := preload("res://fx/ground_wave.gd")
const BoomShader := preload("res://fx/boom.gdshader")

const INK := Color("120a26")
const LIFE := 0.38  # с: столько живёт сама звезда
const REST := 0.80  # с: столько — обломки и дым
const CORN_LIFE := 0.46
const CORN_REST := 1.9  # зёрна ещё полежат
const FIRE_LIFE := 0.95
const FIRE_REST := 2.6  # подпалина тлеет
const TAG_LIFE := 0.56
const TAG_REST := 1.25
const PAPER := Color("fff6e2")
const BOUNCE := 0.42  # какую долю скорости зерно сохраняет, отскочив от пола
const STEPS := 9.0  # на столько кадров разбита жизнь звезды
const FPS := 20.0  # с такой частотой перерисовываются дым и обломки: рывками, как нарисованы герои, и вчетверо дешевле
const GRAVITY := 900.0
const BIG := 90.0  # от этого радиуса взрыв крупный: больше обломков и след на земле
# Краски: край звезды, жар внутри, обломки.
const PAINTS := {
	Kind.FIRE: [Color("ff5a1e"), Color("ffd84a"), [Color("3b1c78"), Color("ff5a1e"), Color("ffc02a")]],
	Kind.POPCORN: [Color("ffb01e"), Color("fff6c8"), [Color("fff6d8"), Color("ffe184"), Color("fff6d8")]],
	Kind.TAGS: [Color("ff2e88"), Color("ffd84a"), [Color("ff2e88"), Color("ffe24a"), Color("18d4e8")]],
	Kind.ARMOR: [Color("18b4e8"), Color("d8fbff"), [Color("18d4e8"), Color("d8fbff"), Color("7a3ae0")]],
}

var kind := Kind.FIRE
var radius := 100.0
var reach := 0.0  # докуда идёт волна по земле, если дальше самой звезды
var color := Color.TRANSPARENT  # свой цвет края, если нужен: взрывы копий голубые
var time := 0.0
var _star: ColorRect
var _look: ShaderMaterial
var _floor: Node2D  # подпалина, только у крупных
var _shown := -1
var _life := LIFE
var _rest := REST
var _paper: Array = []  # конфетти: направление, дальность, поворот, краска
var _salt: Array = []  # крупинки соли: направление, дальность
var _bits: Array = []  # [место на земле, скорость по земле, высота, скорость вверх, поворот, вращение, размер, краска]
var _puffs: Array = []  # [направление, дальность, размер]


func _ready() -> void:
	add_to_group("fx")
	var edge: Color = PAINTS[kind][0] if color.a == 0.0 else color
	var hot: Color = PAINTS[kind][1]
	_look = ShaderMaterial.new()
	_look.shader = BoomShader
	_look.set_shader_parameter("tint", Vector3(edge.r, edge.g, edge.b))
	_look.set_shader_parameter("hot", Vector3(hot.r, hot.g, hot.b))
	_look.set_shader_parameter("seed", randf())
	_look.set_shader_parameter("points", 9.0 + randi() % 4)
	_look.set_shader_parameter("shape", {Kind.POPCORN: 1, Kind.TAGS: 2, Kind.FIRE: 3}.get(kind, 0))
	_look.set_shader_parameter("radius", radius)
	_look.set_shader_parameter("opens", 0.05 if kind == Kind.ARMOR else 0.30)
	var size := radius * (1.05 if radius >= BIG else 1.25)  # мелкие крупнее своей зоны: иначе их не разглядеть
	if kind == Kind.POPCORN:
		size = radius * 1.05
		_life = CORN_LIFE
		_rest = CORN_REST
		for i in 12:
			_salt.append([Vector2.from_angle(randf() * TAU), randf_range(0.7, 1.35) * radius])
	elif kind == Kind.TAGS:
		size = maxf(radius * 0.86, 62.0)
		_life = TAG_LIFE
		_rest = TAG_REST
		for i in 22:
			var tone: Color = PAINTS[kind][2][i % 3]
			_paper.append([Vector2.from_angle(randf() * TAU), randf_range(0.35, 1.1) * radius, randf() * TAU, tone])
	elif kind == Kind.FIRE:
		size = radius * 1.25
		_life = FIRE_LIFE
		_rest = FIRE_REST
	_star = ColorRect.new()
	# Гриб стоит на полу, остальные взрывы — вокруг середины.
	_star.position = Vector2(-size, Ground.FEET - size * 1.62 if kind == Kind.FIRE else -size - 6.0)
	_star.size = Vector2(size, size) * 2.0
	_star.material = _look
	_star.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_star)
	var wave := GroundWave.new()
	wave.mode = GroundWave.Mode.SHOCK
	wave.radius = maxf(radius, reach)
	wave.color = edge.lerp(hot, 0.35)
	wave.life = 0.42
	wave.grow = 0.16
	add_child(wave)
	if kind == Kind.POPCORN:
		_floor = Ground.layer(self, _draw_landed)
	elif kind == Kind.FIRE:
		_floor = Ground.layer(self, _draw_burn)
	var count := 11 if radius >= BIG else 6
	for i in count:
		var way := Vector2.from_angle((i + randf()) * TAU / count)
		var paint: Color = PAINTS[kind][2][i % 3]
		var pace := (randf_range(0.6, 1.5) if kind == Kind.POPCORN else randf_range(0.9, 2.2)) * radius
		_bits.append(
			[
				way * radius * 0.2,
				way * pace,
				10.0,
				randf_range(170.0, 330.0),
				randf() * TAU,
				randf_range(-14.0, 14.0),
				randf_range(0.8, 1.3),
				paint
			]
		)
	var clouds := 8 if radius >= BIG else 5
	for i in clouds:
		_puffs.append(
			[
				Vector2.from_angle(-PI * (0.12 + 0.76 * (i + randf()) / 5.0)),
				randf_range(0.35, 0.75),
				randf_range(0.16, 0.30)
			]
		)
	_show_star()


func _process(delta: float) -> void:
	time += delta
	if time >= _rest:
		queue_free()
		return
	for bit: Array in _bits:
		if bit[2] <= 0.0 and bit[3] <= 0.0:
			continue
		bit[0] += bit[1] * delta
		bit[3] -= GRAVITY * delta
		bit[2] = maxf(bit[2] + bit[3] * delta, 0.0)
		bit[4] += bit[5] * delta
		if bit[2] <= 0.0 and kind in [Kind.POPCORN, Kind.TAGS] and bit[3] < -90.0:
			bit[3] *= -BOUNCE
			bit[1] *= 0.55
			bit[5] *= 0.5
	if int(time * FPS) == _shown:
		return
	_shown = int(time * FPS)
	_show_star()
	queue_redraw()
	if _floor != null:
		_floor.queue_redraw()


func _show_star() -> void:
	_star.visible = time < _life
	var steps: float = {Kind.POPCORN: 12.0, Kind.TAGS: 14.0, Kind.FIRE: 18.0}.get(kind, STEPS)
	_look.set_shader_parameter("k", floorf(time / _life * steps) / steps)


func _draw() -> void:
	if kind == Kind.POPCORN:
		_draw_steam()
		_draw_grains(self, false)
		return
	var fade := 1.0 - smoothstep(0.6, 1.0, time / _rest)
	if kind == Kind.TAGS:
		_draw_paper(fade)
	elif kind == Kind.FIRE:
		fade = 1.0 - smoothstep(0.9, 1.3, time)
	elif time > 0.10 and kind != Kind.ARMOR:  # бронежилет разлетается без дыма: под ним стоит герой
		_draw_smoke()
	for bit: Array in _bits:
		var spot := Vector2(bit[0].x, bit[0].y * Ground.SQUASH + Ground.FEET - bit[2] - 8.0)
		draw_set_transform(spot, bit[4], Vector2.ONE * bit[6])
		_draw_bit(bit[7], fade)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Пар над лопнувшим зерном и соль, которая летит веером.
func _draw_steam() -> void:
	var k := time / 0.62
	if k >= 1.0:
		return
	for i in _puffs.size():
		var puff: Array = _puffs[i]
		var size: float = puff[2] * radius * (0.55 + 0.75 * k)
		var spot: Vector2 = puff[0] * puff[1] * radius * 0.8 + Vector2(sin(time * 9.0 + i) * 5.0, -20.0 - 58.0 * k)
		_puff(spot, size, Color(1.0, 0.98, 0.94, 0.42 * (1.0 - k) * clampf(time / 0.12, 0.0, 1.0)))
	var flown := 1.0 - pow(1.0 - k, 3.0)
	for grain: Array in _salt:
		var spot: Vector2 = grain[0] * grain[1] * flown + Vector2(0.0, 46.0 * k * k)
		draw_rect(Rect2(spot, Vector2.ONE * 3.0), Color(1, 1, 1, 1.0 - k * k))


## Конфетти порхает вниз, два кассовых чека разматываются в стороны и опадают.
func _draw_paper(fade: float) -> void:
	var born := TAG_LIFE * 0.36  # пока наклейка цела, бумаге взяться неоткуда
	var age := time - born
	if age <= 0.0:
		return
	var flown := 1.0 - pow(1.0 - minf(age / 0.55, 1.0), 3.0)
	for bit: Array in _paper:
		var spot: Vector2 = (
			bit[0] * bit[1] * flown + Vector2(sin(age * 7.0 + bit[2]) * 9.0, -24.0 * flown + 62.0 * age * age)
		)
		draw_set_transform(spot, bit[2] + age * 5.0, Vector2(1.0, cos(age * 11.0 + bit[2])))
		draw_rect(Rect2(-4.5, -3.0, 9.0, 6.0), Color(INK, fade))
		draw_rect(Rect2(-3.0, -1.7, 6.0, 3.4), Color(bit[3], fade))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for side: float in [-1.0, 1.0]:
		_draw_receipt(side, age, flown, fade)


## Чек: лента по дуге, край рваный зубчиками, строчки — короткие штрихи.
func _draw_receipt(side: float, age: float, flown: float, fade: float) -> void:
	var count := 11
	var line := PackedVector2Array()
	for i in count:
		var k := float(i) / (count - 1)
		var out := side * radius * (0.16 + 0.86 * k * flown)
		var rise := -radius * 0.62 * sin(k * 2.5) * flown + 74.0 * age * age * (0.3 + k)
		line.append(Vector2(out, rise + 7.0 * sin(k * 8.0 - age * 9.0)))
	var left := PackedVector2Array()
	var right := PackedVector2Array()
	for i in count:
		var way := (line[mini(i + 1, count - 1)] - line[maxi(i - 1, 0)]).normalized().orthogonal()
		left.append(line[i] + way * 8.0)
		right.append(line[i] - way * 8.0)
	for i in count - 1:
		var piece := PackedVector2Array([left[i], left[i + 1], right[i + 1], right[i]])
		if Geometry2D.triangulate_polygon(piece).is_empty():
			continue
		draw_colored_polygon(piece, Color(PAPER, fade))
		var middle := (line[i] + line[i + 1]) / 2.0
		var aside := (left[i] - right[i]).normalized()
		draw_line(middle - aside * 4.5, middle + aside * (4.5 if i % 3 else 0.5), Color(INK, 0.65 * fade), 1.6)
	draw_polyline(left, Color(INK, fade), 2.4)
	draw_polyline(right, Color(INK, fade), 2.4)
	draw_line(left[count - 1], right[count - 1], Color(INK, fade), 2.4)


## Зёрна: пока летят — поверх фигур, упали — под ногами. canvas — слой, в который рисуют.
func _draw_grains(canvas: Node2D, landed: bool) -> void:
	var fade := 1.0 - smoothstep(0.82, 1.0, time / _rest)
	for bit: Array in _bits:
		if (bit[2] <= 0.0) != landed:
			continue
		var spot := Vector2(bit[0].x, bit[0].y * Ground.SQUASH + Ground.FEET - bit[2] - 6.0)
		if not landed:  # тень на полу: видно, что зерно в воздухе
			var under := Vector2(spot.x, spot.y + bit[2] + 6.0)
			canvas.draw_texture_rect(
				FxKit.disc_texture(), Rect2(under - Vector2(8, 4), Vector2(16, 8)), false, Color(INK, 0.35)
			)
		canvas.draw_set_transform(spot, bit[4], Vector2.ONE * bit[6])
		canvas.draw_texture_rect(FxKit.corn_texture(), Rect2(-13, -13, 26, 26), false, Color(bit[7], fade))
		canvas.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_landed(ground: Node2D) -> void:
	_draw_grains(ground, true)


## Облако дыма: сначала тушь всех клубов, потом краска всех — контур у них общий. К концу тает.
func _draw_smoke() -> void:
	var grown := 1.0 - pow(1.0 - minf(time / 0.4, 1.0), 2.0)
	var thin := 1.0 - smoothstep(0.25, 0.95, time / REST)
	for layer in 3:
		for puff: Array in _puffs:
			var size: float = puff[2] * radius * (0.5 + 0.7 * grown) * thin
			if size < 2.0:
				continue
			var spot: Vector2 = puff[0] * puff[1] * radius * (0.5 + 0.7 * grown) + Vector2(0.0, -26.0 * time / REST)
			match layer:
				0:
					_puff(spot, size + 3.0, INK)
				1:
					_puff(spot, size, Color("5b3f9a"))
				2:
					_puff(spot + Vector2(-0.16, -0.24) * size, size * 0.66, Color("8d70d8"))


func _puff(spot: Vector2, size: float, tint: Color) -> void:
	draw_texture_rect(FxKit.disc_texture(), Rect2(spot - Vector2.ONE * size, Vector2.ONE * size * 2.0), false, tint)


func _draw_bit(paint: Color, fade: float) -> void:
	var line := Color(INK, fade)
	var fill := Color(paint, fade)
	match kind:
		Kind.TAGS:
			_plate([Vector2(-9, -6), Vector2(4, -6), Vector2(10, 0), Vector2(4, 6), Vector2(-9, 6)], fill, line)
			draw_circle(Vector2(4, 0), 1.8, line)
		Kind.ARMOR:
			_plate([Vector2(-8, -5), Vector2(3, -9), Vector2(9, 2), Vector2(-2, 8)], fill, line)
		_:
			_plate([Vector2(-7, -4), Vector2(2, -7), Vector2(8, 0), Vector2(1, 6), Vector2(-6, 4)], fill, line)


func _plate(shape: PackedVector2Array, fill: Color, line: Color) -> void:
	draw_colored_polygon(shape, fill)
	var ring := shape.duplicate()
	ring.append(shape[0])
	draw_polyline(ring, line, 2.5)


## Подпалина: тёмная клякса с рваным краем. У гранаты край тлеет и гаснет, над ним искры.
func _draw_burn(ground: Node2D) -> void:
	Ground.lay(ground)
	var fade := (1.0 - smoothstep(0.62, 1.0, time / _rest)) * smoothstep(0.0, 0.1, time)
	var blot := PackedVector2Array()
	for i in 26:
		var a := i * TAU / 26.0
		var jag := 0.66 + 0.10 * sin(a * 3.0 + _bits[0][4]) + 0.07 * sin(a * 7.0 + 1.0) + 0.04 * sin(a * 12.0)
		blot.append(Vector2.from_angle(a) * radius * jag)
	ground.draw_colored_polygon(blot, Color(INK, 0.62 * fade))
	if kind != Kind.FIRE:
		return
	var glow := (1.0 - smoothstep(0.35, 0.85, time / _rest)) * smoothstep(0.15, 0.35, time)
	for i in 26:  # каждый кусок края тлеет сам по себе
		var heat := glow * (0.55 + 0.45 * sin(time * 9.0 + i * 1.7))
		if heat > 0.05:
			var edge := Color("ff5a1e").lerp(Color("ffd84a"), heat * heat)
			ground.draw_line(blot[i], blot[(i + 1) % 26], Color(edge, heat), 3.0 + 2.5 * heat)
	Ground.rise(ground)
	for i in 7:
		var k := fposmod(time * 0.8 + i * 0.37, 1.0)
		var spot := (
			blot[i * 3] * Vector2(Ground.WIDE, Ground.WIDE * Ground.SQUASH)
			+ Vector2(sin(k * 7.0 + i) * 5.0, Ground.FEET - 34.0 * k)
		)
		ground.draw_rect(Rect2(spot, Vector2.ONE * 3.0), Color("ffb42e", glow * (1.0 - k)))
