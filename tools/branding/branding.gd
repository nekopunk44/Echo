extends Node
## Иконка и заставка ECHO, нарисованные самой игрой: те же шрифты и цвета, что в меню.
## Запуск (нужен настоящий рендер, без --headless): godot --path . res://tools/branding/branding.tscn
## Пишет assets/branding/: icon.png (1024, иконка проекта и запасная для Android), icon_foreground.png
## и icon_background.png (432, слои адаптивной иконки Android), splash.png (1080×2340, заставка при запуске).

const Art := preload("res://core/art.gd")
const FxKit := preload("res://fx/fx_kit.gd")
const Logo := preload("res://fx/logo_art.gd")

const OUT_DIR := "res://assets/branding/"
const NIGHT := Color("0b0416")
const DEEP := Color("2a0f4a")


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_DIR))
	await _render("icon.png", Vector2i(1024, 1024), _draw_icon, false)
	await _render("icon_foreground.png", Vector2i(432, 432), _draw_foreground, true)
	await _render("icon_background.png", Vector2i(432, 432), _draw_background, false)
	await _render("splash.png", Vector2i(1080, 2340), _draw_splash, false)
	get_tree().quit(0)


## Отрисовать painter в отдельное окно-картинку размера size и сохранить PNG.
func _render(file: String, size: Vector2i, painter: Callable, transparent: bool) -> void:
	var viewport := SubViewport.new()
	viewport.size = size
	viewport.transparent_bg = transparent
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(viewport)
	var canvas := Control.new()
	canvas.size = Vector2(size)
	canvas.draw.connect(painter.bind(canvas))
	viewport.add_child(canvas)
	for i in 3:
		await RenderingServer.frame_post_draw
	var path := ProjectSettings.globalize_path(OUT_DIR + file)
	viewport.get_texture().get_image().save_png(path)
	print("branding: ", path)
	viewport.queue_free()


# ---------- слои ----------


## Фон: тёмно-фиолетовый с розовым свечением снизу и синтвейв-сеткой пола, как у неоновых афиш.
func _draw_background(ci: Control) -> void:
	var s := ci.size
	ci.draw_rect(Rect2(Vector2.ZERO, s), NIGHT)
	FxKit.glow(ci, s * Vector2(0.5, 0.42), s.x * 0.75, Color(DEEP, 1.0))
	FxKit.glow(ci, s * Vector2(0.5, 0.78), s.x * 0.55, Color(Art.PINK, 0.35))
	var horizon := s.y * 0.66
	ci.draw_line(Vector2(0, horizon), Vector2(s.x, horizon), Color(Art.PINK, 0.8), s.x * 0.006)
	for i in range(-8, 9):  # лучи сетки сходятся к центру горизонта
		var x0 := s.x / 2.0 + i * s.x * 0.04
		var x1 := s.x / 2.0 + i * s.x * 0.22
		ci.draw_line(Vector2(x0, horizon), Vector2(x1, s.y), Color(Art.PINK, 0.35), s.x * 0.004)
	for k in 6:  # поперечные линии сгущаются к горизонту
		var y := horizon + (s.y - horizon) * pow(float(k + 1) / 6.0, 1.8)
		ci.draw_line(Vector2(0, y), Vector2(s.x, y), Color(Art.PINK, 0.3), s.x * 0.004)
	for y in range(0, int(s.y), maxi(2, int(s.y / 200))):  # строки развёртки
		ci.draw_line(Vector2(0, y), Vector2(s.x, y), Color(0, 0, 0, 0.18), 1.0)


## Передний план: кассета ECHO с цветными краями. Помещается в безопасный круг адаптивной иконки (66%).
func _draw_foreground(ci: Control) -> void:
	Logo.cassette(ci, ci.size / 2.0, ci.size.x * 0.56)


func _draw_icon(ci: Control) -> void:
	_draw_background(ci)
	Logo.cassette(ci, ci.size / 2.0 + Vector2(0, -ci.size.y * 0.02), ci.size.x * 0.74)


## Заставка: ночь, кассета и логотип ECHO с цветными копиями. Края — цвета фона заставки,
## поэтому на экране любой высоты стыка нет.
func _draw_splash(ci: Control) -> void:
	var s := ci.size
	ci.draw_rect(Rect2(Vector2.ZERO, s), NIGHT)
	FxKit.glow(ci, Vector2(s.x / 2.0, s.y * 0.45), s.x * 0.8, Color(DEEP, 0.9))
	FxKit.glow(ci, Vector2(s.x / 2.0, s.y * 0.45), s.x * 0.45, Color(Art.PINK, 0.12))
	Logo.cassette(ci, Vector2(s.x / 2.0, s.y * 0.38), s.x * 0.5)
	var font: Font = Art.OSD_FONT
	var size_px := 150
	var w := font.get_string_size("ECHO", HORIZONTAL_ALIGNMENT_LEFT, -1, size_px).x
	var base := Vector2((s.x - w) / 2.0, s.y * 0.56)
	ci.draw_string(font, base + Vector2(-9, 0), "ECHO", HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, Color(Art.CYAN, 0.9))
	ci.draw_string(font, base + Vector2(9, 0), "ECHO", HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, Color(Art.PINK, 0.9))
	ci.draw_string(font, base, "ECHO", HORIZONTAL_ALIGNMENT_LEFT, -1, size_px, Art.WHITE)
	for y in range(0, int(s.y), 4):
		ci.draw_line(Vector2(0, y), Vector2(s.x, y), Color(0, 0, 0, 0.16), 1.0)
