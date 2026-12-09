shader_type canvas_item;
render_mode unshaded;

// Рисованный взрыв: зубчатая звезда в туши, внутри краска набрана растром от белого к цвету. Растёт рывком, потом её
// съедает изнутри дыра с рваным краем. Попкорн (shape 1) вместо этого раздувается: зерно лопается дольками в белое облако,
// острые лучи торчат из-за него, потом дольки расходятся и тают. Ценник
// (shape 2) — круглая наклейка со знаком процента: шлёпнулась, лопнула и разлетелась клиньями. Граната
// (shape 3) — огненный шар, который остывает в дымный гриб. UV — квадрат вокруг середины.

uniform vec3 tint = vec3(1.0, 0.62, 0.1);
uniform vec3 hot = vec3(1.0, 0.95, 0.55);
uniform float k = 0.0; // время от 0 до 1
uniform float seed = 0.0;
uniform int shape = 0;
uniform float points = 11.0;
uniform float opens = 0.34; // когда середину начинает прожигать: у бронежилета раньше, под звездой стоит герой
uniform float radius = 100.0; // в единицах игры

const vec3 INK = vec3(0.071, 0.039, 0.149);
const float CELL = 6.0;

float hash(float x) {
	return fract(sin(x * 127.1 + 311.7) * 43758.5453);
}

// Зубчатый край: у каждого зубца своя длина.
float star(float angle, float count, float shift, float rough) {
	float place = angle / 6.2831853 * count + shift;
	float tooth = 1.0 - abs(fract(place) - 0.5) * 2.0;
	float tall = 0.55 + 0.45 * hash(mod(floor(place), count) + floor(shift * 7.0));
	return mix(1.0 - rough, 1.0, tooth * tall);
}

// Облако попкорна: x — насколько точка внутри (в долях радиуса), y — свет на дольке, z — близость к её середине.
vec3 corn(vec2 p) {
	vec3 best = vec3(-9.0, 0.0, 0.0);
	for (int i = 0; i < 9; i++) {
		float n = float(i);
		float late = n * 0.022; // дольки лопаются одна за другой
		float swell = clamp((k - late) / 0.17, 0.0, 1.0);
		swell = swell * (1.7 - 0.7 * swell); // проскочила и вернулась
		float melt = 1.0 - smoothstep(0.50 + 0.03 * n, 0.86 + 0.015 * n, k);
		float a = n * 2.399 + seed * 6.28;
		float away = n < 1.0 ? 0.0 : mix(0.18, 0.40 + 0.06 * hash(n + seed), clamp(k / 0.25, 0.0, 1.0)) + 0.16 * smoothstep(0.45, 1.0, k);
		vec2 middle = vec2(cos(a), sin(a) * 0.86) * away;
		float size = (n < 1.0 ? 0.38 : 0.20 + 0.11 * hash(n * 3.7 + seed)) * swell * melt;
		vec2 way = p - middle;
		float deep = size - length(way);
		if (size > 0.01 && deep > best.x) {
			best = vec3(deep, dot(way / size, vec2(-0.55, -0.83)), 1.0 - length(way / size - vec2(0.20, 0.16)) * 1.0);
		}
	}
	return best;
}

float capsule(vec2 p, vec2 a, vec2 b) {
	vec2 way = b - a;
	return length(p - a - way * clamp(dot(p - a, way) / dot(way, way), 0.0, 1.0));
}

// Наклейка целиком, в своих координатах: край зубчиками, внутри строчка и процент. Прозрачность — в w.
vec4 label(vec2 p, float dots) {
	float far = length(p);
	float tooth = abs(fract(atan(p.y, p.x) / 6.2831853 * 18.0) - 0.5) * 2.0;
	float edge = 0.90 + 0.075 * tooth;
	vec3 paint = mix(tint, tint * vec3(0.66, 0.45, 0.80), step(dots, (dot(p, vec2(0.45, 0.75)) - 0.12) * 1.7));
	paint = mix(paint, hot, step(abs(far - 0.76), 0.026) * step(0.38, fract(atan(p.y, p.x) / 6.2831853 * 26.0)));
	float slash = capsule(p, vec2(0.27, -0.40), vec2(-0.27, 0.40)) - 0.075;
	float ring = min(abs(length(p - vec2(-0.30, -0.24)) - 0.135), abs(length(p - vec2(0.30, 0.24)) - 0.135)) - 0.062;
	float sign = min(slash, ring);
	paint = mix(paint, INK, step(sign, 0.050));
	paint = mix(paint, vec3(1.0), step(sign, 0.0));
	paint = mix(paint, INK, step(edge - 0.060, far));
	return vec4(paint, step(far, edge));
}

vec4 sticker(vec2 p, float dots) {
	float swell = clamp(k / 0.16, 0.0, 1.0);
	float size = swell * (1.75 - 0.75 * swell) * 0.70; // шлёпнулась с запасом и села
	float lean = mix(-0.75, -0.16, swell);
	float torn = clamp((k - 0.40) / 0.60, 0.0, 1.0);
	mat2 turned = mat2(vec2(cos(lean), sin(lean)), vec2(-sin(lean), cos(lean)));
	if (torn <= 0.0) {
		return label(turned * p / max(size, 0.01), dots);
	}
	vec4 found = vec4(0.0);
	for (int i = 0; i < 6; i++) { // шесть клиньев, каждый улетает в свою сторону и крутится
		float n = float(i);
		float middle = (n + 0.5) / 6.0 * 6.2831853 + 0.25 * sin(n * 5.0 + seed * 9.0);
		vec2 way = vec2(cos(middle), sin(middle));
		vec2 q = p - way * torn * (0.42 + 0.20 * hash(n + seed)) * (1.6 - 0.6 * torn);
		float spin = torn * (hash(n * 2.3 + seed) - 0.5) * 3.4;
		vec2 hub = way * 0.34;
		q = mat2(vec2(cos(spin), sin(spin)), vec2(-sin(spin), cos(spin))) * (q - hub) + hub;
		q /= size * (1.0 - 0.55 * smoothstep(0.45, 1.0, torn));
		float aside = atan(q.y * way.x - q.x * way.y, dot(q, way)); // угол от середины клина
		float jag = 0.10 * (abs(fract(length(q) * 4.0 + n * 0.37) - 0.5) * 2.0 - 0.5);
		float gap = 0.50 + jag - abs(aside);
		vec4 piece = label(turned * q, dots);
		piece.rgb = mix(piece.rgb, INK, step(gap * length(q), 0.045));
		piece.a *= step(0.0, gap) * step(torn, 0.94);
		found = mix(found, piece, piece.a);
	}
	return found;
}

float cloud_noise(vec2 q) {
	vec2 i = floor(q);
	vec2 f = fract(q);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash(i.x + i.y * 57.0);
	float b = hash(i.x + 1.0 + i.y * 57.0);
	float c = hash(i.x + (i.y + 1.0) * 57.0);
	float d = hash(i.x + 1.0 + (i.y + 1.0) * 57.0);
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float melt(float a, float b, float soft) {
	float h = clamp(0.5 + 0.5 * (b - a) / soft, 0.0, 1.0);
	return mix(b, a, h) - soft * h * (1.0 - h);
}

// Гриб: шар поднимается, под ним остаётся ножка и пыльная юбка у земли. Земля — на 0.62 ниже середины.
vec4 fireball(vec2 p, float dots) {
	float burst = 1.0 - pow(1.0 - clamp(k / 0.20, 0.0, 1.0), 3.0);
	float rise = smoothstep(0.10, 0.85, k);
	vec2 head = vec2(0.0, mix(0.34, -0.42, rise));
	float cap = length((p - head) * vec2(mix(1.0, 0.80, rise), mix(1.0, 1.18, rise))) - mix(0.50, 0.40, rise) * burst;
	float stalk = max(abs(p.x) - mix(0.10, 0.15, rise) - 0.10 * smoothstep(0.30, 0.62, p.y), max(head.y - p.y, p.y - 0.60)) + 0.5 * (1.0 - burst);
	float skirt = length((p - vec2(0.0, 0.56)) * vec2(1.0, 3.4)) - mix(0.40, 0.74, rise) * burst;
	float deep = melt(cap, melt(stalk, skirt, 0.10), 0.16);
	vec2 flow = p * 4.2 + vec2(seed * 40.0, k * 5.0);
	float rough = cloud_noise(flow) * 0.62 + cloud_noise(flow * 2.3 + 7.0) * 0.38;
	deep += (rough - 0.5) * 0.26 * burst;
	float gone = smoothstep(0.55, 1.0, k);
	float body = step(deep, 0.0) * step(gone * 1.15, rough * 0.55 + (1.0 - dots) * 0.45 + 0.12);
	// Жар: у середины и внизу горячее, со временем уходит; ниже нуля — дым.
	float heat = 1.05 - k * 2.5 - deep * 1.3 + (rough - 0.5) * 0.9 - 0.35 * max(-p.y, 0.0);
	vec3 smoke = mix(vec3(0.165, 0.090, 0.275), vec3(0.357, 0.247, 0.604), step(dots, dot(normalize(p - head + 0.001), vec2(-0.55, -0.83)) * 0.8 + rough * 0.7 - 0.1));
	vec3 paint = mix(smoke, vec3(0.78, 0.10, 0.20), step(dots, heat * 2.6 + 0.5));
	paint = mix(paint, vec3(1.0, 0.42, 0.10), step(dots, heat * 2.6 - 0.2));
	paint = mix(paint, vec3(1.0, 0.82, 0.24), step(dots, heat * 2.6 - 1.0));
	paint = mix(paint, vec3(1.0, 0.98, 0.86), step(dots, heat * 2.6 - 1.9));
	paint = mix(paint, INK, step(-0.040, deep));
	return vec4(paint, body);
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float far = length(p);
	float angle = atan(p.y, p.x) + 3.14159265;
	float grown = 1.0 - pow(1.0 - min(k / 0.28, 1.0), 3.0);
	float outer = 0.96 * mix(0.30, 1.0, grown) * star(angle, points, seed, 0.46);
	float eaten = smoothstep(opens, 1.0, k);
	float hole = eaten * 1.08 * star(angle, points + 2.0, seed * 1.7 + 0.4, 0.34);
	float line = 0.050;
	vec2 cell = fract(mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) * p * radius / CELL) - 0.5;
	float dots = length(cell) * 1.42;
	float heat = clamp(1.0 - far / max(outer, 0.01), 0.0, 1.0) * (1.0 - 0.55 * eaten);
	vec3 paint = mix(tint * 0.62, tint, step(dots, heat * 3.4));
	paint = mix(paint, hot, step(dots, (heat - 0.26) * 3.2));
	paint = mix(paint, vec3(1.0), step(dots, (heat - 0.55) * 3.0));
	float inside = step(far, outer) * step(hole, far);
	if (shape == 3) {
		COLOR = fireball(p, dots);
	} else if (shape == 2) {
		COLOR = sticker(p, dots);
	} else if (shape == 1) {
		vec3 puff = corn(p);
		float shot = grown * (1.0 - smoothstep(0.26, 0.52, k));
		float ray = 0.97 * shot * star(angle, points, seed, 0.66);
		float under = step(far, ray);
		vec3 paint_ray = mix(INK, mix(tint, hot, step(dots, 1.5 - far * 1.9)), step(far, ray - 0.045));
		float cloud = step(0.0, puff.x);
		vec3 body = mix(vec3(1.0, 0.985, 0.92), vec3(1.0, 0.86, 0.52), step(dots, (-puff.y - 0.02) * 1.5));
		body = mix(body, vec3(0.93, 0.62, 0.22), step(dots, (-puff.y - 0.52) * 1.9));
		body = mix(body, vec3(1.0), step(0.42, puff.y));
		body = mix(body, vec3(0.86, 0.46, 0.13), step(0.87, puff.z) * step(k, 0.52)); // шелуха; на разлетевшихся дольках её нет, иначе они похожи на глаза
		body = mix(INK, body, step(0.040, puff.x));
		COLOR = vec4(mix(paint_ray, body, cloud), max(cloud, under));
	} else {
		float inked = max(step(outer - line, far), step(far, hole + line * 0.7) * step(0.02, eaten));
		COLOR = vec4(mix(paint, INK, inked), inside);
	}
}
