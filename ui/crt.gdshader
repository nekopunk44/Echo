shader_type canvas_item;

// Экран телевизора в видеопрокате: выпуклое стекло, трейлер из листа 6 на 6 кадров или афиша, снег, строки развёртки.
// Что показывать, решает shelf_tv.gd.

uniform sampler2D film : source_color, filter_linear, hint_default_black;
uniform sampler2D poster : source_color, filter_linear, hint_default_black;
uniform int frame = 0;
uniform float still : hint_range(0.0, 1.0) = 0.0; // 0 — трейлер, 1 — афиша
uniform float pan : hint_range(0.0, 1.0) = 0.0; // какая часть афиши видна: сверху вниз
uniform float window = 0.385; // высота видимой части афиши: у экрана и афиши разные пропорции
uniform float snow : hint_range(0.0, 1.0) = 0.0;
uniform float flash : hint_range(0.0, 1.0) = 0.0;
uniform vec2 shift = vec2(0.0); // рывок картинки: тряска на пульте настроек
uniform vec4 tint : source_color = vec4(1.0);

const float COLUMNS = 6.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

vec3 picture(vec2 uv) {
	uv = clamp(uv, vec2(0.004), vec2(0.996));
	vec2 cell = vec2(float(frame % 6), float(frame / 6));
	vec3 moving = texture(film, (cell + uv) / COLUMNS).rgb;
	vec3 card = texture(poster, vec2(uv.x, pan * (1.0 - window) + uv.y * window)).rgb;
	return mix(moving, card, still);
}

void fragment() {
	vec2 c = UV * 2.0 - 1.0;
	c *= 1.0 + 0.055 * c.yx * c.yx; // стекло выпуклое
	vec2 uv = c * 0.5 + 0.5;
	vec2 corner = abs(c) - vec2(0.90, 0.86);
	float inside = 1.0 - smoothstep(0.085, 0.125, length(max(corner, 0.0) * vec2(1.0, 0.8)));

	float beat = floor(TIME * 14.0);
	float row = floor(uv.y * 74.0);
	// Строки дёргаются вместе со снегом, а полоса сбоя всё время ползёт вверх.
	float tear = (hash(vec2(row, beat)) - 0.5) * snow * 0.16;
	float roll = smoothstep(0.07, 0.0, abs(fract(uv.y + TIME * 0.23) - 0.5));
	uv.x += tear + roll * 0.010 * sin(TIME * 40.0);
	uv += shift;
	float apart = 0.0035 + 0.010 * snow;
	vec3 color = vec3(picture(uv + vec2(apart, 0.0)).r, picture(uv).g, picture(uv - vec2(apart, 0.0)).b);

	float grain = hash(floor(uv * vec2(166.0, 111.0)) + vec2(beat, beat * 1.7));
	color = mix(color, vec3(grain * 0.85) * mix(vec3(1.0), tint.rgb, 0.30), smoothstep(0.0, 0.9, snow));
	color += (grain - 0.5) * 0.07 + roll * 0.10;
	color *= 0.86 + 0.14 * sin(uv.y * 74.0 * 6.28318);
	color *= 1.12 - 0.42 * dot(c, c) * 0.5; // углы кинескопа темнее
	color += tint.rgb * flash;
	// Отсвет окна на стекле.
	float shine = smoothstep(0.03, 0.0, abs(UV.x * 0.9 + UV.y * 0.35 - 0.34) - 0.05) * smoothstep(0.62, 0.05, UV.y);
	color += shine * 0.075;
	COLOR = vec4(max(color, vec3(0.012, 0.006, 0.03)), inside);
}
