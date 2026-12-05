shader_type spatial;
render_mode unshaded, shadows_disabled;

// Карта глубины комнаты для menu3d/baked_view.gdshader: насколько точка ближе к зрителю, чем центр комнаты,
// если смотреть по горизонтали. 0.5 — вровень с центром.

uniform vec3 centre;
uniform vec3 towards;  // к зрителю, по горизонтали
uniform float depth_range = 16.0;

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float v = clamp(dot(world_pos - centre, towards) / depth_range + 0.5, 0.0, 1.0);
	// Без тонмаппинга и свечения число попадает в файл как есть.
	ALBEDO = vec3(v);
}
