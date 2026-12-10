"""Кронид, Киномеханик: Хронос на пенсии. Крутит кино в этом зале с тех пор, как его изобрели, и время у него в руках — на
пульте, перемотанном синей изолентой. Длинный, сутулый, как вопросительный знак; за спиной бобина в полроста: над плечами она
встаёт нимбом. Борода до пояса, перехвачена обрезком плёнки. Фиолетовое пальто на оранжевой подкладке — цвета лампы проектора,
каракулевый воротник, валенки с галошами: в будке вечный сквозняк. На лбу латунные очки с линзами от проектора.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, голова; feet, hands — как у героев; face — рот, веки, брови, злость,
взгляд, глаза крупнее; stache — насколько приподняты усы; beard — куда отнесло бороду (вперёд, вбок, вверх); skirt — полы пальто
(вперёд и вбок у подола), flare — насколько их раздуло; reel — поворот бобины; tail — точки хвоста плёнки от неё, если он не висит сам; remote — система пульта
(+z — куда он смотрит, +x — кнопки), watch — система часов (+x — циферблат), hold — где пальцы держат цепочку; goggles — очки: 0 на лбу, 1 на глазах; sway — куда унесло хвост плёнки; bubble — пузырь из носа.
"""

import math

import bmesh
import mathutils
import montage
from censor import bricks, film
from guard import loop, on, rays, seat, shape, table
from hero_kit import COTTON, HAIR, RIB, RUBBER, SATIN, SKIN, TAILOR, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.515, 0.490, 0.345, 0.320
ANKLE = 0.115
SHOULDER = V((-0.010, 0.190, 0.165))
GRIP = ((1.00, 1.05), (1.02, 1.05), (1.05, 1.05), (1.08, 1.05))
OPEN = ((0.05, 0.15), (0.0, 0.12), (0.05, 0.15), (0.12, 0.2))
CLUTCH = ((0.85, 0.95), (0.90, 0.95), (0.95, 1.00), (1.00, 1.00))  # вцепился в бороду
PINCH = ((0.75, 0.70), (0.95, 0.85), (0.55, 0.50), (0.25, 0.30))  # держит цепочку двумя пальцами
REEL = V((-0.270, -0.085, 0.240))  # середина бобины от груди
WAIST = 3.0
# Насколько полы разошлись: угол от середины груди по высоте пальто (см. coat_rows).
GAP = ((0.0, 0.40), (1.0, 0.27), (2.0, 0.13), (2.8, 0.03), (3.4, 0.03), (4.3, 0.14), (5.4, 0.42), (7.0, 0.95))


def paints():
    return {
        "skin": flat("KroSkin", "#f6bd94", SKIN), "blush": flat("KroBlush", "#ff8a78"), "nose": flat("KroNose", "#ff8f78", SKIN), "white": flat("White", "#ffffff", RUBBER), "dark": flat("Dark", "#1c1236", RUBBER),
        "hair": flat("KroHair", "#fbf6ff", SATIN), "hair_low": flat("KroHairLow", "#cdbdf2", SATIN), "coat": flat("KroCoat", "#8a35f2", COTTON), "coat_low": flat("KroCoatLow", "#5a1cb4", COTTON), "lining": flat("KroLining", "#ff8a1e", SATIN),
        "fur": flat("KroFur", "#3b1c78", COTTON), "vest": flat("KroVest", "#ffc02a", TAILOR), "vest_low": flat("KroVestLow", "#c8761a", SATIN), "shirt": flat("KroShirt", "#fff6e2", COTTON), "pants": flat("KroPants", "#2b2358", TAILOR),
        "felt": flat("KroFelt", "#efe2cc", COTTON), "felt_low": flat("KroFeltLow", "#c7ae98", COTTON), "rubber": flat("KroRubber", "#241742", RUBBER), "red": flat("KroRed", "#ff2f4e", RUBBER), "mitt": flat("KroMitt", "#18c4d4", RIB), "mitt_low": flat("KroMittLow", "#ff2e88", RIB),
        "brass": flat("GuGold", "#ffc81e", RUBBER), "brass_low": flat("GuGoldLow", "#d98a10", RUBBER), "amber": flat("KroAmber", "#ff9d1c"), "amber_hot": flat("KroAmberHot", "#ffe06a"), "cyan": flat("KroCyan", "#2ee6f0", RUBBER), "leather": flat("KroLeather", "#8a3f22", RUBBER),
        "steel": flat("ReSteel", "#bccbee", RUBBER), "steel_low": flat("ReSteelLow", "#6478b8", RUBBER), "coil": flat("ReCoil", "#c2602a", SATIN), "turn": flat("ReTurn", "#ffb060", RUBBER), "tape": flat("KroTape", "#2f8cff", RUBBER), "body": flat("KroRemote", "#3a3052", RUBBER),
        "lcd": flat("KroLcd", "#5dffa4"), "key": flat("KroKey", "#c9c2e4", RUBBER), "pink": flat("KroPink", "#ff2e88", RUBBER), "yellow": flat("KroYellow", "#ffe24a", RUBBER), "iris": flat("KroIris", "#12a79c"), "bubble": flat("KroBubble", "#a8f0ff"),
        "film": flat("KroFilm", "#4a2130"), "hole": flat("CenHole", "#fff2d8"), "frames": [flat("KroFrame%d" % i, c) for i, c in enumerate(("#ffb42e", "#22d0c8", "#ff4a9a"))],
    }


# ---------------------------------------------------------------- пальто


def legs_at(H, p):
    """Бедро, колено и щиколотка каждой ноги: пальто должно обойти колени, а не пропустить их сквозь себя."""
    out = {}
    for side, foot, _, _ in p["feet"]:
        hip = H @ V((0.0, side * 0.085, -0.050))
        out[side] = (hip, *bent(hip, foot, THIGH, SHIN, p.get("knees") or H.to_3x3() @ V((1, side * 0.22, 0.05))))
    return out


def coat_rows(H, C, p):
    """Сечения пальто снизу вверх: подол, колени, бёдра, пояс, рёбра, грудь, плечи, ворот. Полы болтаются сами по себе,
    но колени и голени их раздвигают."""
    fore, aside = p.get("skirt", (0.0, 0.0))
    flare = p.get("flare", 0.0)  # полы раздуло: на столько метров подол шире
    straight = -H.to_euler("ZYX").y  # полы висят отвесно, как бы ни наклонился таз
    low = H @ place((fore, aside, 0.0), pitch=straight)
    knee = H @ place((fore * 0.45, aside * 0.45, 0.0), pitch=straight * 0.7)
    legs = legs_at(H, p)

    def around(frame, z, spots, room, x, rx, ry):
        """Сечение, которое охватывает точки spots с запасом room."""
        back = frame.inverted()
        near = [back @ q for q in spots]
        front, rear = max([x + rx] + [q.x + room for q in near]), min([x - rx] + [q.x - room for q in near])
        middle, half, wide = (front + rear) / 2, (front - rear) / 2, max([ry] + [abs(q.y) + room for q in near])
        # Колено стоит наискосок: овал, которого хватает вперёд и вбок, между ними уже — раздать его до самой точки.
        far = max(math.hypot((q.x - middle) / max(0.05, half - room), q.y / max(0.05, wide - room)) for q in near)
        return (frame, middle, z, half * max(1.0, 1 + (far - 1) * 0.55), wide * max(1.0, 1 + (far - 1) * 0.55))

    def shin(leg, z):  # точка голени на высоте z от таза
        _, bend, ankle = leg
        return bend.lerp(ankle, max(0.0, min(1.0, (bend.z - (H.translation.z + z)) / max(0.05, bend.z - ankle.z))))

    back = knee.inverted()
    high = max(-0.460, min(-0.300, max((back @ leg[1]).z for leg in legs.values()) - 0.03))  # нога поднята — и колено под полой выше
    thighs = [leg[0].lerp(leg[1], 0.35) for leg in legs.values()]
    return (
        around(low, -0.860, [shin(leg, -0.86) for leg in legs.values()], 0.112, -0.010, 0.205 + flare, 0.255 + flare), around(knee, high, [leg[1] for leg in legs.values()], 0.088, 0.000, 0.180 + flare * 0.45, 0.228 + flare * 0.45),
        around(H, -0.060, thighs, 0.095, 0.004, 0.162, 0.200), (H, 0.004, 0.130, 0.122, 0.150),
        (C, 0.012, -0.050, 0.136, 0.172), (C, 0.006, 0.075, 0.138, 0.200), (C, -0.008, 0.180, 0.108, 0.182), (C, -0.010, 0.255, 0.070, 0.090),
    )


def cloth(f, rows, span, near, far, grow, material, line=0.014, thick=0.018, steps=(28, 60), wave=0.0):
    """Ткань по поверхности rows. wave — насколько она идёт складками: у подола глубже, к поясу сходят на нет."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("Flow")
    nt, na = steps
    sheets, where = ([], []), {}
    for i in range(nt + 1):
        t = span[0] + (span[1] - span[0]) * i / nt
        a0, a1 = near(t), far(t)
        deep = wave * max(0.0, 1 - t / WAIST) ** 0.8
        for sheet, lift in zip(sheets, (grow, grow - thick)):
            row = []
            for k in range(na + 1):
                a = a0 + (a1 - a0) * k / na
                row.append(bm.verts.new(on(rows, t, a, lift + deep * math.sin(a * 9.0 + 0.7) * (0.6 + 0.4 * math.sin(a * 2.0)))))
                where[row[-1]] = (t * 0.16, a * 0.25)
            sheet.append(row)
    outer, inner = sheets
    faces = []
    for i in range(nt):
        for k in range(na):
            faces.append((outer[i][k], outer[i][k + 1], outer[i + 1][k + 1], outer[i + 1][k]))
            faces.append((inner[i][k], inner[i + 1][k], inner[i + 1][k + 1], inner[i][k + 1]))
        for k in (0, na):
            faces.append((outer[i][k], outer[i + 1][k], inner[i + 1][k], inner[i][k]))
    for k in range(na):
        for i in (0, nt):
            faces.append((outer[i][k], outer[i][k + 1], inner[i][k + 1], inner[i][k]))
    for corners in faces:
        face = bm.faces.new(corners)
        for corner in face.loops:
            corner[uv].uv = where[corner.vert]
    return f.mesh(bm, material, line)


STARS = (  # высота, угол, размер
    (0.62, 0.92, 0.044), (0.95, 1.55, 0.034), (0.58, 2.15, 0.040), (1.35, 2.05, 0.026), (0.60, 3.75, 0.044), (1.05, 4.15, 0.030), (0.62, 4.75, 0.036), (1.45, 0.98, 0.026),
    (0.66, 5.62, 0.036), (1.52, 5.72, 0.026), (1.80, 3.85, 0.022), (1.86, 2.40, 0.022), (4.45, 2.05, 0.024), (4.40, 4.25, 0.024),
)


def hem(f, m, rows, gap):
    """Кайма по подолу — настоящая плёнка: перфорация и цветные кадры."""
    cloth(f, rows, (0.0, 0.34), gap, lambda t: 2 * math.pi - gap(t), 0.040, m["film"], line=0.012, thick=0.014, steps=(5, 96), wave=0.020)
    holes, frames = [], [[], [], []]
    first, last = gap(0.0) + 0.06, 2 * math.pi - gap(0.0) - 0.06

    def flat_at(t, a):  # складки подола те же, что у ткани
        wave = 0.020 * (1 - t / WAIST) ** 0.8 * math.sin(a * 9.0 + 0.7) * (0.6 + 0.4 * math.sin(a * 2.0))
        return seat(rows, t, a, 0.043 + wave)

    count = 26
    for n in range(count):
        a = first + (last - first) * (n + 0.5) / count
        frames[n % 3].append((flat_at(0.17, a), (0, 0, 0), (0.007, 0.047, 0.056)))
    for n in range(count * 3):
        a = first + (last - first) * (n + 0.5) / count / 3
        for t in (0.040, 0.300):
            holes.append((flat_at(t, a), (0, 0, 0), (0.007, 0.010, 0.012)))
    bricks(f, holes, m["hole"])
    for tone, items in zip(m["frames"], frames):
        bricks(f, items, tone)


def coat(f, m, H, C, rows):
    gap = lambda t: table(GAP, t)  # noqa: E731
    back = lambda t: 2 * math.pi - gap(t)  # noqa: E731
    cloth(f, rows, (0.0, 7.0), gap, back, 0.030, m["coat"], line=0.017, thick=0.014, steps=(56, 96), wave=0.020)
    cloth(f, rows, (0.02, 6.6), lambda t: gap(t) + 0.02, lambda t: back(t) - 0.02, 0.013, m["lining"], line=0, thick=0.008, steps=(40, 72), wave=0.020)
    hem(f, m, rows, gap)
    for t, a, size in STARS:  # звёзды: гуще у подола, кверху гаснут
        shape(f, seat(rows, t, a, 0.056, roll=t * 3), rays(4, size, size * 0.36), 0.008, m["brass"], line=0.007)
    for side in (1, -1):  # золотой кант по борту
        edge = [on(rows, t, side * gap(t), 0.036) for t in [0.02 + (6.9 - 0.02) * i / 26 for i in range(27)]]
        f.tube(edge, (0.0090,) * 27, m["brass"], line=0.007, sides=8, per=2)
    for side in (1, -1):
        # Угол полы отвёрнут, видно подкладку; дальше лацкан.
        turned = ((0.0, 0.40), (0.9, 0.20), (1.9, 0.02))
        near, far = (lambda t: gap(t) - 0.03), (lambda t: gap(t) + table(turned, t))
        near, far = (near, far) if side > 0 else ((lambda t: -(gap(t) + table(turned, t))), (lambda t: -(gap(t) - 0.03)))
        cloth(f, rows, (0.02, 1.85), near, far, 0.046, m["lining"], line=0.011, thick=0.010, steps=(22, 8), wave=0.020)
        wide = ((3.7, 0.01), (5.0, 0.36), (6.2, 0.34))
        near, far = (lambda t: gap(t) - 0.02), (lambda t: gap(t) + table(wide, t))
        near, far = (near, far) if side > 0 else ((lambda t: -(gap(t) + table(wide, t))), (lambda t: -(gap(t) - 0.02)))
        cloth(f, rows, (3.7, 6.2), near, far, 0.044, m["lining"], line=0.012, thick=0.012, steps=(20, 8))
        # Карман с клапаном: из правого свисает плёнка, из левого торчат отвёртка и кусачки.
        a0, a1 = (0.72, 1.36) if side > 0 else (-1.36, -0.72)
        cloth(f, rows, (1.62, 2.12), lambda t: a0, lambda t: a1, 0.044, m["coat"], line=0.012, thick=0.012, steps=(6, 12))
        cloth(f, rows, (1.98, 2.18), lambda t: a0 - 0.03, lambda t: a1 + 0.03, 0.054, m["coat_low"], line=0.011, thick=0.012, steps=(4, 12))
        knob = seat(rows, 2.03, side * 1.04, 0.058)
        f.disc(knob, (0, 0, 0), 0.015, 0.010, m["brass"], line=0.007, sides=20)
        for t, a, dt, da in ((3.35, 0.16, 0.42, 0.30), (3.35, 0.22, 0.30, 0.44), (2.65, 0.16, -0.40, 0.22), (2.65, 0.30, -0.46, 0.30), (2.65, 0.90, -0.40, 0.08), (3.35, 1.10, 0.36, 0.05)):  # ткань собрана под поясом
            f.crease([on(rows, t + dt * k, side * (a + da * k), 0.031) for k in (0.0, 0.5, 1.0)], 0.0075)
    for t, a in ((3.95, 0.40), (4.65, 0.48)):  # пуговицы в два ряда — крышки от коробок с плёнкой
        for side in (1, -1):
            knob = seat(rows, t, side * (gap(t) + (0.24 if t < 4.5 else 0.44)), 0.062)
            f.disc(knob, (0, 0, 0), 0.021, 0.014, m["brass"], line=0.009, sides=26)
            f.disc(knob, (0.008, 0, 0), 0.011, 0.005, m["brass_low"], line=0, sides=20)
    # Сзади — разрез с подкладкой, над ним две пуговицы и песочные часы: его знак.
    slit = lambda t: 0.16 * max(0.0, 1 - t / 1.7)  # noqa: E731
    cloth(f, rows, (0.0, 1.65), lambda t: math.pi - slit(t), lambda t: math.pi + slit(t), 0.036, m["lining"], line=0.010, thick=0.010, steps=(20, 6), wave=0.020)
    f.crease([on(rows, t, math.pi, 0.034) for t in (1.6, 2.2, 2.75)], 0.008)
    for a in (-0.34, 0.34):
        knob = seat(rows, 2.55, math.pi + a, 0.040)
        f.disc(knob, (0, 0, 0), 0.021, 0.014, m["brass"], line=0.009, sides=26)
        for da in (-0.10, 0.12):
            f.crease([on(rows, t, math.pi + a + da * k, 0.033) for t, k in ((2.45, 0.6), (1.7, 1.2), (0.7, 1.6))], 0.008)
    glass = seat(rows, 1.35, math.pi - 0.46, 0.050) @ mathutils.Matrix.Scale(1.45, 4)
    for up in (1, -1):
        shape(f, glass, [(-0.040, up * 0.052), (0.040, up * 0.052), (0.004, 0.0), (-0.004, 0.0)], 0.010, m["amber"], line=0.009)
        f.box(glass, (0, 0, up * 0.058), (0.016, 0.104, 0.016), m["brass"], line=0.009, bevel=0.004)
    # Заплатка на поле: пришита цветными нитками.
    patch = seat(rows, 1.02, -1.18, 0.052, roll=0.16)
    f.box(patch, (0, 0, 0), (0.012, 0.110, 0.100), m["mitt"], line=0.010, bevel=0.010)
    for k in range(-1, 2):
        for y, z, ty, tz in ((k * 0.034, 0.050, 0, 0.020), (k * 0.034, -0.050, 0, 0.020), (0.055, k * 0.032, 0.020, 0), (-0.055, k * 0.032, 0.020, 0)):
            f.tube([patch @ V((0.010, y - ty / 2, z - tz / 2)), patch @ V((0.010, y + ty / 2, z + tz / 2))], (0.0042, 0.0042), m["pink"], line=0.003, sides=8)
    # Обрезки плёнки из кармана.
    root = on(rows, 2.08, -1.02, 0.040)
    out = (on(rows, 2.08, -1.02, 0.2) - root).normalized()
    film(f, m, [root + out * 0.004, root + out * 0.030 + V((0, 0, 0.030)), root + out * 0.052 - V((0, 0, 0.030)), root + out * 0.040 - V((0, 0, 0.130)), root + out * 0.062 - V((0, 0, 0.210))], up=out, wide=0.028)
    pen = seat(rows, 2.10, 0.96, 0.040, roll=0.12)
    f.tube([pen @ V((0, 0, -0.02)), pen @ V((0, 0, 0.055))], (0.014, 0.016), m["red"], line=0.009, sides=14)
    pen = seat(rows, 2.10, 1.12, 0.040, roll=-0.10)
    f.tube([pen @ V((0, 0, -0.02)), pen @ V((0, 0, 0.035))], (0.012, 0.012), m["yellow"], line=0.009, sides=14)


def middle(f, m, H, C, p):
    """Под пальто: жилет в полоску, рубашка, пояс с пряжкой-катушкой."""
    f.loft([(H, 0.0, 0, -0.110, 0.115, 0.150), (H, 0.0, 0, 0.0, 0.140, 0.178), (H, 0.006, 0, 0.130, 0.116, 0.144)], m["pants"], line=0.012)
    f.loft([(H, 0.010, 0, 0.060, 0.128, 0.150), (H, 0.010, 0, 0.140, 0.120, 0.142), (C, 0.016, 0, -0.050, 0.134, 0.160), (C, 0.010, 0, 0.085, 0.132, 0.180), (C, 0.0, 0, 0.170, 0.095, 0.150)], m["vest"])
    f.loft([(C, 0.014, 0, 0.110, 0.110, 0.080), (C, 0.006, 0, 0.190, 0.098, 0.100), (C, 0.010, 0, 0.270, 0.076, 0.078)], m["shirt"], line=0.010)


def belt(f, m, rows):
    cloth(f, rows, (2.78, 3.18), lambda t: -math.pi, lambda t: math.pi, 0.042, m["leather"], line=0.014, thick=0.018, steps=(4, 64))
    b = seat(rows, 2.98, 0.0, 0.056)
    f.disc(b, (0, 0, 0), 0.050, 0.020, m["brass"], line=0.012, sides=36)
    f.disc(b, (0.010, 0, 0), 0.036, 0.008, m["brass_low"], line=0.005, sides=30)
    for k in range(5):
        a = math.pi / 2 + k * 2 * math.pi / 5
        f.disc(b, (0.015, math.cos(a) * 0.022, math.sin(a) * 0.022), 0.0085, 0.004, m["dark"], line=0, sides=14)
    f.disc(b, (0.016, 0, 0), 0.007, 0.006, m["brass"], line=0.004, sides=14)
    can = seat(rows, 2.52, 1.42, 0.075)  # коробка с плёнкой на поясе
    f.disc(can, (0, 0, 0), 0.078, 0.046, m["steel"], line=0.013, sides=40)
    f.disc(can, (0.022, 0, 0), 0.062, 0.010, m["mitt_low"], line=0.007, sides=36)
    f.disc(can, (0.028, 0, 0), 0.030, 0.006, m["shirt"], line=0.005, sides=28)
    f.tube([can @ V((0, 0, 0.070)), on(rows, 2.95, 1.42, 0.058)], (0.017, 0.017), m["leather"], line=0.009, sides=12)
    tail = [on(rows, 2.98, -0.20, 0.052), on(rows, 2.90, -0.44, 0.060), on(rows, 2.55, -0.56, 0.066), on(rows, 2.20, -0.58, 0.060)]
    f.tube(tail, (0.026, 0.026, 0.026, 0.020), m["leather"], line=0.011, squash=0.3, up=on(rows, 2.7, -0.4, 0.2) - on(rows, 2.7, -0.4, 0.0))


def collar(f, m, C):
    """Каракулевый воротник: завитки в два ряда."""
    path = [(0.150, 0.082, 0.120), (0.104, 0.128, 0.205), (0.010, 0.150, 0.262), (-0.080, 0.096, 0.300), (-0.105, 0.0, 0.312), (-0.080, -0.096, 0.300), (0.010, -0.150, 0.262), (0.104, -0.128, 0.205), (0.150, -0.082, 0.120)]
    f.tube([C @ V(q) for q in path], (0.034, 0.056, 0.062, 0.062, 0.062, 0.062, 0.062, 0.056, 0.034), m["fur"], line=0.015, sides=22)
    n = 30
    for k in range(n):
        q = k / (n - 1) * (len(path) - 1)
        i = min(int(q), len(path) - 2)
        at = V(path[i]).lerp(V(path[i + 1]), q - i)
        away = V((at.x * 0.8, at.y, 0)).normalized()
        thick = 0.034 + 0.026 * min(1.0, q, len(path) - 1 - q)
        for lift, out in ((0.30, 0.80), (-0.35, 0.80), (0.92, 0.10)):
            jitter = 0.10 * math.sin(k * 2.3 + lift * 5)
            f.ball(C, at + away * thick * (out + jitter) + V((0, 0, thick * (lift + jitter))), (0.021, 0.021, 0.020), m["fur"], line=0.006, detail=12)


# ---------------------------------------------------------------- ноги


def boot(f, m, foot, pitch, yaw, leg):
    """Валенок в блестящей галоше с красной байкой внутри."""
    a = place(foot, pitch=pitch, yaw=yaw)
    top = foot + leg * 0.255
    f.tube([top, foot + leg * 0.15, foot + leg * 0.02, a @ V((-0.004, 0, -0.045))], (0.094, 0.085, 0.082, 0.080), m["felt"], line=0.015)
    f.tube([a @ V((-0.010, 0, -0.050)), a @ V((0.070, 0, -0.050)), a @ V((0.150, 0, -0.062))], (0.078, 0.080, 0.070), m["felt"], squash=0.80)
    f.tube([top + leg * 0.004, top - leg * 0.026], (0.101, 0.100), m["felt_low"], line=0.011)
    for lift, tone in ((0.190, "red"), (0.160, "mitt")):  # вышитый поясок
        f.tube([foot + leg * lift, foot + leg * (lift - 0.012)], (0.0945, 0.0940), m[tone], line=0)
    base = a @ place((0.060, 0, 0.0))
    f.outsole(base, [(-0.115, -0.010), (-0.108, 0.000), (-0.094, 0.000), (-0.090, -0.006)], m["rubber"], length=0.182, width=0.090, line=0.013)
    f.outsole(base, [(-0.094, -0.008), (-0.082, 0.002), (-0.064, 0.004), (-0.046, -0.002), (-0.032, -0.014)], m["rubber"], length=0.182, width=0.092, line=0.013)
    f.outsole(base, [(-0.036, -0.010), (-0.026, -0.010), (-0.024, -0.016)], m["red"], length=0.182, width=0.092, line=0.008)
    f.ball(a, (0.170, 0, -0.060), (0.074, 0.080, 0.056), m["rubber"], line=0.013)
    f.ball(a, (0.206, -0.028, -0.020), (0.018, 0.022, 0.008), m["white"], line=0, detail=12)
    out = (V((0, 0, 1)) - leg * leg.z).normalized() if abs(leg.z) < 0.98 else a.to_3x3() @ V((1, 0, 0))
    f.crease([foot + leg * 0.085 + out * 0.070 + a.to_3x3() @ V((0, 0.045, 0)), foot + leg * 0.070 + a.to_3x3() @ V((0.088, 0, 0)), foot + leg * 0.090 + a.to_3x3() @ V((0.070, -0.045, 0))], 0.008)


def leg_of(f, m, H, p, side, pitch, yaw):
    hip, knee, ankle = legs_at(H, p)[side]
    way = (knee - ankle).normalized()
    boot(f, m, ankle, pitch, yaw, way)
    f.tube([hip, hip.lerp(knee, 0.5), knee, ankle + way * 0.22], (0.092, 0.082, 0.072, 0.078), m["pants"])


# ---------------------------------------------------------------- бобина за спиной


def reel(f, m, C, p):
    """Две стальные щеки с пятью вырезами, между ними плёнка. Сидит на ремнях, как рюкзак; хвост плёнки волочится следом."""
    k = 3.45
    a = C @ place(REEL, pitch=p.get("reel_lean", -0.16), yaw=-0.10) @ place((0, 0, 0), roll=p.get("reel", 0.0))
    turn = a.to_3x3()
    f.disc(a, (0, 0, 0), 0.092 * k, 0.074, m["coil"], line=0.012, sides=72)
    for face in (-1, 1):
        x = face * 0.052
        loop(f, a, x, 0.119 * k, 0.0085 * k, m["steel"], line=0.015, turns=72)
        loop(f, a, x + face * 0.010, 0.108 * k, 0.0022 * k, m["steel_low"], line=0, turns=72)
        for n in range(5):
            t = math.pi / 2 + (n + 0.5) * 2 * math.pi / 5
            y, z = math.cos(t) * k, math.sin(t) * k
            f.tube([a @ V((x, y * 0.026, z * 0.026)), a @ V((x, y * 0.066, z * 0.066)), a @ V((x, y * 0.098, z * 0.098))], (0.0235 * k, 0.0120 * k, 0.0230 * k), m["steel"], squash=0.20, up=turn @ V((1, 0, 0)), line=0.012)
            f.disc(a, (x + face * 0.018, y * 0.1165, z * 0.1165), 0.015, 0.008, m["brass"], line=0.006, sides=18)
        f.disc(a, (x, 0, 0), 0.040 * k, 0.026, m["steel"], line=0.012, sides=48)
        for n in range(6):  # витки в вырезах
            loop(f, a, face * 0.0385, (0.050 + n * 0.0078) * k, 0.0012 * k, m["turn"], line=0, turns=60)
        f.disc(a, (x + face * 0.020, 0, 0), 0.027 * k, 0.018, m["brass"], line=0.012, sides=40)
    f.disc(a, (-0.088, 0, 0), 0.013 * k, 0.020, m["dark"], line=0.008, sides=24)
    # Рукоятка перемотки.
    f.tube([a @ V((-0.092, 0, 0)), a @ V((-0.104, 0.05, 0.10))], (0.014, 0.014), m["brass_low"], line=0.009, sides=12)
    f.tube([a @ V((-0.100, 0.05, 0.10)), a @ V((-0.150, 0.05, 0.10))], (0.020, 0.022), m["red"], line=0.010, sides=16)
    edge = C @ place(REEL)
    points = p.get("tail") or [edge @ V((0.0, -0.315, -0.020)), edge @ V((0.0, -0.300, -0.190)), edge @ V((-0.040, -0.215, -0.420)), edge @ V((-0.130, -0.150, -0.660)), edge @ V((-0.110, -0.250, -0.900)), edge @ V((-0.210, -0.330, -1.010)), edge @ V((-0.350, -0.270, -0.930))]
    drift = V(p.get("sway", (0.0, 0.0, 0.0)))  # куда унесло хвост: у бобины он держится, к концу летит
    points = [q + drift * (k / (len(points) - 1)) ** 1.4 for k, q in enumerate(points)]
    film(f, m, points, up=C.to_3x3() @ V((1, -0.25, 0.1)), wide=0.040)


def straps(f, m, C, rows):
    """Ремни бобины: через плечи под мышки, на груди латунные пряжки."""
    for side in (1, -1):
        path = [C @ V((-0.150, side * 0.120, 0.150)), C @ V((-0.070, side * 0.128, 0.245)), on(rows, 6.05, side * 1.05, 0.050), on(rows, 5.2, side * 0.98, 0.052), on(rows, 4.3, side * 1.12, 0.050), on(rows, 3.7, side * 1.55, 0.046), C @ V((-0.140, side * 0.130, -0.060))]
        f.tube(path, (0.027,) * 7, m["leather"], line=0.011, squash=0.34, up=on(rows, 5.0, side * 1.1, 0.3) - on(rows, 5.0, side * 1.1, 0.0))
        b = seat(rows, 4.85, side * 1.02, 0.066)
        f.box(b, (0, 0, 0), (0.014, 0.072, 0.048), m["brass"], line=0.010, bevel=0.006)
        f.box(b, (0.006, 0, 0), (0.010, 0.044, 0.022), m["leather"], line=0.004, bevel=0.002)


# ---------------------------------------------------------------- голова


def goggles(f, m, D, down):
    """Очки с линзами от проектора: латунные стаканы, янтарное стекло, у левого откидная голубая лупа."""
    pitch, x, z = -0.72 * (1 - down), 0.118 + 0.046 * down, 0.148 - 0.132 * down
    g = D @ place((x, 0, z), pitch=pitch)
    strap = [(0.0, 0.110), (-0.070, 0.158), (-0.165, 0.110), (-0.195, 0.0), (-0.165, -0.110), (-0.070, -0.158), (0.0, -0.110)]
    lift = 0.030 * (1 - down)
    f.tube([D @ V((x + sx, y, z - 0.004 + lift * min(1.0, -sx * 6))) for sx, y in strap], (0.022,) * 7, m["leather"], line=0.010, squash=0.42, up=(1, 0, 0.2))
    f.tube([g @ V((0.010, -0.034, 0.004)), g @ V((0.022, 0, 0.012)), g @ V((0.010, 0.034, 0.004))], (0.012, 0.011, 0.012), m["brass_low"], line=0.008, sides=12)
    for side in (1, -1):
        c = g @ place((0.0, side * 0.073, 0.0), yaw=side * 0.20)
        f.tube([c @ V((-0.030, 0, 0)), c @ V((0.016, 0, 0))], (0.062, 0.058), m["leather"], line=0.011, caps=False, sides=32)
        f.tube([c @ V((0.004, 0, 0)), c @ V((0.044, 0, 0))], (0.060, 0.064), m["brass"], line=0.012, caps=False, sides=36)
        loop(f, c, 0.046, 0.058, 0.0115, m["brass"], line=0.009)
        loop(f, c, 0.020, 0.0615, 0.0045, m["brass_low"], line=0)
        f.disc(c, (0.040, 0, 0), 0.055, 0.010, m["amber"], line=0, sides=36)
        f.ball(c, (0.046, -0.018, 0.018), (0.004, 0.020, 0.011), m["amber_hot"], line=0, turn=(0.7, 0, 0), detail=14)
        f.ball(c, (0.046, 0.022, -0.020), (0.003, 0.009, 0.006), m["amber_hot"], line=0, turn=(0.7, 0, 0), detail=10)
    lens = g @ place((0.052, 0.128, 0.062), yaw=0.35, roll=-0.5)
    f.tube([g @ V((0.040, 0.112, 0.022)), g @ V((0.050, 0.122, 0.044))], (0.009, 0.009), m["steel"], line=0.007, sides=10)
    loop(f, lens, 0, 0.036, 0.0075, m["steel"], line=0.008, turns=30)
    f.disc(lens, (0, 0, 0), 0.034, 0.005, m["cyan"], line=0, sides=28)


def lock(f, m, D, root, way, long, thick, twist, tone="hair", squash=0.62):
    """Прядь с острым концом."""
    way, root = V(way).normalized(), V(root)
    mid = root + way * long * 0.5
    tip = mid + (way * 0.6 + V(twist) * 0.5).normalized() * long * 0.62
    f.tube([D @ (root - way * 0.03), D @ mid, D @ tip], (thick, thick * 0.92, 0.002), m[tone], squash=squash, up=D.to_3x3() @ V((-way.z, 0.3, way.x)), sides=16, line=0.013)


def hair(f, m, D, p):
    """Лысина, а вокруг неё белые вихры, отнесённые назад, будто он всё время едет навстречу ветру."""
    fly = p.get("hair", 0.0)
    f.loft([(D, -0.036, 0, -0.085, 0.112, 0.138), (D, -0.040, 0, -0.030, 0.130, 0.152), (D, -0.040, 0, 0.045, 0.128, 0.146), (D, -0.044, 0, 0.090, 0.104, 0.116)], m["hair_low"], line=0.012)
    for side in (1, -1):
        for x, y, z, way, long, thick, twist in (
            (0.020, 0.140, 0.060, (-0.55, 0.75, 0.70), 0.150, 0.040, (-0.6, 0.2, 0.5)), (-0.020, 0.146, 0.030, (-0.60, 0.90, 0.30), 0.190, 0.046, (-0.7, 0.1, 0.5)), (-0.030, 0.142, -0.020, (-0.60, 0.95, -0.05), 0.180, 0.046, (-0.6, 0.0, 0.7)),
            (-0.040, 0.128, -0.070, (-0.55, 0.85, -0.45), 0.150, 0.042, (-0.5, 0.2, 0.4)), (-0.090, 0.105, 0.070, (-0.80, 0.50, 0.70), 0.170, 0.046, (-0.7, 0.0, 0.4)), (-0.110, 0.080, 0.010, (-0.95, 0.45, 0.20), 0.180, 0.050, (-0.6, 0.0, 0.6)), (-0.110, 0.060, -0.060, (-0.95, 0.35, -0.35), 0.150, 0.046, (-0.4, 0.0, 0.5)),
        ):
            lock(f, m, D, (x, side * y, z), (way[0] - fly, side * way[1], way[2] + fly * 0.6), long, thick, (twist[0], side * twist[1], twist[2]), "hair")
    lock(f, m, D, (0.030, 0.012, 0.176), (0.25, 0.25, 1.0), 0.120, 0.017, (0.9, 0.4, -0.3), "hair")  # последний волос на макушке
    lock(f, m, D, (0.010, -0.012, 0.176), (-0.10, -0.35, 1.0), 0.095, 0.015, (-0.5, -0.8, 0.1), "hair")


def beard(f, m, D, C, H, p):
    """Борода лежит на груди и сужается к поясу; ниже середины её держит бантик из плёнки."""
    fore, aside, lift = p.get("beard", (0.0, 0.0, 0.0))
    jaw = D @ V((0.105, 0, -0.150))
    mid = (C @ V((0.232 + fore * 0.45, aside * 0.35 - 0.020, 0.085 + lift * 0.35))).lerp(D @ V((0.150, 0, -0.330)), 0.30)
    knot = C @ V((0.240 + fore * 0.75, aside * 0.7 + 0.020, -0.085 + lift * 0.6))
    tip = H @ V((0.255 + fore, aside + 0.055, 0.035 + lift))
    side_way = C.to_3x3() @ V((0, 1, 0))
    out = C.to_3x3() @ V((1, 0, 0.1))
    f.tube([jaw, jaw.lerp(mid, 0.55) + out * 0.018, mid, knot], (0.108, 0.122, 0.092, 0.036), m["hair"], line=0.016, squash=0.62, up=out, sides=28, per=8)
    for side in (1, -1):  # баки спускаются в бороду
        f.tube([D @ V((0.020, side * 0.150, -0.020)), D @ V((0.066, side * 0.150, -0.110)), jaw.lerp(mid, 0.45) + side_way * side * 0.094, mid.lerp(knot, 0.35) + side_way * side * 0.062, knot + side_way * side * 0.012], (0.024, 0.052, 0.056, 0.040, 0.014), m["hair"], line=0.013, squash=0.66, up=out, sides=18)
        f.tube([jaw + side_way * side * 0.050 + out * 0.040, jaw.lerp(mid, 0.6) + side_way * side * 0.052 + out * 0.085, mid + side_way * side * 0.040 + out * 0.062, knot + out * 0.016], (0.034, 0.046, 0.036, 0.012), m["hair"], line=0.011, squash=0.6, up=out, sides=16)
    for y0, y1, a, b in ((-0.030, -0.018, 0.25, 0.95), (0.026, 0.014, 0.40, 1.05), (0.074, 0.048, 0.30, 0.90), (-0.076, -0.050, 0.35, 0.90)):  # пряди
        spots = [jaw.lerp(mid, a) + side_way * y0 + out * 0.112, jaw.lerp(mid, (a + b) / 2) + side_way * (y0 + y1) / 2 + out * 0.108, jaw.lerp(mid, b) + side_way * y1 + out * 0.086]
        f.crease(spots, 0.0075)
    # Ниже бантика — кисточка.
    for y, long in ((-0.030, 0.86), (0.028, 0.90), (0.0, 1.0)):
        end = knot.lerp(tip, long) + side_way * y * 1.5
        f.tube([knot - (tip - knot) * 0.05, knot.lerp(end, 0.5) + side_way * y * 0.9 + out * 0.010, end + side_way * 0.012], (0.024, 0.040, 0.002), m["hair"], line=0.012, squash=0.7, up=out, sides=14)
    film(f, m, [knot + side_way * 0.040 - out * 0.020, knot + side_way * 0.030 + out * 0.034, knot - side_way * 0.030 + out * 0.034, knot - side_way * 0.040 - out * 0.020], up=out, wide=0.021)
    for side in (1, -1):
        film(f, m, [knot + out * 0.040, knot + side_way * side * 0.050 + out * 0.054 + V((0, 0, 0.034)), knot + side_way * side * 0.098 + out * 0.038 + V((0, 0, 0.006))], up=out, wide=0.024)
        film(f, m, [knot + out * 0.040, knot + side_way * side * 0.056 + out * 0.058 - V((0, 0, 0.036)), knot + side_way * side * 0.092 + out * 0.052 - V((0, 0, 0.088))], up=out, wide=0.021)
    f.ball(place(knot + out * 0.052), (0, 0, 0), (0.018, 0.022, 0.020), m["red"], line=0.009, detail=16)


def mouth_of(f, m, D, kind):
    ink = f.stroke()
    if kind in ("shout", "laugh"):
        tall = 0.036 if kind == "shout" else 0.028
        f.ball(D, (0.182, 0, -0.158), (0.030, 0.046, tall), ink, line=0.008, detail=24)
        f.ball(D, (0.204, 0, -0.176), (0.012, 0.030, 0.012), flat("Tongue", "#ff5a6e"), line=0, detail=14)
        f.box(D, (0.206, 0.014, -0.136), (0.010, 0.018, 0.016), m["white"], line=0, bevel=0.002)  # единственный зуб
    elif kind == "oh":
        f.ball(D, (0.196, 0, -0.152), (0.018, 0.020, 0.023), ink, line=0.008, detail=20)
    elif kind == "smile":
        f.tube([D @ V((0.196, -0.040, -0.136)), D @ V((0.216, 0, -0.152)), D @ V((0.196, 0.040, -0.136))], (0.003, 0.0085, 0.003), ink, line=0, sides=8)


def head(f, m, D, p):
    kind, lid_left, lid_right, brow_left, brow_right, anger, gaze, big = p["face"]
    turn = D.to_3x3()
    lift = p.get("stache", 0.0)
    f.tube([D @ V((-0.070, 0, -0.300)), D @ V((-0.030, 0, -0.100))], (0.070, 0.076), m["skin"])
    f.loft([  # череп: узкое лицо, высокий лоб, лысина
        (D, 0.050, 0, -0.176, 0.060, 0.062), (D, 0.036, 0, -0.150, 0.098, 0.096), (D, 0.018, 0, -0.080, 0.132, 0.128), (D, 0.008, 0, 0.000, 0.146, 0.142),
        (D, -0.004, 0, 0.080, 0.150, 0.146), (D, -0.010, 0, 0.140, 0.126, 0.124), (D, -0.014, 0, 0.176, 0.076, 0.076), (D, -0.014, 0, 0.187, 0.026, 0.026),
    ], m["skin"], sides=60)
    hair(f, m, D, p)
    for side in (1, -1):
        f.ball(D, (-0.004, side * 0.156, -0.010), (0.034, 0.022, 0.056), m["skin"], line=0.013, turn=(0, 0, side * 0.35))
        f.crease([D @ V((0.020, side * 0.171, 0.022)), D @ V((0.004, side * 0.181, -0.006)), D @ V((0.018, side * 0.171, -0.036))], 0.007)
        f.ball(D, (0.128, side * 0.084, -0.056), (0.013, 0.031, 0.019), m["blush"], line=0, turn=(0, 0, side * 0.66))
        lid = lid_left if side > 0 else lid_right
        at = V((0.128, side * 0.066, 0.012))
        wide, tall = 0.043 * big, 0.049 * big
        f.eye(D, at, side * 0.40, wide, tall, look=(-0.15 * side + gaze[0], gaze[1]), lid=min(lid, 0.62), blink=lid > 0.9, lid_color=m["skin"], pupil=m["iris"], slant=side * 0.10)
        if lid <= 0.9:
            frame = D @ place(at, yaw=side * 0.40, roll=side * 0.10)
            spot = V((0.0200, (-0.15 * side + gaze[0]) * wide * 0.5, gaze[1] * tall * 0.4 - tall * 0.08))
            f.ball(frame, spot, (0.004, wide * 0.30, tall * 0.34), m["dark"], line=0, detail=16)
            f.ball(frame, spot + V((0.0035, -wide * 0.20, tall * 0.22)), (0.003, wide * 0.16, tall * 0.16), m["white"], line=0, detail=10)
        for drop, long in ((0.044, 0.036), (0.060, 0.026)):  # мешки под глазами в два ряда
            f.crease([D @ V((0.150, side * (0.066 - long), 0.012 - drop)), D @ V((0.148, side * 0.070, 0.002 - drop)), D @ V((0.128, side * (0.070 + long), 0.014 - drop))], 0.006)
        for z in (-0.006, 0.014):  # морщинки у глаз
            f.crease([D @ V((0.098, side * 0.117, z)), D @ V((0.084, side * 0.130, z * 1.6)), D @ V((0.066, side * 0.139, z * 2.4))], 0.0055)
        up = brow_left if side > 0 else brow_right
        for n, (y, z, dx, dz, thick) in enumerate(((0.028, 0.060, 0.034, 0.006, 0.026), (0.062, 0.070, 0.034, 0.030, 0.029), (0.096, 0.064, 0.016, 0.052, 0.025))):  # брови торчат козырьком
            root = V((0.148 - n * 0.012, side * y, z + up - 0.022 * anger * (1 - n * 0.8)))
            f.tube([D @ (root - V((0.018, side * 0.012, 0.006))), D @ (root + V((dx * 0.6, side * 0.016, dz * 0.3))), D @ (root + V((dx * 1.2, side * (0.034 + n * 0.012), dz)))], (thick, thick * 0.9, 0.002), m["hair"], line=0.010, squash=0.72, up=turn @ V((0.5, 0, 1)), sides=14)
    for z, wide in ((0.150, 0.026),):  # складка на лбу над очками
        f.crease([D @ V((0.108, -wide, z)), D @ V((0.114, 0, z + 0.006)), D @ V((0.108, wide, z))], 0.006)
    # Нос: длинный, с горбинкой, кончик красный от сквозняка.
    f.tube([D @ V((0.124, 0, 0.044)), D @ V((0.176, 0, 0.012)), D @ V((0.214, 0, -0.034)), D @ V((0.222, 0, -0.072))], (0.020, 0.030, 0.036, 0.034), m["skin"], line=0.013, squash=0.86, up=turn @ V((0.6, 0, 0.8)), sides=22)
    f.ball(D, (0.228, 0, -0.070), (0.036, 0.037, 0.034), m["nose"], line=0.013)
    f.ball(D, (0.258, -0.012, -0.056), (0.005, 0.011, 0.008), m["white"], line=0, detail=12)
    for side in (1, -1):
        f.ball(D, (0.206, side * 0.032, -0.080), (0.020, 0.016, 0.016), m["nose"], line=0.010, detail=18)
    # Карандаш за ухом.
    c = D @ place((0.010, -0.176, 0.040), yaw=0.24, pitch=-0.10)
    f.tube([c @ V((-0.090, 0, 0)), c @ V((0.080, 0, 0))], (0.0115, 0.0115), m["yellow"], line=0.008, sides=8)
    f.tube([c @ V((0.080, 0, 0)), c @ V((0.108, 0, 0))], (0.011, 0.002), m["shirt"], line=0.007, sides=8)
    f.tube([c @ V((-0.108, 0, 0)), c @ V((-0.092, 0, 0))], (0.013, 0.013), m["pink"], line=0.007, sides=10)
    beard(f, m, D, p["C"], p["H"], p)
    mouth_of(f, m, D, kind)
    for side in (1, -1):  # усы свисают двумя волнами
        f.tube([D @ V((0.212, side * 0.006, -0.104)), D @ V((0.222, side * 0.044, -0.116 + lift * 0.2)), D @ V((0.200, side * 0.100, -0.132 + lift * 0.6)), D @ V((0.178, side * 0.158, -0.120 + lift)), D @ V((0.176, side * 0.196, -0.078 + lift * 1.3)), D @ V((0.184, side * 0.176, -0.046 + lift * 1.3))], (0.022, 0.037, 0.034, 0.024, 0.016, 0.004), m["hair"], line=0.013, squash=0.85, sides=18)
        for y in (0.034, 0.070):
            f.crease([D @ V((0.252 - y * 0.12, side * (y - 0.018), -0.102 + lift * 0.3)), D @ V((0.254 - y * 0.18, side * (y + 0.010), -0.114 + lift * 0.3)), D @ V((0.240 - y * 0.24, side * (y + 0.036), -0.120 + lift * 0.4))], 0.0055)
    goggles(f, m, D, p.get("goggles", 0.0))
    if p.get("bubble", 0.0) > 0.004:  # пузырь из носа: спит
        r = p["bubble"]
        at = V((0.256 + r * 0.80, 0.020 + r * 0.45, -0.086 - r * 0.40))
        f.ball(D, at, (r, r, r), m["bubble"], line=0.010, detail=28)
        f.ball(D, at + V((r * 0.70, -r * 0.45, r * 0.42)), (r * 0.18, r * 0.22, r * 0.26), m["white"], line=0, detail=12)


# ---------------------------------------------------------------- вещи


def remote(f, m, L, k=1.0, is_flat=False):
    """Пульт, который останавливает время: красная кнопка, табло с паузой, корпус перемотан изолентой."""
    if montage.worn:
        return montage.swap(f, montage.stopframe_remote, L, k)
    f.box(L, (0, 0, 0.015 * k), (0.046 * k, 0.104 * k, 0.330 * k), m["body"], line=0.014, bevel=0.016)
    f.box(L, (0.022 * k, 0, 0.020 * k), (0.010 * k, 0.086 * k, 0.296 * k), m["dark"], line=0, bevel=0.004)
    f.box(L, (0.0, 0, 0.186 * k), (0.032 * k, 0.066 * k, 0.026 * k), m["red"], line=0.010, bevel=0.006)
    s = L @ place((0.028 * k, 0, 0.106 * k))
    f.box(s, (0, 0, 0), (0.008, 0.074 * k, 0.060 * k), m["dark" if is_flat else "lcd"], line=0.007, bevel=0.003)
    for y in (-0.013, 0.013):  # пауза
        f.box(s, (0.005, y * k, 0), (0.004, 0.013 * k, 0.038 * k), m["dark"], line=0, bevel=0)
    f.disc(L, (0.030 * k, 0, 0.044 * k), 0.022 * k, 0.018, m["red"], line=0.009, sides=26)
    for row in range(3):
        for col, tone in enumerate(("key", "key", "key") if row else ("pink", "cyan", "yellow")):
            f.box(L, (0.030 * k, (col - 1) * 0.027 * k, (0.006 - row * 0.024) * k), (0.012, 0.019 * k, 0.015 * k), m[tone], line=0.005, bevel=0.003)
    for z in (-0.092, -0.122):
        f.box(L, (0, 0, z * k), (0.054 * k, 0.112 * k, 0.026 * k), m["tape"], line=0.009, bevel=0.012, turn=(0.10 if z > -0.1 else -0.06, 0, 0))
    f.tube([L @ V((-0.010 * k, 0.036 * k, 0.176 * k)), L @ V((-0.014 * k, 0.050 * k, 0.300 * k))], (0.006, 0.005), m["steel"], line=0.006, sides=10)
    f.ball(L, (-0.014 * k, 0.050 * k, 0.306 * k), (0.015, 0.015, 0.015), m["yellow"], line=0.008, detail=16)


def watch(f, m, W, hold, pocket, now=0.0):
    """Карманные часы с откинутой крышкой качаются на цепочке; hold — где её держат, дальше она провисает к жилету."""
    f.disc(W, (0, 0, 0), 0.070, 0.030, m["brass"], line=0.013, sides=40)
    f.disc(W, (0.015, 0, 0), 0.057, 0.008, m["white"], line=0.006, sides=36)
    for n in range(12):
        a = n * math.pi / 6
        f.box(W @ place((0.020, 0, 0)) @ place((0, 0, 0), roll=a), (0, 0, 0.046), (0.003, 0.0065, 0.013 if n % 3 else 0.018), m["dark"], line=0, bevel=0)
    for a, long, tone, wide in ((now, 0.038, "red", 0.009), (now * 0.31 + 2.1, 0.028, "dark", 0.010)):
        f.box(W @ place((0.022, 0, 0)) @ place((0, 0, 0), roll=-a), (0, 0, long / 2), (0.004, wide, long), m[tone], line=0, bevel=0)
    f.ball(W, (0.024, 0, 0), (0.005, 0.007, 0.007), m["dark"], line=0, detail=12)
    lid = W @ place((-0.006, 0.070, 0.0), yaw=-1.95) @ place((0, 0.066, 0))
    f.disc(lid, (0, 0, 0), 0.068, 0.012, m["brass"], line=0.012, sides=40)
    shape(f, lid @ place((-0.008, 0, 0)), rays(6, 0.040, 0.020), 0.006, m["brass_low"], line=0.005)
    f.ball(W, (0, 0, 0.082), (0.012, 0.014, 0.014), m["brass_low"], line=0.008, detail=16)
    ring = W @ V((0, 0, 0.100))
    f.tube([ring, hold], (0.0085, 0.0085), m["brass"], line=0.007, sides=8)
    f.tube([hold, hold.lerp(pocket, 0.35) - V((0, 0, 0.075)), hold.lerp(pocket, 0.72) - V((0, 0, 0.080)), pocket], (0.0085,) * 4, m["brass"], line=0.007, sides=8)
    loop(f, W @ place((0, 0, 0.104), yaw=0.6), 0, 0.016, 0.0055, m["brass"], line=0.006, turns=20)


def arm(f, m, C, p, side):
    doing = p["hands"][side]
    chest = C.to_3x3()
    shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z + p.get("shrug", 0.0)))
    elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
    way = (wrist - elbow).normalized()
    plane = (elbow - shoulder).cross(wrist - elbow)
    plane = plane.normalized() if plane.length > 1e-4 else chest @ V((0, 0, 1))
    f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.5), wrist - way * 0.050], (0.088, 0.084, 0.076, 0.080, 0.092), m["coat"], up=plane, per=8)
    f.tube([wrist - way * 0.105, wrist - way * 0.030], (0.100, 0.106), m["lining"], line=0.013, up=plane, caps=False)  # отворот
    for back_by in (0.112, 0.030):
        f.tube([wrist - way * back_by, wrist - way * (back_by - 0.010)], (0.104, 0.104) if back_by > 0.1 else (0.109, 0.109), m["brass"], line=0.007, up=plane, caps=False)
    f.tube([wrist - way * 0.034, wrist - way * 0.030], (0.090, 0.090), m["coat_low"], line=0, up=plane)
    f.tube([wrist - way * 0.060, wrist + way * 0.012], (0.058, 0.052), m["mitt"], line=0.010, up=plane)
    f.tube([wrist - way * 0.024, wrist - way * 0.008], (0.0595, 0.0580), m["mitt_low"], line=0, up=plane)
    bend = elbow - (shoulder + wrist) / 2
    if bend.length > 0.02:
        bend.normalize()
        f.ball(place(elbow + bend * 0.052), (0, 0, 0), (0.050, 0.050, 0.050), m["leather"], line=0.011, detail=20)  # заплатка на локте
        for shift, wide in ((-0.16, 0.026), (0.14, 0.034), (0.36, 0.026)):
            spot = elbow.lerp(wrist, shift) if shift > 0 else elbow.lerp(shoulder, -shift)
            f.crease([spot - bend * 0.066 + plane * wide, spot - bend * 0.082, spot - bend * 0.064 - plane * wide], 0.008)
    size = 1.42
    hand = f.hand(wrist + way * 0.020, doing["facing"], doing["back"], m["skin"], size=size, reach=1.18, left=side < 0, thumb=doing.get("thumb", 0.7), fingers=doing["fingers"], spread=doing.get("spread", 0.14), fans=doing.get("fans"))
    # Митенка закрывает ладонь, пальцы голые: плёнку в варежках не зарядишь.
    f.tube([hand @ V((-0.010, 0, 0)), hand @ V((0.030 * size, 0, 0)), hand @ V((0.060 * size, 0, 0))], (0.0385 * size, 0.0500 * size, 0.0475 * size), m["mitt"], squash=0.66, up=hand.to_3x3() @ V((0, 0, 1)), line=0.011)
    f.tube([hand @ V((0.054 * size, 0, 0)), hand @ V((0.064 * size, 0, 0))], (0.0490 * size, 0.0480 * size), m["mitt_low"], squash=0.67, up=hand.to_3x3() @ V((0, 0, 1)), line=0.007)
    return hand


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    rows = coat_rows(H, C, p)
    for side, _, pitch, yaw in p["feet"]:
        leg_of(f, m, H, p, side, pitch, yaw)
    middle(f, m, H, C, p)
    coat(f, m, H, C, rows)
    belt(f, m, rows)
    reel(f, m, C, p)
    straps(f, m, C, rows)
    collar(f, m, C)
    for side in (1, -1):
        arm(f, m, C, p, side)
    if p.get("remote"):
        remote(f, m, p["remote"], p.get("remote_size", 1.0), p.get("is_flat", False))
    if p.get("watch"):
        watch(f, m, p["watch"], p["hold"], on(rows, 3.45, 0.10, 0.030), p.get("now", 0.0))
    head(f, m, D, p)


SLY = ("smile", 0.34, 0.20, 0.0, 0.022, 0.1, (0.05, 0.0), 1.0)


def axes(z, x):
    """Система вещи: +z вдоль неё, +x — лицом."""
    from censor import frame_of

    return frame_of((0, 0, 0), z, x)


def portrait():
    """Поза для знакомства: ссутулился, показывает часы — «время!» — и уже держит палец на паузе."""
    H = place((-0.045, 0.030, 1.140), pitch=-0.10, roll=0.07, yaw=-0.12)
    C = H @ place((-0.010, 0.0, 0.340), pitch=0.33, roll=-0.09, yaw=-0.12)
    D = C @ place((0.105, 0.0, 0.345), pitch=-0.20, roll=0.13, yaw=-0.10)
    stick = axes(V((0.36, -0.42, 1.0)), V((0.75, -0.50, -0.3)))
    stick.translation = C @ V((0.260, -0.435, 0.225))
    turn = stick.to_3x3()
    grip_f, grip_b = turn @ V((0.25, 1.0, 0.10)), turn @ V((-1.0, 0.25, 0.10))
    hold = C @ V((0.300, 0.420, 0.190))
    face = place(hold - V((0.0, 0.010, 0.200)), yaw=-0.45, roll=0.10)
    return {
        "H": H, "C": C, "D": D, "feet": [(-1, V((-0.02, -0.105, ANKLE)), 0.0, -0.30), (1, V((0.13, 0.165, ANKLE)), 0.0, 0.42)],
        "hands": {
            -1: {"at": stick @ V((-0.055, -0.085, -0.075)), "pole": V((-0.5, -0.9, -0.7)), "facing": grip_f, "back": grip_b, "fingers": GRIP, "thumb": 0.9},
            1: {"at": hold + V((-0.115, 0.030, 0.045)), "pole": V((-0.5, 0.9, -0.6)), "facing": V((0.90, -0.28, -0.10)), "back": V((0.15, 0.30, 0.95)), "fingers": PINCH, "thumb": 0.55},
        },
        "remote": stick, "watch": face, "hold": hold, "now": 5.4, "face": SLY, "stache": 0.010, "goggles": 0.0,
    }


def badge():
    """Фото на бейдж: приосанился, расправил усы, улыбается единственным зубом и щурится от вспышки; очки сдвинуты набекрень."""
    p = portrait()
    H = place((-0.03, 0.0, 1.140), pitch=-0.06, yaw=-0.28)
    C = H @ place((-0.010, 0.0, 0.340), pitch=0.20, roll=0.04, yaw=-0.10)
    p.update({
        "H": H, "C": C, "D": C @ place((0.105, 0.0, 0.345), pitch=-0.22, roll=-0.12, yaw=-0.02), "remote": None, "watch": None, "stache": 0.034, "goggles": 0.12,
        "face": ("laugh", 0.10, 0.50, 0.020, 0.006, -0.1, (0.0, 0.15), 1.04),
        "hands": {side: {"at": H @ V((0.05, side * 0.36, -0.05)), "pole": V((-0.6, side, 0.0)), "facing": V((0.2, 0, -1)), "back": V((0, side, 0)), "fingers": OPEN} for side in (-1, 1)},
    })
    return p


FACES = (  # выражения для знакомства
    {"face": ("smile", 1.0, 1.0, 0.012, 0.012, -0.2, (0.0, 0.0), 1.0), "stache": 0.024},
    {"face": ("shout", 0.0, 0.0, 0.0, 0.0, 1.2, (0.1, 0.0), 1.06), "stache": 0.036},
    {"face": ("oh", 0.0, 0.0, 0.034, 0.034, -0.6, (-0.3, 0.2), 1.18), "stache": 0.012},
    {"face": ("calm", 0.5, 0.5, 0.0, 0.0, 0.3, (0.0, 0.0), 1.0), "stache": -0.006, "goggles": 1.0},
)
