shader_type canvas_item;
render_mode blend_add;

// Живой огонь: у каждого пятна своё дрожание, фаза берётся из его цвета (зелёный канал чуть сдвинут).

varying flat vec4 lamp;

void vertex() {
	lamp = COLOR;
}

void fragment() {
	float seed = fract(lamp.g * 977.0) * 6.28;
	float flame = 0.86 + 0.09 * sin(TIME * 7.3 + seed) + 0.05 * sin(TIME * 17.1 + seed * 2.0);
	COLOR = vec4(lamp.rgb, lamp.a * texture(TEXTURE, UV).a * flame);
}
