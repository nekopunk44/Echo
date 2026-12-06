shader_type spatial;

// Поверхность движущихся предметов меню (бобины, оружие, лампы): рисунок тот же, что у комнаты, но дешёвый.

#define LIVE
#include "res://menu3d/surface.gdshaderinc"

void vertex() {
	spot = VERTEX + seed * 13.0;
	room_pos = VERTEX;
}

void fragment() {
	float lines = drawing(spot);
	ALBEDO = painted(spot, lines, 0.0);
	METALLIC = metal * mix(0.35, 1.0, lines);
	ROUGHNESS = clamp(rough + (1.0 - lines) * 0.25, 0.08, 1.0);
}
