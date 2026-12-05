shader_type canvas_item;

// Земля арены: два бесшовных квадрата, разложенные большими пятнами, лунный свет, стелющийся туман и свет героя.
// Ракурс как в Hades: плоскость земли повёрнута углом к зрителю и сжата по высоте, как у предметов на ней.
// Квадраты повторяются, а карта пятен во много раз крупнее их, поэтому глаз не видит повтора.

uniform sampler2D ground_a : filter_linear_mipmap, repeat_enable;
uniform sampler2D ground_b : filter_linear_mipmap, repeat_enable;
uniform sampler2D tufts : filter_linear_mipmap, repeat_enable;  // трава стоит прямо, а не лежит ромбами
uniform sampler2D noise : filter_linear, repeat_enable;
uniform vec2 hero = vec2(0.0);
uniform float flash = 0.0;  // молния
uniform vec3 moon : source_color = vec3(0.74, 0.86, 1.0);
uniform vec3 fog : source_color = vec3(0.26, 0.33, 0.52);

const float SQUASH = 0.6;  // синус наклона камеры в tools/blender/horror_set.py

varying vec2 place;

void vertex() {
	place = VERTEX;
}

void fragment() {
	vec3 wide = texture(noise, place / 2900.0).rgb;
	float ripple = texture(noise, place / 520.0).b;
	float paved = smoothstep(0.44, 0.50, wide.g + (ripple - 0.5) * 0.10);
	vec2 deep = vec2(place.x, place.y / SQUASH);
	vec2 floor_uv = vec2(deep.x + deep.y, deep.y - deep.x) * 0.7071 / 512.0;
	vec3 col = mix(texture(ground_a, floor_uv).rgb, texture(ground_b, floor_uv).rgb, paved);
	vec4 blade = texture(tufts, place / 512.0);
	col = mix(col, blade.rgb, blade.a * (1.0 - paved * 0.85));
	// Луна светит пятнами, между ними почти темно: у арены появляются места.
	float lit = smoothstep(0.38, 0.72, texture(noise, place / 1750.0 + 0.37).r);
	col *= mix(vec3(0.52, 0.47, 0.66), moon * 1.28, lit);
	float near = length((place - hero) * vec2(1.0, 1.35));
	col *= 1.0 + 0.5 * smoothstep(300.0, 20.0, near);
	col += col * moon * flash * 1.0;
	float haze = texture(noise, place / 900.0 + vec2(TIME * 0.010, TIME * 0.004)).r
		* texture(noise, place / 610.0 - vec2(TIME * 0.007, 0.0)).r;
	haze = smoothstep(0.16, 0.62, haze) * smoothstep(60.0, 260.0, near);
	col = mix(col, fog * (0.62 + flash * 0.4), haze * 0.55);
	COLOR = vec4(col, 1.0);
}
