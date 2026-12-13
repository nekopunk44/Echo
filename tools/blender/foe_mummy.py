"""Мумия («Ужасы», склеп): замотана в туалетную бумагу, платок фараона — полосатое кухонное полотенце, кобра на лбу — резиновая
игрушка, борода — малярная кисть. На ногах домашние тапки, в правой руке рулон, с него волочится хвост и висит ценник.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, голова; feet — [(сторона, щиколотка, наклон, разворот)]; hands — как у всех;
roll — рулон в правой руке (None — катится по полу), tail — куда отстал его хвост (точки в мире), eyes — насколько горят глаза;
drift — куда относит свободные концы бумаги (в мире); сквозь щели между витками светит зеленью: внутри пусто;
loose — размоталась: 0 — цела, 1 — лежит кучей; spin — как повёрнуты слетающие витки.
"""

import math
import random

import mathutils
from foe_kit import REACH, common, paw, rental_tag
from hero_kit import COTTON, PLAIN, RUBBER, SATIN, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.36, 0.35, 0.300, 0.300
SHOULDER = V((0.010, 0.205, 0.150))
HEAD = 1.22  # голова крупнее: её видно в темноте первой
SOLE = 0.085


def paints():
    return {
        **common(),
        "wrap": flat("MumWrap", "#c4b48e", COTTON), "wrap_low": flat("MumWrapLow", "#8d7c5e", COTTON), "gap": flat("MumGap", "#1d2c2a", PLAIN), "glow": flat("MumGlow", "#3fc08a"), "stain": flat("MumStain", "#77603f", PLAIN), "paper": flat("MumPaper", "#d6cbaa", COTTON), "card": flat("MumCard", "#86694a", COTTON),
        "towel": flat("MumTowel", "#2f6a6a", COTTON), "towel_low": flat("MumTowelLow", "#a8873e", COTTON), "gold": flat("MumGold", "#a07c3a", RUBBER), "snake": flat("MumSnake", "#4f8a4a", RUBBER), "slip": flat("MumSlip", "#a04e5e", COTTON), "fluff": flat("MumFluff", "#c8b4a6", COTTON),
        "bulb": flat("MumBulb", "#6af0b0"), "hot": flat("MumHot", "#e8fff2"), "dull": flat("MumDull", "#3a4a44", RUBBER), "brush": flat("MumBrush", "#6a4a34", SATIN), "tin": flat("MumTin", "#7f8a92", RUBBER),
    }


def bands(f, m, a, c, r0, r1, count, seed, lean=0.35):
    """Конечность в витках: каждый следующий перекрывает прошлый, края неровные."""
    a, c = V(a), V(c)
    way = (c - a).normalized()
    side = way.cross(V((0.3, 1, 0.2))).normalized()
    rnd = random.Random(seed)
    f.tube([a, (a + c) / 2, c], (r0 * 0.93, (r0 + r1) / 2 * 0.93, r1 * 0.93), m["gap"], line=0.014)
    for i in range(count):
        k0, k1 = i / count, (i + 1.12) / count
        tilt = side * lean * (r0 + r1) * 0.28 * (1 if i % 2 else -1) * rnd.uniform(0.5, 1.2)
        grow = rnd.uniform(1.00, 1.05)
        q0, q1 = a.lerp(c, k0), a.lerp(c, min(1.0, k1))
        up = (way + tilt).normalized()
        long = (q1 - q0).length
        mid = (q0 + q1) / 2
        f.tube([mid - up * long * 0.5, mid + up * long * 0.5], ((r0 + (r1 - r0) * k0) * grow * 0.95, (r0 + (r1 - r0) * k1) * grow * 1.10), m["wrap" if (i + seed) % 3 else "wrap_low"], line=0.010, per=2)
        edge = mid + up * long * 0.46
        ring, x = [], up.cross(V((0.2, 0.9, 0.3))).normalized()
        for n in range(13):
            t = math.tau * n / 12
            ring.append(edge + (x * math.cos(t) + up.cross(x) * math.sin(t)) * (r0 + (r1 - r0) * k1) * grow * 1.115)
        f.tube(ring, (0.0042, 0.0042), f.stroke(), line=0, caps=False, per=2, sides=6)


def ribbon(f, m, points, wide, mat="wrap", up=(1, 0.3, 0.2), holes=True):
    """Свободный конец: плоская лента с перфорацией через каждый листок."""
    points = [V(q) for q in points]
    f.tube(points, (wide * 0.9, *([wide] * (len(points) - 2)), wide * 0.72), m[mat], line=0.010, squash=0.10, up=up, per=6)
    if not holes:
        return
    for a, c in zip(points, points[1:]):
        way = (c - a).normalized()
        side = way.cross(V(up)).normalized()
        out = side.cross(way).normalized()
        for face in (-1, 1):
            for k in range(-2, 3):
                spot = (a + c) / 2 + side * (k * wide * 0.36) + out * face * wide * 0.105
                f.ball(place(spot), (0, 0, 0), (0.0055, 0.0055, 0.0055), m["stain"], line=0, detail=6)


def trunk(f, m, H, C, p):
    """Туловище: под витками зелёный свет, сами витки крест-накрест, разной ширины и неплотно."""
    rows = [(H, -0.120, 0.104, 0.124), (H, -0.030, 0.110, 0.132), (H, 0.060, 0.110, 0.134), (H, 0.150, 0.110, 0.136), (C, -0.110, 0.112, 0.142), (C, -0.020, 0.116, 0.150), (C, 0.070, 0.118, 0.160), (C, 0.150, 0.112, 0.162), (C, 0.215, 0.088, 0.120)]
    f.loft([(frame, 0, 0, z, rx * 0.94, ry * 0.94) for frame, z, rx, ry in rows], m["glow"], line=0.014)
    # [сечение, доля до следующего, наклон вбок, наклон вперёд, полуширина, светлая ли]: пропуски между ними — щели.
    for base, half, lean, tip, tall, light in (
        (0, 0.0, 0.10, 0.0, 0.044, 1), (0, 0.8, -0.24, 0.05, 0.036, 0), (1, 0.5, 0.20, -0.06, 0.040, 1), (2, 0.2, -0.34, 0.08, 0.034, 1), (3, 0.0, 0.30, 0.0, 0.038, 1), (3, 0.9, -0.20, -0.10, 0.032, 0),
        (4, 0.6, 0.34, 0.0, 0.038, 1), (5, 0.3, -0.36, 0.0, 0.040, 1), (6, 0.2, 0.30, 0.0, 0.036, 0), (6, 0.9, -0.16, 0.0, 0.046, 1), (7, 0.7, 0.12, 0.0, 0.036, 1),
    ):
        (fa, za, xa, ya), (fb, zb, xb, yb) = rows[base], rows[min(base + 1, 8)]
        x, y = xa + (xb - xa) * half, ya + (yb - ya) * half
        z = za + ((zb - za) if fa is fb else 0.07) * half
        frame = fa @ place((0, 0, z), roll=lean, pitch=tip)
        wide = 1.0 + 0.10 * abs(lean)
        f.loft([(frame, 0, 0, -tall, x * 1.05, y * 1.05 * wide), (frame, 0, 0, tall * 0.2, x * 1.10, y * 1.09 * wide), (frame, 0, 0, tall, x * 1.06, y * 1.05 * wide)], m["wrap" if light else "wrap_low"], line=0.012)
    drift = V(p.get("drift", (0.0, 0.0, 0.0)))
    for frame, at, long, mat in ((H, (-0.09, 0.10, 0.02), 0.44, "wrap"), (H, (0.05, -0.13, -0.02), 0.34, "wrap_low"), (C, (-0.12, -0.10, 0.06), 0.56, "wrap"), (C, (-0.10, 0.14, 0.12), 0.36, "wrap_low")):
        root = frame @ V(at)
        out = (root - frame @ V((0, 0, at[2]))) * 0.5
        ribbon(f, m, [root, root + out + V((0, 0, -long * 0.35)) + drift * 0.25, root + out * 1.3 + V((0, 0, -long * 0.70)) + drift * 0.62, root + out * 1.1 + V((0, 0, -long)) + drift], 0.036, mat, up=(1, 0.2, 0.1), holes=mat == "wrap")
    # Ожерелье фараона: крышки от бутылок на проволоке.
    for k in range(9):
        a = -1.25 + 2.5 * k / 8
        f.ball(C, (0.02 + 0.142 * math.cos(a), 0.178 * math.sin(a), 0.140 - 0.056 * math.cos(a)), (0.018, 0.029, 0.029), m["gold" if k % 2 else "towel"], line=0.009, detail=12)


def head(f, m, D, p):
    """Голова в витках, щель для глаз, полотенце, кобра и борода-кисть."""
    D = D @ mathutils.Matrix.Scale(HEAD, 4)
    f.ball(D, (0.0, 0, 0.130), (0.122, 0.116, 0.148), m["gap"])
    for i, (z, r, lean) in enumerate(((0.018, 0.086, 0.14), (0.056, 0.110, -0.12), (0.192, 0.118, 0.10), (0.232, 0.100, -0.14))):
        frame = D @ place((0.002, 0, z), roll=lean)
        f.loft([(frame, 0, 0, -0.024, r * 1.06, r * 1.01), (frame, 0, 0, 0.026, r * 1.07, r * 1.02)], m["wrap" if i % 3 else "wrap_low"], line=0.010)
    lit = p.get("eyes", 1.0)
    for side, size in ((1, 0.050), (-1, 0.034)):  # один глаз больше другого
        f.ball(D, (0.106, side * 0.052, 0.124), (0.024, size, size), m["bulb" if lit > 0.35 else "dull"], line=0.008, detail=18)
        if lit > 0.35:
            f.ball(D, (0.128, side * 0.052, 0.130), (0.008, size * 0.45 * lit, size * 0.45 * lit), m["hot"], line=0, detail=12)
    f.tube([D @ V((0.122, -0.098, 0.150)), D @ V((0.140, -0.052, 0.146)), D @ V((0.128, 0.004, 0.158))], (0.018, 0.022, 0.016), m["wrap"], line=0.008, squash=0.5, up=D.to_3x3() @ V((1, 0, 0)))  # веко из бумаги
    # Полотенце: шапочкой сверху и двумя полами на плечи.
    f.loft([(D, -0.006, 0, 0.176, 0.136, 0.132), (D, -0.012, 0, 0.240, 0.130, 0.128), (D, -0.018, 0, 0.290, 0.092, 0.094), (D, -0.022, 0, 0.308, 0.030, 0.034)], m["towel"])
    f.loft([(D, -0.004, 0, 0.170, 0.141, 0.136), (D, -0.006, 0, 0.200, 0.140, 0.135)], m["gold"], line=0.010)
    for side in (1, -1):
        for k, (x, out, low, mat) in enumerate(((0.050, 0.128, -0.10, "towel_low"), (0.010, 0.146, -0.12, "towel"), (-0.034, 0.152, -0.13, "towel_low"), (-0.078, 0.136, -0.12, "towel"))):
            f.tube([D @ V((x * 0.9, side * 0.120, 0.205)), D @ V((x, side * out * 1.10, 0.090)), D @ V((x + 0.006, side * out * 1.20, low))], (0.022, 0.034, 0.040), m[mat], line=0.011, squash=0.5, up=D.to_3x3() @ V((0.2, side, 0)))
    for k, y in enumerate((-0.07, -0.024, 0.024, 0.07)):
        f.tube([D @ V((-0.120, y, 0.220)), D @ V((-0.156, y, 0.070)), D @ V((-0.140, y * 1.2, -0.140))], (0.026, 0.032, 0.034), m["towel" if k % 2 else "towel_low"], line=0.010, squash=0.5, up=D.to_3x3() @ V((1, 0, 0)))
    f.tube([D @ V((0.132, 0, 0.182)), D @ V((0.166, 0.004, 0.214)), D @ V((0.140, 0, 0.262)), D @ V((0.176, 0, 0.312))], (0.017, 0.018, 0.017, 0.020), m["snake"], line=0.009)
    f.ball(D, (0.194, 0, 0.318), (0.032, 0.026, 0.019), m["snake"], line=0.009, detail=14)
    f.tube([D @ V((0.222, 0, 0.316)), D @ V((0.250, 0.008, 0.310))], (0.005, 0.003), m["slip"], line=0.004, sides=6)
    chin = D @ place((0.112, 0, 0.020), pitch=-0.42)
    f.box(chin, (0, 0, -0.030), (0.030, 0.056, 0.044), m["tin"], line=0.009, bevel=0.005)
    f.loft([(chin, 0, 0, -0.050, 0.016, 0.029), (chin, 0.004, 0, -0.120, 0.020, 0.034), (chin, 0.012, 0, -0.158, 0.012, 0.020)], m["brush"], line=0.011)


def slipper(f, m, foot, pitch, yaw):
    a = place(foot, pitch=pitch, yaw=yaw)
    f.tube([a @ V((0, 0, 0.040)), a @ V((0.004, 0, -0.025))], (0.060, 0.064), m["wrap_low"])
    f.tube([a @ V((-0.060, 0, -0.045)), a @ V((0.050, 0, -0.040)), a @ V((0.150, 0, -0.048))], (0.056, 0.070, 0.062), m["slip"], squash=0.72)
    f.tube([a @ V((-0.080, 0, -0.078)), a @ V((0.050, 0, -0.078)), a @ V((0.176, 0, -0.076))], (0.056, 0.070, 0.054), m["fluff"], squash=0.20, line=0.010)
    for side in (-1, 1):  # тапки-зайцы: уши и глаза
        f.tube([a @ V((0.100, side * 0.024, -0.010)), a @ V((0.070, side * 0.040, 0.040)), a @ V((0.030, side * 0.058, 0.072))], (0.016, 0.022, 0.010), m["fluff"], line=0.009, squash=0.55, up=a.to_3x3() @ V((1, 0, 0.6)))
        f.ball(a, (0.168, side * 0.026, -0.018), (0.010, 0.010, 0.012), m["dark"], line=0, detail=10)
    f.ball(a, (0.208, 0, -0.040), (0.014, 0.017, 0.013), m["fluff"], line=0.007, detail=10)
    for k in range(6):  # меховая опушка
        t = math.tau * k / 6
        f.ball(a, (0.034 + 0.050 * math.cos(t), 0.056 * math.sin(t), 0.006), (0.026, 0.024, 0.021), m["fluff"], line=0.008, detail=10)


def paper_roll(f, m, R, k=1.0):
    """Рулон: ось вдоль y системы R, на торцах слои и картонная втулка."""
    axis = R @ place((0, 0, 0), yaw=math.pi / 2)
    f.disc(axis, (0, 0, 0), 0.105 * k, 0.150 * k, m["paper"], line=0.014, sides=36)
    for side in (-1, 1):
        f.disc(axis, (side * 0.0760 * k, 0, 0), 0.040 * k, 0.004, m["card"], line=0.006, sides=20)
        f.disc(axis, (side * 0.0790 * k, 0, 0), 0.029 * k, 0.004, m["gap"], line=0, sides=20)
        for r in (0.060, 0.080):
            f.tube([R @ V((r * k * math.cos(t), side * 0.0770 * k, r * k * math.sin(t))) for t in [math.tau * i / 16 for i in range(17)]], (0.0035, 0.0035), f.stroke(), line=0, caps=False, per=2, sides=6)


def heap(f, m, p):
    """Размоталась: куча бумаги, сверху полотенце и кобра, рядом тапки."""
    rnd = random.Random(4)
    for k in range(13):
        r, z = 0.34 - 0.018 * k, 0.03 + 0.020 * k
        turn = rnd.uniform(0, 6.3)
        loop = []
        for i in range(15):
            t = turn + math.tau * i / 14
            wave = 1 + 0.16 * math.sin(t * 3 + k)
            loop.append(V((math.cos(t) * r * wave + rnd.uniform(-0.01, 0.01), math.sin(t) * r * wave * 0.95, z + 0.022 * math.sin(t * 2 + k * 1.7))))
        f.tube(loop, (0.040, 0.040), m["wrap" if k % 3 else "wrap_low"], line=0.011, caps=False, per=3, squash=0.42, up=(0, 0, 1))


def build(f, p):
    m = paints()
    if p.get("reach"):  # ещё лежит: из гроба торчит одна рука
        tip, face, lean = p["reach"]
        elbow = V((lean, 0.0, 0.66))
        bands(f, m, V((0.0, 0.0, 0.30)), elbow, 0.066, 0.056, 5, 12)
        bands(f, m, elbow, V(tip), 0.056, 0.046, 5, 15)
        paw(f, V(tip), V(face), V((0.3, 0.2, 1.0)) if abs(face[2]) < 0.8 else V((-1, 0, 0.1)), m["wrap"], 1.15, True, REACH, "open", 0.30)
        ribbon(f, m, [V(tip), V(tip) + V((0.03, 0.06, -0.10)), V(tip) + V((-0.03, 0.09, -0.24)), V(tip) + V((0.02, 0.10, -0.36))], 0.040, "wrap", up=(1, 0.5, 0.1))
        return
    H, C, D = p["H"], p["C"], p["D"]
    loose = p.get("loose", 0.0)
    for side, foot, pitch, yaw in p["feet"]:
        slipper(f, m, foot, pitch, yaw)
    if loose > 0.0:  # слетевшие витки крутятся вокруг
        for k in range(7):
            high = (1.35 - 0.17 * k) * max(0.0, 1.0 - loose * 1.15) + 0.05
            r = 0.24 + 0.20 * loose + 0.02 * k
            a = p.get("spin", 0.0) + k * 0.9
            arc = [V((math.cos(a + t) * r, math.sin(a + t) * r, high + 0.10 * (t / 4.4) * (1 - loose))) for t in [0.55 * i for i in range(9)]]
            f.tube(arc, (0.016,) + (0.040,) * 7 + (0.014,), m["wrap" if k % 3 else "wrap_low"], line=0.010, per=3, squash=0.35, up=(0, 0, 1))
    if loose >= 0.85:
        heap(f, m, p)
        head(f, m, D, {**p, "eyes": 0.0})
    else:
        turn = H.to_3x3()
        for side, foot, pitch, yaw in p["feet"]:
            hip = H @ V((0.0, side * 0.085, -0.060))
            knee, ankle = bent(hip, foot, THIGH, SHIN, turn @ V((1, side * 0.12, 0.0)))
            bands(f, m, hip, knee, 0.092, 0.072, 6, 3 + side)
            bands(f, m, knee, ankle, 0.072, 0.056, 6, 6 + side)
        trunk(f, m, H, C, p)
        for side in (1, -1):
            doing = p["hands"][side]
            shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
            elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
            f.ball(place(shoulder), (0, 0, 0), (0.078, 0.078, 0.076), m["wrap"])
            bands(f, m, shoulder, elbow, 0.066, 0.054, 5, 11 + side)
            bands(f, m, elbow, wrist, 0.054, 0.044, 5, 14 + side)
            paw(f, wrist, doing["facing"], doing["back"], m["wrap"], 1.05, side > 0, doing["fingers"], "open", 0.20)
            if side > 0:  # с левой руки свисает край
                way = doing.get("rag", V((0, 0, -1)))
                ribbon(f, m, [wrist, wrist + V((0.03, 0.03, -0.10)) + way * 0.02, wrist + V((-0.02, 0.01, -0.22)) + way * 0.10, wrist + V((0.01, 0.03, -0.34)) + way * 0.20], 0.040, "wrap", up=(1, 0.5, 0.1))
            drift = V(p.get("drift", (0.0, 0.0, 0.0)))
            ribbon(f, m, [elbow, elbow + V((-0.02, side * 0.03, -0.10)) + drift * 0.3, elbow + V((-0.03, side * 0.04, -0.22)) + drift * 0.8], 0.032, "wrap_low", up=(0.3, 1, 0.1), holes=False)
        head(f, m, D, p)
    if p.get("roll") is not None:
        R = p["roll"]
        paper_roll(f, m, R)
        if p.get("tail"):
            ribbon(f, m, [R @ V((-0.100, 0, 0.0)), *p["tail"]], 0.066, "paper", up=(0.25, 0, 1))
        rental_tag(f, m, mathutils.Matrix.Translation(R @ V((0.05, -0.080, -0.04))), lean=0.1, k=0.9)


def portrait():
    """Бредёт, вытянув руку; рулон у бедра, хвост тянется следом."""
    H = place((-0.02, 0.0, 0.770), pitch=0.10, roll=0.05, yaw=-0.08)
    C = H @ place((0.0, 0, 0.310), pitch=0.30, roll=-0.08, yaw=-0.10)
    D = C @ place((0.050, 0, 0.235), pitch=-0.24, roll=0.20, yaw=0.12)
    turn = C.to_3x3()
    grip = V((0.12, -0.40, 0.70))
    return {
        "H": H, "C": C, "D": D, "feet": [(1, V((0.14, 0.125, SOLE)), 0.0, 0.18), (-1, V((-0.12, -0.135, SOLE)), 0.0, -0.28)], "eyes": 1.0, "drift": (-0.12, 0.02, 0.0),
        "hands": {1: {"at": C @ V((0.47, 0.22, 0.13)), "pole": turn @ V((-0.2, 0.7, -0.7)), "facing": turn @ V((1, -0.1, 0.1)), "back": V((0, 0, 1)), "fingers": REACH}, -1: {"at": grip + V((0, 0, 0.13)), "pole": turn @ V((-0.8, -0.5, 0.0)), "facing": V((0.25, 0.1, -1)), "back": V((0.5, -0.9, 0)), "fingers": REACH}},
        "roll": place(grip - V((0, 0, 0.03))), "tail": [V((-0.10, -0.40, 0.40)), V((-0.26, -0.40, 0.08)), V((-0.60, -0.36, 0.03)), V((-0.90, -0.30, 0.03))],
    }


CAST = {"mummy": (build, portrait)}
