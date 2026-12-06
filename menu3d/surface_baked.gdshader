shader_type spatial;

// Поверхность неподвижных предметов комнаты: только для съёмки (tools/menu_bake), поэтому тяжёлая.

#include "res://menu3d/surface.gdshaderinc"

void vertex() {
	spot = VERTEX + seed * 13.0;
	room_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float lines = drawing(spot);
	// На ребре нормаль ломается между соседними точками кадра: там краска вытерта до светлого.
	float bend = length(fwidth(NORMAL));
	float worn = smoothstep(0.25, 0.9, bend) * smoothstep(0.32, 0.55, noise3(spot * 9.0)) * 0.55;
	vec3 col = painted(spot, lines, worn);
	// Грязь копится на стенах у пола и в углу комнаты; сам пол остаётся светлым.
	float upright = 1.0 - abs((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y);
	float low = smoothstep(0.55, 0.0, room_pos.y) * upright;
	float corner = smoothstep(0.7, 0.0, min(room_pos.x, room_pos.z) + 3.0);
	col *= mix(vec3(1.0), vec3(0.52, 0.46, 0.62), clamp(low * 0.7 + corner * 0.25, 0.0, 1.0) * mix(0.55, 1.0, fbm(spot * 4.0)));
	ALBEDO = col;
	METALLIC = metal * mix(0.35, 1.0, lines);
	ROUGHNESS = clamp(rough + (1.0 - lines) * 0.25 - (kind == TILE ? 0.16 * fbm(spot * 3.0) : 0.0), 0.12, 1.0);
	// Рельеф: наклон нормали по перепаду рисунка между соседними точками.
	vec3 sx = dFdx(VERTEX);
	vec3 sy = dFdy(VERTEX);
	vec3 r1 = cross(sy, NORMAL);
	vec3 r2 = cross(NORMAL, sx);
	float det = dot(sx, r1);
	float height = lines * (kind == METAL || kind == PAINT ? 0.0012 : (kind == TILE ? 0.002 : 0.005));
	vec3 slope = sign(det) * (dFdx(height) * r1 + dFdy(height) * r2);
	NORMAL = normalize(abs(det) * NORMAL - slope);
}
