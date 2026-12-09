shader_type canvas_item;
render_mode blend_add, unshaded;

// Волны на земле, набранные растром. mode: 0 — циферблат паузы, 1 — ударная волна, 2 — откат: стрелки бегут против
// часовой, 3 — «Фокус»: лепестки диафрагмы сходятся вокруг героя, 4 — свет вспышки: сектор или весь круг. UV — квадрат вокруг середины, 1 — край.

uniform int mode = 0;
uniform vec3 tint = vec3(1.0, 0.92, 0.35);
uniform float spread = 0.0; // докуда дошла волна, в долях радиуса
uniform float fade = 1.0;
uniform float turn = 0.0; // поворот стрелок, рад
uniform float aim = 0.0; // куда светит вспышка и половина её угла, рад
uniform float half_angle = 3.2;
uniform float radius = 200.0; // в единицах игры: шаг растра не зависит от размера волны

const float CELL = 7.0;
const float TAU_ = 6.2831853;

float line(float far, float half_width) {
	return 1.0 - smoothstep(half_width * 0.6, half_width, far);
}

float hand(vec2 p, float angle, float reach, float half_width) {
	vec2 way = vec2(sin(angle), -cos(angle));
	float along = dot(p, way);
	float aside = abs(dot(p, vec2(way.y, -way.x)));
	return line(aside, half_width * (1.3 - along / reach)) * step(0.02, along) * step(along, reach);
}

// Деления по кругу: big — каждое третье длиннее.
float ticks(vec2 p, float far, float rim) {
	float around = atan(p.x, -p.y) / TAU_ * 12.0;
	float number = floor(around + 0.5);
	float aside = abs(around - number) / 12.0 * TAU_ * far;
	float big = step(abs(mod(number, 3.0)), 0.1);
	return line(aside, mix(0.011, 0.020, big)) * step(mix(0.82, 0.74, big), rim) * step(rim, 0.94);
}

// Галочки по кругу смотрят против часовой.
float chevrons(vec2 p, float far, float rim, float count) {
	float place = (atan(p.y, p.x) + turn) / TAU_ * count;
	float at = fract(place) - 0.5;
	float bend = abs(rim - 0.80) * 2.6;
	return line(abs(at + 0.18 - bend), 0.11) * step(0.68, rim) * step(rim, 0.92);
}

// Диафрагма: шесть лепестков, каждый — прямая кромка, вместе они оставляют шестиугольное окно.
float blades(vec2 p, float open) {
	float edge = 0.0;
	for (int i = 0; i < 6; i++) {
		float a = float(i) * TAU_ / 6.0 + turn;
		vec2 out_way = vec2(cos(a), sin(a));
		float d = dot(p, out_way) - open;
		float along = dot(p, vec2(-out_way.y, out_way.x));
		edge = max(edge, line(abs(d), 0.016) * step(-open * 0.62, along) * step(along, 0.95));
	}
	return edge;
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float far = length(p);
	float inside = 1.0 - smoothstep(spread - 0.01, spread, far);
	float aside = abs(mod(atan(p.y, p.x) - aim + TAU_ * 1.5, TAU_) - TAU_ * 0.5);
	float width = mode == 1 ? 0.24 : 0.34;
	float front = smoothstep(spread - width, spread, far) * inside; // гребень волны
	if (mode == 4) {
		inside *= step(aside, half_angle);
		front = inside * (1.0 - 0.72 * far) * (1.0 - 0.6 * smoothstep(half_angle * 0.55, half_angle, aside));
	}
	vec2 cell = fract(mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) * p * radius / CELL) - 0.5;
	float dots = 1.0 - smoothstep(0.0, 0.16, length(cell) - 0.66 * sqrt(front));
	float rim = far / max(spread, 0.01);
	float ink = line(abs(far - spread + 0.014), 0.024);
	if (mode == 0) {
		ink += 0.6 * line(abs(far - 0.52 * spread), 0.009) + 0.9 * ticks(p, far, rim);
		ink += 0.9 * (hand(p, turn, 0.68 * spread, 0.026) + hand(p, turn * 0.083 + 2.2, 0.44 * spread, 0.034));
	} else if (mode == 1) {
		ink += 0.7 * line(abs(far - 0.80 * spread), 0.012);
	} else if (mode == 2) {
		ink += 0.9 * chevrons(p, far, rim, 10.0) + 0.5 * line(abs(far - 0.60 * spread), 0.010);
	} else if (mode == 4) {
		ink = inside * line(abs(far - spread + 0.014), 0.014) * 0.7;
	} else {
		ink = 0.8 * line(abs(far - spread + 0.014), 0.016) + inside * blades(p, 0.50 * spread) + 0.7 * ticks(p, far, rim);
		front *= 0.7;
	}
	ink = clamp(ink, 0.0, 1.0);
	vec3 light = tint * (front * 0.20 + dots * front * 0.55) + mix(tint, vec3(1.0), 0.55) * ink;
	COLOR = vec4(light * fade, 1.0);
}
