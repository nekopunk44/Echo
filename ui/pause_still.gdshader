shader_type canvas_item;

// Стоп-кадр на экране паузы: бой замирает, как плёнка на паузе, — картинка чуть выцвела, по ней дрожат две полосы
// помех. Сила помех — из настроек игрока (strength), power — насколько пауза уже наступила.

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform float power : hint_range(0.0, 1.0) = 0.0;
uniform float strength : hint_range(0.0, 1.0) = 1.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	float beat = floor(TIME * 18.0);
	float row = floor(UV.y * 420.0);
	float wave = 0.004 * sin(TIME * 2.1);
	// Одна полоса у верха кадра, вторая пониже, обе чуть гуляют.
	float band = smoothstep(0.030, 0.0, abs(UV.y - 0.155 - wave)) + 0.8 * smoothstep(0.018, 0.0, abs(UV.y - 0.365 + wave * 2.0));
	float torn = (hash(vec2(row, beat)) - 0.5) * band * 0.10 * strength;
	vec2 uv = SCREEN_UV + vec2(torn, 0.0) * power;
	float apart = 0.0022 * power * strength;
	vec3 color = vec3(
		texture(screen_tex, uv + vec2(apart, 0.0)).r,
		texture(screen_tex, uv).g,
		texture(screen_tex, uv - vec2(apart, 0.0)).b
	);
	float grey = dot(color, vec3(0.299, 0.587, 0.114));
	vec3 still = mix(color, vec3(grey) * vec3(0.86, 0.88, 1.18), 0.32);
	still *= mix(0.82, 0.22, smoothstep(0.35, 0.80, UV.y)); // книзу темнее: там аппарат
	still *= 0.90 + 0.10 * step(0.5, fract(UV.y * 210.0));
	float fleck = step(1.0 - 0.34 * band, hash(vec2(floor(UV.x * 90.0) + beat * 3.0, row)));
	still += fleck * band * 0.55 * strength;
	COLOR = vec4(mix(color, still, power), 1.0);
}
