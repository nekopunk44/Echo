shader_type spatial;
render_mode unshaded, shadows_disabled;

// Киноэкран в зале за окном проекционной: трейлер из листа 6 на 6 кадров или афиша. Развёртки у модели нет, поэтому
// место на экране берётся из мировых координат. Кадры и яркость выставляет booth_3d.gd.

uniform sampler2D film : source_color, filter_linear, hint_default_black;
uniform sampler2D poster : source_color, filter_linear, hint_default_black;
uniform int frame = 0;
uniform float still : hint_range(0.0, 1.0) = 0.0;
uniform float pan = 0.3;
uniform float window = 0.385;
uniform float shown : hint_range(0.0, 1.0) = 1.0; // яркость лампы проектора
// Гость: силуэт Цензора между залом и экраном. Лист из четырёх кадров (tools/art/booth_guest.py).
uniform sampler2D guest : source_color, filter_linear, hint_default_transparent;
uniform int guest_pose = 0;
uniform vec2 guest_at = vec2(-1.0, 0.0); // середина силуэта по ширине экрана и подъём на шаге
uniform vec3 centre;
uniform vec2 area = vec2(2.0, 1.334);

const vec2 GUEST = vec2(0.52, 0.975); // размер силуэта в долях экрана

varying vec3 at;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = vec2((centre.z - at.z) / area.x, (centre.y - at.y) / area.y) + 0.5;
	vec2 inside = clamp(uv, vec2(0.004), vec2(0.996));
	vec2 cell = vec2(float(frame % 6), float(frame / 6));
	vec3 moving = texture(film, (cell + inside) / 6.0).rgb;
	vec3 card = texture(poster, vec2(inside.x, pan * (1.0 - window) + inside.y * window)).rgb;
	vec3 color = mix(moving, card, still);
	float beat = floor(TIME * 24.0);
	color += (hash(floor(uv * vec2(240.0, 160.0)) + beat) - 0.5) * 0.05;
	// Царапины и пылинки старой копии.
	float scratch = step(0.992, hash(vec2(floor(uv.x * 90.0), floor(TIME * 5.0)))) * 0.18;
	color += scratch;
	vec2 c = uv * 2.0 - 1.0;
	color *= 1.0 - 0.28 * dot(c, c) * 0.5;
	color *= shown * 1.25;
	vec2 g = (uv - vec2(guest_at.x, 0.52 + guest_at.y)) / GUEST + 0.5;
	if (all(greaterThan(g, vec2(0.004))) && all(lessThan(g, vec2(0.996)))) {
		vec4 figure = textureLod(guest, vec2((g.x + float(guest_pose)) / 4.0, g.y), 0.0);
		color = mix(color, figure.rgb, figure.a);
	}
	ALBEDO = color;
}
