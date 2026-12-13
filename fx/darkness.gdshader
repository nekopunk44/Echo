shader_type canvas_item;
render_mode unshaded;

// Темнота склепа: всё, куда не достаёт свет, почти не видно. Край света — растр, как в комиксе, а не мягкий градиент.
// Огни — места в мире: середина и радиус; герой первый. Круг света лежит на земле, поэтому сплюснут.

const int MAX_LAMPS = 20;

uniform vec3 lamps[MAX_LAMPS];
uniform int count = 0;
uniform float dark = 0.8;
uniform vec3 ink : source_color = vec3(0.012, 0.035, 0.043);

varying vec2 place;

void vertex() {
	place = VERTEX;
}

void fragment() {
	float lit = 0.0;
	for (int i = 0; i < count; i++) {
		vec2 away = (place - lamps[i].xy) * vec2(1.0, 1.35);
		float sway = 1.0 + 0.025 * sin(TIME * 6.3 + float(i) * 2.1) + 0.015 * sin(TIME * 15.0 + float(i));
		float near = 1.0 - clamp(length(away) / (lamps[i].z * sway), 0.0, 1.0);
		lit = 1.0 - (1.0 - lit) * (1.0 - smoothstep(0.0, 0.62, near));
	}
	float shade = 1.0 - lit;
	vec2 cell = fract(vec2(place.x + place.y, place.y - place.x) / 7.0) - 0.5;
	float dots = length(cell) * 1.42;
	float raster = smoothstep(dots - 0.12, dots + 0.12, shade * 1.15);
	COLOR = vec4(ink, dark * mix(shade, raster, 0.38) * step(0.001, shade));
}
