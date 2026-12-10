"""Гренадёр («Боевик»): толстяк, обвешанный гранатами. Реквизитор понял слово буквально: на перевязях лимонки — это лимоны,
гранаты — это гранаты с рынка, а главный снаряд — ананас. Всё окунули в армейскую краску, но не до конца: снизу видно фрукт. Каска — кастрюля, наколенники — крышки от неё.

build(f, p): H, C, D — таз, грудь, шея; feet — как у героев; hands — кисть правой несёт ананас, в кулаке левой —  кольцо от чеки.
fruit — во сколько раз увеличен ананас в правой руке (0 — уже бросил), toss — на сколько он подброшен над ладонью; loose — ананас летит сам: место в мире и три угла;
ring — есть ли кольцо; howl — насколько открыт рот (0–1);
scared — испуг (0–1); look — куда смотрит; pot — куда съехала кастрюля (вперёд, вбок); bob — куда качнуло фрукты (вперёд, вбок).
"""

import math

import bmesh
import mathutils
from foe_kit import FIST, blot, common, oval, paw, rental_tag, shell
from guard import loop, on, seat, wrap
from hero_kit import CANVAS, COTTON, PLAIN, RUBBER, SKIN, STEEL, V, bent, curve, flat, place

THIGH, SHIN, UPPER, FORE = 0.350, 0.330, 0.320, 0.310
SHOULDER = V((-0.030, 0.315, 0.150))
PAW = 1.62
CUP = ((0.34, 0.56, 0.42), (0.30, 0.54, 0.42), (0.32, 0.56, 0.42), (0.40, 0.58, 0.42))  # ладонь чашей: в ней лежит ананас
# Перевязь: сечение и угол; вторая — зеркальная. Обходит туловище кругом и возвращается к плечу.
SASH = ((6.75, 0.86), (6.05, 0.52), (5.15, 0.10), (4.10, -0.46), (3.10, -1.02), (2.70, -1.65), (3.10, -2.30), (4.20, -2.80), (5.30, -3.30), (6.10, -3.80), (6.75, -4.35), (7.05, -4.85), (6.75, 0.86 - math.tau))


def paints():
    return {
        **common(),
        "suit": flat("GrSuit", "#b3935f", CANVAS), "suit_low": flat("GrSuitLow", "#7a5c40", CANVAS), "shirt": flat("GrShirt", "#d9d0c2", COTTON), "stripe": flat("GrStripe", "#46508a", COTTON), "skin": flat("GrSkin", "#dc9a78", SKIN), "blush": flat("GrBlush", "#cf7460", SKIN),
        "strap": flat("GrStrap", "#4d3650", RUBBER), "strap_low": flat("GrStrapLow", "#32233e", RUBBER), "steel": flat("GrSteel", "#a9aec8", STEEL), "steel_low": flat("GrSteelLow", "#6a6e98", RUBBER), "pot": flat("GrPot", "#767ca8", RUBBER), "pot_low": flat("GrPotLow", "#4c5080", RUBBER),
        "army": flat("GrArmy", "#7c8450", RUBBER), "lemon": flat("GrLemon", "#d9a83c", RUBBER), "seed": flat("GrSeed", "#a83a40", RUBBER), "pine": flat("GrPine", "#84874c", RUBBER), "pine_low": flat("GrPineLow", "#3c3a30", PLAIN), "leaf": flat("GrLeaf", "#5a8a56", RUBBER), "leaf_low": flat("GrLeafLow", "#365a4a", RUBBER),
        "glass": flat("GrGlass", "#e6cd8a", PLAIN), "mask": flat("GrMask", "#3d3866", RUBBER), "tube": flat("GrTube", "#3d3866", RUBBER), "tip": flat("GrTip", "#e0682c", RUBBER), "ink": flat("ButThread", "#2a1030", PLAIN), "hair": flat("GrHair", "#4a2a22", PLAIN),
        "glove": flat("GrGlove", "#d3c6b0", RUBBER), "cuff": flat("GrCuff", "#4d3650", COTTON), "boot": flat("GrBoot", "#6e4a3a", RUBBER), "boot_low": flat("GrBootLow", "#45302e", RUBBER), "sole": flat("GrSole", "#2b2644", RUBBER), "bag": flat("GrBag", "#4d5280", CANVAS), "bag_low": flat("GrBagLow", "#353962", CANVAS),
    }


def trunk(H, C):
    """Сечения туловища снизу вверх: 0–3 от таза, 4–8 от груди. Пузо шире плеч."""
    return (
        (H, -0.005, -0.150, 0.205, 0.255), (H, 0.030, -0.030, 0.310, 0.345), (H, 0.090, 0.100, 0.400, 0.405), (H, 0.095, 0.235, 0.410, 0.418),
        (C, 0.050, -0.010, 0.365, 0.405), (C, 0.006, 0.115, 0.290, 0.372), (C, -0.024, 0.215, 0.215, 0.305), (C, -0.030, 0.290, 0.160, 0.200), (C, -0.030, 0.330, 0.130, 0.150),
    )


def head_rows(D):
    """Голова без шеи: 0 — второй подбородок, 2 — щёки, 4 — глаза, 6 — макушка (под кастрюлей)."""
    return tuple((D, x, z, rx, ry) for x, z, rx, ry in (
        (0.004, -0.085, 0.165, 0.178), (0.030, -0.020, 0.205, 0.222), (0.040, 0.060, 0.215, 0.234), (0.032, 0.140, 0.200, 0.212), (0.018, 0.220, 0.182, 0.188), (0.004, 0.290, 0.150, 0.158), (0.000, 0.335, 0.060, 0.064),
    ))


def ribbon(f, rows, path, half, grow, material, line=0.013, thick=0.018, per=7):
    """Ремень по поверхности: лежит плашмя, куда бы ни повернул."""
    spots, _ = curve([V((t, a, 0)) for t, a in path], per)
    bm, rings, flow, far = bmesh.new(), [], [], 0.0
    line_of = [on(rows, q.x, q.y, grow) for q in spots]
    for i, q in enumerate(spots):
        way = (line_of[min(i + 1, len(spots) - 1)] - line_of[max(i - 1, 0)]).normalized()
        out = seat(rows, q.x, q.y).to_3x3() @ V((1, 0, 0))
        side = out.cross(way).normalized()
        out = way.cross(side)
        far += (line_of[i] - line_of[i - 1]).length if i else 0.0
        flow.append((far, 0.4))
        rings.append([bm.verts.new(line_of[i] + side * y * half + out * z * thick) for y, z in ((-1, -1), (-1, 0.2), (-0.86, 0.6), (0, 0.75), (0.86, 0.6), (1, 0.2), (1, -1))])
    f.skin(bm, rings, True, flow=flow)
    f.mesh(bm, material, line)


def pin(f, m, at, k=1.0):
    """Запал, скоба и кольцо: втыкаются во что угодно — и вот вам граната."""
    f.tube([at @ V((0, 0, -0.012 * k)), at @ V((0, 0, 0.022 * k))], (0.023 * k, 0.019 * k), m["steel"], line=0.009, sides=18)
    f.tube([at @ V((0, 0.004 * k, 0.026 * k)), at @ V((0.004 * k, 0.034 * k, 0.024 * k)), at @ V((0.010 * k, 0.052 * k, -0.018 * k)), at @ V((0.010 * k, 0.056 * k, -0.058 * k))], (0.011 * k, 0.011 * k, 0.010 * k, 0.009 * k), m["steel_low"], line=0.007, sides=10)
    loop(f, at @ place((0.004 * k, -0.034 * k, 0.012 * k), yaw=0.3), 0.0, 0.021 * k, 0.0052 * k, m["steel"], line=0.006, turns=20)


def lemon(f, m, at, k=1.0):
    f.tube([at @ V((0, 0, z * k)) for z in (-0.088, -0.076, -0.050, 0.0, 0.044, 0.062)], [r * k for r in (0.008, 0.021, 0.046, 0.057, 0.042, 0.020)], m["army"], line=0.013, sides=24)
    f.tube([at @ V((0, 0, z * k)) for z in (-0.0885, -0.077, -0.052, -0.030)], [r * k for r in (0.0085, 0.0225, 0.0470, 0.0535)], m["lemon"], line=0, sides=24, caps=False)
    pin(f, m, at @ place((0, 0, 0.066 * k)), k)


def seedy(f, m, at, k=1.0):
    """Гранат с рынка: круглый, внизу корона."""
    f.ball(at, (0, 0, -0.006 * k), (0.060 * k, 0.062 * k, 0.058 * k), m["seed"], line=0.013, detail=24)
    for n in range(5):
        a = math.tau * n / 5 + 0.3
        f.tube([at @ V((0.012 * math.cos(a) * k, 0.012 * math.sin(a) * k, -0.056 * k)), at @ V((0.030 * math.cos(a) * k, 0.030 * math.sin(a) * k, -0.090 * k))], (0.013 * k, 0.003 * k), m["seed"], line=0.008, sides=8)
    pin(f, m, at @ place((0, 0, 0.062 * k)), k)


def pineapple(f, m, at, k=1.0, is_armed=True):
    """Ананас: z — вверх, к листьям. Сетка — две встречные спирали, в каждой клетке бугорок."""
    tall = lambda z: 0.100 * max(0.0, 1.0 - abs(z / 0.150) ** 2.6) ** 0.5  # noqa: E731
    marks = [-0.150 * math.cos(math.pi * n / 14) for n in range(15)]
    f.tube([at @ V((0, 0, z * k)) for z in marks], [max(0.012, tall(z)) * k for z in marks], m["pine"], line=0.016, sides=36, per=2)
    f.tube([at @ V((0, 0, z * k)) for z in marks[:6]], [max(0.012, tall(z)) * k + 0.001 for z in marks[:6]], m["lemon"], line=0, sides=36, per=2, caps=False)
    for n in range(8):
        for s in (1, -1):
            line = []
            for j in range(15):
                z = -0.128 + 0.256 * j / 14
                a, r = math.tau * n / 8 + s * z * 7.4, tall(z) + 0.0015
                line.append(at @ V((r * math.cos(a) * k, r * math.sin(a) * k, z * k)))
            f.tube(line, (0.0062 * k,) * 15, m["pine_low"], line=0, sides=6, per=1)
    for ring, (count, long, out, tint) in enumerate(((8, 0.135, 0.110, "leaf_low"), (7, 0.180, 0.070, "leaf"), (4, 0.215, 0.024, "leaf"))):
        for n in range(count):
            a = math.tau * n / count + ring * 0.45
            way = V((math.cos(a), math.sin(a), 0))
            f.tube([at @ (V((0, 0, 0.128)) * k + way * 0.026 * k), at @ (V((0, 0, 0.128 + long * 0.55)) * k + way * out * 0.62 * k), at @ (V((0, 0, 0.128 + long * (0.80 if ring == 0 else 1.0))) * k + way * out * 1.25 * k)], (0.026 * k, 0.023 * k, 0.003 * k), m[tint], line=0.011, squash=0.42, up=at.to_3x3() @ way, sides=12)
    if is_armed:
        spot = at @ place((0.066 * k, -0.074 * k, 0.092 * k), pitch=0.75, yaw=-0.85)
        pin(f, m, spot, 1.35 * k)


def boot(f, m, ankle, pitch, yaw, leg):
    a = place(ankle, pitch=pitch, yaw=yaw)
    f.tube([ankle + leg * 0.150, ankle + leg * 0.07, ankle - leg * 0.02], (0.108, 0.098, 0.092), m["boot"], caps=False)
    f.tube([ankle + leg * 0.132, ankle + leg * 0.170], (0.117, 0.118), m["boot_low"], line=0.013)
    f.tube([a @ V((-0.045, 0, -0.045)), a @ V((0.075, 0, -0.040)), a @ V((0.180, 0, -0.048))], (0.088, 0.098, 0.094), m["boot"], squash=0.86)
    f.outsole(a @ place((0.074, 0, 0)), [(-0.134, 0.0), (-0.130, 0.006), (-0.096, 0.006), (-0.092, 0.0)], m["sole"], length=0.212, width=0.108, line=0.014)
    front = (a.to_3x3() @ V((1, 0, 0.25))).normalized()
    side = leg.cross(front).normalized()
    for s in (0.030, 0.085):
        q = ankle + leg * s + front * 0.096
        f.tube([q - side * 0.040 - front * 0.012, q + front * 0.006, q + side * 0.040 - front * 0.012], (0.011,) * 3, m["lemon"], line=0.006, sides=10)


def legs(f, m, H, p):
    turn = H.to_3x3()
    for side, foot, pitch, yaw in p["feet"]:
        hip = H @ V((0.0, side * 0.140, -0.080))
        knee, ankle = bent(hip, foot, THIGH, SHIN, turn @ V((1, side * 0.35, 0.0)))
        leg = (knee - ankle).normalized()
        f.tube([hip, hip.lerp(knee, 0.55), knee, knee.lerp(ankle, 0.45), ankle + leg * 0.13], (0.182, 0.158, 0.134, 0.124, 0.104), m["suit"], per=8, up=turn @ V((0, 1, 0)))
        front = ((knee - hip).normalized() - (ankle - knee).normalized()).normalized() if (knee - hip).angle(ankle - knee) > 0.25 else turn @ V((1, side * 0.2, 0))
        lid = mathutils.Matrix((*zip(front, leg.cross(front).normalized(), front.cross(leg.cross(front).normalized()), knee + front * 0.118), (0, 0, 0, 1)))
        for x, r, tint in ((0.000, 0.122, "steel_low"), (0.014, 0.106, "steel")):  # крышка от кастрюли на колене
            f.ball(lid, (x, 0, 0), (0.034, r, r), m[tint], line=0.013 if x == 0 else 0.007, detail=30)
        f.ball(lid, (0.060, 0, 0), (0.022, 0.026, 0.026), m["ink"], line=0.008, detail=18)
        f.tube([knee + leg * 0.012, knee - leg * 0.012], (0.143, 0.143), m["strap"], line=0.008, sides=36, caps=False)
        boot(f, m, ankle, pitch, yaw, leg)


def suit(f, m, rows):
    """Комбинезон, который не сходится на пузе: в прореху видна тельняшка."""
    shell(f, rows, 0.0, 8.0, 0.0, m["suit"], steps=56)
    gap = [(2.75 + 1.32 * math.sin(q), 0.290 * math.copysign(abs(math.cos(q)) ** 1.15, math.cos(q))) for q in [math.tau * k / 48 for k in range(48)]]
    blot(f, rows, gap, m["shirt"], 0.006)
    for t in (1.86, 2.22, 2.58, 2.94, 3.30, 3.66):
        wide = 0.290 * max(0.0, 1 - ((t - 2.75) / 1.32) ** 2) ** 0.62 * 0.96
        f.tube([on(rows, t, wide * x, 0.008) for x in (-1, -0.5, 0, 0.5, 1)], (0.014,) * 5, m["stripe"], line=0, squash=0.25, up=seat(rows, t, 0).to_3x3() @ V((1, 0, 0)), per=3, sides=10)
    f.tube([on(rows, *q, 0.008) for q in gap + gap[:1]], (0.013, 0.013), m["suit_low"], line=0.009, per=1, sides=10, caps=False)
    for t in (1.95, 3.52):  # последние две пуговицы держатся из последних сил
        for s in (1, -1):
            for d in (-0.20, 0.0, 0.20):
                f.crease([on(rows, t + d * 0.4, s * 0.25, 0.004), on(rows, t + d, s * 0.36, 0.004), on(rows, t + d * 1.9, s * 0.48, 0.003)], 0.008)
        f.tube([on(rows, t, a, 0.016) for a in (-0.26, 0.0, 0.26)], (0.012, 0.010, 0.012), m["suit_low"], line=0.008, sides=10)
        f.disc(seat(rows, t, 0.0, 0.026), (0, 0, 0), 0.028, 0.014, m["steel"], line=0.009, sides=22)
    f.crease([on(rows, 4.12, 0.0, 0.005), on(rows, 5.4, 0.0, 0.005), on(rows, 6.7, 0.0, 0.004)], 0.009)
    shell(f, rows, 7.05, 7.9, 0.022, m["suit_low"], steps=6, line=0.014)
    shell(f, rows, 0.95, 1.36, 0.014, m["strap"], steps=5, line=0.013)
    buckle = seat(rows, 1.16, 0.0, 0.022)
    f.box(buckle, (0, 0, 0), (0.022, 0.110, 0.080), m["lemon"], line=0.012, bevel=0.012)
    f.box(buckle, (0.012, 0, 0), (0.006, 0.066, 0.040), m["strap_low"], line=0, bevel=0)


def harness(f, m, rows, bob):
    """Две перевязи крест-накрест, на них лимоны и гранаты вперемежку."""
    for s, grow in ((1, 0.018), (-1, 0.032)):
        path = [(t, s * a) for t, a in SASH]
        ribbon(f, rows, path, 0.038, grow, m["strap"])
        spots, _ = curve([V((t, a, 0)) for t, a in path], 12)
        reach, last, due, n = 0.0, None, 0.105 if s > 0 else 0.080, 0
        for q in spots[:-1]:
            here = on(rows, q.x, q.y, grow)
            reach += (here - last).length if last else 0.0
            last = here
            if reach < due:
                continue
            due += 0.158
            n += 1
            is_middle = abs(q.y) < 0.24 or abs(abs(q.y) - math.pi) < 0.50  # на кресте тесно, на спине рюкзак
            if q.x > 6.35 or is_middle and s < 0 or abs(abs(q.y) - math.pi) < 0.85:
                continue
            base = seat(rows, q.x, q.y, grow + 0.052)
            at = mathutils.Matrix.Translation(base.translation) @ place((0, 0, 0), pitch=-0.10 + bob[0], roll=bob[1] + 0.12 * math.sin(n * 2.1 + s), yaw=math.atan2(base[1][0], base[0][0]))
            (lemon if (n + (s > 0)) % 2 else seedy)(f, m, at, 0.98)
    f.disc(seat(rows, 5.22, 0.0, 0.054), (0, 0, 0), 0.040, 0.020, m["lemon"], line=0.011, sides=28)


def backpack(f, m, rows, C):
    """Детский рюкзак: в нём запас ананасов."""
    B = C @ place((-0.350, 0, 0.060), pitch=-0.12)
    for y, lean, k in ((0.092, -0.26, 0.82), (-0.092, 0.30, 0.86)):
        pineapple(f, m, B @ place((0.000, y, 0.235), roll=lean, pitch=-0.10), k, False)
    f.tube([B @ V((0.010, 0, -0.216)), B @ V((0.010, 0, -0.210)), B @ V((0, 0, -0.165)), B @ V((0, 0, 0.0)), B @ V((0.004, 0, 0.180)), B @ V((0.010, 0, 0.212))], (0.004, 0.120, 0.186, 0.205, 0.190, 0.172), m["bag"], line=0.016, squash=0.62, up=B.to_3x3() @ V((1, 0, 0)), sides=40, caps=False)
    f.box(B, (0, 0, 0.196), (0.170, 0.290, 0.020), m["ink"], line=0, bevel=0)
    f.tube([B @ V((0.004, 0, 0.176)), B @ V((0.006, 0, 0.214))], (0.202, 0.196), m["bag_low"], line=0.013, squash=0.62, up=B.to_3x3() @ V((1, 0, 0)), sides=40, caps=False)
    f.box(B, (-0.112, 0, -0.070), (0.070, 0.230, 0.160), m["bag_low"], line=0.014, bevel=0.030)
    f.box(B, (-0.122, 0, -0.012), (0.070, 0.240, 0.050), m["bag"], line=0.012, bevel=0.018)
    for y in (-0.060, 0.060):
        f.ball(B, (-0.160, y, -0.018), (0.010, 0.016, 0.020), m["lemon"], line=0.006, detail=16)
    for s in (1, -1):  # лямки
        ribbon(f, rows, [(6.0, s * 2.55), (6.75, s * 2.00), (6.95, s * 1.45), (6.55, s * 1.02), (5.7, s * 0.92), (4.7, s * 1.06), (4.0, s * 1.45), (3.6, s * 2.00), (3.6, s * 2.70)], 0.036, 0.030, m["bag_low"], line=0.011)


def head(f, m, D, p):
    rows = head_rows(D)
    howl, scared, look = p.get("howl", 0.25), p.get("scared", 0.0), p.get("look", (0.0, 0.0))
    shell(f, rows, 0.0, 6.0, 0.0, m["skin"], steps=40, sides=84)
    for s in (1, -1):  # щёки
        f.ball(seat(rows, 2.02, s * 0.70, -0.018), (0, 0, 0), (0.048, 0.080, 0.070), m["blush"], line=0, detail=26)
    f.crease([on(rows, 0.62, a, 0.004) for a in (-0.80, -0.30, 0.30, 0.80)], 0.010)  # второй подбородок
    # Рот: оскал с золотым зубом.
    t = 1.42 - 0.12 * howl
    mouth = [(t + (0.26 + 0.34 * howl) * math.sin(q) + 0.16 * math.cos(q) ** 2, 0.47 * math.cos(q)) for q in [math.tau * k / 36 for k in range(36)]]
    blot(f, rows, mouth, m["ink"], 0.006)
    f.tube([on(rows, *q, 0.005) for q in mouth + mouth[:1]], (0.007, 0.007), m["ink"], line=0, per=1, sides=8, caps=False)
    for n in range(6):
        a = -0.33 + 0.132 * n
        top = t + (0.20 + 0.28 * howl) * (1 - (a / 0.52) ** 2) ** 0.5 + 0.16 * (a / 0.47) ** 2
        blot(f, rows, [(top, a - 0.058), (top, a + 0.058), (top - 0.25, a + 0.052), (top - 0.25, a - 0.052)], m["lemon" if n == 4 else "white"], 0.010)
    # Маска для ныряния: стекло, за ним глаза, под ним резиновый нос.
    glass = [(3.42 + 0.66 * math.copysign(abs(math.sin(q)) ** 0.70, math.sin(q)) - 0.20 * math.exp(-((math.cos(q) / 0.30) ** 2)) * (math.sin(q) < 0) * -1.0, 0.80 * math.copysign(abs(math.cos(q)) ** 0.62, math.cos(q))) for q in [math.tau * k / 56 for k in range(56)]]
    wrap(f, rows, (3.18, 3.62), lambda _: 0.70, lambda _: math.tau - 0.70, 0.016, m["ink"], line=0.010, thick=0.016, steps=(4, 60))
    blot(f, rows, glass, m["glass"], 0.032)
    for s, big in ((1, 1.0), (-1, 1.15)):
        blot(f, rows, oval(3.44, s * 0.35, 0.43 * big, 0.235 * big), m["white"], 0.037)
        blot(f, rows, oval(3.38 + look[1] * 0.2, s * 0.30 + look[0] * 0.1, 0.17 - 0.06 * scared, 0.092 - 0.030 * scared), m["ink"], 0.041)
        blot(f, rows, oval(3.46 + look[1] * 0.2, s * 0.30 + look[0] * 0.1 - 0.03, 0.05, 0.028, count=12), m["white"], 0.044)
        inner, outer = 3.72 + 0.30 * scared, 4.00 - 0.22 * scared
        f.tube([on(rows, inner, s * 0.09, 0.044), on(rows, (inner + outer) / 2 + 0.03, s * 0.34, 0.048), on(rows, outer, s * 0.62, 0.042)], (0.015, 0.022, 0.008), m["hair"], line=0.006, per=6, sides=12)
    for t0, a0, t1, a1 in ((2.96, 0.52, 3.62, 0.70), (2.94, 0.40, 3.20, 0.47)):  # блик на стекле
        f.tube([on(rows, t0, a0, 0.044), on(rows, t1, a1, 0.044)], (0.010, 0.010), m["white"], line=0, squash=0.4, up=seat(rows, 3.4, a0).to_3x3() @ V((1, 0, 0)), sides=10)
    f.tube([on(rows, *q, 0.030) for q in glass + glass[:1]], (0.0235, 0.0235), m["mask"], line=0.012, per=1, sides=14, caps=False)
    f.ball(seat(rows, 2.66, 0.0, 0.030), (0, 0, 0), (0.046, 0.048, 0.050), m["mask"], line=0.013, detail=26)
    # Трубка сбоку.
    turn = D.to_3x3()
    side = seat(rows, 3.4, 1.16, 0.045)
    base = side.translation
    f.tube([base + turn @ V((0.050, 0.004, -0.150)), base + turn @ V((0.020, 0.020, -0.075)), base, base + turn @ V((-0.020, 0.045, 0.120)), base + turn @ V((-0.050, 0.060, 0.300))], (0.022, 0.024, 0.024, 0.024, 0.024), m["tube"], line=0.013)
    f.tube([base + turn @ V((-0.046, 0.0585, 0.275)), base + turn @ V((-0.058, 0.064, 0.345))], (0.031, 0.031), m["tip"], line=0.012)
    f.ball(side, (0.0, 0, 0), (0.034, 0.030, 0.034), m["ink"], line=0.008, detail=18)
    saucepan(f, m, D, rows, p.get("pot", (0.0, 0.0)))


def saucepan(f, m, D, rows, slip):
    """Кастрюля вверх дном: эмаль, белый ободок, две ручки, сбоку скол; подвязана шнурком."""
    P = D @ place((0.004, 0, 0.268), pitch=0.02 + slip[0], roll=0.10 + slip[1])
    up = P.to_3x3() @ V((1, 0, 0))
    f.tube([P @ V((0, 0, z)) for z in (-0.004, 0.060, 0.130, 0.178, 0.197, 0.200)], (0.226, 0.226, 0.224, 0.214, 0.186, 0.004), m["pot"], line=0.017, up=up, sides=56, per=3, caps=False)
    f.tube([P @ V((0, 0, -0.012)), P @ V((0, 0, 0.022))], (0.240, 0.238), m["white"], line=0.013, up=up, sides=56, caps=False)
    f.tube([P @ V((0, 0, 0.112)), P @ V((0, 0, 0.138))], (0.2275, 0.2265), m["lemon"], line=0, up=up, sides=56, caps=False)
    for s in (1, -1):
        f.tube([P @ V((0.055, s * 0.212, 0.086)), P @ V((0.050, s * 0.290, 0.092)), P @ V((-0.050, s * 0.290, 0.092)), P @ V((-0.055, s * 0.212, 0.086))], (0.019,) * 4, m["ink"], line=0.011, per=7, sides=14)
        path = [(4.35, 1.62), (3.3, 1.50), (2.1, 1.28), (1.0, 0.98), (0.45, 0.50), (0.35, 0.0)]
        f.tube([on(rows, t, s * a, 0.010) for t, a in path], (0.012,) * 6, m["white"], line=0.009, per=6, sides=12)
    rental_tag(f, m, P @ place((0.030, -0.292, 0.080), yaw=-0.45), -0.12, 1.30)
    for a, z, r in ((-0.55, 0.066, 0.024), (-0.42, 0.080, 0.013), (2.6, 0.060, 0.026)):  # эмаль откололась
        f.disc(P @ place((0.226 * math.cos(a), 0.226 * math.sin(a), z), yaw=a), (0, 0, 0), r, 0.008, m["ink"], line=0, sides=9)


def arm(f, m, C, side, doing, p):
    shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
    elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
    way, high = (wrist - elbow).normalized(), (elbow - shoulder).normalized()
    f.tube([shoulder - high * 0.03, shoulder.lerp(elbow, 0.45), elbow, elbow.lerp(wrist, 0.5), wrist - way * 0.050], (0.152, 0.130, 0.106, 0.104, 0.086), m["suit"], per=9)
    patch = elbow + (elbow - (shoulder + wrist) / 2).normalized() * 0.062
    f.ball(place(patch), (0, 0, 0), (0.062, 0.062, 0.062), m["suit_low"], line=0.011, detail=24)
    f.tube([wrist - way * 0.090, wrist - way * 0.010], (0.096, 0.078), m["cuff"], line=0.013)
    f.tube([wrist - way * 0.104, wrist - way * 0.078], (0.101, 0.100), m["lemon"], line=0.011, sides=30)
    hand = paw(f, wrist + way * 0.012, doing["facing"], doing["back"], m["glove"], PAW, side > 0, doing["fingers"], doing.get("thumb", "open"), doing.get("spread", 0.10))
    if doing.get("thumb") != "wrap":  # ложбинки между пальцами: белая перчатка без них слипается
        for i in range(3):
            y = (0.0259 - 0.0262 * i) * (1 if side < 0 else -1)
            f.tube([hand @ V((0.036, y * 0.92, 0.0285)), hand @ V((0.060, y, 0.0190)), hand @ V((0.080, y * 1.18, 0.0085)), hand @ V((0.102, y * 1.38, -0.0020))], (0.001, 0.0085, 0.0095, 0.0085), f.stroke(), line=0, sides=8)
    if side < 0 and p.get("fruit"):
        k = p["fruit"]
        pine = hand @ V((0.070, 0, -0.030)) - hand.to_3x3().normalized() @ V((0, 0, 0.122 * k))
        pine.z += p.get("toss", 0.0)
        turn = p.get("fruit_turn") or place((0, 0, 0), pitch=0.10, roll=0.12)
        at = mathutils.Matrix.Translation(pine) @ turn
        pineapple(f, m, at, k)
    if side > 0 and p.get("ring"):
        knuckle = hand @ V((0.066, 0, -0.045)) - V((0, 0, 0.082))  # кольцо зажато в кулаке, усик чеки болтается
        spot = mathutils.Matrix.Translation(knuckle) @ place((0, 0, 0), yaw=-0.45, roll=0.10)
        loop(f, spot, 0.0, 0.062, 0.0095, m["steel"], line=0.011, turns=34)
        f.tube([spot @ V((0, 0.010, -0.060)), spot @ V((0.006, 0.020, -0.105)), spot @ V((0.0, 0.012, -0.160))], (0.0110, 0.0095, 0.0050), m["steel_low"], line=0.009, sides=10)


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    rows = trunk(H, C)
    legs(f, m, H, p)
    suit(f, m, rows)
    backpack(f, m, rows, C)
    harness(f, m, rows, p.get("bob", (0.0, 0.0)))
    for side in (1, -1):
        arm(f, m, C, side, p["hands"][side], p)
    head(f, m, D, p)
    if p.get("loose"):
        at, (pitch, roll, yaw) = p["loose"]
        pineapple(f, m, place(at, pitch=pitch, roll=roll, yaw=yaw), 1.25)


def portrait():
    """Чеку уже выдернул, ананас занёс над плечом."""
    H = place((0.0, 0.0, 0.790), pitch=-0.02, roll=0.03, yaw=0.02)
    C = H @ place((0.010, 0, 0.360), pitch=0.05, roll=-0.06, yaw=-0.10)
    D = C @ place((0.040, 0, 0.385), pitch=0.02, roll=0.06, yaw=-0.02)
    return {
        "H": H, "C": C, "D": D, "feet": [(1, V((0.14, 0.22, 0.135)), 0.0, 0.40), (-1, V((-0.06, -0.22, 0.135)), 0.0, -0.50)],
        "hands": {
            -1: {"at": V((0.10, -0.66, 1.40)), "pole": V((-0.5, -0.9, -0.8)), "facing": V((0.60, -0.55, 0.42)), "back": V((0.35, -0.15, -0.92)), "fingers": CUP, "spread": 0.34},
            1: {"at": V((0.42, 0.52, 1.02)), "pole": V((-0.5, 1.0, -0.6)), "facing": V((0.90, -0.05, -0.12)), "back": V((0.12, 0.22, 0.95)), "fingers": FIST, "thumb": "wrap", "spread": 0.0},
        },
        "fruit": 1.25, "ring": True, "howl": 0.35, "look": (0.0, 0.0),
    }


def fruit(f, p):
    """Один ананас: летит на поле боя (assets/pineapple.webp)."""
    pineapple(f, paints(), p["at"], 1.25)


CAST = {"grenadier": (build, portrait), "pineapple": (fruit, lambda: {"at": place((0, 0, 0.5), pitch=0.1, yaw=0.5)})}
