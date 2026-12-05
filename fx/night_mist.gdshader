shader_type canvas_item;

// Туман поверх боя: тонкий, рвётся вокруг героя, чтобы не прятать врагов.

uniform sampler2D noise : filter_linear, repeat_enable;
uniform vec2 hero = vec2(0.0);
uniform vec4 tint : source_color = vec4(0.56, 0.62, 0.95, 0.20);

varying vec2 place;

void vertex() {
	place = VERTEX;
}

void fragment() {
	float haze = texture(noise, place / 1150.0 + vec2(TIME * 0.016, TIME * 0.006)).r
		* texture(noise, place / 760.0 + vec2(TIME * -0.011, 0.31)).r;
	COLOR = vec4(tint.rgb, tint.a * smoothstep(0.22, 0.70, haze) * smoothstep(110.0, 330.0, length(place - hero)));
}
