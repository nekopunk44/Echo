shader_type canvas_item;

// Комната меню без трёхмерной отрисовки: готовая картинка и карта глубины к ней (tools/menu_bake).
// Камера диорамы покачивается вокруг вертикали; сдвиг каждой точки при таком повороте зависит только от того,
// насколько она ближе или дальше центра комнаты, поэтому его можно посчитать по карте глубины, без моделей.
// Живой слой поверх рисует настоящая камера с тем же поворотом, и предметы не разъезжаются.

uniform sampler2D room : filter_linear, repeat_disable;
uniform sampler2D room_dim : filter_linear, repeat_disable;  // та же комната с просевшим неоном
uniform sampler2D depth_map : filter_linear, repeat_disable;
uniform float dim : hint_range(0.0, 1.0) = 0.0;
// Сколько света добавляет в комнату киноэкран за окном: снято белым, цвет и яркость даёт идущий фильм.
uniform sampler2D room_glow : filter_linear, repeat_disable, hint_default_black;
uniform vec3 glow = vec3(0.0);
uniform float yaw = 0.0;
uniform float pitch_sin = 0.5;
uniform vec2 view = vec2(720.0, 1280.0);  // размер кадра в единицах вёрстки
uniform vec2 target = vec2(360.0, 640.0);  // где на экране центр комнаты
uniform vec2 baked_size = vec2(750.0, 1722.0);
uniform float rise = 0.0;  // на сколько середина картинки выше центра комнаты
uniform float px_per_metre = 111.3;
uniform float depth_range = 16.0;
uniform vec2 depth_limits = vec2(-8.0, 8.0);  // самая дальняя и самая ближняя точки комнаты, в метрах

const int STEPS = 8;

vec2 to_uv(vec2 p) {
	return vec2(0.5 + p.x / baked_size.x, 0.5 + (p.y + rise) / baked_size.y);
}

// Какая точка картинки видна здесь, если её глубина — near.
vec2 source_of(vec2 seen, float near) {
	float x = seen.x + near * px_per_metre * yaw;
	return vec2(x, seen.y - pitch_sin * x * yaw);
}

float depth_at(vec2 p) {
	return (textureLod(depth_map, to_uv(p), 0.0).r - 0.5) * depth_range;
}

// Луч идёт от зрителя вглубь до первой поверхности. Если он сразу оказался глубоко внутри предмета, значит,
// предмет сдвинулся и открыл место, которого на картинке нет: туда тянется фон, стоявший рядом.
vec2 find(vec2 seen) {
	float layer = (depth_limits.y - depth_limits.x) / float(STEPS);
	float near = depth_limits.y;
	vec2 above = source_of(seen, near);
	float gap = near - depth_at(above);
	for (int i = 0; i < STEPS; i++) {
		near -= layer;
		vec2 p = source_of(seen, near);
		float over = near - depth_at(p);
		if (over <= 0.0) {
			return -over > layer * 1.2 ? above : mix(p, above, over / (over - gap));
		}
		above = p;
		gap = over;
	}
	return above;
}

void fragment() {
	vec2 uv = to_uv(find(UV * view - target));
	vec3 lit = textureLod(room, uv, 0.0).rgb;
	lit = dim > 0.001 ? mix(lit, textureLod(room_dim, uv, 0.0).rgb, dim) : lit;
	COLOR = vec4(lit + textureLod(room_glow, uv, 0.0).rgb * glow, 1.0);
}
