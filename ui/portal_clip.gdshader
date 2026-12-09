shader_type canvas_item;

// Герой и Цензор в портале: всё, что ниже переднего края, уже под полом и не видно. Снизу их освещает сам портал.

uniform vec2 centre;
uniform vec2 half_size;
uniform vec2 side_centre; // второй портал, если он есть
uniform vec2 side_half = vec2(0.0);
uniform vec3 lamp;

varying vec2 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	vec4 paint = texture(TEXTURE, UV) * COLOR;
	float side = (at.x - centre.x) / half_size.x;
	float front = centre.y + half_size.y * sqrt(max(1.0 - side * side, 0.0));
	if (side_half.x > 1.0) {
		float aside = (at.x - side_centre.x) / side_half.x;
		front = max(front, side_centre.y + side_half.y * sqrt(max(1.0 - aside * aside, 0.0)));
	}
	paint.a *= 1.0 - smoothstep(front - 3.0, front - 1.0, at.y);
	float near = clamp(1.0 - (front - at.y) / 210.0, 0.0, 1.0);
	paint.rgb = mix(paint.rgb, paint.rgb * 0.45 + lamp * 0.75, near * near * 0.62);
	COLOR = paint;
}
