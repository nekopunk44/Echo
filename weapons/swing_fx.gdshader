shader_type canvas_item;
render_mode unshaded;

// След биты: мазок кисти по дуге. Впереди острый кончик, сзади мазок распадается на полосы. Белый, по внешнему краю —
// цвет колец на бите. Углы — на земле, в радианах; UV — квадрат вокруг бьющего, 1 — конец биты.

uniform vec3 tint = vec3(0.09, 0.83, 0.91);
uniform vec3 core = vec3(1.0);
uniform float from = 0.0; // откуда бита пошла
uniform float side = 1.0; // 1 — по часовой стрелке
uniform float head = 1.0; // докуда дошла и откуда след уже растаял, рад от from
uniform float tail = 0.0;
uniform float radius = 110.0;
uniform float thick = 1.0;
uniform float worn = 0.0; // к концу мазок редеет

const vec3 INK = vec3(0.071, 0.039, 0.149);
const float TAU_ = 6.2831853;

float hash(float x) {
	return fract(sin(x * 127.1 + 311.7) * 43758.5453);
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0 * 1.12;
	float far = length(p);
	float turn = mod(side * (atan(p.y, p.x) - from), TAU_);
	turn -= TAU_ * step(TAU_ * 0.75, turn);
	float u = (turn - tail) / max(head - tail, 0.001);
	float wide = min(0.66 * thick, 0.86) * pow(clamp(u, 0.0, 1.0), 0.70) * pow(clamp((1.0 - u) / 0.42, 0.0, 1.0), 0.62); // полумесяц: толще всего ближе к бите
	float outer = 1.0 - 0.05 * (1.0 - u) - 0.10 * smoothstep(0.75, 1.0, u); // кончик заворачивает внутрь
	float inner = outer - wide;
	float place = (far - inner) / max(wide, 0.001); // 0 — внутренний край, 1 — внешний
	float lane = floor(far * 15.0);
	float starts = hash(lane) * 0.50 + worn * hash(lane + 9.0) * 0.9; // каждая полоска кончается по-своему
	float ragged = step(starts, u + 0.03 * sin(far * 90.0));
	float inside = step(0.0, u) * step(u, 1.0) * step(inner, far) * step(far, outer) * ragged;
	float line = 0.030;
	float edge = step(far - inner, line * 0.8) + step(outer - far, line) + step(u - starts, 0.022 / max(head - tail, 0.2));
	vec2 cell = fract(mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) * p * radius / 5.0) - 0.5;
	float dots = length(cell) * 1.42;
	vec3 paint = mix(core, tint, step(dots, (place - 0.52) * 3.4));
	paint = mix(paint, tint * 0.72, step(dots, (0.62 - u) * 1.6) * step(0.45, place));
	paint = mix(paint, INK, clamp(edge, 0.0, 1.0));
	COLOR = vec4(paint, inside);
}
