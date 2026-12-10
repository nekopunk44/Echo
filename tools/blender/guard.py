"""Потап, Охранник: добрый великан ночной смены. Аргус, у которого лишний глаз завёлся сам: на левом погоне, как попугай у
пирата, сидит камера наблюдения и смотрит туда, куда не смотрит он. Китель не сходится на пузе — оттуда торчит тельняшка,
одна пуговица уже отлетела; на ногах клетчатые домашние тапки, чтобы ходить по залу бесшумно; на боку связка ключей ото всего.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, голова; feet, hands — как у героев; face — рот, веки, брови, взгляд;
stache — насколько приподняты усы; cam — куда смотрит камера (поворот, кивок) и насколько прикрыто её веко; torch — система
фонаря, стекло вперёд по +x, torch_size — его величина, lit — горит ли; mug — система кружки, empty — чай из неё вылетел, tea — его капли (место, размер); lean — камера клонится к голове; keys — как отлетели ключи, keys_out — насколько они отстоят от ноги; cap — (сдвиг вверх, наклон) фуражки, cap_at — система головы, если фуражка не на ней; belly — насколько пузо раздалось.
"""

import math

import bmesh
import mathutils
import montage
from hero_kit import COTTON, HAIR, RIB, RUBBER, SATIN, SKIN, TAILOR, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.275, 0.265, 0.310, 0.285
ANKLE = 0.100
SHOULDER = V((-0.015, 0.318, 0.090))
FIST = ((1.00, 1.05), (1.02, 1.05), (1.05, 1.05), (1.08, 1.05))
DAINTY = ((0.72, 0.85), (0.80, 0.90), (0.95, 0.95), (-0.10, 0.20))  # мизинец отставлен
OPEN = ((0.05, 0.15), (0.0, 0.12), (0.05, 0.15), (0.12, 0.2))
HEM, NECK = 1.30, 7.25  # от подола до ворота — в долях туловища (см. trunk)
GAP = ((1.30, 0.66), (1.75, 0.40), (2.55, 0.035), (3.05, 0.085), (3.55, 0.030), (4.20, 0.13), (5.40, 0.36), (6.40, 0.62), (7.25, 0.95))


def paints():
    return {
        "skin": flat("PotSkin", "#f2a878", SKIN), "blush": flat("PotBlush", "#ff7f66"), "nose": flat("PotNose", "#ff8a6a", SKIN), "hair": flat("PotHair", "#8c3a16", HAIR), "hair_low": flat("PotHairLow", "#5c2210", HAIR),
        "coat": flat("PotCoat", "#2f6cf4", TAILOR), "coat_low": flat("PotCoatLow", "#1f2f8c", SATIN), "shirt": flat("PotShirt", "#fffaf0", COTTON), "stripe": flat("PotStripe", "#12b6c8", COTTON), "pants": flat("PotPants", "#2c2768", TAILOR),
        "gold": flat("GuGold", "#ffc81e", RUBBER), "gold_low": flat("GuGoldLow", "#d98a10", RUBBER), "steel": flat("GuSteel", "#b4c0fa", RUBBER), "dark": flat("Dark", "#1c1236", RUBBER), "visor": flat("GuVisor", "#2a1c52", RUBBER), "white": flat("White", "#ffffff", RUBBER),
        "felt": flat("PotFelt", "#ff4a55", COTTON), "felt_low": flat("PotFeltLow", "#a81848", COTTON), "fur": flat("PotFur", "#fff0d2", COTTON), "sock": flat("PotSock", "#ffd83a", RIB), "sole": flat("PotSole", "#d9822f", RUBBER), "pink": flat("PotPink", "#ff2e88", RUBBER),
        "glass": flat("GuGlass", "#ffe05a"), "glow": flat("GuGlow", "#fff6c0"), "core": flat("GuCore", "#ffffff"), "cyan": flat("PotCyan", "#20d4f0", RUBBER), "red": flat("PotRed", "#ff2a3a"), "tea": flat("PotTea", "#c4601a"), "iris": flat("PotIris", "#2a86e8"),
        "case": flat("PotCase", "#f2f0ff", RUBBER), "case_low": flat("PotCaseLow", "#8f96d8", RUBBER),
    }


# ---------------------------------------------------------------- туловище: одна поверхность, к ней крепится всё остальное


def trunk(H, C, belly=0.0):
    """Сечения бочки снизу вверх: система, вперёд, высота, полуоси. Таз и грудь ходят отдельно, пузо между ними тянется.
    belly — на какую долю пузо раздалось: его сжали сверху."""
    rows = (
        (H, 0.000, -0.110, 0.200, 0.235), (H, 0.010, -0.005, 0.250, 0.285), (H, 0.055, 0.115, 0.330, 0.340), (H, 0.072, 0.240, 0.355, 0.358), (C, 0.050, -0.060, 0.335, 0.352),
        (C, 0.016, 0.055, 0.288, 0.335), (C, -0.006, 0.140, 0.215, 0.282), (C, -0.016, 0.205, 0.130, 0.175), (C, -0.016, 0.240, 0.090, 0.115),
    )
    swell = (0.0, 0.5, 1.0, 1.0, 0.8, 0.3, 0.0, 0.0, 0.0)
    return [(*row[:3], row[3] * (1 + belly * k), row[4] * (1 + belly * k)) for row, k in zip(rows, swell)]


def on(rows, t, a, grow=0.0):
    """Точка поверхности: t — сечение (можно дробное), a — угол от середины груди к левому боку, grow — насколько над нею."""

    def ring(i):
        frame, x, z, rx, ry = rows[max(0, min(len(rows) - 1, i))]
        c, s = math.cos(a), math.sin(a)
        return frame @ V((x + math.copysign(abs(c) ** 0.92, c) * (rx + grow), math.copysign(abs(s) ** 0.92, s) * (ry + grow), z))

    i = max(0, min(len(rows) - 2, int(t)))
    k = t - i
    a0, b0, c0, d0 = ring(i - 1), ring(i), ring(i + 1), ring(i + 2)
    return 0.5 * ((2 * b0) + (c0 - a0) * k + (2 * a0 - 5 * b0 + 4 * c0 - d0) * k * k + (3 * b0 - a0 - 3 * c0 + d0) * k**3)


def seat(rows, t, a, grow=0.0, roll=0.0):
    """Система на поверхности: +x наружу, +z вверх вдоль туловища."""
    at = on(rows, t, a, grow)
    up = (on(rows, t + 0.05, a, grow) - on(rows, t - 0.05, a, grow)).normalized()
    side = on(rows, t, a + 0.03, grow) - on(rows, t, a - 0.03, grow)
    out = side.cross(up).normalized()
    side = up.cross(out)
    return mathutils.Matrix((*zip(out, side, up, at), (0, 0, 0, 1))) @ mathutils.Matrix.Rotation(roll, 4, "X")


def table(marks, t):
    if t <= marks[0][0]:
        return marks[0][1]
    for (a, va), (b, vb) in zip(marks, marks[1:]):
        if t <= b:
            k = (t - a) / (b - a)
            k = k * k * (3 - 2 * k)
            return va + (vb - va) * k
    return marks[-1][1]


def wrap(f, rows, span, near, far, grow, material, line=0.014, thick=0.018, steps=(24, 40)):
    """Кусок одежды по туловищу: от сечения span[0] до span[1], по углу от near(t) до far(t), толщиной thick."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("Flow")
    nt, na = steps
    outer, inner, where = [], [], {}
    for i in range(nt + 1):
        t = span[0] + (span[1] - span[0]) * i / nt
        a0, a1 = near(t), far(t)
        for sheet, lift in ((outer, grow), (inner, grow - thick)):
            sheet.append([bm.verts.new(on(rows, t, a0 + (a1 - a0) * k / na, lift)) for k in range(na + 1)])
            for k, v in enumerate(sheet[-1]):
                where[v] = (t * 0.115, (a0 + (a1 - a0) * k / na) * 0.33)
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


def shape(f, frame, outline, depth, material, line=0.006):
    """Плоская фигура в плоскости yz: бляха, звезда."""
    bm = bmesh.new()
    front = [bm.verts.new(frame @ V((depth / 2, y, z))) for y, z in outline]
    back = [bm.verts.new(frame @ V((-depth / 2, y, z))) for y, z in outline]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(outline)
    for k in range(n):
        bm.faces.new((front[k], front[(k + 1) % n], back[(k + 1) % n], back[k]))
    f.mesh(bm, material, line, smooth=False)


def rays(count, far, near):
    return [(math.cos(math.pi / 2 + k * math.pi / count) * (near if k % 2 else far), math.sin(math.pi / 2 + k * math.pi / count) * (near if k % 2 else far)) for k in range(count * 2)]


def loop(f, frame, x, radius, thick, material, line=0.006, turns=40):
    """Обод в плоскости yz."""
    points = [frame @ V((x, math.cos(2 * math.pi * k / turns) * radius, math.sin(2 * math.pi * k / turns) * radius)) for k in range(turns + 1)]
    f.tube(points, (thick, thick), material, line=line, up=frame.to_3x3() @ V((1, 0, 0)), sides=12, per=2, caps=False)


def badge_of(f, m, frame, k):
    """Бляха: щит со звездой на лучистой звезде — его знак: на фуражке, груди и спине."""
    shape(f, frame, rays(8, 0.040 * k, 0.027 * k), 0.012, m["gold"], line=0.010)
    shape(f, frame @ place((0.010, 0, 0)), [(y * k, z * k) for y, z in ((-0.018, 0.020), (0.0, 0.024), (0.018, 0.020), (0.019, -0.002), (0.011, -0.017), (0.0, -0.025), (-0.011, -0.017), (-0.019, -0.002))], 0.010, m["steel"], line=0.006)
    shape(f, frame @ place((0.017, 0, 0.001 * k)), rays(5, 0.0135 * k, 0.006 * k), 0.006, m["gold"], line=0.004)


# ---------------------------------------------------------------- ноги


def slipper(f, m, foot, pitch, yaw, leg):
    """Клетчатый войлочный тапок: мех по краю, помпон, пятка наружу — видно жёлтый носок."""
    a = place(foot, pitch=pitch, yaw=yaw)
    f.tube([foot + leg * 0.13, foot, a @ V((-0.012, 0, -0.030))], (0.066, 0.062, 0.064), m["sock"])
    f.tube([a @ V((-0.050, 0, -0.042)), a @ V((0.050, 0, -0.040)), a @ V((0.120, 0, -0.045))], (0.060, 0.062, 0.060), m["sock"], squash=0.80)
    base = a @ place((0.072, 0, 0.002))
    f.outsole(base, [(-0.100, 0.0), (-0.097, 0.004), (-0.084, 0.004), (-0.081, 0.0)], m["sole"], length=0.206, width=0.102, line=0.014)
    f.outsole(base, [(-0.081, 0.004), (-0.070, 0.006), (-0.064, 0.002)], m["fur"], length=0.204, width=0.100, line=0.008)
    mid, size = V((0.128, 0, -0.066)), V((0.142, 0.112, 0.082))
    bm = bmesh.new()  # купол со срезанным низом: он стоит на подошве
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    uv = bm.loops.layers.uv.new("Flow")
    for v in bm.verts:
        v.co = mid + V((v.co.x * size.x, v.co.y * size.y, max(v.co.z * size.z, -0.008)))
    for face in bm.faces:
        for corner in face.loops:
            corner[uv].uv = (corner.vert.co.x + 0.5, corner.vert.co.y + 0.5)
    bm.transform(a)
    f.mesh(bm, m["felt"])

    def skin_at(x, y):
        z = math.sqrt(max(0.0, 1 - x * x - y * y))
        return a @ (mid + V((x * size.x, y * size.y, z * size.z)))

    for x in (-0.10, 0.52):  # клетка: поперёк и вдоль
        far = math.sqrt(1 - x * x) * 0.985
        f.tube([skin_at(x, math.sin(q) * far) for q in (-1.5, -1.1, -0.6, 0, 0.6, 1.1, 1.5)], (0.0150,) * 7, m["felt_low"], line=0, squash=0.35, up=a.to_3x3() @ V((x, 0, 1)), sides=10, per=3)
    for y in (-0.42, 0.42):
        far = math.sqrt(1 - y * y)
        f.tube([skin_at(math.sin(q) * far, y) for q in (-0.5, 0.0, 0.5, 1.0, 1.45)], (0.0150,) * 5, m["felt_low"], line=0, squash=0.35, up=a.to_3x3() @ V((0, y, 1)), sides=10, per=3)
    f.tube([a @ V((0.030, -0.088, -0.066)), a @ V((0.040, -0.070, -0.012)), a @ V((0.050, 0, 0.024)), a @ V((0.040, 0.070, -0.012)), a @ V((0.030, 0.088, -0.066))], (0.018, 0.025, 0.028, 0.025, 0.018), m["fur"], line=0.011)
    f.ball(a, (0.106, 0, 0.026), (0.032, 0.032, 0.030), m["fur"], line=0.011, detail=20)


def leg_of(f, m, H, p, side, foot, pitch, yaw):
    hip = H @ V((0.0, side * 0.125, -0.050))
    aim = p.get("knees") or H.to_3x3() @ V((1, side * 0.30, 0.05))
    knee, ankle = bent(hip, foot, THIGH, SHIN, aim)
    way = (knee - ankle).normalized()
    slipper(f, m, ankle, pitch, yaw, way)
    low = ankle + way * 0.095
    f.tube([hip, hip.lerp(knee, 0.5), knee, knee.lerp(low, 0.55), low], (0.152, 0.142, 0.120, 0.108, 0.098), m["pants"])
    f.tube([low + way * 0.012, low - way * 0.006], (0.104, 0.104), m["pants"], line=0.010)
    out = H.to_3x3() @ V((0.10, side, 0))
    f.tube([hip.lerp(knee, 0.20) + out * 0.142, hip.lerp(knee, 0.6) + out * 0.132, knee + out * 0.114, knee.lerp(low, 0.6) + out * 0.108, low + out * 0.106], (0.016,) * 5, m["gold"], squash=0.35, up=out, line=0.007, sides=10)
    front = knee - (hip + ankle) / 2
    front = front.normalized() if front.length > 0.02 else V((1, 0, 0))
    f.crease([knee + front * 0.110 + out * 0.05 + V((0, 0, 0.01)), knee + front * 0.121 - V((0, 0, 0.012)), knee + front * 0.108 - out * 0.055], 0.008)
    f.crease([low + front * 0.106 + out * 0.04 + way * 0.035, low + front * 0.113 + way * 0.022, low + front * 0.105 - out * 0.05 + way * 0.040], 0.007)


# ---------------------------------------------------------------- вещи


def torch(f, m, L, k=2.15, lit=True):
    """Фонарь — тот же, что лежит на плёнке выбора: рукоять с насечкой, золотые кольца, стальной раструб."""
    if montage.worn:
        return montage.swap(f, montage.stopframe_torch, L, k)
    L = L @ mathutils.Matrix.Scale(k, 4)
    f.tube([L @ V((-0.150, 0, 0)), L @ V((0.026, 0, 0))], (0.0220 * k, 0.0220 * k), m["dark"])
    f.disc(L, (-0.160, 0, 0), 0.0255, 0.018, m["steel"])
    loop(f, L, -0.146, 0.0235, 0.0040 * k, m["gold"])
    for n in range(8):
        loop(f, L, -0.130 + n * 0.013, 0.0222, 0.0040 * k, m["visor"], line=0)
    loop(f, L, -0.016, 0.0240, 0.0052 * k, m["gold"])
    f.tube([L @ V((-0.004, 0, 0)), L @ V((0.022, 0, 0)), L @ V((0.040, 0, 0)), L @ V((0.078, 0, 0))], (0.0265 * k, 0.0265 * k, 0.034 * k, 0.048 * k), m["steel"], caps=False)
    loop(f, L, 0.080, 0.0455, 0.0090 * k, m["dark"], line=0.012)
    for x, r, name in ((0.076, 0.0430, "glass" if lit else "case"), (0.0805, 0.0290, "glow" if lit else "cyan"), (0.0840, 0.0160, "core" if lit else "case")):
        f.disc(L, (x, 0, 0), r, 0.004, m[name], line=0, sides=48)
    f.box(L, (0.004, 0, 0.0285), (0.030, 0.018, 0.012), m["gold"], line=0.007, bevel=0.004)


TEA_GRIP = ((1.15, 1.20), (1.20, 1.20), (1.25, 1.20), (1.30, 1.20))  # отставленный мизинец на зрителя читался как большой палец снизу


def tea_hold(cup, tilt, around):
    """Кружку держат за ручку: кулак сбоку от неё, большой палец сверху на ручке, сама кружка перед костяшками.

    cup — середина кружки, tilt — её наклон, around — куда смотрит кулак. Возвращает кисть и систему кружки.
    """
    hold = tilt.to_3x3()
    ahead, out = hold @ V((math.cos(around), math.sin(around), 0)), hold @ V((-math.sin(around), math.cos(around), 0))
    hand = {"at": cup - ahead * 0.095 + out * 0.222 - hold @ V((0, 0, 0.004)), "facing": ahead, "back": out, "fingers": TEA_GRIP, "thumb": 0.55}
    return hand, place(cup) @ tilt @ place((0, 0, 0), yaw=around + 1.45) @ mathutils.Matrix.Scale(1.18, 4)


def mug_of(f, m, M, steam, is_empty=False):
    """Эмалированная кружка со звездой; +x — где ручка, z — вверх. steam — фаза пара (None — пара нет)."""
    f.loft([(M, 0, 0, -0.062, 0.058, 0.058), (M, 0, 0, -0.054, 0.064, 0.064), (M, 0, 0, 0.056, 0.067, 0.067)], m["white"])
    f.loft([(M, 0, 0, 0.050, 0.071, 0.071), (M, 0, 0, 0.066, 0.071, 0.071)], m["felt"], line=0.010)
    f.loft([(M, 0, 0, 0.064, 0.059, 0.059), (M, 0, 0, 0.0675, 0.059, 0.059)], m["dark" if is_empty else "tea"], line=0)
    f.tube([M @ V((0.060, 0, 0.040)), M @ V((0.132, 0, 0.036)), M @ V((0.132, 0, -0.030)), M @ V((0.060, 0, -0.038))], (0.012,) * 4, m["felt"], line=0.010, sides=12)
    if steam is None:
        return
    for n, (x, y) in enumerate(((-0.018, 0.012), (0.022, -0.014))):
        s = [math.sin(steam * 2 * math.pi + n * 2.2 + k * 1.5) * 0.017 * (0.5 + k * 0.35) for k in range(5)]
        f.tube([M @ V((x + s[k], y - s[k], 0.095 + k * (0.040 + n * 0.008))) for k in range(5)], (0.004, 0.012, 0.015, 0.011, 0.004), m["white"], line=0.006, sides=12)


def bunch(f, m, frame, swing, out=0.0):
    """Связка ключей на стальном кольце: ото всех дверей кинотеатра."""
    drop = frame @ place((0.036 + out * 0.10, 0, -0.070), roll=swing, pitch=-out) @ mathutils.Matrix.Scale(1.22, 4)
    f.tube([frame @ V((0.006, 0, 0.040)), frame @ V((0.034, 0, 0.012)), drop @ V((0, 0, 0.020))], (0.014, 0.013, 0.010), m["dark"], line=0.008, sides=10)
    loop(f, drop, 0, 0.050, 0.0075, m["steel"], line=0.009)
    for n, (lean, long, name) in enumerate(((-0.95, 0.090, "steel"), (-0.48, 0.125, "gold"), (0.0, 0.105, "pink"), (0.48, 0.130, "steel"), (0.95, 0.090, "gold"))):
        k = drop @ place((0.004 + n * 0.005, 0, 0), roll=lean + swing * 0.5) @ place((0, 0, -0.064))
        f.disc(k, (0, 0, -0.012), 0.027, 0.009, m[name], line=0.009, sides=24)
        f.disc(k, (0.005, 0, -0.008), 0.009, 0.004, m["dark"], line=0, sides=14)
        f.box(k, (0, 0, -0.036 - long / 2), (0.009, 0.013, long), m[name], line=0.008, bevel=0.002)
        for z in (0.0, 0.022):
            f.box(k, (0, 0.012, -0.032 - long + z), (0.009, 0.020, 0.012), m[name], line=0.007, bevel=0.002)


def parrot(f, m, base, look):
    """Камера наблюдения сидит на погоне, как попугай: лапки-зажимы, шея-шарнир, объектив-глаз с веком, хвост из провода."""
    yaw, pitch, lid = look
    for y in (-0.034, 0.034):
        f.tube([base @ V((0.004, y * 0.5, 0.060)), base @ V((0.012, y, 0.030)), base @ V((0.034, y * 1.2, 0.012)), base @ V((0.044, y * 1.2, -0.012))], (0.011, 0.011, 0.010, 0.006), m["steel"], line=0.009, sides=10)
        f.tube([base @ V((0.012, y, 0.030)), base @ V((-0.028, y * 1.2, 0.010)), base @ V((-0.034, y * 1.2, -0.012))], (0.010, 0.010, 0.006), m["steel"], line=0.009, sides=10)
    f.tube([base @ V((0, 0, 0.040)), base @ V((0, 0, 0.128))], (0.020, 0.017), m["dark"], line=0.010, sides=16)
    f.ball(base, (0, 0, 0.136), (0.030, 0.030, 0.026), m["gold"], line=0.010, detail=20)
    head = base @ place((0, 0, 0.196), yaw=yaw, pitch=pitch)
    f.tube([head @ V((-0.085, 0, -0.010)), head @ V((-0.135, 0.010, -0.050)), head @ V((-0.115, 0.004, -0.130)), head @ V((-0.140, 0, -0.200)), base @ V((-0.110, -0.070, -0.060))], (0.010,) * 5, m["dark"], line=0.007, sides=10)
    f.box(head, (-0.010, 0, 0), (0.170, 0.104, 0.096), m["case"], line=0.014, bevel=0.020)
    f.box(head, (0.006, 0, 0.054), (0.215, 0.122, 0.018), m["coat"], line=0.012, bevel=0.007)  # козырёк — своя фуражка
    f.box(head, (-0.020, -0.054, -0.006), (0.100, 0.006, 0.020), m["gold"], line=0.005, bevel=0.002)
    f.box(head, (-0.020, 0.054, -0.006), (0.100, 0.006, 0.020), m["gold"], line=0.005, bevel=0.002)
    f.tube([head @ V((0.070, 0, -0.002)), head @ V((0.112, 0, -0.002))], (0.044, 0.050), m["dark"], line=0.012, caps=False)
    f.disc(head, (0.102, 0, -0.002), 0.046, 0.010, m["white"], line=0, sides=36)
    f.disc(head, (0.109, 0, -0.002), 0.031, 0.006, m["cyan"], line=0.004, sides=32)
    f.disc(head, (0.113, 0, -0.002), 0.016, 0.006, m["dark"], line=0, sides=24)
    f.ball(head, (0.117, -0.014, 0.014), (0.003, 0.008, 0.008), m["white"], line=0, detail=10)
    if lid > 0:  # веко опускается сверху
        edge = 0.050 * (1 - 2 * lid)
        half = [(math.cos(q) * 0.052, math.sin(q) * 0.052) for q in [math.asin(max(-1, min(1, edge / 0.052))) + (math.pi - 2 * math.asin(max(-1, min(1, edge / 0.052)))) * i / 12 for i in range(13)]]
        shape(f, head @ place((0.120, 0, -0.002)), half, 0.010, m["case_low"], line=0.007)
    for y in (-0.040, 0.040):
        f.ball(head, (0.078, y, -0.036), (0.010, 0.009, 0.009), m["red"], line=0.005, detail=14)


# ---------------------------------------------------------------- голова


def cap_of(f, m, D, p):
    """Фуражка с киноплёнки выбора: высокая тулья, околыш с кантом, витой шнур, лаковый козырёк, бляха."""
    up, tilt = p.get("cap", (0.0, 0.0))
    k = 1.96
    c = D @ place((-0.012, 0, 0.122 + up), pitch=-0.230 + tilt, roll=0.05) @ mathutils.Matrix.Scale(k, 4)
    crown = c @ place((0, 0, 0), pitch=-0.16)
    f.loft([(c, 0, 0, 0.000, 0.084, 0.084), (c, 0, 0, 0.034, 0.086, 0.086), (c @ place((0, 0, 0), pitch=-0.10), 0.004, 0, 0.054, 0.100, 0.106), (crown, 0.008, 0, 0.076, 0.120, 0.128)], m["coat"], line=0.018, sides=72)
    f.loft([(crown, 0.008, 0, 0.076, 0.121, 0.129), (crown, 0.009, 0, 0.086, 0.122, 0.130), (crown, 0.006, 0, 0.096, 0.104, 0.110), (crown, 0.004, 0, 0.098, 0.050, 0.054)], m["coat"], line=0.017, sides=72)
    loop(f, crown @ place((0.008, 0, 0.078), pitch=-math.pi / 2), 0, 0.1245, 0.0105, m["gold"], line=0.007, turns=60)
    for y, lean in ((-0.062, 0.3), (-0.034, 0.1), (0.036, -0.1), (0.066, -0.3)):
        f.crease([c @ V((0.096 - abs(y) * 0.35, y * 0.86, 0.040)), c @ V((0.109 - abs(y) * 0.4, y, 0.056)), c @ V((0.121 - abs(y) * 0.45, y * 1.10 + lean * 0.01, 0.072))], 0.006)
    f.loft([(c, 0, 0, -0.006, 0.0885, 0.0885), (c, 0, 0, 0.032, 0.0905, 0.0905)], m["coat_low"], line=0.014, sides=72)
    for z in (0.000, 0.0285):
        loop(f, c @ place((0, 0, z), pitch=-math.pi / 2), 0, 0.0908, 0.0050, m["gold"], line=0, turns=56)
    f.loft([(c, 0.060, 0, -0.030, 0.066, 0.078, 2.2), (c, 0.056, 0, -0.023, 0.074, 0.085, 2.2), (c, 0.038, 0, -0.003, 0.062, 0.086, 2.2)], m["visor"], line=0.016, sides=64)
    f.tube([c @ V((0.057 + math.cos(a) * 0.0735, math.sin(a) * 0.084, -0.0235)) for a in [-1.35 + 2.7 * n / 12 for n in range(13)]], (0.0055,) * 13, m["gold_low"], line=0, sides=8, per=3)
    for shift in (0, 1):
        cord = []
        for n in range(29):
            a, twist = -1.28 + 2.56 * n / 28, n * 1.35 + shift * math.pi
            cord.append(c @ V((math.cos(a) * (0.0965 + 0.003 * math.cos(twist)), math.sin(a) * (0.0950 + 0.003 * math.cos(twist)), 0.0075 + 0.003 * math.sin(twist))))
        f.tube(cord, (0.0075, 0.0075), m["gold" if shift else "gold_low"], line=0.005, sides=8, per=2)
    for side in (1, -1):
        f.ball(c, (0.030, side * 0.091, 0.0095), (0.0095, 0.0095, 0.0095), m["gold"], line=0.007, detail=16)
    bare = c.copy() @ mathutils.Matrix.Scale(1 / k, 4)
    badge_of(f, m, bare @ place((0.226, 0, 0.098), pitch=-0.42), 2.0)


def mouth_of(f, m, D, kind):
    """Рот под усами."""
    ink = f.stroke()
    if kind in ("shout", "laugh"):
        deep = 0.032 if kind == "shout" else 0.026
        rim = [D @ V((0.166 - abs(y) * 0.40, y, -0.140 + (0.014 * (y / 0.05) ** 2 if kind == "laugh" else 0.0))) for y in (-0.052, -0.028, 0.0, 0.028, 0.052)]
        f.tube(rim, (0.008, deep * 0.9, deep, deep * 0.9, 0.008), ink, line=0.008, sides=14)
        f.ball(D, (0.182, 0, -0.156), (0.012, 0.030, 0.011), flat("Tongue", "#ff5a6e"), line=0, detail=14)
    elif kind == "oh":
        f.ball(D, (0.168, 0, -0.146), (0.016, 0.021, 0.022), ink, line=0.007, detail=20)
    elif kind == "smile":
        f.tube([D @ V((0.150, -0.046, -0.134)), D @ V((0.172, 0, -0.152)), D @ V((0.150, 0.046, -0.134))], (0.003, 0.008, 0.003), ink, line=0, sides=8)
    else:
        f.tube([D @ V((0.160, -0.028, -0.146)), D @ V((0.170, 0, -0.148)), D @ V((0.160, 0.028, -0.146))], (0.003, 0.0065, 0.003), ink, line=0, sides=8)


def head(f, m, D, p):
    kind, lid_left, lid_right, brow_left, brow_right, anger, gaze, big = p["face"]
    turn = D.to_3x3()
    lift = p.get("stache", 0.0)
    f.tube([D @ V((-0.050, 0, -0.260)), D @ V((-0.020, 0, -0.100))], (0.128, 0.124), m["skin"])
    f.loft([
        (D, 0.045, 0, -0.192, 0.060, 0.070), (D, 0.036, 0, -0.176, 0.112, 0.126), (D, 0.020, 0, -0.122, 0.160, 0.178), (D, 0.010, 0, -0.050, 0.168, 0.184),
        (D, 0.002, 0, 0.030, 0.162, 0.172), (D, -0.004, 0, 0.100, 0.150, 0.158), (D, -0.010, 0, 0.160, 0.112, 0.118), (D, -0.012, 0, 0.184, 0.048, 0.050),
    ], m["skin"], sides=60)
    f.loft([(D, -0.030, 0, -0.070, 0.146, 0.176), (D, -0.030, 0, -0.030, 0.156, 0.186), (D, -0.030, 0, 0.070, 0.156, 0.178), (D, -0.026, 0, 0.130, 0.130, 0.140)], m["hair_low"], line=0.013)
    f.tube([D @ V((0.060, -0.090, -0.196)), D @ V((0.128, 0, -0.206)), D @ V((0.060, 0.090, -0.196))], (0.020, 0.036, 0.020), m["skin"], line=0.010)  # второй подбородок
    for z in (-0.105, -0.150):  # складки на загривке
        f.crease([D @ V((-0.135, -0.085, z + 0.012)), D @ V((-0.158, 0, z)), D @ V((-0.135, 0.085, z + 0.012))], 0.008)
    for side in (1, -1):
        f.ball(D, (-0.004, side * 0.190, -0.022), (0.036, 0.024, 0.050), m["skin"], line=0.013, turn=(0, 0, side * 0.35))
        f.crease([D @ V((0.022, side * 0.206, 0.006)), D @ V((0.006, side * 0.216, -0.018)), D @ V((0.020, side * 0.206, -0.044))], 0.007)
        f.tube([D @ V((0.052, side * 0.166, 0.070)), D @ V((0.066, side * 0.176, 0.000)), D @ V((0.082, side * 0.172, -0.072))], (0.028, 0.032, 0.006), m["hair_low"], squash=0.45, up=turn @ V((0.4, side, 0)), line=0.011, sides=14)
        f.ball(D, (0.134, side * 0.118, -0.052), (0.012, 0.036, 0.022), m["blush"], line=0, turn=(0, 0, side * 0.72))
        lid = lid_left if side > 0 else lid_right
        at = V((0.146, side * 0.074, 0.016))
        wide, tall = 0.037 * big, 0.044 * big
        f.eye(D, at, side * 0.42, wide, tall, look=(-0.15 * side + gaze[0], gaze[1]), lid=min(lid, 0.62), blink=lid > 0.9, lid_color=m["skin"], pupil=m["iris"], slant=side * -0.12)
        if lid <= 0.9:
            frame = D @ place(at, yaw=side * 0.42, roll=side * -0.12)
            spot = V((0.0200, (-0.15 * side + gaze[0]) * wide * 0.5, gaze[1] * tall * 0.4 - tall * 0.08))
            f.ball(frame, spot, (0.004, wide * 0.30, tall * 0.34), m["dark"], line=0, detail=16)
            f.ball(frame, spot + V((0.0035, -wide * 0.20, tall * 0.22)), (0.003, wide * 0.16, tall * 0.16), m["white"], line=0, detail=10)
        f.crease([D @ V((0.166, side * 0.046, -0.030)), D @ V((0.160, side * 0.080, -0.043)), D @ V((0.140, side * 0.112, -0.030))], 0.006)  # мешки под глазами: ночная смена
        up = brow_left if side > 0 else brow_right
        f.tube([D @ V((0.172, side * 0.030, 0.068 + up - 0.024 * anger)), D @ V((0.170, side * 0.076, 0.088 + up)), D @ V((0.132, side * 0.130, 0.070 + up * 0.7 + 0.008 * anger))], (0.016, 0.024, 0.005), m["hair"], line=0.010, squash=0.62, up=turn @ V((0.5, 0, 1)), sides=16)
    mouth_of(f, m, D, kind)
    for side in (1, -1):  # усы: верхняя волна с завитком и нижняя прядь под ней
        f.tube([D @ V((0.186, side * 0.012, -0.112)), D @ V((0.184, side * 0.055, -0.128 + lift * 0.2)), D @ V((0.156, side * 0.108, -0.126 + lift * 0.6)), D @ V((0.140, side * 0.140, -0.108 + lift))], (0.016, 0.026, 0.018, 0.002), m["hair_low"], line=0.011, squash=0.8, sides=16)
        f.tube([
            D @ V((0.200, side * 0.008, -0.082)), D @ V((0.200, side * 0.054, -0.100 + lift * 0.2)), D @ V((0.172, side * 0.118, -0.102 + lift * 0.5)), D @ V((0.142, side * 0.182, -0.072 + lift)),
            D @ V((0.136, side * 0.202, -0.028 + lift * 1.2)), D @ V((0.146, side * 0.176, -0.012 + lift * 1.2)),
        ], (0.022, 0.041, 0.035, 0.026, 0.020, 0.012), m["hair"], line=0.013, sides=18)
        for y, z in ((0.040, -0.086), (0.078, -0.090), (0.112, -0.086)):  # пряди
            f.crease([D @ V((0.236 - y * 0.30, side * (y - 0.016), z + 0.012 + lift * 0.3)), D @ V((0.234 - y * 0.36, side * (y + 0.012), z - 0.006 + lift * 0.3)), D @ V((0.222 - y * 0.42, side * (y + 0.040), z - 0.004 + lift * 0.4))], 0.0055)
    f.ball(D, (0.194, 0, -0.040), (0.050, 0.058, 0.045), m["nose"], line=0.013)
    f.ball(D, (0.236, -0.018, -0.022), (0.006, 0.014, 0.010), m["white"], line=0, detail=12)
    cap_of(f, m, p.get("cap_at") or D, p)


# ---------------------------------------------------------------- сборка


def coat(f, m, C, rows):
    """Китель держится на двух пуговицах: ниже пузо его распахнуло, выше — лацканы и тельняшка."""
    gap = lambda t: table(GAP, t)  # noqa: E731
    wrap(f, rows, (0.9, 7.7), lambda t: -math.pi, lambda t: math.pi, 0.0, m["shirt"], line=0.010, steps=(28, 56))
    t = 1.18
    while t < 7.3:  # тельняшка
        wrap(f, rows, (t, t + 0.20), lambda t: -1.25, lambda t: 1.25, 0.006, m["stripe"], line=0, thick=0.010, steps=(3, 30))
        t += 0.43
    wrap(f, rows, (HEM, NECK), gap, lambda t: 2 * math.pi - gap(t), 0.030, m["coat"], line=0.018, thick=0.026, steps=(44, 90))
    wrap(f, rows, (HEM - 0.02, HEM + 0.17), gap, lambda t: 2 * math.pi - gap(t), 0.036, m["coat_low"], line=0.010, thick=0.020, steps=(3, 80))
    wrap(f, rows, (3.58, 3.96), lambda t: 1.62, lambda t: 2 * math.pi - 1.62, 0.036, m["gold"], line=0.009, thick=0.012, steps=(4, 60))  # светоотражающая полоса
    wrap(f, rows, (3.71, 3.83), lambda t: 1.62, lambda t: 2 * math.pi - 1.62, 0.040, m["white"], line=0, thick=0.012, steps=(2, 60))
    wide = ((4.05, 0.02), (5.55, 0.40), (5.60, 0.32), (6.90, 0.30))
    for side in (1, -1):
        edge = [on(rows, HEM + (4.1 - HEM) * i / 14, side * gap(HEM + (4.1 - HEM) * i / 14), 0.034) for i in range(15)]
        f.tube(edge, (0.0085,) * 15, m["gold"], line=0.006, sides=8, per=2)
        low, high = (lambda t: gap(t) - 0.02), (lambda t: gap(t) + table(wide, t))
        near, far = (low, high) if side > 0 else ((lambda t: -high(t)), (lambda t: -low(t)))
        wrap(f, rows, (4.05, 6.90), near, far, 0.046, m["coat_low"], line=0.012, thick=0.014, steps=(24, 8))
        # Карман с клапаном.
        a0, a1 = (0.86, 1.30) if side > 0 else (-1.30, -0.86)
        wrap(f, rows, (2.10, 2.42), lambda t: a0, lambda t: a1, 0.044, m["coat"], line=0.013, thick=0.016, steps=(4, 12))
        f.ball(seat(rows, 2.20, side * 1.08, 0.050), (0, 0, 0), (0.010, 0.016, 0.016), m["gold"], line=0.007, detail=16)
        for t, a, dt, da in ((2.55, 0.10, -0.24, 0.34), (2.55, 0.11, 0.06, 0.36), (3.55, 0.10, 0.20, 0.30), (3.55, 0.10, -0.12, 0.34)):  # ткань тянется к пуговицам
            f.crease([on(rows, t + dt * k, side * (a + da * k), 0.031) for k in (0.0, 0.5, 1.0)], 0.0075)
    for t in (2.55, 3.55):
        knob = seat(rows, t, -0.012, 0.050)
        f.disc(knob, (0, 0, 0), 0.027, 0.018, m["gold"], line=0.011, sides=30)
        f.disc(knob, (0.010, 0, 0), 0.015, 0.006, m["gold_low"], line=0, sides=24)
    torn = seat(rows, 1.72, -table(GAP, 1.72) - 0.05, 0.036)  # здесь была третья: остались нитки
    f.tube([torn @ V((0, 0, 0)), torn @ V((0.022, 0.016, -0.006)), torn @ V((0.026, 0.034, -0.040)), torn @ V((0.016, 0.026, -0.068))], (0.0045,) * 4, m["white"], line=0.004, sides=8)
    f.tube([torn @ V((0, 0, 0)), torn @ V((0.020, -0.010, 0.012)), torn @ V((0.024, -0.026, -0.006))], (0.0045,) * 3, m["white"], line=0.004, sides=8)
    badge_of(f, m, seat(rows, 4.72, 0.74, 0.058), 1.75)
    badge_of(f, m, seat(rows, 5.05, math.pi, 0.040), 3.3)
    # Ворот.
    f.tube([C @ V((0.115, 0.105, 0.185)), C @ V((0.030, 0.168, 0.232)), C @ V((-0.120, 0.105, 0.262)), C @ V((-0.155, 0.0, 0.268)), C @ V((-0.120, -0.105, 0.262)), C @ V((0.030, -0.168, 0.232)), C @ V((0.115, -0.105, 0.185))], (0.020, 0.040, 0.044, 0.044, 0.044, 0.040, 0.020), m["coat_low"], squash=0.85)
    # Рация на правой стороне груди.
    r = seat(rows, 4.62, -0.80, 0.064, roll=0.06)
    f.box(r, (0, 0, 0), (0.048, 0.088, 0.128), m["dark"], line=0.012, bevel=0.012)
    f.tube([r @ V((0.004, 0.028, 0.060)), r @ V((0.004, 0.030, 0.150))], (0.009, 0.006), m["dark"], line=0.008, sides=10)
    f.ball(r, (0.004, 0.030, 0.156), (0.012, 0.012, 0.012), m["pink"], line=0.006, detail=14)
    f.box(r, (0.024, 0, 0.034), (0.006, 0.062, 0.026), m["cyan"], line=0.004, bevel=0.002)
    for z in (0.004, -0.014, -0.032):
        f.box(r, (0.024, 0, z), (0.006, 0.060, 0.007), m["case_low"], line=0, bevel=0)
    # Свисток на розовом шнурке.
    cord = [C @ V((-0.070, side_y, 0.265)) for side_y in (0.0,)]
    left = [on(rows, t, a, 0.014) for t, a in ((6.7, 0.62), (5.8, 0.40), (5.1, 0.20), (4.65, 0.03))]
    right = [on(rows, t, a, 0.014) for t, a in ((4.65, -0.03), (5.1, -0.20), (5.8, -0.40), (6.7, -0.62))]
    f.tube(cord + left, (0.0075,) * 5, m["pink"], line=0.006, sides=8)
    f.tube(right + cord, (0.0075,) * 5, m["pink"], line=0.006, sides=8)
    w = seat(rows, 4.42, 0.02, 0.040, roll=0.25)
    f.disc(w @ place((0, 0, 0), yaw=math.pi / 2), (0, 0, 0), 0.030, 0.036, m["steel"], line=0.010, sides=28)
    f.box(w, (0, 0.036, 0.016), (0.034, 0.060, 0.026), m["steel"], line=0.009, bevel=0.004)


def belt(f, m, rows, p):
    wrap(f, rows, (0.62, 1.10), lambda t: -math.pi, lambda t: math.pi, 0.016, m["dark"], line=0.014, thick=0.020, steps=(4, 64))
    b = seat(rows, 0.86, 0.0, 0.030)
    f.box(b, (0, 0, 0), (0.024, 0.118, 0.088), m["gold"], line=0.013, bevel=0.010)
    shape(f, b @ place((0.020, 0, 0)), rays(5, 0.036, 0.018), 0.014, m["gold_low"], line=0.008)
    bunch(f, m, seat(rows, 0.80, -0.98, 0.034), p.get("keys", 0.0), p.get("keys_out", 0.0))
    # Термос в петле на левом боку: клетка та же, что на тапках.
    s = seat(rows, 0.95, 1.95, 0.075) @ place((0, 0, 0.0), roll=-0.10)
    f.loft([(s, 0, 0, -0.150, 0.052, 0.052), (s, 0, 0, -0.140, 0.058, 0.058), (s, 0, 0, 0.080, 0.058, 0.058), (s, 0, 0, 0.100, 0.046, 0.046)], m["felt"])
    for z in (-0.115, -0.045, 0.030):
        f.loft([(s, 0, 0, z, 0.0605, 0.0605), (s, 0, 0, z + 0.020, 0.0605, 0.0605)], m["felt_low"], line=0)
    f.loft([(s, 0, 0, 0.098, 0.050, 0.050), (s, 0, 0, 0.160, 0.044, 0.044), (s, 0, 0, 0.168, 0.034, 0.034)], m["steel"], line=0.013)
    f.loft([(s, 0, 0, -0.014, 0.066, 0.066), (s, 0, 0, 0.018, 0.066, 0.066)], m["dark"], line=0.009)


def arm(f, m, C, p, side):
    doing = p["hands"][side]
    chest = C.to_3x3()
    shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z + p.get("shrug", 0.0)))
    elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
    way = (wrist - elbow).normalized()
    plane = (elbow - shoulder).cross(wrist - elbow)
    plane = plane.normalized() if plane.length > 1e-4 else chest @ V((0, 0, 1))
    f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.5), wrist - way * 0.040], (0.128, 0.122, 0.106, 0.102, 0.088), m["coat"], up=plane, per=8)
    f.tube([wrist - way * 0.075, wrist - way * 0.012], (0.098, 0.098), m["coat_low"], line=0.013, up=plane)
    f.tube([wrist - way * 0.080, wrist - way * 0.070], (0.104, 0.104), m["gold"], line=0.007, up=plane)
    f.tube([wrist - way * 0.020, wrist + way * 0.006], (0.078, 0.074), m["shirt"], line=0.009, up=plane)
    inner = elbow - (shoulder + wrist) / 2
    if inner.length > 0.02:
        inner.normalize()
        for shift, wide in ((-0.12, 0.030), (0.10, 0.040), (0.32, 0.030)):
            spot = elbow.lerp(wrist, shift) if shift > 0 else elbow.lerp(shoulder, -shift)
            f.crease([spot - inner * 0.092 + plane * wide, spot - inner * 0.107, spot - inner * 0.090 - plane * wide], 0.009)
    f.hand(wrist + way * 0.020, doing["facing"], doing["back"], m["skin"], size=1.86, left=side < 0, thumb=doing.get("thumb", 0.7), fingers=doing["fingers"], spread=doing.get("spread", 0.14), fans=doing.get("fans"))
    # Погон с бахромой.
    e = C @ place((-0.012, side * 0.300, 0.212 + p.get("shrug", 0.0)), roll=-side * 0.42)
    f.box(e, (0, 0, 0.004), (0.128, 0.170, 0.024), m["gold"], line=0.013, bevel=0.010)
    f.box(e, (0, 0, 0.017), (0.084, 0.126, 0.006), m["gold_low"], line=0, bevel=0.003)
    for n in range(7):
        q = (n - 3) / 3
        root = e @ V((q * 0.070, side * (0.098 - q * q * 0.018), 0.002))
        f.tube([root, root + chest @ V((q * 0.012, side * 0.024, -0.030)), root + chest @ V((q * 0.016, side * 0.026, -0.072))], (0.0135, 0.0140, 0.010), m["gold"], line=0.008, sides=10)
    return e


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    rows = trunk(H, C, p.get("belly", 0.0))
    for side, foot, pitch, yaw in p["feet"]:
        leg_of(f, m, H, p, side, foot, pitch, yaw)
    wrap(f, rows, (0.0, 1.25), lambda t: -math.pi, lambda t: math.pi, 0.004, m["pants"], steps=(8, 56))
    f.ball(H, (0, 0, -0.090), (0.190, 0.215, 0.070), m["pants"], line=0.012)
    coat(f, m, C, rows)
    belt(f, m, rows, p)
    perch = {side: arm(f, m, C, p, side) for side in (1, -1)}
    if p.get("cam"):
        base = perch[1].copy()
        flat_base = C @ place((0, 0, 0))
        flat_base.translation = base @ V((0.010, 0.050, 0.020))
        parrot(f, m, flat_base @ place((0, 0, 0), roll=p.get("lean", 0.0)), p["cam"])
    if p.get("torch"):
        torch(f, m, p["torch"], p.get("torch_size", 2.15), p.get("lit", True))
    if p.get("mug"):
        mug_of(f, m, p["mug"], p.get("steam", 0.0), p.get("empty", False))
    for at, size in p.get("tea", ()):  # чай, который сейчас не в кружке
        f.ball(place(at), (0, 0, 0), size, m["tea"], line=0.012 if size[0] > 0.03 else 0.008, detail=24)
        f.ball(place(at + V((size[0] * 0.55, -size[1] * 0.45, size[2] * 0.45))), (0, 0, 0), tuple(v * 0.26 for v in size), m["glass"], line=0, detail=10)
    head(f, m, D, p)


SLEEPY = ("calm", 0.40, 0.30, 0.0, 0.020, 0.0, (0.05, 0.0), 1.0)


def portrait():
    """Поза для знакомства: обход. Фонарь у виска, в другой руке кружка чая; камера косится на зрителя."""
    H = place((-0.02, 0.0, 0.655), pitch=-0.05, roll=-0.03, yaw=-0.10)
    C = H @ place((-0.010, 0.0, 0.415), pitch=-0.03, roll=0.07, yaw=-0.10)
    D = C @ place((0.085, 0.0, 0.372), pitch=0.08, roll=-0.09, yaw=-0.10)
    lamp = C @ V((0.150, -0.470, 0.245))
    aim = place(lamp, yaw=-0.28, pitch=0.10)
    turn = aim.to_3x3()
    grip_f, grip_b = turn @ V((0.0, 0.34, 0.94)), turn @ V((0.0, -0.94, 0.34))
    cup = C @ V((0.440, 0.185, -0.025))
    tea_hand, mug = tea_hold(cup, place((0, 0, 0)), -0.16)
    return {
        "H": H, "C": C, "D": D, "feet": [(-1, V((0.0, -0.175, ANKLE)), 0.0, -0.42), (1, V((0.045, 0.185, ANKLE)), 0.0, 0.40)],
        "hands": {
            -1: {"at": lamp - grip_f * 0.165 + grip_b * 0.066, "pole": V((-0.2, -0.9, -0.7)), "facing": grip_f, "back": grip_b, "fingers": FIST, "thumb": 0.5},
            1: {**tea_hand, "pole": V((-0.5, 0.9, -0.6))},
        },
        "torch": aim, "mug": mug, "steam": 0.2, "face": SLEEPY, "stache": 0.0, "cam": (-0.62, 0.06, 0.0), "keys": 0.10,
    }


def badge():
    """Фото на бейдж: Потап моргнул от вспышки, зато камера на плече смотрит точно в объектив."""
    p = portrait()
    H = place((-0.02, 0.0, 0.655), yaw=-0.30)
    C = H @ place((-0.010, 0.0, 0.415), roll=0.03, yaw=-0.08)
    p.update({
        "H": H, "C": C, "D": C @ place((0.085, 0.0, 0.372), pitch=0.02, roll=-0.08, yaw=-0.04), "torch": None, "mug": None, "stache": 0.024, "cam": (-0.46, 0.02, 0.0), "lean": 0.10,
        "face": ("smile", 1.0, 0.45, 0.016, 0.022, -0.3, (0.0, 0.2), 1.0),
        "hands": {side: {"at": H @ V((0.05, side * 0.40, -0.02)), "pole": V((-0.6, side, 0.0)), "facing": V((0.2, 0, -1)), "back": V((0, side, 0)), "fingers": OPEN} for side in (-1, 1)},
    })
    return p


FACES = (  # выражения для знакомства
    {"face": ("smile", 1.0, 1.0, 0.014, 0.014, -0.3, (0.0, 0.0), 1.0), "stache": 0.022, "cam": (-0.62, 0.0, 0.42)},
    {"face": ("shout", 0.05, 0.05, 0.004, 0.004, 1.2, (-0.1, 0.1), 1.05), "stache": 0.034, "cam": (-0.30, -0.10, 0.0)},
    {"face": ("oh", 0.0, 0.0, 0.034, 0.034, -0.6, (0.5, 0.1), 1.16), "stache": -0.012, "cam": (0.9, 0.0, 0.0), "cap": (0.030, 0.0)},
    {"face": ("calm", 1.0, 0.55, -0.010, 0.012, 0.0, (0.0, -0.4), 1.0), "stache": -0.014, "cam": (-0.62, 0.25, 0.30)},
)
