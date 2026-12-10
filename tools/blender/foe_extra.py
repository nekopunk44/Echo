"""Статист («Боевик»): один из двадцати одинаковых злодеев. Балаклаву связала бабушка — с помпоном, бронежилет из поролона на
скотче, перчатки для мытья посуды, а автомат — водяной, с биркой проката. На спине номер, чтобы режиссёр не путался.

build(f, p): H, C, D — таз, грудь, шея; feet — как у героев; gun — система водяного автомата (x — куда целит, z — вверх): руки сами
ложатся на рукоять и цевьё, если для них не задано своё место в hands; jet — струя: откуда и докуда, м от дула, и сколько в ней брызг (0–1); brow — насколько насуплен (0 — испуган, 1 — злой).
"""

import math

import mathutils
from foe_kit import FIST, blot, common, limb_rows, oval, paw, rental_tag, shell, splat
from guard import on, seat, wrap
from hero_kit import CANVAS, COTTON, HAIR, PLAIN, RIB, RUBBER, SKIN, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.455, 0.440, 0.305, 0.300
SHOULDER = V((-0.010, 0.222, 0.120))
PAW = 1.32
CLASP = ((0.62, 1.10, 0.85), (0.62, 1.10, 0.85), (0.66, 1.10, 0.85), (0.74, 1.10, 0.85))  # обхватил толстое: пальцы сгибаются меньше, чем в кулаке
GRIP, PUMP = V((-0.045, 0.0, -0.085)), V((0.330, 0.0, -0.030))  # где держат автомат


def paints():
    return {
        **common(),
        "wool": flat("ExWool", "#565084", RIB), "wool_low": flat("ExWoolLow", "#35315c", RIB), "pom": flat("ExPom", "#d6cbbd", COTTON), "skin": flat("ExSkin", "#dc9a78", SKIN), "hair": flat("ExHair", "#4a2a22", HAIR), "ink": flat("ButThread", "#2a1030", PLAIN),
        "number": flat("ExNumber", "#b8363c", COTTON), "knit": flat("ExKnit", "#3c3a62", COTTON), "knit_low": flat("ExKnitLow", "#28264a", COTTON), "foam": flat("ExFoam", "#b89a6c", CANVAS), "foam_low": flat("ExFoamLow", "#7d6248", CANVAS), "tape": flat("ExTape", "#a6abc8", RUBBER), "patch": flat("ExPatch", "#ddd3c4", COTTON),
        "camo": flat("ExCamo", "#7d82a6", CANVAS), "camo_a": flat("ExCamoA", "#4a4d74", PLAIN), "camo_b": flat("ExCamoB", "#b3b2bd", PLAIN), "belt": flat("ExBelt", "#5c3a30", RUBBER), "boot": flat("ExBoot", "#6e4a3a", RUBBER), "boot_low": flat("ExBootLow", "#45302e", RUBBER), "sole": flat("ExSole", "#2b2644", RUBBER),
        "glove": flat("ExGlove", "#d09040", RUBBER), "glove_low": flat("ExGloveLow", "#94582c", RUBBER),
        "gun": flat("ExGun", "#5a5a80", RUBBER), "gun_low": flat("ExGunLow", "#343456", RUBBER), "tip": flat("ExTip", "#e0682c", RUBBER), "water": flat("ExWater", "#6fa9bd", RUBBER),
    }


def trunk(H, C):
    return (
        (H, 0.000, -0.130, 0.130, 0.172), (H, 0.004, -0.010, 0.136, 0.176), (H, 0.006, 0.100, 0.122, 0.154), (C, 0.006, -0.120, 0.134, 0.170),
        (C, 0.012, 0.000, 0.156, 0.212), (C, 0.000, 0.105, 0.140, 0.222), (C, -0.010, 0.180, 0.098, 0.158), (C, -0.012, 0.232, 0.068, 0.082),
    )


def head_rows(D):
    """Голова в балаклаве: 0 — ворот, 3 — глаза, 6 — макушка."""
    return tuple((D, x, z, rx, ry) for x, z, rx, ry in (
        (0.000, -0.060, 0.098, 0.106), (0.010, 0.000, 0.096, 0.102), (0.030, 0.075, 0.146, 0.142), (0.026, 0.165, 0.166, 0.160), (0.014, 0.250, 0.150, 0.148), (0.004, 0.312, 0.098, 0.100), (0.000, 0.336, 0.030, 0.032),
    ))


def boot(f, m, ankle, pitch, yaw, leg):
    """Высокий ботинок на толстой подошве: шнурки, язычок торчит."""
    a = place(ankle, pitch=pitch, yaw=yaw)
    f.tube([ankle + leg * 0.190, ankle + leg * 0.09, ankle - leg * 0.01], (0.083, 0.074, 0.074), m["boot"], caps=False)
    f.tube([ankle + leg * 0.172, ankle + leg * 0.200], (0.090, 0.092), m["boot_low"], line=0.012)
    f.tube([a @ V((-0.038, 0, -0.038)), a @ V((0.060, 0, -0.034)), a @ V((0.140, 0, -0.044))], (0.069, 0.075, 0.068), m["boot"], squash=0.86)
    f.outsole(a @ place((0.060, 0, 0)), [(-0.115, 0.0), (-0.111, 0.006), (-0.080, 0.006), (-0.076, 0.0)], m["sole"], length=0.170, width=0.083, line=0.013)
    front = (a.to_3x3() @ V((1, 0, 0.25))).normalized()
    for s in (0.02, 0.065, 0.11):
        q = ankle + leg * s + front * 0.071
        side = leg.cross(front).normalized()
        f.tube([q - side * 0.034 - front * 0.010, q + front * 0.006, q + side * 0.034 - front * 0.010], (0.0095,) * 3, m["patch"], line=0.006, sides=10)


def legs(f, m, H, p):
    turn = H.to_3x3()
    for side, foot, pitch, yaw in p["feet"]:
        hip = H @ V((0.0, side * 0.090, -0.055))
        knee, ankle = bent(hip, foot, THIGH, SHIN, turn @ V((1, side * 0.28, 0.0)))
        leg = (knee - ankle).normalized()
        rows = limb_rows([hip, hip.lerp(knee, 0.5), knee, knee.lerp(ankle, 0.45), ankle + leg * 0.150], (0.118, 0.106, 0.090, 0.090, 0.066))
        shell(f, rows, 0.0, len(rows) - 1.0, 0.0, m["camo"], steps=40, sides=48)
        spots = ((1.5, 3.4), (2.2, 1.7), (2.6, 4.9), (3.5, 0.2), (3.8, 3.1), (4.6, 5.4), (5.0, 1.6), (6.3, 3.8), (6.6, 0.6), (7.2, 5.2), (7.6, 2.2), (8.6, 3.6), (8.9, 0.4), (9.4, 5.0))
        for n, (t, a) in enumerate(spots):
            splat(f, rows, t, a + side * 0.3, 0.44 + 0.10 * (n % 3), 0.62 + 0.10 * (n % 2), m["camo_a" if n % 2 else "camo_b"], 0.003, seed=n * 1.7 + side, lobes=3, rough=0.20)
        f.ball(place(knee) @ mathutils.Matrix.Translation(turn @ V((0.062, side * 0.016, 0))), (0, 0, 0), (0.062, 0.086, 0.092), m["foam"], line=0.013, detail=26)  # наколенник
        for lift in (0.040, -0.040):  # примотан скотчем
            f.tube([knee + leg * (lift + 0.012), knee + leg * (lift - 0.012)], (0.096, 0.096), m["tape"], line=0.007, sides=36, caps=False)
        boot(f, m, ankle, pitch, yaw, leg)


def vest(f, m, rows, H):
    """Поролоновый бронежилет: спереди плиты и кармашки, по бокам скотч, на спине номер."""
    shell(f, rows, 2.55, 6.15, 0.026, m["foam"], steps=30, line=0.017)
    for t in (3.42, 4.45):  # швы между плитами
        f.tube([on(rows, t, a, 0.028) for a in [math.tau * k / 40 for k in range(41)]], (0.008, 0.008), m["foam_low"], line=0, sides=8, per=2, caps=False)
    for s in (1, -1):
        f.tube([on(rows, 5.95, s * 0.62, 0.030), on(rows, 6.65, s * 0.95, 0.034), on(rows, 6.70, s * 1.9, 0.030), on(rows, 5.95, s * 2.45, 0.030)], (0.040,) * 4, m["foam"], line=0.013, squash=0.42, up=rows[5][0].to_3x3() @ V((0.1, 0, 1)), per=6)
        for t in (3.05, 3.95):  # скотч
            wrap(f, rows, (t, t + 0.36), lambda _: s * 1.57 - 0.55, lambda _: s * 1.57 + 0.55, 0.036, m["tape"], line=0.008, thick=0.014, steps=(3, 12))  # noqa: B023
        pouch = seat(rows, 3.22, s * 0.44, 0.052)
        f.box(pouch, (0, 0, 0), (0.060, 0.092, 0.105), m["foam_low"], line=0.013, bevel=0.016)
        f.box(pouch, (0.012, 0, 0.040), (0.064, 0.100, 0.042), m["foam"], line=0.011, bevel=0.012)
        f.ball(pouch, (0.046, 0, 0.026), (0.008, 0.012, 0.012), m["tape"], line=0.005, detail=14)
    card = [(3.40, -0.62), (3.40, 0.62), (5.55, 0.56), (5.55, -0.56)]
    edge = []
    for (t0, a0), (t1, a1) in zip(card, card[1:] + card[:1]):
        edge += [(t0 + (t1 - t0) * k / 7, math.pi + a0 + (a1 - a0) * k / 7) for k in range(7)]
    blot(f, rows, edge, m["patch"], 0.031, line=0.010)
    for t, tall, wide in ((4.92, 0.36, 0.165), (4.10, 0.46, 0.205)):  # восьмёрка: в отражённых ракурсах она не переворачивается
        f.tube([on(rows, t + tall * math.sin(math.tau * k / 20), math.pi + wide * math.cos(math.tau * k / 20), 0.040) for k in range(21)], (0.015, 0.015), m["number"], line=0, per=2, squash=0.5, up=rows[4][0].to_3x3() @ V((1, 0, 0)), caps=False)
    for q in ((5.30, 0.46), (5.30, -0.46), (3.62, 0.50), (3.62, -0.50)):
        f.ball(place(on(rows, q[0], math.pi + q[1], 0.040)), (0, 0, 0), (0.010, 0.010, 0.010), m["ink"], line=0, detail=12)
    shell(f, rows, 1.35, 1.95, 0.016, m["belt"], steps=5, line=0.013)  # ремень
    buckle = seat(rows, 1.65, 0.0, 0.026)
    f.box(buckle, (0, 0, 0), (0.020, 0.088, 0.066), m["yellow"], line=0.011, bevel=0.010)
    f.box(buckle, (0.011, 0, 0), (0.006, 0.050, 0.032), m["belt"], line=0, bevel=0)


def head(f, m, D, p):
    rows = head_rows(D)
    turn = D.to_3x3()
    brow, scared = p.get("brow", 1.0), p.get("scared", 0.0)
    shell(f, rows, 0.0, 6.0, 0.0, m["wool"], steps=36, sides=80, line=0.016)
    shell(f, rows, 0.05, 0.75, 0.012, m["wool_low"], steps=6, line=0.013)
    top = D @ place((-0.004, 0, 0.375), roll=p.get("pom", 0.0))
    f.ball(top, (0, 0, 0), (0.066, 0.066, 0.062), m["pom"], line=0.015, detail=28)
    for k in range(9):  # помпон лохматый
        a, b = k * 2.4, 0.4 + (k % 3) * 0.55
        way = V((math.cos(a) * math.sin(b), math.sin(a) * math.sin(b), math.cos(b)))
        f.tube([top @ (way * 0.048), top @ (way * 0.086)], (0.018, 0.004), m["pom"], line=0.010, sides=10)
    # Прорезь для глаз: бабушка вязала на глаз, вышло криво.
    slot = [(3.12 + 0.60 * math.copysign(abs(math.sin(q)) ** 0.75, math.sin(q)) + 0.05 * math.sin(2 * q), 0.80 * math.copysign(abs(math.cos(q)) ** 0.62, math.cos(q))) for q in [math.tau * k / 44 for k in range(44)]]
    blot(f, rows, slot, m["skin"], 0.006)
    f.tube([on(rows, *q, 0.007) for q in slot + slot[:1]], (0.0155, 0.0155), m["wool_low"], line=0.010, per=1, sides=12, caps=False)
    look = p.get("look", (0.0, 0.0))
    for s, big in ((1, 1.0), (-1, 1.12)):
        blot(f, rows, oval(3.10, s * 0.36, 0.40 * big, 0.200 * big), m["white"], 0.011)
        blot(f, rows, oval(3.06 + look[1] * 0.2, s * 0.32 + look[0] * 0.1, 0.17, 0.082), m["ink"], 0.014)
        blot(f, rows, oval(3.13 + look[1] * 0.2, s * 0.32 + look[0] * 0.1 - 0.03, 0.05, 0.026, count=12), m["white"], 0.016)
        inner, outer = 3.52 - 0.22 * brow + 0.20 * scared, 3.56 + 0.12 * brow - 0.10 * scared
        f.tube([on(rows, inner, s * 0.10, 0.016), on(rows, (inner + outer) / 2 + 0.05, s * 0.34, 0.022), on(rows, outer, s * 0.60, 0.014)], (0.016, 0.021, 0.007), m["hair"], line=0.008, per=6, sides=12)
    f.ball(place(on(rows, 2.42, 0.0, 0.004)), (0, 0, 0), (0.030, 0.034, 0.030), m["wool"], line=0.012, detail=22)  # нос под шерстью
    # Рот: дырка, из неё торчат усы.
    howl = p.get("howl", 0.3)
    blot(f, rows, oval(1.90 - 0.10 * howl, 0.0, 0.20 + 0.22 * howl, 0.36), m["ink"], 0.006)
    f.tube([on(rows, *q, 0.007) for q in oval(1.90 - 0.10 * howl, 0.0, 0.20 + 0.22 * howl, 0.36) + [(1.90 - 0.10 * howl, 0.36)]], (0.012, 0.012), m["wool_low"], line=0.009, per=1, sides=10, caps=False)
    wide = [on(rows, 1.84 - 0.12 * howl, a, 0.012) for a in (-0.24, -0.08, 0.08, 0.24)]
    f.tube(wide, (0.010, 0.014, 0.014, 0.010), m["white"], line=0.006, sides=12)
    for s in (1, -1):
        f.tube([on(rows, 2.12, s * 0.02, 0.020), on(rows, 2.10, s * 0.24, 0.026), on(rows, 1.92, s * 0.50, 0.026) + turn @ V((0, s * 0.012, 0)), on(rows, 2.10, s * 0.72, 0.024) + turn @ V((0, s * 0.020, 0.010))], (0.016, 0.027, 0.018, 0.003), m["hair"], line=0.011, per=6, sides=14)
    for q in ((4.6, 1.5), (4.3, 2.4), (4.8, -1.9), (2.6, 2.0)):  # спущенные петли
        f.crease([on(rows, q[0] + 0.12, q[1], 0.003), on(rows, q[0], q[1] + 0.10, 0.003), on(rows, q[0] - 0.12, q[1], 0.003)], 0.007)


def soaker(f, m, L):
    """Водяной автомат: ствол вдоль x, сверху бак, снизу помпа и рукоять. Оранжевый кончик — чтобы не приняли за настоящий."""
    turn = L.to_3x3()
    up = turn @ V((0, 0, 1))
    f.tube([L @ V((-0.190, 0, -0.005)), L @ V((-0.05, 0, 0.0)), L @ V((0.190, 0, 0.0))], (0.050, 0.062, 0.054), m["gun"], line=0.015, squash=1.15, up=up)
    f.tube([L @ V((-0.300, 0, -0.035)), L @ V((-0.170, 0, -0.012))], (0.052, 0.040), m["gun_low"], line=0.014, squash=1.35, up=up)  # приклад
    f.tube([L @ V((0.170, 0, 0.0)), L @ V((0.500, 0, 0.0))], (0.031, 0.029), m["gun_low"], line=0.013)
    f.tube([L @ V((0.485, 0, 0.0)), L @ V((0.560, 0, 0.0))], (0.038, 0.032), m["tip"], line=0.013)
    f.ball(L, (0.578, 0, 0.0), (0.012, 0.016, 0.016), m["ink"], line=0, detail=16)
    f.tube([L @ V((0.235, 0, -0.036)), L @ V((0.330, 0, -0.038)), L @ V((0.425, 0, -0.036))], (0.040, 0.046, 0.040), m["tip"], line=0.013)  # помпа
    for x in (0.275, 0.330, 0.385):
        f.tube([L @ V((x - 0.006, 0, -0.038)), L @ V((x + 0.006, 0, -0.038))], (0.0485, 0.0485), m["foam_low"], line=0, sides=26, caps=False)
    f.tube([L @ V((-0.105, 0, 0.115)), L @ V((0.0, 0, 0.128)), L @ V((0.120, 0, 0.115))], (0.062, 0.072, 0.060), m["water"], line=0.015)  # бак
    f.tube([L @ V((0.02, 0, 0.055)), L @ V((0.02, 0, 0.080))], (0.034, 0.034), m["gun_low"], line=0.010, sides=20)
    f.tube([L @ V((-0.170, 0, 0.112)), L @ V((-0.150, 0, 0.113))], (0.038, 0.038), m["tip"], line=0.011, sides=22)
    f.tube([L @ V((-0.040, 0, -0.040)), L @ V((-0.050, 0, -0.105)), L @ V((-0.066, 0, -0.160))], (0.034, 0.030, 0.034), m["gun_low"], line=0.013, squash=0.8, up=turn @ V((0, 1, 0)))  # рукоять
    f.tube([L @ V((0.005, 0, -0.045)), L @ V((0.030, 0, -0.085)), L @ V((-0.030, 0, -0.105))], (0.0085,) * 3, m["gun"], line=0.008, sides=10)
    rental_tag(f, m, L @ place((0.215, -0.040, -0.045), yaw=-1.5), 0.12, 1.05)


def squirt(f, m, L, jet):
    """Струя из водяного автомата: провисает, на конце рассыпается в брызги."""
    near, far, spray = jet
    muzzle, way = L @ V((0.585, 0, 0)), L.to_3x3() @ V((1, 0, 0))
    side = way.cross(V((0, 0, 1))).normalized()
    high = side.cross(way)
    at = lambda d: muzzle + way * d - V((0, 0, 0.16 * d * d))  # noqa: E731
    if far - near > 0.03:
        line = [at(near + (far - near) * k / 6) for k in range(7)]
        f.tube(line, (0.016 if near < 0.01 else 0.006, 0.026, 0.031, 0.036, 0.040, 0.044, 0.030), m["water"], line=0.012, sides=16)
        f.tube([q + high * 0.022 + side * 0.006 for q in line[1:-1]], (0.004, 0.010, 0.011, 0.010, 0.004), m["white"], line=0, sides=10)
    for k in range(round(11 * spray)):
        a, out = k * 2.4, 0.030 + 0.105 * ((k * 0.37) % 1.0)
        spot = at(far + 0.02 + 0.15 * ((k * 0.61) % 1.0)) + (side * math.cos(a) + high * math.sin(a)) * out * (0.5 + spray * 0.7)
        size = 0.012 + 0.016 * ((k * 0.53) % 1.0)
        f.ball(place(spot), (0, 0, 0), (size, size, size * 1.15), m["water"], line=0.009, detail=14)


def arms(f, m, C, p):
    L = p["gun"]
    turn = L.to_3x3()
    ahead, left, up = (turn @ V(q) for q in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    natural = {
        -1: {"spot": L @ GRIP, "facing": (ahead * 0.55 + left * 0.83).normalized(), "up": up},
        1: {"spot": L @ PUMP, "facing": (-left * 0.95 + up * 0.05).normalized(), "up": -ahead, "fingers": CLASP, "thumb": "open", "deep": 0.066, "far": 0.030},
    }
    for side in (1, -1):
        doing = {**natural[side], **(p.get("hands") or {}).get(side, {})}
        if "back" not in doing:
            doing["back"] = doing["facing"].cross(doing["up"])
        facing, back = V(doing["facing"]).normalized(), V(doing["back"]).normalized()
        wrist_at = doing.get("at") or doing["spot"] - facing * doing.get("far", 0.050) * PAW + back * doing.get("deep", 0.045) * PAW
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
        elbow, wrist = bent(shoulder, wrist_at, UPPER, FORE, doing.get("pole") or C.to_3x3() @ V((-0.35, side * 0.9, -0.75)))
        way, high = (wrist - elbow).normalized(), (elbow - shoulder).normalized()
        f.tube([shoulder - high * 0.02, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.5), wrist - way * 0.05], (0.098, 0.084, 0.070, 0.070, 0.058), m["knit"], per=8)
        for s in (0.30, 0.62):
            at, r = shoulder.lerp(elbow, s), 0.093 - 0.026 * s
            f.tube([at - high * 0.012, at + high * 0.012], (r, r), m["knit_low"], line=0, sides=34, caps=False)
        back_way = (elbow - (shoulder + wrist) / 2).normalized()
        f.ball(place(elbow + back_way * 0.040), (0, 0, 0), (0.054, 0.054, 0.054), m["foam"], line=0.012, detail=24)  # налокотник
        f.tube([wrist - way * 0.115, wrist - way * 0.060, wrist + way * 0.006], (0.076, 0.062, 0.052), m["glove"], line=0.013)
        f.tube([wrist - way * 0.128, wrist - way * 0.104], (0.080, 0.080), m["glove_low"], line=0.011, sides=28)
        paw(f, wrist + way * 0.010, facing, back, m["glove"], PAW, side > 0, doing.get("fingers", FIST), doing.get("thumb", "wrap"), doing.get("spread", 0.0))


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    rows = trunk(H, C)
    legs(f, m, H, p)
    shell(f, rows, 0.0, 1.7, 0.0, m["camo"], steps=12)
    for n, (t, a) in enumerate(((0.6, 0.7), (0.9, -0.9), (0.5, 2.6), (1.0, -2.3))):
        splat(f, rows, t, a, 0.40, 0.36, m["camo_a" if n % 2 else "camo_b"], 0.004, seed=n, lobes=3)
    shell(f, rows, 1.5, 7.0, 0.0, m["knit"], steps=40)
    vest(f, m, rows, H)
    soaker(f, m, p["gun"])
    if p.get("jet"):
        squirt(f, m, p["gun"], p["jet"])
    arms(f, m, C, p)
    head(f, m, D, p)


def portrait():
    """Крадётся на полусогнутых, водяной автомат наперевес."""
    H = place((-0.02, 0.0, 0.905), pitch=0.10, yaw=0.10)
    C = H @ place((0.010, 0, 0.330), pitch=0.10, yaw=0.18)
    D = C @ place((0.035, 0, 0.262), pitch=-0.10, roll=0.06, yaw=-0.30)
    return {
        "H": H, "C": C, "D": D, "feet": [(1, V((0.24, 0.17, 0.115)), 0.0, 0.25), (-1, V((-0.22, -0.18, 0.115)), 0.0, -0.45)],
        "gun": place((0.300, -0.050, 1.170), pitch=-0.10, yaw=0.62), "brow": 1.0, "look": (-0.2, 0.0),
    }


CAST = {"extra": (build, portrait)}
