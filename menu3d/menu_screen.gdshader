shader_type spatial;

// Экраны в комнатах меню: мониторы охраны, табло кассы, киноэкран. Узор строится от мировых координат,
// поэтому развёртки у моделей из Blender не нужны. Параметры выставляет diorama_view.gd по исходному материалу.

uniform vec4 tint : source_color = vec4(0.6, 0.9, 1.0, 1.0);
uniform float energy = 2.0;
uniform float grain : hint_range(0.0, 1.0) = 0.4;
uniform float scan : hint_range(0.0, 1.0) = 0.3;
uniform float seed = 0.0;
// Киноэкран: на белый свет ложатся медленно плывущие цветные пятна, как кадры фильма издалека.
uniform float film : hint_range(0.0, 1.0) = 0.0;

varying vec3 world_pos;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float frame = floor(TIME * 12.0);
	vec2 cell = floor(vec2(world_pos.x + world_pos.z, world_pos.y) * 70.0);
	float noise = hash(cell + vec2(frame, seed));
	float lines = 1.0 - scan * (0.5 + 0.5 * sin(world_pos.y * 520.0));
	// Светлая полоса ползёт снизу вверх, как у сбитой синхронизации.
	float roll = smoothstep(0.12, 0.0, abs(fract(world_pos.y * 1.6 - TIME * 0.3 + seed) - 0.5));
	float flicker = 0.92 + 0.08 * hash(vec2(frame, seed + 3.0));
	float light = (1.0 - grain + grain * noise) * lines * flicker + roll * 0.35 * scan;
	vec3 color = tint.rgb;
	if (film > 0.0) {
		float t = TIME * 0.12 + seed;
		vec2 p = vec2(world_pos.x - world_pos.z, world_pos.y);
		float wave = 0.5 + 0.5 * sin(p.x * 1.7 + t * 2.0) * cos(p.y * 2.3 - t * 1.3);
		vec3 scene = mix(vec3(1.0, 0.42, 0.7), vec3(0.35, 0.85, 1.0), wave);
		color = mix(color, scene, film);
	}
	ALBEDO = vec3(0.02);
	ROUGHNESS = 0.3;
	EMISSION = color * light * energy;
}
