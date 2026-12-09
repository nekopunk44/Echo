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
// Плёнку заело: кадр сполз на долю slip, лампа прожигает его (melt от 0 до 1).
uniform float slip = 0.0;
uniform float melt : hint_range(0.0, 1.0) = 0.0;
uniform int fault = 0; // что натворили выключатели: 1 — вверх ногами, 2 — кадр катится, 3 — девять кадров, 4 — полосы, 5 — темнота
uniform vec3 centre;
uniform vec2 area = vec2(2.0, 1.334);

const vec2 GUEST = vec2(0.52, 0.975); // размер силуэта в долях экрана

varying vec3 at;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

float bumps(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = smoothstep(0.0, 1.0, p - cell);
	float low = mix(hash(cell), hash(cell + vec2(1.0, 0.0)), f.x);
	float high = mix(hash(cell + vec2(0.0, 1.0)), hash(cell + vec2(1.0, 1.0)), f.x);
	return mix(low, high, f.y);
}

// Прожог: дыра ползёт от середины кадра рваным краем, по краю пузырится бурая плёнка, в дыре — голый свет лампы.
vec3 burnt(vec3 color, vec2 uv) {
	vec2 from = (uv - vec2(0.56, 0.44)) * vec2(1.5, 1.0);
	float ragged = bumps(uv * 7.0) * 0.30 + bumps(uv * 19.0 + TIME * 0.6) * 0.12;
	float left = length(from) + ragged - melt * 1.55;
	float near = 1.0 - smoothstep(0.0, 0.20, left);
	color = mix(color, color * vec3(0.55, 0.24, 0.08), near);
	color += vec3(1.0, 0.42, 0.06) * (1.0 - smoothstep(0.0, 0.045, abs(left))) * 0.9;
	float bare = 0.92 + 0.06 * hash(vec2(floor(TIME * 24.0), 3.0));
	return mix(color, vec3(1.0, 0.95, 0.82) * bare, 1.0 - smoothstep(-0.03, 0.0, left));
}

// Настроечные полосы, которые съезжают рывками, и снег.
vec3 bars(vec2 uv) {
	float row = floor(uv.y * 14.0);
	float shift = (hash(vec2(row, floor(TIME * 6.0))) - 0.5) * 0.16;
	float n = floor(clamp(fract(uv.x + shift), 0.0, 0.999) * 7.0);
	vec3 bar = vec3(mod(n, 2.0), mod(floor(n / 4.0), 2.0), mod(floor(n / 2.0), 2.0));
	return (1.0 - bar * vec3(0.95, 0.85, 0.9)) * vec3(0.92, 0.80, 0.88) + vec3(0.04, 0.0, 0.08);
}

vec3 spoiled(vec3 color, vec2 uv) {
	if (fault == 1) {
		return mix(color, 1.0 - color, 0.85) * vec3(1.0, 0.75, 1.1);
	}
	if (fault == 2) {
		return vec3(color.g * 1.3, color.r * 0.45, color.b * 1.2 + 0.1);
	}
	if (fault == 4) {
		return bars(uv);
	}
	if (fault == 5) {
		float snow = hash(floor(uv * vec2(150.0, 100.0)) + floor(TIME * 18.0));
		return vec3(0.02, 0.01, 0.05) + snow * vec3(0.12, 0.10, 0.20);
	}
	return color;
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = vec2((centre.z - at.z) / area.x, (centre.y - at.y) / area.y) + 0.5;
	vec2 inside = clamp(uv, vec2(0.004), vec2(0.996));
	inside.y = fault == 1 ? 1.0 - inside.y : inside.y;
	inside = fault == 3 ? fract(inside * 3.0) : inside;
	inside.y = fract(inside.y + slip);
	float line = step(0.001, abs(slip)) * (1.0 - smoothstep(0.02, 0.03, min(inside.y, 1.0 - inside.y)));
	inside.y = clamp(inside.y, 0.004, 0.996);
	vec2 cell = vec2(float(frame % 6), float(frame / 6));
	vec3 moving = texture(film, (cell + inside) / 6.0).rgb;
	vec3 card = texture(poster, vec2(inside.x, pan * (1.0 - window) + inside.y * window)).rgb;
	vec3 color = mix(moving, card, still) * (1.0 - line);
	float beat = floor(TIME * 24.0);
	color += (hash(floor(uv * vec2(240.0, 160.0)) + beat) - 0.5) * 0.05;
	// Царапины и пылинки старой копии.
	float scratch = step(0.992, hash(vec2(floor(uv.x * 90.0), floor(TIME * 5.0)))) * 0.18;
	color += scratch;
	vec2 c = uv * 2.0 - 1.0;
	color *= 1.0 - 0.28 * dot(c, c) * 0.5;
	color *= 1.25;
	color = fault > 0 ? spoiled(color, uv) : color;
	color = melt > 0.0 ? burnt(color, uv) : color;
	color *= shown;
	vec2 g = (uv - vec2(guest_at.x, 0.52 + guest_at.y)) / GUEST + 0.5;
	if (all(greaterThan(g, vec2(0.004))) && all(lessThan(g, vec2(0.996)))) {
		vec4 figure = textureLod(guest, vec2((g.x + float(guest_pose)) / 4.0, g.y), 0.0);
		color = mix(color, figure.rgb, figure.a);
	}
	ALBEDO = color;
}
