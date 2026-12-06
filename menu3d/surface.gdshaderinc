// Рисованные поверхности комнат меню: доски, штукатурка, кирпич, плитка, металл, ткань, картон, краска.
// Всё считается в координатах предмета, без картинок. Подключают surface_baked.gdshader (съёмка комнат, со всеми
// подробностями) и surface_live.gdshader (движущиеся предметы на телефоне: без трещин и рельефа).

uniform vec4 tint : source_color = vec4(0.5, 0.5, 0.5, 1.0);
uniform float rough = 0.85;
uniform float metal = 0.0;
uniform int kind = 0;  // номер поверхности, порядок как в menu3d/surfaces.gd
uniform int grain_axis = 0;  // вдоль какой оси волокна и царапины
uniform float seed = 0.0;

varying vec3 spot;  // точка предмета в метрах
varying vec3 room_pos;

const int PAINT = 0;
const int WOOD = 1;
const int PLASTER = 2;
const int PANEL = 3;
const int TILE = 4;
const int STONE = 5;
const int METAL = 6;
const int CLOTH = 7;
const int CARD = 8;

float hash31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

float noise3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(mix(hash31(i), hash31(i + vec3(1, 0, 0)), f.x), mix(hash31(i + vec3(0, 1, 0)), hash31(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash31(i + vec3(0, 0, 1)), hash31(i + vec3(1, 0, 1)), f.x), mix(hash31(i + vec3(0, 1, 1)), hash31(i + vec3(1, 1, 1)), f.x), f.y),
		f.z);
}

float fbm(vec3 p) {
#ifdef LIVE
	return noise3(p) * 0.65 + noise3(p * 2.1 + 7.7) * 0.35;
#else
	return noise3(p) * 0.5 + noise3(p * 2.03 + 7.7) * 0.27 + noise3(p * 4.1 + 3.1) * 0.15 + noise3(p * 8.3 + 1.9) * 0.08;
#endif
}

vec3 along(vec3 p, float squeeze) {
	if (grain_axis == 0) {
		p.x *= squeeze;
	} else if (grain_axis == 1) {
		p.y *= squeeze;
	} else {
		p.z *= squeeze;
	}
	return p;
}

// Шов через каждые step метров: 1 — чисто, 0 — шов.
float seam(float x, float step_m, float width) {
	float d = abs(fract(x / step_m + 0.5) - 0.5) * step_m;
	return smoothstep(width * 0.35, width, d);
}

#ifndef LIVE
// Расстояние до границы ячеек: трещины.
float cell_edge(vec3 p) {
	vec3 base = floor(p);
	vec3 f = fract(p);
	float first = 9.0;
	float second = 9.0;
	for (int z = -1; z <= 1; z++) {
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				vec3 cell = vec3(float(x), float(y), float(z));
				vec3 at = cell + vec3(hash31(base + cell), hash31(base + cell + 17.3), hash31(base + cell + 41.9)) - f;
				float d = dot(at, at);
				if (d < first) {
					second = first;
					first = d;
				} else {
					second = min(second, d);
				}
			}
		}
	}
	return sqrt(second) - sqrt(first);
}

float cracks(vec3 p, float size, float rarity) {
	vec3 bent = p * size + (fbm(p * 3.0) - 0.5) * 1.1;
	float line = smoothstep(0.012, 0.045, cell_edge(bent));
	return max(line, smoothstep(rarity, rarity + 0.06, 1.0 - noise3(p * 1.3 + 5.0)));
}
#endif

// Рисунок: 1 — чистый цвет, меньше — темнее.
float drawing(vec3 p) {
	if (kind == WOOD) {
		float grain = fbm(along(p, 0.07) * 21.0 + noise3(p * 2.0) * 1.3);
		return smoothstep(0.28, 0.46, grain) * mix(0.72, 1.0, smoothstep(0.62, 0.5, grain));
	}
	if (kind == PANEL) {
		vec3 up = vec3(p.x, p.y * 0.06, p.z);
		float grain = smoothstep(0.30, 0.47, fbm(up * 19.0));
		return grain * seam(room_pos.x, 0.42, 0.022) * seam(room_pos.z, 0.42, 0.022);
	}
	if (kind == METAL) {
		float scratch = smoothstep(0.24, 0.36, noise3(along(p, 0.05) * 60.0));
		return mix(0.6, 1.0, scratch) * smoothstep(0.24, 0.34, fbm(p * 9.0));
	}
	if (kind == CLOTH) {
		float weave = 0.72 + 0.28 * sin(p.x * 210.0) * sin((p.y + p.z) * 210.0);
		return weave * smoothstep(0.22, 0.52, fbm(p * vec3(5.0, 2.0, 5.0)));
	}
	if (kind == CARD) {
		return mix(0.72, 1.0, smoothstep(0.3, 0.55, fbm(vec3(p.x * 9.0, p.y * 60.0, p.z * 9.0)))) * smoothstep(0.2, 0.42, fbm(p * 5.0));
	}
#ifndef LIVE
	if (kind == PLASTER) {
		// Подтёки от потолка и редкие трещины.
		float drip = smoothstep(0.30, 0.50, fbm(vec3(p.x * 6.0, p.y * 0.5, p.z * 6.0)));
		return mix(0.70, 1.0, drip) * mix(0.35, 1.0, cracks(p, 0.9, 0.62)) * mix(0.8, 1.0, smoothstep(0.3, 0.45, fbm(p * 14.0)));
	}
	if (kind == STONE) {
		return cracks(p, 2.3, 0.50) * smoothstep(0.24, 0.40, fbm(p * 12.0));
	}
	if (kind == TILE) {
		return mix(0.45, 1.0, cracks(p, 1.5, 0.40)) * mix(0.72, 1.0, smoothstep(0.26, 0.44, fbm(p * vec3(8.0, 8.0, 3.0))));
	}
#endif
	return smoothstep(0.20, 0.27, fbm(p * 7.0)) * mix(0.7, 1.0, smoothstep(0.22, 0.42, fbm(vec3(p.x, p.y * 0.12, p.z) * 14.0)));
}

float drawing_depth() {
	return kind == PAINT ? 0.34 : (kind == METAL ? 0.34 : (kind == PLASTER ? 0.40 : (kind == CLOTH ? 0.40 : 0.56)));
}

vec3 painted(vec3 p, float lines, float worn) {
	vec3 base = tint.rgb * 1.22;  // рисунок только темнит: без запаса комната потеряла бы свет
	// Тени уходят в лиловый, как у героев; тёмное пятно не чёрное, светлое не белое.
	vec3 dark = base * vec3(0.27, 0.23, 0.38);
	vec3 pale = min(base * 1.6 + 0.03, vec3(1.0));
	float blot = fbm(p * 1.7 + seed);
	vec3 col = mix(base, dark, smoothstep(0.46, 0.28, blot) * 0.34);
	col = mix(col, pale, smoothstep(0.50, 0.70, blot) * 0.34);
	col = mix(col, dark, (1.0 - lines) * drawing_depth());
	return mix(col, pale, worn);
}
