extends RefCounted
## Общие кисти эффектов боя: сложение цветов для вспышек и лучей, мягкое пятно света и разлёт искр.
## Текстура и материал создаются один раз: эффектов на экране сотни.

static var _glow: Texture2D
static var _add: CanvasItemMaterial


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
