"""Цензор: портной наоборот — не шьёт, а вырезает. Длинный, сутулый, как стервятник: белый фрак с острыми плечами и стоячим
воротом, фалды — как лезвия, полосатые брюки. На шее вместо сантиметра киноплёнка, на запястье подушечка с булавками,
вместо трости — ножницы в половину роста, на поясе — вырезанные кадры, его трофеи.

Голова — куб из пяти пластов в крупный пиксель, как замазанное лицо на экране; пласты проворачиваются, когда он
думает или злится, а от угла всё время отрываются пиксели. Глаза горят в чёрной прорези; когда он смеётся, откидывается
нижний пласт.

build(f, p) — фигура в позе p: H, C, D — таз, грудь и шея; feet, hands — как у героев; head — пласты, глаза, челюсть, shed —
насколько разлетелись пиксели; film — точки плёнки; scissors — (система, раствор). Рост с головой около 2,3 м.
"""

import math

import bmesh
import mathutils
from hero_kit import RUBBER, SATIN, STEEL, TAILOR, V, bent, curve, flat, place

THIGH, SHIN, UPPER, FORE = 0.54, 0.54, 0.345, 0.325
GRIP = ((0.95, 1.0), (1.0, 1.05), (1.0, 1.05), (1.0, 1.05))
OPEN = ((0.05, 0.15), (0.0, 0.12), (0.05, 0.15), (0.12, 0.2))
CLAW = ((0.40, 0.70), (0.35, 0.70), (0.35, 0.70), (0.40, 0.75))
PINCH = ((0.75, 0.70), (0.95, 0.85), (1.25, 1.2), (1.35, 1.3))
SHOULDER = V((-0.015, 0.245, 0.165))
CUBE = 0.205  # половина головы
# Пласты снизу вверх: высота середины и толщина; четвёртый — прорезь с глазами.
SLABS = ((-0.185, 0.080), (-0.100, 0.086), (-0.012, 0.086), (0.090, 0.112), (0.192, 0.086))
VISOR = 3
SHARDS = (  # осколки у верхнего угла за левым ухом: место от середины головы и размер
    (-0.10, 0.285, 0.215, 0.082), (-0.20, 0.300, 0.110, 0.060), (0.03, 0.300, 0.300, 0.062), (-0.13, 0.385, 0.290, 0.050), (-0.26, 0.375, 0.200, 0.040), (0.00, 0.390, 0.390, 0.040), (-0.12, 0.460, 0.380, 0.030), (-0.05, 0.240, 0.360, 0.048),
)
CALM = {"twist": (0.05, -0.06, 0.04, 0.0, -0.05), "eyes": "cold", "jaw": 0.0, "shed": 0.0}


def paints():
    return {
        "suit": flat("CenSuit", "#fbf5ff", TAILOR), "suit_low": flat("CenSuitLow", "#d2c0f4", SATIN), "lining": flat("CenLining", "#ff2e88", SATIN), "vest": flat("CenVest", "#c01468", SATIN),
        "trousers": flat("CenTrousers", "#43226f", TAILOR), "stripe": flat("CenStripe", "#ff2e88"), "shirt": flat("CenShirt", "#fffdf6", RUBBER), "tie": flat("CenTie", "#1d0b33", SATIN),
        "glove": flat("CenGlove", "#ffffff", RUBBER), "cuff": flat("CenCuff", "#2c1250", SATIN), "shoe": flat("CenShoe", "#22103c", RUBBER), "spat": flat("CenSpat", "#ffffff", RUBBER), "sole": flat("CenSole", "#ff2e88", RUBBER),
        "gold": flat("CenGold", "#ffd23a", RUBBER), "dark": flat("CenDark", "#150724", RUBBER), "grid": flat("CenGrid", "#4a1240"), "steel": flat("CenSteel", "#c3cdf5", STEEL), "steel_low": flat("CenSteelLow", "#8e98d4", STEEL),
        "pink": flat("CenPink", "#ff2e88", RUBBER), "film": flat("CenFilm", "#2a1a3a", RUBBER), "hole": flat("CenHole", "#fff2d8"), "eye": flat("CenEye", "#ff4a9a"), "hot": flat("CenHot", "#fff4fa"),
        "tones": [flat("CenTone%d" % i, c) for i, c in enumerate(("#fff4fb", "#ffc2de", "#ff86bb", "#ff2e88", "#b81468"))], "frames": [flat("CenFrame%d" % i, c) for i, c in enumerate(("#ffb42e", "#22d0c8", "#ff4a9a"))],
    }


def bricks(f, items, material):
    """Много коробочек одной сеткой: (система, середина, размер)."""
    bm = bmesh.new()
    for frame, at, size in items:
        bmesh.ops.create_cube(bm, size=1.0, matrix=frame @ mathutils.Matrix.Translation(V(at)) @ mathutils.Matrix.Diagonal((*size, 1.0)))
    f.mesh(bm, material, 0, smooth=False)


def tone(a, b, c):
    """Оттенок пикселя: светлые края, тёмная середина — под мозаикой угадывается лицо."""
    noise = (a * 7 + b * 13 + c * 29 + a * b * 5 + c * c * 3) % 11
    return (0, 1, 3, 2, 0, 3, 1, 4, 2, 0, 3)[noise]


def head(f, D, m, look=None):
    look = {**CALM, **(look or {})}
    neck = [D @ V((-0.055, 0, -0.17)), D @ V((-0.01, 0, 0.09))]
    f.tube(neck, (0.075, 0.070), m["shirt"])
    skull = D @ place((0.040, 0, 0.305))
    side = CUBE * 2 / 5
    tiles = {k: [] for k in range(5)}
    for i, (z, thick) in enumerate(SLABS):
        slab = skull @ place((0, 0, z), yaw=look["twist"][i])
        if i == 0 and look["jaw"]:  # смеётся: нижний пласт откинут, внутри темно и ровный ряд зубов
            drop = look["jaw"]
            hinge = skull @ place((-CUBE, 0, z + thick / 2)) @ place((0, 0, 0), pitch=drop)
            f.box(skull, (-0.01, 0, z + 0.012), (CUBE * 1.8, CUBE * 1.8, 0.05), m["dark"], line=0.010, bevel=0.0)
            slab = hinge @ place((CUBE, 0, -thick / 2))
            bricks(f, [(slab, (CUBE - 0.018, (k - 2) * side, thick / 2 + 0.014), (0.020, side * 0.80, 0.034)) for k in range(5)], m["hot"])
        if i == VISOR:
            f.box(slab, (0, 0, 0), (CUBE * 2 + 0.055, CUBE * 2 + 0.055, thick), m["dark"], line=0.016, bevel=0.014)
            eyes(f, slab, m, look["eyes"])
            continue
        f.box(slab, (0, 0, 0), (CUBE * 2, CUBE * 2, thick), m["grid"], line=0.017, bevel=0.010)
        for k in range(5):
            u = (k - 2) * side
            wide, tall = side * 0.93, thick * 0.90
            for face, at, size in ((0, (CUBE, u, 0), (0.010, wide, tall)), (1, (u, CUBE, 0), (wide, 0.010, tall)), (2, (u, -CUBE, 0), (wide, 0.010, tall)), (3, (-CUBE, u, 0), (0.010, wide, tall))):
                bulge = (0.0, 0.008, 0.016)[(k * 5 + i * 3 + face * 7) % 3]  # пиксели стоят неровно, как кладка
                grown = tuple(v + bulge if v == 0.010 else v for v in size)
                tiles[tone(k, i, face)].append((slab, at, grown))
            if i == len(SLABS) - 1:
                for n in range(5):
                    tiles[tone(k, n, 5)].append((slab, (u, (n - 2) * side, thick / 2), (wide, wide, 0.010)))
    for k, items in tiles.items():
        if items:
            bricks(f, items, m["tones"][k])
    for n, (x, y, z, size) in enumerate(SHARDS):  # пиксели, которые оторвались от угла
        drift = look["shed"] + n * 0.61
        lift = 0.018 * math.sin(drift * 2 * math.pi)
        away = 1.0 + 0.06 * math.sin(drift * 2 * math.pi + 1.0)
        turn = place((x * away, y * away, z + lift), pitch=0.35 * math.sin(drift * 3 + n), roll=0.35 * math.cos(drift * 2 + n), yaw=n * 0.5)
        f.box(skull @ turn, (0, 0, 0), (size, size, size), m["tones"][(n * 2 + 1) % 5], line=0.013, bevel=0.004)


def eyes(f, slab, m, kind):
    front = CUBE + 0.030
    for side in (-1, 1):
        at = slab @ place((front, side * 0.105, 0.0))
        if kind == "shut":
            f.tube([at @ V((0, -0.062, 0.010)), at @ V((0.003, 0, -0.012)), at @ V((0, 0.062, 0.010))], (0.007, 0.011, 0.007), m["eye"], line=0, sides=8)
        elif kind == "glee":  # смеётся: дужки вверх
            f.tube([at @ V((0, -0.064, -0.022)), at @ V((0.003, 0, 0.026)), at @ V((0, 0.064, -0.022))], (0.010, 0.017, 0.010), m["eye"], line=0, sides=10)
        else:
            tall, wide, slant = {"cold": (0.044, 0.142, 0.26), "wide": (0.088, 0.126, 0.05), "angry": (0.056, 0.150, 0.50), "bored": (0.026, 0.142, 0.04)}[kind]
            eye = at @ place((0, 0, 0), roll=-side * slant)
            f.box(eye, (0, 0, 0), (0.010, wide, tall), m["eye"], line=0, bevel=0)
            f.box(eye, (0.005, -side * 0.012, 0), (0.010, wide * 0.52, tall * 0.55), m["hot"], line=0, bevel=0)


def scissors(f, m, frame, gap, k=1.0):
    """Ножницы закройщика: винт в начале системы, лезвия вдоль +z, плоскостью к +x."""
    for side in (-1, 1):
        blade = frame @ place((side * 0.008, 0, 0), roll=side * gap / 2)
        f.tube([blade @ V((0, -side * 0.012 * k, -0.06 * k)), blade @ V((0, side * 0.018 * k, 0.12 * k)), blade @ V((0, side * 0.012 * k, 0.42 * k)), blade @ V((0, -side * 0.004 * k, 0.72 * k))], (0.036 * k, 0.040 * k, 0.030 * k, 0.003), m["steel" if side > 0 else "steel_low"], squash=0.30, up=frame.to_3x3() @ V((1, 0, 0)), line=0.013)
        f.tube([blade @ V((0, -side * 0.010 * k, -0.02 * k)), blade @ V((0, -side * 0.040 * k, -0.14 * k)), blade @ V((0, -side * 0.055 * k, -0.20 * k))], (0.030 * k, 0.024 * k, 0.024 * k), m["pink"], line=0.013)
        ring = blade @ V((0, -side * 0.092 * k, -0.295 * k))
        turn = blade.to_3x3()
        loop = [ring + turn @ V((0, 0.072 * k * math.cos(a), 0.108 * k * math.sin(a))) for a in [2 * math.pi * n / 16 for n in range(17)]]
        f.tube(loop, (0.024 * k, 0.024 * k), m["pink"], line=0.013, caps=False, per=3)
    f.disc(frame, (0.030, 0, 0), 0.030 * k, 0.020, m["gold"], line=0.010)
    f.crease([frame @ V((0.042, -0.018 * k, -0.010)), frame @ V((0.043, 0, 0)), frame @ V((0.042, 0.018 * k, 0.010))], 0.005)


def film(f, m, points, up=(1, 0, 0), wide=0.050):
    """Плёнка: тёмная лента с перфорацией по краям и цветными кадрами."""
    f.tube(points, (wide, wide), m["film"], squash=0.12, up=up, line=0.011, per=8)
    path, _ = curve(points, 14)
    long, last = 0.0, path[0]
    holes, frames, step = [], [[], [], []], 0
    for i in range(1, len(path) - 1):
        long += (path[i] - last).length
        last = path[i]
        if long < 0.034 * (step + 1):
            continue
        step += 1
        way = (path[i + 1] - path[i - 1]).normalized()
        side = way.cross(V(up)).normalized()
        out = side.cross(way).normalized()
        frame = mathutils.Matrix((side, out, way)).transposed().to_4x4()
        frame.translation = path[i]
        for s in (-1, 1):
            for face in (-1, 1):
                holes.append((frame, (s * wide * 0.80, face * wide * 0.10, 0), (0.010, 0.006, 0.013)))
        if step % 3 == 0:
            for face in (-1, 1):
                frames[(step // 3) % 3].append((frame, (0, face * wide * 0.125, 0), (wide * 1.15, 0.006, 0.070)))
    if holes:
        bricks(f, holes, m["hole"])
    for k in range(3):
        if frames[k]:
            bricks(f, frames[k], m["frames"][k])


def shoe(f, m, foot, pitch, yaw, leg):
    """Лаковый туфель с острым носом, белая гетра на пуговках, розовая подошва."""
    a = place(foot, pitch=pitch, yaw=yaw)
    f.tube([a @ V((-0.055, 0, -0.050)), a @ V((0.050, 0, -0.056)), a @ V((0.150, 0, -0.070)), a @ V((0.245, 0, -0.078))], (0.052, 0.058, 0.047, 0.014), m["shoe"], squash=0.80)
    f.tube([a @ V((-0.075, 0, -0.103)), a @ V((0.06, 0, -0.105)), a @ V((0.235, 0, -0.100))], (0.052, 0.058, 0.016), m["sole"], squash=0.22, line=0.010)
    f.tube([foot + leg * 0.100, foot + leg * 0.02, a @ V((0.030, 0, -0.030)), a @ V((0.085, 0, -0.048))], (0.060, 0.062, 0.062, 0.050), m["spat"])
    for k in range(3):
        f.ball(a, (0.052 - k * 0.016, 0.050, -0.020 + k * 0.034), (0.010, 0.010, 0.010), m["dark"], line=0, detail=10)


def legs(f, m, H, p):
    """Узкие полосатые брюки с лампасом; в портале ступней нет — ноги уходят вниз."""
    turn = H.to_3x3()
    feet = p["feet"] or [(side, H @ V((0.03, side * 0.125, -1.03)), None, 0.0) for side in (-1, 1)]
    for side, foot, pitch, yaw in feet:
        hip = H @ V((0.0, side * 0.082, -0.03))
        knee, ankle = bent(hip, foot, THIGH, SHIN, p["knees"][side] if p.get("knees") else turn @ V((1, side * 0.18, 0.0)))
        leg = (knee - ankle).normalized()
        low = ankle + leg * 0.070
        if pitch is not None:
            shoe(f, m, ankle, pitch, yaw, leg)
        path = [hip, hip.lerp(knee, 0.52), knee, knee.lerp(low, 0.50), low]
        f.tube(path, (0.100, 0.084, 0.063, 0.066, 0.074), m["trousers"], per=10, sides=28, up=turn @ V((1, 0, 0)))
        way = turn @ V((0.15, side, 0))
        f.tube([q + way.normalized() * r for q, r in zip(path, (0.101, 0.086, 0.065, 0.068, 0.076))], (0.011,) * 5, m["stripe"], line=0, sides=8, per=10, squash=0.6, up=way)
        if pitch is not None:  # отворот
            f.tube([low + leg * 0.030, low - leg * 0.012], (0.079, 0.081), m["trousers"], line=0.013)


def trophies(f, m, H):
    """Вырезанные кадры на цепочке у пояса."""
    ring = [H @ V((0.100, 0.060, 0.030)), H @ V((0.150, 0.110, -0.060)), H @ V((0.120, 0.175, -0.060)), H @ V((0.030, 0.165, 0.020))]
    f.tube(ring, (0.009, 0.009), m["gold"], line=0.007, sides=8)
    for k, (x, y, z, lean) in enumerate(((0.158, 0.080, -0.150, 0.12), (0.150, 0.155, -0.185, -0.06), (0.098, 0.205, -0.140, 0.14))):
        card = H @ place((x, y, z), yaw=0.35 + k * 0.42, roll=lean)
        f.box(card, (0, 0, 0), (0.012, 0.082, 0.118), m["film"], line=0.010, bevel=0.004)
        f.box(card, (0.007, 0, 0), (0.004, 0.056, 0.076), m["frames"][k], line=0, bevel=0)
        f.ball(card, (0.010, 0, 0.010), (0.003, 0.013, 0.014), m["dark"], line=0, detail=10)  # силуэт того, кого вырезали
        f.ball(card, (0.010, 0, -0.024), (0.003, 0.021, 0.018), m["dark"], line=0, detail=10)
        bricks(f, [(card, (0.007, s * 0.035, q * 0.016), (0.004, 0.006, 0.007)) for s in (-1, 1) for q in range(-3, 4)], m["hole"])


def coat(f, m, H, C, p):
    """Фрак: талия рюмкой, острые плечи, лацканы-пики, стоячий ворот на розовой подкладке, фалды-лезвия."""
    turn = H.to_3x3()
    chest = C.to_3x3()
    f.loft([(H, -0.030, 0, 0.040, 0.086, 0.116), (H, -0.034, 0, 0.120, 0.086, 0.112), (C, -0.036, 0, -0.08, 0.098, 0.140), (C, -0.034, 0, 0.05, 0.112, 0.200), (C, -0.030, 0, 0.140, 0.100, 0.236), (C, -0.028, 0, 0.205, 0.066, 0.150)], m["suit"], sides=56)
    for side in (1, -1):
        f.loft([(H, 0.018, side * 0.078, 0.045, 0.088, 0.042, 2.4), (H, 0.020, side * 0.076, 0.120, 0.088, 0.044, 2.4), (C, 0.016, side * 0.096, -0.08, 0.102, 0.056, 2.4), (C, 0.012, side * 0.142, 0.05, 0.110, 0.074, 2.2), (C, -0.008, side * 0.170, 0.145, 0.094, 0.078)], m["suit"], sides=40)
        # Подплечник выдаётся острым козырьком.
        f.tube([C @ V((-0.015, side * 0.110, 0.200)), C @ V((-0.015, side * 0.220, 0.205)), C @ V((-0.015, side * 0.318, 0.228))], (0.074, 0.076, 0.012), m["suit"], squash=0.62, up=(0, 0, 1))
        f.crease([C @ V((0.040, side * 0.262, 0.176)), C @ V((-0.010, side * 0.284, 0.186)), C @ V((-0.060, side * 0.262, 0.176))], 0.006)
        # Лацкан: пика торчит к плечу.
        fold = chest @ V((1, side * 0.40, 0.05))
        f.tube([C @ V((0.066, side * 0.066, 0.225)), C @ V((0.110, side * 0.118, 0.140)), C @ V((0.126, side * 0.102, 0.03)), C @ V((0.118, side * 0.050, -0.115))], (0.014, 0.052, 0.040, 0.004), m["suit_low"], squash=0.24, up=fold, line=0.012)
        f.tube([C @ V((0.104, side * 0.100, 0.150)), C @ V((0.094, side * 0.176, 0.205))], (0.034, 0.003), m["suit_low"], squash=0.24, up=fold, line=0.012)
        # Ворот стойкой: за шеей поднимается к голове.
        for shift, mat, wide, line in ((0.0, "suit", 0.078, 0.015), (0.012, "lining", 0.062, 0)):
            f.tube([C @ V((0.030 + shift, side * (0.100 - shift), 0.190)), C @ V((-0.010 + shift, side * (0.150 - shift), 0.262)), C @ V((-0.045 + shift, side * (0.205 - shift), 0.350))], (wide, wide * 0.92, 0.004), m[mat], squash=0.16, up=chest @ V((0.35, -side, 0.2)), line=line)
        for k in range(3):  # два ряда пуговиц
            f.ball(H.lerp(C, 0.35 + 0.26 * k), (0.112, side * (0.040 + 0.008 * k), 0.03), (0.010, 0.016, 0.016), m["gold"], line=0.007, detail=14)
        sway = p.get("tails", 0.0)
        ends = [H @ V((-0.080, side * 0.062, 0.075)), H @ V((-0.128, side * 0.082, -0.10)), H @ V((-0.160 - sway * 0.6, side * 0.108, -0.34)), H @ V((-0.175 - sway * 1.4, side * 0.070, -0.72))]
        f.tube(ends, (0.060, 0.086, 0.082, 0.004), m["suit"], squash=0.13, up=turn @ V((1, 0, 0.1)), line=0.014, per=8)
        f.tube([q + turn @ V((0.013, 0, 0)) for q in ends], (0.050, 0.074, 0.070, 0.002), m["lining"], squash=0.10, up=turn @ V((1, 0, 0.1)), line=0, per=8)


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    turn = H.to_3x3()
    legs(f, m, H, p)
    f.loft([(H, 0, 0, -0.095, 0.092, 0.142), (H, 0, 0, 0.0, 0.096, 0.126), (H, 0, 0, 0.05, 0.092, 0.114)], m["trousers"])
    # Жилет мысом, сорочка, галстук с булавкой.
    f.loft([(H, 0.020, 0, -0.045, 0.076, 0.030), (H, 0.014, 0, 0.02, 0.092, 0.080), (H, 0.012, 0, 0.13, 0.092, 0.086), (C, 0.012, 0, -0.06, 0.102, 0.110), (C, 0.006, 0, 0.06, 0.106, 0.150), (C, -0.01, 0, 0.17, 0.066, 0.110)], m["vest"])
    f.loft([(C, 0.036, 0, -0.03, 0.082, 0.022), (C, 0.036, 0, 0.07, 0.082, 0.060), (C, 0.006, 0, 0.19, 0.072, 0.078), (C, -0.01, 0, 0.255, 0.068, 0.070)], m["shirt"], line=0.010)
    f.tube([C @ V((0.084, 0, 0.195)), C @ V((0.124, 0, 0.12)), C @ V((0.128, 0, 0.02)), C @ V((0.122, 0, -0.075))], (0.018, 0.026, 0.036, 0.006), m["tie"], squash=0.45, up=turn @ V((1, 0, 0)), line=0.011)
    f.ball(C, (0.090, 0, 0.192), (0.024, 0.030, 0.024), m["tie"], line=0.011)
    f.ball(C, (0.142, 0, 0.085), (0.012, 0.014, 0.014), m["pink"], line=0.007, detail=14)
    coat(f, m, H, C, p)
    trophies(f, m, H)
    # Руки.
    for side in (1, -1):
        doing = p["hands"][side]
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z + p.get("shrug", 0.0)))
        elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
        way = (wrist - elbow).normalized()
        plane = (elbow - shoulder).cross(wrist - elbow).normalized()
        f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.55), wrist - way * 0.045], (0.070, 0.062, 0.050, 0.055, 0.064), m["suit"], per=8, up=plane)
        f.tube([wrist - way * 0.060, wrist - way * 0.016], (0.068, 0.068), m["cuff"], line=0.012)
        f.tube([wrist - way * 0.022, wrist + way * 0.004], (0.054, 0.052), m["shirt"], line=0.010)
        pin = way.cross(V(doing["back"])).normalized()
        f.ball(place(wrist - way * 0.036 + pin * 0.068), (0, 0, 0), (0.015, 0.015, 0.015), m["gold"], line=0.007, detail=14)
        hand = f.hand(wrist + way * 0.030, doing["facing"], doing["back"], m["glove"], size=1.36, reach=1.38, left=(side > 0) != doing.get("swap", False), thumb=doing.get("thumb", 0.8), fingers=doing["fingers"], spread=0.20, fans=doing.get("fans"))
        for k in (-1, 0, 1):  # три стрелки на перчатке
            f.crease([hand @ V((0.045, k * 0.022, 0.040)), hand @ V((0.075, k * 0.026, 0.044)), hand @ V((0.098, k * 0.029, 0.034))], 0.006)
        if side > 0:  # подушечка с булавками
            back = V(doing["back"]).normalized()
            spot = elbow.lerp(wrist, 0.72) + back * 0.062
            f.ball(place(spot), (0, 0, 0), (0.044, 0.044, 0.040), m["pink"], line=0.011)
            for k in range(5):
                lean = (back + V((math.cos(k * 1.9), math.sin(k * 1.9), 0.3)) * 0.55).normalized()
                f.tube([spot + lean * 0.030, spot + lean * 0.090], (0.0035, 0.0035), m["steel"], line=0.003, sides=6)
                f.ball(place(spot + lean * 0.094), (0, 0, 0), (0.011, 0.011, 0.011), m["gold" if k % 2 else "hot"], line=0.005, detail=10)
    if p.get("film"):
        film(f, m, p["film"], up=turn @ V((1, 0, 0.0)))
    else:  # накинута на шею, концы свисают по фраку
        for side, low in ((1, -0.34), (-1, -0.20)):
            film(f, m, [C @ V((-0.055, side * 0.040, 0.275)), C @ V((0.010, side * 0.112, 0.262)), C @ V((0.122, side * 0.150, 0.13)), C @ V((0.150, side * 0.140, -0.04)), C @ V((0.150, side * 0.132, low))], up=turn @ V((1, side * 0.2, 0.25)))
    if p.get("scissors"):
        scissors(f, m, *p["scissors"])
    if p.get("extra"):
        p["extra"](f, m)
    head(f, D, m, p.get("head"))


def frame_of(at, along, normal):
    """Система предмета: ось z вдоль along, x — к normal."""
    z = V(along).normalized()
    x = (V(normal) - z * V(normal).dot(z)).normalized()
    m = mathutils.Matrix((x, z.cross(x), z)).transposed().to_4x4()
    m.translation = V(at)
    return m


def strip(f, m, at, along, normal):
    """Кусок плёнки в три кадра, который Цензор смотрит на просвет."""
    piece = frame_of(at, along, normal)
    film(f, m, [piece @ V((0, 0, -0.115)), piece @ V((0.004, 0, 0.0)), piece @ V((0, 0, 0.115))], up=piece.to_3x3() @ V((1, 0, 0)), wide=0.052)


def portrait():
    """Поза для знакомства: ссутулился, опёрся на ножницы, как на трость, и смотрит на просвет вырезанный кусок плёнки."""
    H = place((-0.03, 0.04, 1.165), pitch=-0.10, roll=-0.08, yaw=-0.02)
    C = H @ place((-0.020, 0, 0.375), pitch=0.30, roll=0.10, yaw=-0.12)
    D = C @ place((0.050, 0, 0.235), pitch=-0.12, roll=0.13, yaw=-0.18)
    tip, top = V((0.34, -0.46, 0.02)), V((0.22, -0.40, 1.0))
    cane = frame_of(tip + (top - tip).normalized() * 0.735, tip - top, (0.9, -0.44, 0))
    hold = C @ V((0.330, 0.330, 0.200))
    pinch = hold + V((0.105, -0.050, 0.075))
    return {
        "H": H, "C": C, "D": D, "feet": [(-1, V((-0.08, -0.11, 0.115)), 0.0, -0.30), (1, V((0.16, 0.13, 0.115)), 0.0, 0.40)],
        "hands": {
            -1: {"at": cane @ V((0.0, 0.0, -0.420)) + V((-0.06, 0.02, 0.075)), "pole": V((-0.5, -1.0, -0.1)), "facing": V((0.8, -0.2, -0.55)), "back": V((0.4, -0.1, 0.9)), "fingers": GRIP, "thumb": 0.7},
            1: {"at": hold, "pole": V((-0.2, 0.9, -0.8)), "facing": V((0.55, -0.35, 0.75)), "back": V((-0.5, 0.75, 0.40)), "fingers": PINCH, "thumb": 0.5},
        },
        "scissors": (cane, 0.0), "head": {"twist": (0.12, -0.10, 0.06, 0.0, -0.12), "eyes": "cold"},
        "extra": lambda f, m: strip(f, m, pinch + V((0.02, -0.01, 0.105)), V((-0.10, 0.10, 1.0)), V((0.9, -0.44, 0.0))),
    }


FACES = (  # выражения для знакомства: поворот пластов, глаза, челюсть
    {"twist": (0.0, 0.0, 0.0, 0.0, 0.0), "eyes": "bored", "jaw": 0.0},
    {"twist": (0.35, -0.30, 0.22, 0.0, -0.38), "eyes": "angry", "jaw": 0.0},
    {"twist": (0.0, 0.10, -0.08, 0.0, 0.14), "eyes": "glee", "jaw": 0.42},
    {"twist": (-0.10, 0.12, -0.10, 0.05, 0.16), "eyes": "wide", "jaw": 0.0},
)
