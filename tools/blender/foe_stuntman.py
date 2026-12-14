"""Каскадёр («Боевик», парковка): горит, но у него всё под контролем. Стёганый комбинезон, открытый шлем со звездой, лётные очки,
усы, на руках кухонные прихватки, на спине карабин с обрезанным тросом и бирка проката.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, голова; feet — [(сторона, система стопы)]; hands — {сторона: {at, pole, facing,
back}}, thumb — насколько отставлен большой палец; fire — сколько огня (0 — потух), phase — миг горения 0–1; grin — улыбка (0 — сжал
зубы, 1 — до ушей); foam — клубы пены огнетушителя: [(место, размер)]; soot — закоптился.
"""

import math

import mathutils
from foe_kit import common, rental_tag
from guard import shape
from hero_kit import CANVAS, COTTON, HAIR, PLAIN, RUBBER, SKIN, V, along, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.390, 0.375, 0.285, 0.275
SHOULDER = V((0.000, 0.215, 0.120))
SOLE = 0.085


def paints():
    return {
        **common(),
        "suit": flat("StnSuit", "#9a958c", CANVAS), "suit_low": flat("StnSuitLow", "#6b6a6c", CANVAS), "stripe": flat("StnStripe", "#7e3444", COTTON), "pad": flat("StnPad", "#3b4354", RUBBER), "pad_low": flat("StnPadLow", "#272c3c", RUBBER),
        "helmet": flat("StnHelmet", "#8c3a48", RUBBER), "trim": flat("StnTrim", "#cfc9bc", RUBBER), "skin": flat("StnSkin", "#c98e6e", SKIN), "skin_low": flat("StnSkinLow", "#a86a54", SKIN), "hair": flat("StnHair", "#4a2c26", HAIR), "lens": flat("StnLens", "#5f8fa0", RUBBER), "shine": flat("StnShine", "#d8ecec"),
        "mitt": flat("StnMitt", "#4f7f80", COTTON), "cuff": flat("StnCuff", "#c9c0ac", COTTON), "shoe": flat("StnShoe", "#b8b2a6", RUBBER), "sole": flat("StnSole", "#4a4652", RUBBER), "steel": flat("StnSteel", "#9aa2b4", RUBBER), "rope": flat("StnRope", "#b08a54", CANVAS),
        "fire": flat("StnFire", "#f07a24"), "fire_mid": flat("StnFireMid", "#ffb238"), "fire_hot": flat("StnFireHot", "#fff0a0"), "foam": flat("StnFoam", "#dfe6ea", COTTON), "soot": flat("StnSoot", "#3a3440", PLAIN),
    }


def tongue(f, m, root, lean, size, phase, k):
    """Пучок пламени: высокий язык и два низких по бокам. Снизу светлый, к кончику рыжий: светлое надето поверх, как чехол,
    поэтому видно с любой стороны. Со временем языки качаются и вытягиваются."""
    up = (V((0, 0, 1)) + V(lean)).normalized()
    side = up.cross(V((1, 0.3, 0))).normalized()
    for n, (shift, share) in enumerate(((0.0, 1.0), (-0.30, 0.62), (0.30, 0.54))):
        a = math.tau * (phase + k * 0.37 + n * 0.31)
        tall = size * share * (1.05 + 0.26 * math.sin(a))
        bend = side * (math.cos(a + k * 1.7) * 0.22 * tall)
        foot = root + side * shift * size + V((0, 0, -0.02 * n))
        spots = [foot, foot + up * tall * 0.30 - bend * 0.5, foot + up * tall * 0.66 + bend * 0.3, foot + up * tall + bend * 1.3]
        wide = size * share * 0.27
        radii = (wide * 0.72, wide, wide * 0.58, 0.003)
        f.tube(spots, radii, m["fire"], line=0.012, sides=14)
        for cut, grow, tone in ((0.62, 0.004, "fire_mid"), (0.34, 0.008, "fire_hot")):
            tip = spots[0].lerp(spots[1], min(1.0, cut * 3)) if cut < 0.34 else spots[1].lerp(spots[2], (cut - 0.33) / 0.33)
            f.tube([foot - up * 0.006, foot.lerp(tip, 0.55), tip], (radii[0] + grow, along((radii[0], radii[1], radii[2], 0.003), cut * 0.5) + grow, along((radii[0], radii[1], radii[2], 0.003), cut) * 0.55), m[tone], line=0, sides=14)


def mitt(f, m, wrist, facing, back, is_left, thumb):
    """Прихватка: лопата без пальцев и большой палец. thumb: 0 — прижат, 1 — торчит вверх."""
    x = V(facing).normalized()
    z = V(back)
    z = (z - x * z.dot(x)).normalized()
    y = z.cross(x) * (-1.0 if is_left else 1.0)  # сторона большого пальца
    at = V(wrist)
    f.tube([at - x * 0.045, at + x * 0.012], (0.064, 0.070), m["cuff"], line=0.012, per=3)
    f.tube([at, at + x * 0.060, at + x * 0.125, at + x * (0.160 - 0.045 * thumb)], (0.058, 0.074, 0.068, 0.046), m["mitt"], squash=0.72, up=z)
    way = (y * (0.55 + 0.9 * thumb) + x * (0.8 - 0.75 * thumb)).normalized()
    f.tube([at + x * 0.045 + y * 0.030, at + x * 0.060 + y * 0.055 + way * 0.030, at + x * 0.060 + y * 0.050 + way * (0.085 + 0.035 * thumb)], (0.034, 0.035, 0.028), m["mitt"], line=0.012)
    f.ball(place(at + x * 0.080 + z * 0.046), (0, 0, 0), (0.020, 0.020, 0.014), m["cuff"], line=0, detail=12)


def shoe(f, m, a):
    f.tube([a @ V((-0.004, 0, 0.070)), a @ V((0, 0, 0.020)), a @ V((-0.004, 0, -0.020))], (0.062, 0.062, 0.060), m["pad"])
    f.tube([a @ V((-0.046, 0, -0.038)), a @ V((0.060, 0, -0.032)), a @ V((0.148, 0, -0.046))], (0.060, 0.068, 0.058), m["shoe"], squash=0.80)
    f.tube([a @ V((-0.060, 0, -0.074)), a @ V((0.060, 0, -0.074)), a @ V((0.170, 0, -0.070))], (0.062, 0.070, 0.054), m["sole"], squash=0.22, line=0.010)
    f.tube([a @ V((0.020, -0.060, 0.000)), a @ V((0.050, 0, 0.034)), a @ V((0.020, 0.060, 0.000))], (0.011, 0.012, 0.011), m["stripe"], line=0.006, sides=10)
    f.tube([a @ V((0.060, -0.060, -0.010)), a @ V((0.090, 0, 0.024)), a @ V((0.060, 0.060, -0.010))], (0.011, 0.012, 0.011), m["stripe"], line=0.006, sides=10)


def star(radius, sides=5):
    return [(radius * (1.0 if k % 2 == 0 else 0.44) * math.sin(math.pi * k / sides), radius * (1.0 if k % 2 == 0 else 0.44) * math.cos(math.pi * k / sides)) for k in range(sides * 2)]


def head(f, m, D, p):
    """Открытый шлем, очки, усы и улыбка человека, у которого всё по плану."""
    grin = p.get("grin", 0.8)
    f.ball(D, (-0.020, 0, 0.170), (0.178, 0.172, 0.172), m["helmet"], detail=36)
    f.ball(D, (0.052, 0, 0.112), (0.128, 0.124, 0.136), m["skin"], detail=32)
    f.ball(D, (0.074, 0, 0.022), (0.082, 0.082, 0.056), m["skin"])  # подбородок
    # Край шлема вокруг лица.
    rim = [D @ V((0.080 + 0.034 * math.sin(q), 0.150 * math.cos(q), 0.140 + 0.118 * math.sin(q))) for q in [math.radians(-38 + 256 * i / 16) for i in range(17)]]
    f.tube(rim, (0.022, 0.022), m["trim"], line=0.011, per=2, sides=12)
    f.tube([D @ V((-0.190, 0, 0.120)), D @ V((-0.150, 0, 0.290)), D @ V((-0.020, 0, 0.346)), D @ V((0.090, 0, 0.300))], (0.036, 0.042, 0.042, 0.034), m["trim"], line=0.010, squash=0.28, up=D.to_3x3() @ V((0.3, 0, 1)))
    for side in (1, -1):
        f.disc(D @ place((-0.018, side * 0.166, 0.120), yaw=side * math.pi / 2), (0, 0, 0), 0.066, 0.040, m["pad"], line=0.012, sides=24)
        shape(f, D @ place((-0.018, side * 0.190, 0.120), yaw=side * math.pi / 2), star(0.046), 0.006, m["trim"], line=0)
        f.tube([D @ V((0.020, side * 0.150, 0.070)), D @ V((0.055, side * 0.105, 0.000)), D @ V((0.080, side * 0.030, -0.036))], (0.013, 0.013), m["pad"], line=0.008, sides=10)
    # Очки.
    f.tube([D @ V((0.120, -0.145, 0.170)), D @ V((0.172, -0.070, 0.166)), D @ V((0.184, 0, 0.164)), D @ V((0.172, 0.070, 0.166)), D @ V((0.120, 0.145, 0.170))], (0.030, 0.044, 0.036, 0.044, 0.030), m["pad"], line=0.012, squash=0.9, up=D.to_3x3() @ V((0, 0, 1)))
    for side in (1, -1):
        glass = D @ place((0.196, side * 0.064, 0.166), yaw=side * 0.38)
        f.ball(glass, (0, 0, 0), (0.022, 0.056, 0.044), m["lens"], line=0.009, detail=24)
        f.ball(glass, (0.018, 0.016, 0.014), (0.006, 0.018, 0.010), m["shine"], line=0, detail=12, turn=(0.5, 0, 0))
    f.ball(D, (0.196, 0, 0.100), (0.036, 0.032, 0.030), m["skin_low"], line=0.011)
    # Рот: белая полоса зубов под усами.
    wide = 0.046 + 0.036 * grin
    lips = [D @ V((0.176 - 1.9 * y * y, y, 0.028 + 3.2 * grin * y * y - 0.006)) for y in [wide * (i / 4 - 1) for i in range(9)]]
    f.tube(lips, (0.012, 0.022, 0.026, 0.022, 0.012), m["dark"], line=0.006, per=2, squash=0.9)
    f.tube([q + D.to_3x3() @ V((0.010, 0, 0.002)) for q in lips], (0.007, 0.016, 0.019, 0.016, 0.007), m["white"], line=0, per=2, squash=0.9)
    for side in (1, -1):  # усы подковой вверх
        f.tube([D @ V((0.190, side * 0.008, 0.066)), D @ V((0.186, side * 0.050, 0.060)), D @ V((0.158, side * 0.098, 0.070)), D @ V((0.136, side * 0.128, 0.112))], (0.020, 0.028, 0.018, 0.003), m["hair"], line=0.011, sides=14)
    if p.get("soot"):
        for y, z, r in ((0.085, 0.070, 0.024), (-0.070, 0.050, 0.018), (-0.095, 0.090, 0.016)):
            f.ball(D, (0.136, y, z), (0.010, r, r * 0.8), m["soot"], line=0, detail=12)


def suit(f, m, H, C):
    """Стёганый комбинезон: валики поперёк, по бокам полоса, на спине карабин с тросом, на груди звезда."""
    rows = [
        (H, 0.000, 0, -0.130, 0.128, 0.160), (H, 0.000, 0, -0.030, 0.146, 0.178), (H, 0.004, 0, 0.080, 0.138, 0.164),
        (C, 0.004, 0, -0.100, 0.144, 0.172), (C, 0.006, 0, 0.000, 0.164, 0.206), (C, 0.000, 0, 0.100, 0.156, 0.214), (C, -0.004, 0, 0.170, 0.112, 0.160), (C, 0.000, 0, 0.215, 0.082, 0.096),
    ]
    f.loft(rows, m["suit"])
    for frame, x, z, rx, ry in ((C, 0.005, 0.052, 0.166, 0.214), (C, 0.006, -0.046, 0.160, 0.194), (H, 0.002, 0.030, 0.148, 0.176)):  # строчка
        f.tube([frame @ V((x + rx * math.cos(a), ry * math.sin(a), z)) for a in [math.tau * k / 24 for k in range(25)]], (0.007, 0.007), m["suit_low"], line=0, per=2, sides=8, caps=False)
    f.tube([H @ V((0.004 + 0.150 * math.cos(a), 0.180 * math.sin(a), -0.040)) for a in [math.tau * k / 24 for k in range(25)]], (0.030, 0.030), m["pad"], line=0.010, per=2, squash=0.5, up=H.to_3x3() @ V((1, 0, 0)), caps=False)
    f.box(H, (0.156, 0, -0.040), (0.024, 0.074, 0.060), m["steel"], line=0.010, bevel=0.010)
    f.tube([C @ V((0.090, 0, 0.170)), C @ V((0.166, 0, 0.080)), C @ V((0.172, 0, -0.030)), H @ V((0.146, 0, 0.060))], (0.012, 0.012), m["suit_low"], line=0.006, sides=10)  # молния
    for side in (1, -1):  # лямки страховки
        f.tube([C @ V((-0.120, side * 0.100, 0.130)), C @ V((0.000, side * 0.130, 0.190)), C @ V((0.140, side * 0.112, 0.090)), C @ V((0.156, side * 0.090, -0.060)), H @ V((0.140, side * 0.080, 0.000))], (0.022,) * 5, m["pad"], line=0.009, squash=0.35, up=C.to_3x3() @ V((1, 0, 0.5)))
    shape(f, C @ place((0.160, 0.098, 0.030), yaw=0.50, pitch=-0.10), star(0.054), 0.010, m["stripe"], line=0.008)
    hook = C @ V((-0.172, 0, 0.060))
    f.tube([hook + C.to_3x3() @ V((0, 0.036 * math.cos(a), 0.044 * math.sin(a) + 0.010)) for a in [math.tau * k / 16 for k in range(17)]], (0.010, 0.010), m["steel"], line=0.007, per=2, sides=10, caps=False)
    if (C.to_3x3() @ V((0, 0, 1))).z < 0.55:  # летит или лежит: трос под ним
        return
    down = V((0, 0, -1))
    f.tube([hook + V((0, 0, 0.0)), hook + C.to_3x3() @ V((-0.050, 0.014, 0.010)), hook + C.to_3x3() @ V((-0.085, 0.022, 0.0)) + down * 0.110, hook + C.to_3x3() @ V((-0.070, 0.050, 0.0)) + down * 0.220], (0.015, 0.015, 0.015, 0.020), m["rope"], line=0.009, sides=12)


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    fire, phase = p.get("fire", 1.0), p.get("phase", 0.0)
    turn = H.to_3x3()
    burning = []
    for side, a in p["feet"]:
        hip = H @ V((0.0, side * 0.086, -0.090))
        knee, ankle = bent(hip, a @ V((0, 0, 0)), THIGH, SHIN, p["knees"][side] if "knees" in p else turn @ V((1, side * 0.28, 0.0)))
        f.tube([hip, hip.lerp(knee, 0.5), knee, knee.lerp(ankle, 0.5), ankle], (0.112, 0.102, 0.086, 0.084, 0.066), m["suit"])
        out = (turn @ V((0, side, 0))).normalized()
        f.tube([hip.lerp(knee, 0.15) + out * 0.096, hip.lerp(knee, 0.6) + out * 0.086, knee + out * 0.074, knee.lerp(ankle, 0.6) + out * 0.064], (0.020, 0.020, 0.018, 0.014), m["stripe"], line=0, squash=0.5, up=turn @ V((1, 0, 0)))
        ahead = (knee - hip.lerp(ankle, 0.5))
        ahead = ahead.normalized() if ahead.length > 0.02 else (turn @ V((1, 0, 0)))
        f.ball(place(knee + ahead * 0.046), (0, 0, 0), (0.070, 0.076, 0.082), m["pad"], line=0.013, detail=24)
        f.ball(place(knee + ahead * 0.092), (0, 0, 0), (0.034, 0.042, 0.046), m["trim"], line=0.008, detail=18)
        shoe(f, m, a)
        burning.append((knee.lerp(ankle, 0.55) - ahead * 0.03, 0.17))
    suit(f, m, H, C)
    f.tube([C @ V((0.010, 0, 0.180)), D @ V((0.010, 0, 0.060))], (0.076, 0.070), m["skin_low"])
    f.loft([(C, 0.006, 0, 0.196, 0.092, 0.106), (C, 0.006, 0, 0.236, 0.084, 0.094)], m["stripe"], line=0.011)
    for side in (1, -1):
        doing = p["hands"][side]
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
        elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
        f.ball(place(shoulder), (0, 0, 0), (0.094, 0.094, 0.090), m["suit"])
        f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.55), wrist], (0.088, 0.078, 0.072, 0.070, 0.056), m["suit"])
        point = (elbow - shoulder.lerp(wrist, 0.5))
        point = point.normalized() if point.length > 0.02 else V(doing["pole"]).normalized()
        f.ball(place(elbow + point * 0.034), (0, 0, 0), (0.064, 0.064, 0.064), m["pad"], line=0.012, detail=22)
        mitt(f, m, wrist, doing["facing"], doing["back"], side > 0, p.get("thumb", {}).get(side, 0.2))
        burning.append((elbow.lerp(wrist, 0.45) + V((0, 0, 0.02)), 0.19))
        burning.append((C @ V((-0.040, side * 0.190, 0.190)), 0.27))
    head(f, m, D, p)
    rental_tag(f, m, H @ place((0.168, -0.095, -0.060)), 0.2, 0.95)
    if fire > 0.02:
        back = C.to_3x3() @ V((-1, 0, 0))
        burning += [(C @ V((-0.150, 0.080, 0.090)), 0.33), (C @ V((-0.150, -0.085, 0.060)), 0.31), (C @ V((-0.140, 0.0, -0.060)), 0.27), (D @ V((-0.130, 0.0, 0.270)), 0.27)]
        drag = V(p.get("drag", (-0.35, 0.0, 0.0)))  # огонь сносит назад
        for k, (spot, size) in enumerate(burning):
            tongue(f, m, V(spot), drag + back * 0.15, size * fire, phase, k)
    for spot, size in p.get("foam", ()):
        f.ball(place(spot), (0, 0, 0), (size, size, size * 0.8), m["foam"], line=0.014, detail=22)


def feet_at(spots, whole=None):
    """Стопы: ((вперёд, вбок, вверх, наклон), ...) левая и правая; whole — переворот всей фигуры."""
    whole = whole or mathutils.Matrix.Identity(4)
    return [(side, whole @ place((x, y, SOLE + z), pitch=pitch, yaw=side * 0.22)) for side, (x, y, z, pitch) in zip((1, -1), spots)]


def portrait():
    """Бежит, горит и показывает большой палец."""
    H = place((-0.02, 0.0, 0.790), pitch=0.16, yaw=-0.12)
    C = H @ place((0.010, 0, 0.240), pitch=0.10, roll=0.04, yaw=-0.10)
    D = C @ place((0.020, 0, 0.215), pitch=-0.22, roll=-0.08, yaw=0.20)
    turn = C.to_3x3()
    return {
        "H": H, "C": C, "D": D, "feet": feet_at(((0.24, 0.110, 0.0, -0.1), (-0.26, -0.120, 0.05, 0.6))), "grin": 1.0, "phase": 0.3, "fire": 1.0, "thumb": {1: 0.2, -1: 1.0},
        "hands": {1: {"at": C @ V((-0.16, 0.38, -0.12)), "pole": turn @ V((-1, 0.6, -0.2)), "facing": turn @ V((0.3, 0.2, -1.0)), "back": turn @ V((-0.3, 1, 0))}, -1: {"at": C @ V((0.36, -0.26, 0.06)), "pole": turn @ V((-0.3, -0.9, -0.5)), "facing": turn @ V((0.5, 0.85, 0.1)), "back": turn @ V((0.9, -0.5, 0.0))}},
    }


CAST = {"stuntman": (build, portrait)}
