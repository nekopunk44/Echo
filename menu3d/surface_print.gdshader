shader_type spatial;

// Предмет, напечатанный как комикс: ровная краска, тени растром, белёсое ребро. Так нарисованы и герои, поэтому
// проектор и вещи вокруг Лео не выпадают из его мира. Тушь вокруг — оболочка из Blender (материал InkHull).

uniform vec4 tint : source_color = vec4(0.5, 0.5, 0.5, 1.0);
uniform float shine : hint_range(0.0, 1.0) = 0.0;  // хром и лак: резкий блик и тёмное отражение
uniform float pitch = 6.5;  // шаг растра в точках кадра
uniform float seed = 0.0;

varying vec3 spot;

float hash(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

float noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y),
		f.z);
}

void vertex() {
	spot = VERTEX + seed;
}

void fragment() {
	vec3 col = tint.rgb * 1.12;
	// Потёртости крупными плоскими пятнами, без мелкой ряби.
	float patchy = noise(spot * 5.0) * 0.65 + noise(spot * 13.0) * 0.35;
	col = mix(col, col * vec3(0.70, 0.62, 0.80), smoothstep(0.60, 0.63, patchy) * 0.55);
	col = mix(col, min(col * 1.25 + 0.05, vec3(1.0)), smoothstep(0.34, 0.31, patchy) * 0.5);
	float bend = length(fwidth(NORMAL));
	col = mix(col, min(col * 1.5 + 0.14, vec3(1.0)), smoothstep(0.10, 0.45, bend) * 0.6);
	// Хром отражает тёмный потолок полосой.
	float facing = NORMAL.y * 0.8 + NORMAL.x * 0.4;
	float band = smoothstep(0.02, 0.07, facing) * smoothstep(0.36, 0.30, facing);
	col = mix(col, col * vec3(0.45, 0.38, 0.62), band * shine * 0.8);
	ALBEDO = col;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	float lit = clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * ATTENUATION;
	vec2 grid = vec2(FRAGCOORD.x + FRAGCOORD.y, FRAGCOORD.y - FRAGCOORD.x) / pitch / 1.414;
	vec2 cell = fract(grid) - 0.5;
	float dots = clamp(length(cell) * 1.42, 0.0, 1.0);
	float level = smoothstep(dots * 0.55, dots * 0.55 + 0.14, lit);
	DIFFUSE_LIGHT += (lit * 0.45 + level * min(lit + 0.30, 1.0) * 0.60) * LIGHT_COLOR / PI;
	float gloss = pow(clamp(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0, 1.0), 36.0) * ATTENUATION;
	SPECULAR_LIGHT += smoothstep(0.35, 0.45, gloss) * shine * 0.7 * LIGHT_COLOR / PI;
}
