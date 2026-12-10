shader_type canvas_item;

// Портал в фильм: рисованная воронка с горящим краем. Лежит на весь экран, чтобы в конце проглотить его целиком.
// Цвета — по фильму (portal_drag.gd); четыре четверти красятся отдельно: случайный фильм переливается всеми жанрами.

uniform vec2 centre = vec2(214.0, 856.0);
uniform float radius = 180.0;
uniform float squash = 0.46;
uniform vec3 deep[4];
uniform vec3 middle[4];
uniform vec3 bright[4];
uniform float clock = 0.0;  // время портала: на паузе Кронида стоит, на отмотке идёт назад
uniform float hollow = 0.0;  // дыра посередине: через неё открывается арена, в долях радиуса

varying vec2 at;

void vertex() {
	at = VERTEX;
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec2 p = (at - centre) / vec2(radius, radius * squash);
	float far = length(p);
	float turn = atan(p.y, p.x);
	int part = int(mod(floor((turn / TAU + clock * 0.22) * 4.0), 4.0));
	vec3 low = deep[part];
	vec3 mid = middle[part];
	vec3 top = bright[part];
	// Край живой: языки, которые бегут по кругу.
	float edge = 1.0 + 0.035 * sin(turn * 9.0 + clock * 8.0) + 0.025 * sin(turn * 17.0 - clock * 11.0);
	// Воронка: рукава закручиваются вглубь, между ними растр.
	float depth = 1.0 / (far + 0.16);
	float arms = sin(turn * 5.0 + depth * 2.6 + clock * 7.0);
	vec2 grid = vec2(at.x + at.y, at.y - at.x) / 9.0 / 1.414;
	float dots = length(fract(grid) - 0.5) * 1.42;
	vec3 color = mix(low, mid, smoothstep(dots * 0.8 - 0.1, dots * 0.8 + 0.1, arms * 0.5 + far * 0.55 - 0.05));
	color = mix(color, top, smoothstep(0.86, 0.90, arms) * smoothstep(0.12, 0.45, far));
	color = mix(low * 0.35, color, smoothstep(0.04, 0.42, far));
	float rim = smoothstep(edge - 0.13, edge - 0.09, far);
	color = mix(color, top, rim);
	color = mix(color, vec3(1.0), smoothstep(edge - 0.06, edge - 0.04, far) * 0.8);
	float inside = 1.0 - smoothstep(edge - 0.012, edge, far);
	float ink = 1.0 - smoothstep(edge + 0.030, edge + 0.045, far);
	vec3 painted = mix(vec3(0.07, 0.03, 0.14), color, inside);
	float glow = exp(-max(far - edge, 0.0) * 3.6) * 0.62;
	COLOR = ink > 0.0 ? vec4(mix(top, painted, ink), mix(glow, 1.0, ink)) : vec4(top, glow);
	if (hollow > 0.0) {
		float left = far - hollow * (1.0 + 0.03 * sin(turn * 9.0 + clock * 8.0));
		COLOR.rgb = mix(vec3(1.0), COLOR.rgb, smoothstep(0.0, 0.05, left));
		COLOR.a *= smoothstep(-0.004, 0.004, left);
	}
}
