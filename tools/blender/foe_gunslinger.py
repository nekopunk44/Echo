"""Скелет-стрелок («Вестерн»): наглядное пособие из кабинета биологии. Висит на стойке с колёсиками и отталкивается ногой, как на
самокате; суставы на пружинках и винтах, в макушке крюк. Шляпа, жилет со звездой из консервной крышки, в патронташе — мелки, а ружьё
сделано из костыля: прицел — картонная трубка на скотче, вместо курка прищепка.

build(f, p): H, C, D — таз, грудь, шея; feet — (сторона, щиколотка, наклон, разворот); base — где стойка (x, y) и roll — поворот
её колёс; gun — система ружья (x — ствол, z — вверх): руки сами ложатся на него, если для них не задано своё место в hands;
hat — система шляпы, если она не на голове, иначе tip — куда съехала (вперёд, вбок, вверх); jaw — открыт рот (0–1); brow — насуплен
(0–1), look — куда смотрят огоньки в глазницах, dim — погасли (0–1); swing — куда качнуло жилет и кобуру (вперёд, вбок);
puff — дым из ствола (0–1, иначе None); spine — где валяются позвонки, когда он рассыпался (таз, рёбра и череп — H, C, D порознь),
lean — система упавшей стойки.
"""

import math

import bmesh
import mathutils
from foe_kit import blot, common, limb_rows, oval, rental_tag, shell
from guard import on, rays, seat, shape, wrap
from hero_kit import CANVAS, COTTON, PLAIN, RUBBER, STEEL, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.420, 0.410, 0.290, 0.270
SHOULDER = V((-0.005, 0.205, 0.135))
HAND = 1.30
TIPS = ((0.10, 0.22, 0.20), (0.12, 0.24, 0.20), (0.18, 0.30, 0.24), (0.30, 0.40, 0.30))  # держит шляпу за край
CURL = ((0.75, 0.95, 0.70), (0.80, 1.00, 0.70), (0.85, 1.05, 0.70), (0.90, 1.05, 0.70))
WIDE = ((0.05, 0.20, 0.20), (0.00, 0.16, 0.18), (0.04, 0.20, 0.20), (0.12, 0.28, 0.24))
PINCH = ((0.55, 0.75, 0.45), (0.65, 0.80, 0.50), (0.80, 0.90, 0.60), (0.95, 0.95, 0.60))


def paints():
    return {
        **common(),
        "bone": flat("GsBone", "#e0c594", RUBBER), "bone_low": flat("GsBoneLow", "#a07c58", RUBBER), "dusk": flat("GsDusk", "#3f2632", PLAIN), "brass": flat("GsBrass", "#c8923e", RUBBER), "ink": flat("ButThread", "#2a1030", PLAIN), "ember": flat("GsEmber", "#ffb03a"), "ember_hot": flat("GsEmberHot", "#fff0a8"),
        "hat": flat("GsHat", "#5c3638", COTTON), "hat_low": flat("GsHatLow", "#3c2430", COTTON), "brick": flat("GsBrick", "#b0503a", COTTON), "ochre": flat("GsOchre", "#c8923e", COTTON), "vest": flat("GsVest", "#7d7048", CANVAS), "vest_low": flat("GsVestLow", "#544a38", CANVAS), "scarf": flat("GsScarf", "#b0503a", COTTON),
        "belt": flat("GsBelt", "#74412e", RUBBER), "belt_low": flat("GsBeltLow", "#48282c", RUBBER), "steel": flat("GsSteel", "#ab9480", STEEL), "steel_low": flat("GsSteelLow", "#6c5452", RUBBER), "wheel": flat("GsWheel", "#3c2630", RUBBER), "boot": flat("GsBoot", "#7e4a30", RUBBER), "boot_low": flat("GsBootLow", "#4c2c2c", RUBBER), "sole": flat("GsSole", "#2a1c30", RUBBER),
        "wood": flat("GsWood", "#b5803f", RUBBER), "wood_low": flat("GsWoodLow", "#7c5032", RUBBER), "pad": flat("GsPad", "#d8b88a", RUBBER), "tape": flat("GsTape", "#c4ab88", RUBBER), "paper": flat("GsPaper", "#cf9c5a", CANVAS), "tin": flat("GsTin", "#cdb48c", STEEL), "smoke": flat("GsSmoke", "#d3b79c", PLAIN), "chalk_a": flat("GsChalkA", "#ead6ae", PLAIN), "chalk_b": flat("GsChalkB", "#c9684a", PLAIN), "chalk_c": flat("GsChalkC", "#a3a274", PLAIN),
    }


# ---------------------------------------------------------------- кости


def bone(f, m, a, b, thick, ends=1.55, line=0.013):
    """Длинная кость: тонкая посередине, на концах головки."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    f.tube([a, a.lerp(b, 0.18), a.lerp(b, 0.5), a.lerp(b, 0.82), b], (thick * ends, thick * 1.05, thick, thick * 1.05, thick * ends), m["bone"], line=line, sides=18)
    side = way.cross(V((1, 0.1, 0.2))).normalized()
    for at in (a, b):
        for s in (1, -1):
            f.ball(place(at + side * s * thick * 0.75), (0, 0, 0), (thick * 1.15,) * 3, m["bone"], line=line * 0.8, detail=16)


def hinge(f, m, at, r, axis):
    """Сустав учебного скелета: латунный винт с гайкой."""
    way = V(axis).normalized()
    f.tube([at - way * r * 1.5, at + way * r * 1.5], (r * 0.55, r * 0.55), m["brass"], line=0.008, sides=14)
    for s in (1, -1):
        f.tube([at + way * s * r * 1.25, at + way * s * r * 1.75], (r * 0.95, r * 0.95), m["brass"], line=0.007, sides=6, caps=False)
        f.ball(place(at + way * s * r * 1.75), (0, 0, 0), (r * 0.80,) * 3, m["brass"], line=0.007, detail=12)


def coil(f, a, b, radius, turns, thick, material):
    way = b - a
    side = way.cross(V((0.3, 1, 0.1))).normalized()
    high = way.cross(side).normalized()
    points = [a + way * (k / (turns * 10)) + side * math.cos(math.tau * k / 10) * radius + high * math.sin(math.tau * k / 10) * radius for k in range(turns * 10 + 1)]
    f.tube(points, (thick, thick), material, line=0.006, per=1, sides=8)


def bony(f, m, wrist, forward, back, k, is_left, fingers, thumb=0.5, spread=0.10):
    """Кисть: запястье, пясть, у каждого пальца три косточки. Возвращает систему кисти."""
    x = V(forward).normalized()
    z = V(back)
    z = (z - x * z.dot(x)).normalized()
    y = z.cross(x)
    frame = mathutils.Matrix((*zip(x, y, z, V(wrist)), (0, 0, 0, 1))) @ mathutils.Matrix.Scale(k, 4)
    side = -1.0 if is_left else 1.0
    f.tube([frame @ V((-0.012, 0, 0)), frame @ V((0.022, 0, 0))], (0.024 * k, 0.029 * k), m["bone"], squash=0.62, up=z, line=0.010)
    for i in range(4):
        base = V((0.076, (0.033 - 0.0222 * i) * side, 0.002))
        fan = (0.033 - 0.0222 * i) * side * spread / 0.033
        f.tube([frame @ V((0.018, base.y * 0.6, 0)), frame @ base], (0.0092 * k, 0.0088 * k), m["bone"], line=0.008, sides=10)
        spots, bend = [base], 0.0
        for long, turn in zip((0.040, 0.032, 0.026), fingers[i]):
            bend += turn
            long *= (0.95, 1.05, 1.0, 0.82)[i]
            spots.append(spots[-1] + V((math.cos(bend) * math.cos(fan), math.sin(fan), -math.sin(bend))) * long)
        for a, b in zip(spots, spots[1:]):
            f.tube([frame @ a, frame @ a.lerp(b, 0.5), frame @ b], (0.0118 * k, 0.0082 * k, 0.0108 * k), m["bone"], line=0.0085, sides=12)
    tips = [V((0.012, 0.024 * side, -0.002)), V((0.040, (0.052 + 0.010 * (1 - thumb)) * side, -0.012 - 0.010 * thumb)), V((0.062, (0.060 + 0.020 * (1 - thumb) - 0.018 * thumb) * side, -0.022 - 0.030 * thumb))]
    for a, b in zip(tips, tips[1:]):
        f.tube([frame @ a, frame @ a.lerp(b, 0.5), frame @ b], (0.0125 * k, 0.0090 * k, 0.0115 * k), m["bone"], line=0.0085, sides=12)
    return frame


def chest_rows(H, C):
    """Рёбра: 0 — нижние, 5 — ключицы."""
    return (
        (C, 0.010, -0.150, 0.098, 0.128), (C, 0.016, -0.085, 0.122, 0.158), (C, 0.016, -0.010, 0.130, 0.172), (C, 0.010, 0.060, 0.122, 0.166), (C, 0.000, 0.120, 0.098, 0.138), (C, -0.010, 0.165, 0.062, 0.088), (C, -0.012, 0.190, 0.034, 0.040),
    )


def torso(f, m, H, C, rows, swing, spine=None):
    turn = C.to_3x3()
    # Позвоночник: от таза до рёбер пружинка с позвонками.
    low, high = H @ V((-0.045, 0, 0.060)), C @ V((-0.070, 0, -0.130))
    for k in range(5):
        q = V(spine[k]) if spine else low.lerp(high, k / 4) + H.to_3x3() @ V((0.018 * math.sin(math.pi * k / 4), 0, 0))
        f.ball(place(q), (0, 0, 0), (0.036, 0.040, 0.026), m["bone"], line=0.011, detail=18)
        f.tube([q, q + H.to_3x3() @ V((-0.055, 0, -0.012))], (0.014, 0.008), m["bone"], line=0.009, sides=10)
    shell(f, rows, 0.10, 5.4, -0.016, m["dusk"], steps=24, sides=48, line=0)  # темнота между рёбрами
    for n, t in enumerate((0.25, 1.00, 1.72, 2.45, 3.18, 3.90)):
        gap = 0.62 - 0.09 * n if n < 3 else 0.20
        for s in (1, -1):
            f.tube([on(rows, t + 0.42 * math.cos(a * 0.5) ** 2 * -1 + 0.30, s * a, 0.004) for a in [gap + (math.pi - gap) * k / 14 for k in range(15)]], (0.0135, 0.0165, 0.0165, 0.0135), m["bone"], line=0.011, per=1, sides=12)
    f.tube([on(rows, t, 0.0, 0.010) for t in (1.35, 2.4, 3.6, 4.6)], (0.020, 0.024, 0.026, 0.034), m["bone"], line=0.012, squash=0.6, up=turn @ V((1, 0, 0)))  # грудина
    f.tube([on(rows, t, math.pi, 0.004) for t in (0.0, 1.5, 3.0, 4.5, 5.6)], (0.024,) * 5, m["bone"], line=0.012)
    for s in (1, -1):
        f.tube([C @ V((0.082, s * 0.022, 0.150)), C @ V((0.066, s * 0.110, 0.172)), C @ V((0.000, s * 0.205, 0.160))], (0.017, 0.014, 0.020), m["bone"], line=0.011, sides=12)  # ключица
    pelvis(f, m, H)
    vest(f, m, C, rows, swing)


def pelvis(f, m, H):
    turn = H.to_3x3()
    f.ball(H, (-0.040, 0, 0.030), (0.040, 0.046, 0.060), m["bone"], line=0.012, detail=20)
    for s in (1, -1):
        points = [H @ V(q) for q in ((-0.050, s * 0.030, 0.050), (-0.030, s * 0.105, 0.095), (0.020, s * 0.140, 0.070), (0.030, s * 0.105, 0.010), (0.012, s * 0.080, -0.040), (0.046, s * 0.018, -0.050))]
        f.tube(points, (0.026, 0.046, 0.044, 0.034, 0.030, 0.020), m["bone"], line=0.013, squash=0.62, up=turn @ V((1, 0, 0)), sides=18)
        f.ball(H, (0.004, s * 0.095, -0.020), (0.034, 0.034, 0.034), m["bone"], line=0.011, detail=18)


def vest(f, m, C, rows, swing):
    """Жилет висит на рёбрах, как на вешалке; звезда вырезана из крышки."""
    fore, aside = swing
    over = [(fr @ place((fore * k, aside * k, 0)), x, z, rx + 0.030, ry + 0.034) for (fr, x, z, rx, ry), k in zip(rows, (1.0, 0.7, 0.4, 0.2, 0.0, 0.0, 0.0))]
    side = lambda t: 0.72 - 0.10 * t if t < 3.4 else 0.38 + 0.36 * (t - 3.4)  # noqa: E731
    wrap(f, over, (-0.35, 4.75), side, lambda t: math.tau - side(t), 0.004, m["vest"], line=0.015, thick=0.016, steps=(28, 60))
    f.tube([on(over, -0.33, 0.76 + (math.tau - 1.52) * k / 30, 0.006) for k in range(31)], (0.012,) * 31, m["vest_low"], line=0, per=1, sides=10)
    for s in (1, -1):
        f.tube([on(over, t, s * (side(t) + 0.03), 0.007) for t in (-0.3, 1.0, 2.4, 3.4, 4.6)], (0.013,) * 5, m["vest_low"], line=0, sides=10)
        for t in (0.55, 0.75):
            f.tube([on(over, t, s * (side(t) + 0.20 + 0.08 * k), 0.007) for k in range(5)], (0.007,) * 5, m["vest_low"], line=0, sides=8)
        for t in (0.4, 1.3, 2.2):
            f.ball(seat(over, t, s * (side(t) + 0.10), 0.008), (0, 0, 0), (0.010, 0.013, 0.013), m["brass"], line=0.006, detail=12)
    star = seat(over, 3.05, 0.78, 0.014)
    f.disc(star, (0, 0, 0), 0.052, 0.010, m["tin"], line=0.010, sides=28)
    shape(f, star @ place((0.008, 0, 0)), rays(5, 0.050, 0.021), 0.008, m["ochre"], line=0.008)
    neck = on(rows, 5.3, 0.0, 0.010)
    turn = C.to_3x3()
    for k in range(2):  # платок
        f.tube([C @ V((math.cos(a) * 0.066 - 0.006, math.sin(a) * 0.080, 0.190 + 0.026 * k - 0.016 * math.cos(a))) for a in [math.tau * n / 20 for n in range(21)]], (0.025 - 0.004 * k,) * 21, m["scarf"], line=0.011, per=1, sides=14, caps=False)
    for s in (1, -1):
        f.tube([neck, neck + turn @ V((0.030, s * 0.036, -0.040)), neck + turn @ V((0.034, s * 0.062, -0.110))], (0.018, 0.034, 0.008), m["scarf"], squash=0.42, up=turn @ V((1, 0, 0)), line=0.011)


def belt(f, m, H, swing):
    """Патронташ велик и висит наискось: вместо патронов мелки, кобура пустая."""
    fore, aside = swing
    B = H @ place((fore * 0.3, aside * 0.3, 0.012), roll=0.22, pitch=0.06)
    ring = [B @ V((math.cos(a) * 0.130 - 0.006, math.sin(a) * 0.172, 0)) for a in [math.tau * k / 40 for k in range(41)]]
    f.tube(ring, (0.0125,) * 41, m["belt"], line=0.012, squash=2.5, up=B.to_3x3() @ V((0, 0, 1)), per=1, sides=14, caps=False)
    for k in range(18):
        a = math.tau * (k + 0.5) / 18
        if abs(a - math.pi * 2) < 0.4 or a < 0.4:
            continue
        q = B @ place((math.cos(a) * 0.146 - 0.006, math.sin(a) * 0.188, 0.0))
        f.tube([q @ V((0, 0, -0.026)), q @ V((0, 0, 0.034))], (0.0115, 0.0100), m[("chalk_a", "chalk_b", "chalk_c")[k % 3]], line=0.007, sides=12)
        f.tube([q @ V((0, 0, -0.012)), q @ V((0, 0, 0.008))], (0.0150, 0.0150), m["belt_low"], line=0.006, sides=12, caps=False)
    f.box(B, (0.130, 0, 0), (0.018, 0.076, 0.072), m["tin"], line=0.011, bevel=0.010)
    f.box(B, (0.141, 0, 0), (0.006, 0.046, 0.040), m["belt_low"], line=0, bevel=0)
    P = B @ place((-0.010, -0.196, -0.020), pitch=-fore, roll=0.10 + aside)
    f.tube([P @ V((0, 0, 0.020)), P @ V((0.004, 0, -0.060)), P @ V((0.016, 0, -0.170))], (0.048, 0.046, 0.030), m["belt"], squash=0.52, up=P.to_3x3() @ V((0, 1, 0)), line=0.013)
    f.disc(P @ place((0, 0, 0.022), pitch=math.pi / 2), (0, 0, 0), 0.030, 0.006, m["ink"], line=0, sides=18)
    f.tube([P @ V((-0.030, -0.028, -0.040)), P @ V((0.036, -0.028, -0.040))], (0.010, 0.010), m["belt_low"], line=0.006, sides=8)


def legs(f, m, H, p):
    for side, foot, pitch, yaw in p["feet"]:
        hip = H @ V((0.004, side * 0.095, -0.020))
        knee, ankle = bent(hip, foot, THIGH, SHIN, H.to_3x3() @ V((1, side * 0.22, 0.0)))
        up, leg = (hip - knee).normalized(), (knee - ankle).normalized()
        across = H.to_3x3() @ V((0, 1, 0))
        bone(f, m, hip - up * 0.02, knee + up * 0.030, 0.0215)
        hinge(f, m, knee, 0.0215, across)
        f.ball(place(knee + (H.to_3x3() @ V((1, 0, 0))) * 0.030), (0, 0, 0), (0.020, 0.026, 0.028), m["bone"], line=0.010, detail=16)
        bone(f, m, knee - leg * 0.030, ankle + leg * 0.012, 0.0185)
        f.tube([knee - leg * 0.045 + across * side * 0.034, ankle + leg * 0.05 + across * side * 0.030], (0.0095, 0.0095), m["bone"], line=0.009, sides=10)
        a = place(ankle, pitch=pitch, yaw=yaw)
        if side > 0:  # сапог достался один
            f.tube([ankle + leg * 0.190, ankle + leg * 0.09, ankle - leg * 0.01], (0.080, 0.066, 0.062), m["boot"], caps=False, line=0.014)
            f.tube([ankle + leg * 0.172, ankle + leg * 0.200], (0.086, 0.088), m["boot_low"], line=0.011, caps=False)
            f.disc(place(ankle + leg * 0.186, yaw=yaw) @ place((0, 0, 0), pitch=math.pi / 2), (0, 0, 0), 0.074, 0.006, m["ink"], line=0, sides=22)
            f.tube([a @ V((-0.032, 0, -0.034)), a @ V((0.060, 0, -0.032)), a @ V((0.170, 0, -0.044))], (0.058, 0.064, 0.044), m["boot"], squash=0.86, line=0.014)
            f.outsole(a @ place((0.066, 0, 0)), [(-0.108, 0.0), (-0.104, 0.005), (-0.080, 0.005), (-0.076, 0.0)], m["sole"], length=0.160, width=0.064, line=0.011)
        else:
            f.ball(a, (-0.034, 0, -0.050), (0.036, 0.028, 0.030), m["bone"], line=0.011, detail=16)
            f.tube([a @ V((0, 0, 0)), a @ V((0.030, 0, -0.030)), a @ V((0.085, 0, -0.058))], (0.028, 0.030, 0.034), m["bone"], squash=1.25, up=a.to_3x3() @ V((0, 0, 1)), line=0.011, sides=14)
            for k in range(5):
                y = (k - 2) * 0.0185
                f.tube([a @ V((0.080, y * 0.9, -0.060)), a @ V((0.128, y * 1.2, -0.064)), a @ V((0.158 - 0.006 * abs(k - 1), y * 1.35, -0.074))], (0.0095, 0.0080, 0.0098), m["bone"], line=0.008, sides=10)


def stand(f, m, H, p):
    """Стойка из кабинета: крестовина на пяти колёсиках, шест до таза."""
    x, y = p.get("base", (-0.080, 0.0))
    lean = p.get("lean")
    B = lean or place((x, y, 0.0))
    top = lean @ V((0, 0, 0.985)) if lean else H @ V((-0.075, 0, 0.040))
    f.tube([B @ V((0, 0, 0.085)), top], (0.0190, 0.0165), m["steel"], line=0.012, sides=16)
    f.tube([(B @ V((0, 0, 0.085))).lerp(top, 0.42), (B @ V((0, 0, 0.085))).lerp(top, 0.50)], (0.028, 0.028), m["steel_low"], line=0.010, sides=16)
    f.tube([B @ V((0, 0, 0.060)), B @ V((0, 0, 0.140))], (0.042, 0.028), m["steel_low"], line=0.012, sides=20)
    for k in range(5):
        a = math.tau * k / 5 + 0.35
        way = V((math.cos(a), math.sin(a), 0))
        tip = way * 0.285
        f.tube([B @ (way * 0.02 + V((0, 0, 0.082))), B @ (way * 0.16 + V((0, 0, 0.082))), B @ (tip + V((0, 0, 0.072)))], (0.021, 0.018, 0.015), m["steel"], line=0.011, sides=12)
        W = B @ place(tip + V((0, 0, 0.036)), yaw=math.pi / 2)
        f.disc(W, (0, 0, 0), 0.036, 0.026, m["wheel"], line=0.010, sides=20)
        for s in (1, -1):
            f.disc(W, (s * 0.014, 0, 0), 0.016, 0.006, m["brass"], line=0, sides=12)
            q = p.get("roll", 0.0)
            f.ball(W, (s * 0.014, math.cos(q) * 0.026, math.sin(q) * 0.026), (0.004, 0.006, 0.006), m["bone"], line=0, detail=8)


def skull_rows(D):
    """Череп без нижней челюсти: 0 — верхние зубы, 2 — скулы, 3 — глазницы, 6 — макушка."""
    return tuple((D, x, z, rx, ry) for x, z, rx, ry in (
        (0.040, 0.050, 0.068, 0.066), (0.036, 0.080, 0.092, 0.090), (0.018, 0.120, 0.126, 0.128), (0.008, 0.175, 0.142, 0.138), (-0.006, 0.245, 0.150, 0.142), (-0.014, 0.300, 0.118, 0.114), (-0.016, 0.326, 0.040, 0.040),
    ))


def skull(f, m, D, p):
    rows = skull_rows(D)
    turn = D.to_3x3()
    brow, look, dim, jaw = p.get("brow", 1.0), p.get("look", (0.0, 0.0)), p.get("dim", 0.0), p.get("jaw", 0.1)
    coil(f, D @ V((-0.010, 0, -0.045)), D @ V((-0.004, 0, 0.070)), 0.024, 5, 0.0065, m["steel"])
    f.tube([D @ V((-0.010, 0, -0.045)), D @ V((-0.004, 0, 0.075))], (0.014, 0.014), m["dusk"], line=0, sides=10)
    shell(f, rows, 0.0, 6.0, 0.0, m["bone"], steps=36, sides=80, line=0.016)
    for s in (1, -1):
        socket = [(3.02 + 0.66 * math.sin(q) + 0.10 * math.cos(q) * s, s * 0.44 + 0.300 * math.cos(q)) for q in [math.tau * k / 36 for k in range(36)]]
        blot(f, rows, socket, m["pit"], 0.004)
        f.tube([on(rows, *q, 0.004) for q in socket + socket[:1]], (0.0085, 0.0085), m["bone_low"], line=0, per=1, sides=8, caps=False)
        if dim < 0.6:
            size = 1.0 - dim
            spot = seat(rows, 3.00 + look[1] * 0.25, s * 0.42 + look[0] * 0.11, 0.010)
            f.ball(spot, (0, 0, 0), (0.008, 0.026 * size, 0.026 * size), m["ember"], line=0, detail=20)
            f.ball(spot, (0.006, -0.002, 0.003), (0.005, 0.012 * size, 0.012 * size), m["ember_hot"], line=0, detail=14)
        f.tube([on(rows, 3.58 - 0.34 * brow, s * 0.12, 0.010), on(rows, 3.70, s * 0.42, 0.016), on(rows, 3.62 + 0.20 * brow, s * 0.76, 0.008)], (0.014, 0.022, 0.012), m["bone"], line=0.011, sides=12)
        f.tube([on(rows, 2.02, s * 0.36, 0.004), on(rows, 1.98, s * 0.80, 0.012), on(rows, 2.30, s * 1.32, 0.008)], (0.014, 0.022, 0.012), m["bone"], line=0.011, sides=12)  # скула
        blot(f, rows, [(1.95, s * 0.03), (2.50, s * 0.055), (2.28, s * 0.13), (1.88, s * 0.16)], m["pit"], 0.006)
        f.disc(place(on(rows, 3.1, s * 1.50, 0.006), yaw=math.atan2((turn @ V((0, s, 0))).y, (turn @ V((0, s, 0))).x)), (0, 0, 0), 0.016, 0.014, m["brass"], line=0.008, sides=6)
    f.tube([on(rows, 4.55, math.tau * k / 40, 0.0015) for k in range(41)], (0.0050, 0.0050), m["ink"], line=0, per=1, sides=6, caps=False)  # крышка черепа снимается
    f.crease([on(rows, 4.45, 0.62, 0.003), on(rows, 3.95, 0.72, 0.003), on(rows, 3.80, 0.60, 0.003), on(rows, 3.45, 0.78, 0.002)], 0.009)
    teeth(f, m, rows, 0.36, -1)
    J = D @ place((-0.020, 0, 0.098), pitch=0.02 + 0.55 * jaw) @ place((0.020, 0, -0.098))
    low = tuple((J, x, z, rx, ry) for x, z, rx, ry in ((0.052, -0.036, 0.044, 0.044), (0.046, -0.022, 0.062, 0.066), (0.040, 0.014, 0.068, 0.070), (0.040, 0.034, 0.063, 0.064)))
    shell(f, low, 0.0, 3.0, 0.0, m["bone"], steps=12, sides=60, line=0.014)
    for s in (1, -1):
        f.tube([on(low, 1.6, s * 1.35, -0.006), J @ V((-0.010, s * 0.092, 0.040)), J @ V((-0.020, s * 0.104, 0.098))], (0.022, 0.018, 0.015), m["bone"], line=0.011, sides=12)
    teeth(f, m, low, 2.62, 1)
    f.tube([D @ V((-0.016, 0, 0.330)), D @ V((-0.016, 0, 0.372)), D @ V((-0.040, 0, 0.392)), D @ V((-0.058, 0, 0.368)), D @ V((-0.044, 0, 0.350))], (0.008,) * 5, m["steel"], line=0.008, sides=10)  # крюк


def teeth(f, m, rows, t, way):
    for k in range(8):
        a = (k - 3.5) * 0.215
        q = seat(rows, t, a, 0.004)
        f.box(q, (0.002, 0, way * 0.010), (0.014, 0.0165, 0.030 if k not in (0, 7) else 0.024), m["brass" if way < 0 and k == 5 else "bone"], line=0.0065, bevel=0.004)


def hat(f, m, D, p):
    """Ковбойская шляпа: поля загнуты по бокам, на тулье вмятина."""
    fore, aside, high = p.get("tip", (0.0, 0.0, 0.0))
    B = p.get("hat") or D @ place((-0.012, 0, 0.268 + high), pitch=fore - 0.14, roll=aside)

    def brim(u, a, grow=0.0):
        r = 0.140 + 0.165 * u
        bend = abs(math.sin(a)) ** 2.2
        return B @ V((math.cos(a) * r * 1.12, math.sin(a) * r * (1.0 - 0.10 * bend * u), 0.120 * u**1.5 * bend - 0.020 * u * (1 - bend) + grow))

    bm = bmesh.new()
    f.skin(bm, [[bm.verts.new(brim(u, math.tau * k / 72, g)) for k in range(72)] for u, g in ((0.0, 0.008), (0.33, 0.008), (0.66, 0.008), (0.94, 0.008), (1.0, 0.0), (0.94, -0.010), (0.66, -0.010), (0.33, -0.010), (0.0, -0.010))], False)
    f.mesh(bm, m["hat"], 0.016)
    f.tube([brim(0.99, math.tau * k / 60) for k in range(61)], (0.0115, 0.0115), m["hat_low"], line=0.009, per=1, sides=10, caps=False)
    crown = tuple((B, x, z, rx, ry) for x, z, rx, ry in ((0.0, -0.008, 0.158, 0.142), (0.0, 0.060, 0.150, 0.132), (0.004, 0.130, 0.136, 0.112), (0.008, 0.180, 0.118, 0.080), (0.010, 0.186, 0.060, 0.030)))
    dent = lambda t, a: -0.020 * max(0.0, t - 1.4) * max(0.0, math.cos((abs((a + math.pi) % math.tau - math.pi) - 0.75) * 2.2)) if t < 3.2 else 0.0  # noqa: E731
    shell(f, crown, 0.0, 4.0, 0.0, m["hat"], steps=22, sides=64, ripple=dent)
    f.crease([B @ V((0.085, 0, 0.184)), B @ V((0.010, 0, 0.172)), B @ V((-0.075, 0, 0.184))], 0.013)
    shell(f, crown, 0.16, 0.78, 0.007, m["brick"], steps=3, sides=64, line=0.010)
    for k in range(12):
        a = math.tau * k / 12
        f.disc(seat(crown, 0.47, a, 0.010), (0, 0, 0), 0.0135, 0.008, m["tin"], line=0.006, sides=12)


def crutch(f, m, L, puff=None):
    """Ружьё: костыль, к нему примотаны труба и картонный прицел."""
    turn = L.to_3x3()
    up = turn @ V((0, 0, 1))
    f.tube([L @ V((-0.420, 0, 0.082)), L @ V((-0.426, 0, 0.0)), L @ V((-0.420, 0, -0.082))], (0.030, 0.028, 0.030), m["pad"], line=0.013, sides=18)
    for s in (1, -1):
        f.tube([L @ V((-0.410, 0, s * 0.066)), L @ V((-0.220, 0, s * 0.060)), L @ V((-0.020, 0, s * 0.040)), L @ V((0.150, 0, s * 0.013))], (0.0165, 0.0165, 0.0165, 0.0165), m["wood"], line=0.012, sides=14)
    f.tube([L @ V((0.110, 0, 0.0)), L @ V((0.500, 0, 0.0))], (0.0215, 0.0195), m["wood"], line=0.012, sides=16)
    f.tube([L @ V((0.485, 0, 0.0)), L @ V((0.535, 0, 0.0))], (0.030, 0.026), m["wheel"], line=0.011, sides=18)
    f.tube([L @ V((-0.150, 0, 0.052)), L @ V((-0.150, 0, -0.052))], (0.0200, 0.0200), m["wood_low"], line=0.011, sides=16)  # перекладина-рукоять
    f.tube([L @ V((0.060, 0, 0.040)), L @ V((0.660, 0, 0.040))], (0.0185, 0.0185), m["steel"], line=0.012, sides=18)
    f.tube([L @ V((0.640, 0, 0.040)), L @ V((0.700, 0, 0.040))], (0.022, 0.040), m["tin"], line=0.012, sides=22, caps=False)  # воронка на конце
    f.disc(L, (0.688, 0, 0.040), 0.034, 0.006, m["pit"], line=0, sides=20)
    f.tube([L @ V((-0.080, 0, 0.098)), L @ V((0.120, 0, 0.098))], (0.030, 0.030), m["paper"], line=0.012, sides=22)
    for x in (-0.083, 0.123):
        f.disc(L, (x, 0, 0.098), 0.0225, 0.006, m["pit"], line=0, sides=18)
    for x in (-0.040, 0.075):
        f.tube([L @ V((x - 0.012, 0, 0.066)), L @ V((x + 0.014, 0, 0.066))], (0.040, 0.040), m["tape"], line=0.008, squash=1.75, up=up, sides=20, caps=False)
    for x in (0.240, 0.400):
        f.tube([L @ V((x - 0.015, 0, 0.020)), L @ V((x + 0.016, 0, 0.020))], (0.030, 0.030), m["tape"], line=0.008, squash=1.60, up=up, sides=20, caps=False)
    for s in (1, -1):  # прищепка вместо курка
        f.tube([L @ V((-0.095, s * 0.006, -0.040)), L @ V((-0.085, s * 0.012, -0.105))], (0.010, 0.008), m["wood_low"], line=0.007, sides=8)
    rental_tag(f, m, L @ place((0.320, -0.032, -0.010), yaw=-1.45), 0.10, 1.05)
    if puff is not None:
        for k in range(5):
            a = k * 1.9
            grow = 0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.2 + puff * 0.8))
            at = L @ V((0.760 + 0.10 * puff + 0.040 * math.cos(a), 0.052 * math.sin(a) * (1 + puff), 0.050 + 0.10 * puff + 0.040 * math.sin(a * 1.7)))
            size = (0.040 + 0.014 * (k % 3)) * grow
            f.ball(place(at), (0, 0, 0), (size, size, size), m["smoke"], line=0.011, detail=16)


def arms(f, m, C, p):
    turn = C.to_3x3()
    natural = {}
    if p.get("gun"):
        L = p["gun"]
        spin = L.to_3x3()
        natural = {
            -1: {"spot": L @ V((-0.150, 0, 0.0)), "facing": spin @ V((0.62, 0.78, 0.0)), "back": spin @ V((0.55, -0.80, 0.10)), "fingers": CURL},
            1: {"spot": L @ V((0.310, 0, -0.012)), "facing": spin @ V((0.35, -0.90, 0.20)), "back": spin @ V((0.10, -0.20, -1.0)), "fingers": PINCH},
        }
    for side in (1, -1):
        doing = {**natural.get(side, {}), **(p.get("hands") or {}).get(side, {})}
        facing, back = V(doing["facing"]).normalized(), V(doing["back"]).normalized()
        wrist_at = doing.get("at") or doing["spot"] - facing * 0.072 * HAND + back * 0.026 * HAND
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
        elbow, wrist = bent(shoulder, wrist_at, UPPER, FORE, doing.get("pole") or turn @ V((-0.35, side * 0.9, -0.70)))
        high, way = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
        plane = high.cross(way)
        plane = plane.normalized() if plane.length > 1e-3 else turn @ V((0, 1, 0))
        f.ball(place(shoulder), (0, 0, 0), (0.036, 0.036, 0.036), m["bone"], line=0.012, detail=18)
        bone(f, m, shoulder + high * 0.02, elbow - high * 0.026, 0.0180)
        hinge(f, m, elbow, 0.0180, plane)
        for s in (1, -1):
            f.tube([elbow + way * 0.026 + plane * s * 0.014, elbow.lerp(wrist, 0.5) + plane * s * 0.022, wrist - way * 0.010 + plane * s * 0.014], (0.0145, 0.0105, 0.0150), m["bone"], line=0.010, sides=12)
        f.ball(place(wrist), (0, 0, 0), (0.026, 0.026, 0.026), m["bone"], line=0.010, detail=14)
        bony(f, m, wrist + way * 0.012, facing, back, HAND, side > 0, doing.get("fingers", CURL), doing.get("thumb", 0.8), doing.get("spread", 0.06))
        if side < 0:  # манжета — всё, что осталось от рубашки
            rows = limb_rows([elbow.lerp(wrist, 0.52), wrist - way * 0.014], (0.050, 0.060))
            shell(f, rows, 0.0, len(rows) - 1.0, 0.0, m["scarf"], steps=5, sides=30, line=0.012, caps=False)


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    swing = p.get("swing", (0.0, 0.0))
    rows = chest_rows(H, C)
    stand(f, m, H, p)
    legs(f, m, H, p)
    torso(f, m, H, C, rows, swing, p.get("spine"))
    if not p.get("spine"):  # шея — пружина: от удара череп подскакивает
        low, high = C @ V((-0.012, 0, 0.185)), D @ V((-0.010, 0, -0.040))
        if (high - low).length > 0.03:
            coil(f, low, high, 0.024, max(2, round((high - low).length / 0.030)), 0.0065, m["steel"])
    belt(f, m, H, swing)
    arms(f, m, C, p)
    if p.get("gun"):
        crutch(f, m, p["gun"], p.get("puff"))
    skull(f, m, D, p)
    hat(f, m, D, p)


def portrait():
    """Прикатился, вежливо приподнял шляпу, а ружьё уже наготове."""
    H = place((0.0, 0.0, 0.955), pitch=0.04, roll=0.05, yaw=-0.04)
    C = H @ place((0.010, 0, 0.340), pitch=0.08, roll=-0.10, yaw=0.10)
    D = C @ place((0.000, 0, 0.235), pitch=0.02, roll=0.14, yaw=-0.18)
    lifted = D @ place((0.010, 0.120, 0.440), pitch=-0.20, roll=-0.42)
    return {
        "H": H, "C": C, "D": D, "feet": [(1, V((0.14, 0.17, 0.150)), 0.25, 0.30), (-1, V((-0.16, -0.17, 0.125)), 0.30, -0.35)], "gun": place((0.260, -0.300, 1.130), pitch=-0.10, yaw=0.10),
        "hat": lifted, "jaw": 0.45, "look": (-0.1, 0.0),
        "hands": {1: {"at": lifted @ V((0.050, 0.425, 0.085)), "facing": lifted.to_3x3() @ V((-0.10, -0.95, -0.10)), "back": lifted.to_3x3() @ V((0.10, -0.10, 1.0)), "fingers": TIPS, "thumb": 1.0, "pole": V((-0.2, 1.0, -0.4))}},
    }


CAST = {"gunslinger": (build, portrait)}
