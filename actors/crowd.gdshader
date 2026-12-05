shader_type canvas_item;

// Толпа одним вызовом: процессор сообщает только место, рост и вспышку каждого, а походку считает видеокарта.
// INSTANCE_CUSTOM: вид (номер ячейки листа), сдвиг фазы, наклон, флаги (1 — шагает, 2 — дышит, 4 — смотрит влево).
// Тем же данным служит второй проход со is_shadow: пятно под ногами.

const int KINDS = 16;

uniform vec4 cells[KINDS];  // ячейка листа
uniform vec4 gait[KINDS];  // частота шага, размах, поворот на размах, подскок в долях роста
uniform vec4 hover[KINDS];  // покачивание в воздухе: частота, размах и подъём в долях роста; есть ли тень
uniform vec4 shadow_cell;
uniform bool is_shadow = false;
uniform float clock = 0.0;  // игровое время: «Фокус» замедляет и походку

varying flat vec4 flash;

void vertex() {
	int kind = int(INSTANCE_CUSTOM.x + 0.5);
	int flags = int(INSTANCE_CUSTOM.w + 0.5);
	vec4 cell = cells[kind];
	flash = COLOR;
	if (is_shadow) {
		// Ширина прямоугольника — по спрайту, а тени — по росту.
		float aspect = cell.z / cell.w;
		VERTEX = vec2(VERTEX.x * 0.6 / aspect, 0.46 + VERTEX.y * 0.27) * hover[kind].w;
		UV = shadow_cell.xy + UV * shadow_cell.zw;
	} else {
		float age = clock + INSTANCE_CUSTOM.y;
		float bob = (flags & 1) != 0 ? sin(age * gait[kind].x) * gait[kind].y : 0.0;
		float breathe = (flags & 2) != 0 ? sin(age * 2.4) : 0.0;
		float stride = abs(bob);
		// Всё вокруг ступней: что бы ни делал спрайт, они стоят на месте.
		vec2 p = vec2(VERTEX.x * cell.z / cell.w, VERTEX.y - 0.5);
		if ((flags & 4) != 0) {
			p.x = -p.x;
		}
		p *= vec2((1.0 - stride * 0.02) * (1.0 - breathe * 0.015), (1.0 + stride * 0.04) * (1.0 + breathe * 0.025));
		float turn = bob * gait[kind].z + INSTANCE_CUSTOM.z;
		p = vec2(p.x * cos(turn) - p.y * sin(turn), p.x * sin(turn) + p.y * cos(turn));
		p.y += 0.5 - stride * gait[kind].w - hover[kind].z + sin(age * hover[kind].x) * hover[kind].y;
		VERTEX = vec2(p.x * cell.w / cell.z, p.y);
		UV = cell.xy + UV * cell.zw;
	}
}

void fragment() {
	vec4 sprite = texture(TEXTURE, UV);
	COLOR = is_shadow ? sprite : vec4(mix(sprite.rgb, flash.rgb, flash.a), sprite.a);
}
