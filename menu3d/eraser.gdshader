shader_type spatial;
render_mode unshaded, blend_mul, depth_draw_always, shadows_disabled;

// Ластик живого слоя: неподвижный предмет уже есть на картинке комнаты, но он стоит перед живым и должен его
// закрывать. Умножение на ноль стирает живое вместе с прозрачностью, и сквозь слой видна картинка.

void fragment() {
	ALBEDO = vec3(0.0);
	ALPHA = 0.0;
}
