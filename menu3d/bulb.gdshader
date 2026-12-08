shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, shadows_disabled;

// Огонёк гирлянды: яркая сердцевина, мягкий ореол и короткие лучи. Лампочек два десятка, рисуются одной сеткой;
// цвет и силу каждой (в альфе) даёт booth_3d.gd. Непрозрачность нулевая: свет только прибавляется, а живой слой меню
// под ореолом остаётся прозрачным (с blend_add там были бы чёрные квадраты).

void vertex() {
	mat4 facing = mat4(
		normalize(INV_VIEW_MATRIX[0]), normalize(INV_VIEW_MATRIX[1]), normalize(INV_VIEW_MATRIX[2]), MODEL_MATRIX[3]
	);
	MODELVIEW_MATRIX = VIEW_MATRIX * facing;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float far = length(p);
	float power = COLOR.a;
	float core = smoothstep(0.15, 0.05, far);
	float halo = pow(max(1.0 - far, 0.0), 2.4) * 0.85;
	float rays = max(1.0 - abs(p.x) * 26.0, 0.0) * max(1.0 - abs(p.y) * 1.3, 0.0);
	rays = max(rays, max(1.0 - abs(p.y) * 26.0, 0.0) * max(1.0 - abs(p.x) * 1.3, 0.0));
	ALBEDO = (COLOR.rgb * (halo + rays * 0.5 * power) + mix(COLOR.rgb, vec3(1.0), 0.65) * core) * power;
	ALPHA = 0.0;
}
