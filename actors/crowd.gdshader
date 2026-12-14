shader_type canvas_item;

// Толпа и стоячие декорации арены одним вызовом, по глубине: процессор сообщает только место, рост и вспышку каждого, а походку считает видеокарта.
// INSTANCE_CUSTOM: вид (номер ячейки листа), сдвиг фазы, наклон, флаги (1 — шагает, 2 — дышит, 4 — смотрит влево,
// 8 — здесь только тень, сам спрайт в верхнем слое; 16 — кадр с листа фильма, вместо вида его номер, 32 — то же с листа места). Виды от SCENERY — полосы декораций с другого листа.
// Тем же данным служит второй проход со is_shadow: пятно под ногами.

const int KINDS = 112;
const int WALKERS = 32;  // враги и осколок: походка нужна только им, а место под числа у телефонов не бесконечное
const int SCENERY = 21;

uniform vec4 cells[KINDS];  // ячейка листа
uniform vec4 gait[WALKERS];  // частота шага, размах, поворот на размах, подскок в долях роста
uniform vec4 hover[WALKERS];  // покачивание в воздухе: частота, размах и подъём в долях роста; есть ли тень
uniform vec4 shadow_cell;
uniform bool is_shadow = false;
uniform float clock = 0.0;  // игровое время: «Фокус» замедляет и походку
uniform sampler2D scenery : filter_linear_mipmap;
uniform sampler2D film : filter_linear;  // враги фильма, нарисованные кадрами
uniform sampler2D film_cells : filter_nearest;
uniform sampler2D guests : filter_linear;  // враги, которые живут только в этом месте фильма
uniform sampler2D guest_cells : filter_nearest;
uniform float flash_light = 0.0;  // молния на декорациях
uniform vec2 hero = vec2(1e6);  // предметы перед героем тают вокруг него: за стеной его не потерять

varying flat vec4 flash;
varying flat int is_scenery;
varying vec2 place;

void vertex() {
	int kind = int(INSTANCE_CUSTOM.x + 0.5);
	int flags = int(INSTANCE_CUSTOM.w + 0.5);
	bool is_drawn = (flags & 16) != 0;
	bool is_guest = (flags & 32) != 0;
	ivec2 spot = ivec2(kind % 256, kind / 256);
	vec4 cell = cells[min(kind, KINDS - 1)];
	if (is_guest) {
		cell = texelFetch(guest_cells, spot, 0);
	} else if (is_drawn) {
		cell = texelFetch(film_cells, spot, 0);
	}
	flash = COLOR;
	is_scenery = is_guest ? 3 : (is_drawn ? 2 : (kind >= SCENERY ? 1 : 0));
	if (is_scenery > 0) {
		VERTEX *= is_shadow ? 0.0 : 1.0;
		UV = cell.xy + vec2((flags & 4) != 0 ? 1.0 - UV.x : UV.x, UV.y) * cell.zw;
	} else if (!is_shadow && (flags & 8) != 0) {
		VERTEX = vec2(0.0);
	} else if (is_shadow) {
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
	place = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	if (is_scenery == 1) {
		vec4 set_piece = texture(scenery, UV);
		float clear = mix(0.35, 1.0, smoothstep(45.0, 120.0, length(place - hero)));
		COLOR = vec4(set_piece.rgb * (1.0 + flash_light * vec3(0.35, 0.4, 0.6)), set_piece.a * clear);
	} else {
		vec4 sprite;
		if (is_scenery == 3) {
			sprite = texture(guests, UV);
		} else if (is_scenery == 2) {
			sprite = texture(film, UV);
		} else {
			sprite = texture(TEXTURE, UV);
		}
		COLOR = is_shadow ? sprite : vec4(mix(sprite.rgb, flash.rgb, flash.a), sprite.a);
	}
}
