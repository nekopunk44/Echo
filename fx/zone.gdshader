shader_type canvas_item;
render_mode unshaded;

// Разметка опасного места на полу. mode 0 — граната: полосатая кайма бежит по кругу, внутри растр густеет к взрыву;
// 1 — сканер: сетка, перекрестие и бегущий луч развёртки. t — сколько времени прошло, от 0 до 1. UV — квадрат, 1 — край.

uniform int mode = 0;
uniform vec3 tint = vec3(1.0, 0.18, 0.53);
uniform float t = 0.0;
uniform float radius = 70.0;

const vec3 INK = vec3(0.071, 0.039, 0.149);
const float TAU_ = 6.2831853;

float line(float far, float half_width) {
	return 1.0 - smoothstep(half_width * 0.6, half_width, far);
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float far = length(p);
	float angle = atan(p.y, p.x) / TAU_;
	vec2 cell = fract(mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) * p * radius / 6.0) - 0.5;
	float dots = length(cell) * 1.42;
	float hurry = 0.5 + 0.5 * sin(t * t * 60.0); // мигает всё чаще
	vec3 paint = tint;
	float cover = 0.0;
	if (mode == 0) {
		float filled = step(far, t * 0.84);
		float dense = mix(0.16, 0.34 + 0.34 * t, filled) + 0.10 * hurry * t;
		cover = step(dots, dense * 1.5) * 0.85 * step(far, 0.86);
		paint = mix(tint, vec3(1.0, 0.85, 0.25), step(abs(far - t * 0.84), 0.030));
		cover = max(cover, step(abs(far - t * 0.84), 0.030));
		float band = step(0.86, far) * step(far, 0.985);
		float stripe = step(0.5, fract(angle * 20.0 + far * 2.2 + t * 1.6));
		paint = mix(paint, mix(INK, mix(vec3(1.0, 0.80, 0.12), tint, hurry * t * 0.7), stripe), band);
		cover = max(cover, band * 0.95);
		float rim = max(line(abs(far - 0.985), 0.022), line(abs(far - 0.86), 0.018));
		paint = mix(paint, INK, rim);
		cover = max(cover, rim);
	} else {
		vec2 grid = abs(fract(p * 3.5 + 0.5) - 0.5);
		float mesh = max(line(grid.x, 0.055), line(grid.y, 0.055)) * 0.42;
		float cross_ = max(line(abs(p.x), 0.022), line(abs(p.y), 0.022)) * step(0.16, far);
		float focus = mix(0.92, 0.16, t); // кольцо сжимается к середине: сколько осталось до удара
		float rings = max(line(abs(far - 0.96), 0.030), line(abs(far - focus), 0.036));
		float sweep = fract(angle - t * 3.0);
		float trail = smoothstep(0.72, 1.0, sweep) * step(dots, sweep * 1.25 - 0.25);
		float corners = line(abs(far - 0.80), 0.045) * step(0.40, abs(fract(angle * 4.0) - 0.5));
		cover = clamp(max(max(mesh, cross_ * 0.9), max(max(rings, corners), trail * 0.7)), 0.0, 1.0);
		cover = max(cover, step(dots, 0.30 * t * hurry + 0.12) * 0.6) * step(far, 0.99);
		paint = mix(tint, vec3(1.0), 0.55 * max(rings, cross_ * 0.7) + 0.3 * hurry * t);
	}
	COLOR = vec4(paint, cover * smoothstep(0.0, 0.06, t));
}
