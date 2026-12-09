shader_type canvas_item;
render_mode blend_add, unshaded;
// Луч фонаря в сценке героя: печатный растр, как на картинке с фуражкой. UV.x — вдоль луча (или от середины ореола),
// UV.y — поперёк, от -1 до 1; COLOR.a — сила.

const vec3 WARM = vec3(1.0, 0.86, 0.36);
const float CELL = 7.0; // шаг растра в точках экрана

void fragment() {
	float edge = 1.0 - smoothstep(0.62, 1.0, abs(UV.y));
	float power = COLOR.a * edge * pow(1.0 - clamp(UV.x, 0.0, 1.0), 1.3);
	mat2 turn = mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071));
	vec2 cell = fract(turn * FRAGCOORD.xy / CELL) - 0.5;
	float dots = 1.0 - smoothstep(0.0, 0.12, length(cell) - 0.72 * sqrt(clamp(power * 1.5, 0.0, 1.0)));
	COLOR = vec4(WARM * (power * 0.42 + dots * power * 0.55), 1.0);
}
