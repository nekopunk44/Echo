extends RefCounted
## Общие кисти эффектов боя: сложение цветов для вспышек и лучей, мягкое пятно света и разлёт искр.
## Текстура и материал создаются один раз: эффектов на экране сотни.

static var _glow: Texture2D
static var _add: CanvasItemMaterial
static var _disc: Texture2D
static var _corn: Texture2D
static var _star: Texture2D


## Сложение цветов: вспышка светится поверх арены, а не закрашивает её; на тёмном полу это читается как свет.
static func additive() -> CanvasItemMaterial:
	if _add == null:
		_add = CanvasItemMaterial.new()
		_add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return _add


## Мягкое круглое пятно: яркое в центре, к краю сходит на нет.
static func glow_texture() -> Texture2D:
	if _glow == null:
		var gradient := Gradient.new()
		gradient.offsets = PackedFloat32Array([0.0, 0.3, 1.0])
		gradient.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.45), Color(1, 1, 1, 0)])
		var tex := GradientTexture2D.new()
		tex.gradient = gradient
		tex.fill = GradientTexture2D.FILL_RADIAL
		tex.fill_from = Vector2(0.5, 0.5)
		tex.fill_to = Vector2(1.0, 0.5)
		tex.width = 128
		tex.height = 128
		_glow = tex
	return _glow


## Ровный кружок с гладким краем. Красится цветом при рисовании: draw_circle на десятках клубов дыма слишком дорог.
static func disc_texture() -> Texture2D:
	if _disc == null:
		_disc = _blob([Vector3(24.0, 24.0, 23.0)], 0.0)
	return _disc


## Зерно попкорна: три дольки в общей туши.
static func corn_texture() -> Texture2D:
	if _corn == null:
		_corn = _blob([Vector3(16.0, 27.0, 11.0), Vector3(32.0, 28.0, 11.0), Vector3(24.0, 17.0, 13.0)], 5.0)
	return _corn


## Пятиконечная звёздочка в туши: кружат над головой ослеплённого.
static func star_texture() -> Texture2D:
	if _star == null:
		var shapes: Array[PackedVector2Array] = [PackedVector2Array(), PackedVector2Array()]
		for i in 10:
			var way := Vector2.from_angle(i * TAU / 10.0 - PI / 2.0)
			shapes[0].append(Vector2(24, 25) + way * (23.5 if i % 2 == 0 else 14.0))
			shapes[1].append(Vector2(24, 25) + way * (15.5 if i % 2 == 0 else 7.5))
		var image := Image.create_empty(48, 48, false, Image.FORMAT_RGBA8)
		for y in 48:
			for x in 48:
				var cover := [0.0, 0.0]  # доля точки под тушью и под краской: четыре пробы на точку
				for probe in 4:
					var spot := Vector2(x + 0.25 + 0.5 * (probe % 2), y + 0.25 + 0.5 * floorf(probe / 2.0))
					for i in 2:
						cover[i] += 0.25 if Geometry2D.is_point_in_polygon(spot, shapes[i]) else 0.0
				image.set_pixel(x, y, Color(Color("120a26").lerp(Color.WHITE, cover[1]), cover[0]))
		_star = ImageTexture.create_from_image(image)
	return _star


## Картинка 48x48 из слитых кругов (x, y, радиус); ink — толщина туши внутри края. Рисуется один раз за игру.
static func _blob(circles: Array, ink: float) -> Texture2D:
	var image := Image.create_empty(48, 48, false, Image.FORMAT_RGBA8)
	for y in 48:
		for x in 48:
			var deep := -INF  # насколько точка внутри
			for circle: Vector3 in circles:
				deep = maxf(deep, circle.z - Vector2(x + 0.5 - circle.x, y + 0.5 - circle.y).length())
			var tint := (
				Color.WHITE if ink == 0.0 else Color("120a26").lerp(Color.WHITE, clampf(deep - ink + 0.5, 0.0, 1.0))
			)
			image.set_pixel(x, y, Color(tint, clampf(deep + 0.5, 0.0, 1.0)))
	return ImageTexture.create_from_image(image)


static func glow(ci: CanvasItem, center: Vector2, radius: float, color: Color) -> void:
	ci.draw_texture_rect(glow_texture(), Rect2(center - Vector2.ONE * radius, Vector2.ONE * radius * 2.0), false, color)


## Случайные направления и дальности для разлёта искр: считаются один раз при создании эффекта.
static func spray(count: int, reach_min: float, reach_max: float) -> Array:
	var dirs := PackedVector2Array()
	var reach := PackedFloat32Array()
	for i in count:
		dirs.append(Vector2.from_angle(randf() * TAU))
		reach.append(randf_range(reach_min, reach_max))
	return [dirs, reach]


## Искры-штрихи из центра: летят быстро и тормозят, хвост короче головы. k — прогресс 0..1.
static func streaks(ci: CanvasItem, spray_data: Array, k: float, color: Color, width: float) -> void:
	var dirs: PackedVector2Array = spray_data[0]
	var reach: PackedFloat32Array = spray_data[1]
	var travel := 1.0 - pow(1.0 - k, 3.0)
	for i in dirs.size():
		var head := dirs[i] * reach[i] * travel
		var tail := dirs[i] * reach[i] * travel * 0.5
		ci.draw_line(tail, head, Color(color, 1.0 - k), width * (1.0 - k) + 1.0)
