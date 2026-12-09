shader_type canvas_item;
render_mode blend_add, unshaded;
// Луч фонаря в бою: тот же печатный растр, что у фонаря на экране выбора, но виден до самого конца — докуда светит,
// дотуда и жжёт. UV.x — вдоль луча, UV.y — поперёк (в пятне света — от середины), COLOR — цвет и сила.

uniform float cell_size = 5.0; // шаг растра в точках экрана

void fragment() {
	float across = abs(UV.y);
	float edge = 1.0 - smoothstep(0.70, 1.0, across);
	float power = COLOR.a * edge * mix(1.0, 0.42, clamp(UV.x, 0.0, 1.0));
	float core = (1.0 - smoothstep(0.0, 0.42, across)) * power;
	mat2 turn = mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071));
	vec2 cell = fract(turn * FRAGCOORD.xy / cell_size) - 0.5;
	float dots = 1.0 - smoothstep(0.0, 0.14, length(cell) - 0.72 * sqrt(clamp(power, 0.0, 1.0)));
	COLOR = vec4(COLOR.rgb * (power * 0.40 + dots * power * 0.34) + vec3(core * 0.22), 1.0);
}
