"""Ракетчик («Боевик», крыша): летает на двух огнетушителях. Лётный комбинезон, кожаный шлем с ушами, детские очки для плавания,
шарф на проволоке, чтобы всегда развевался, крылья из картонной коробки и бирка проката.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, голова; feet — [(сторона, система стопы)]; hands — {сторона: {at, pole, facing,
back}}; jet — сила струи из огнетушителей (0 — молчат), phase — миг её дрожания 0–1; grin — улыбка (0 — сжал зубы); spread —
насколько раскрыты крылья; foam — клубы пены на полу: [(место, размер)].
"""

import math

from foe_kit import common, rental_tag
from foe_stuntman import feet_at, mitt, shoe
from guard import shape
from hero_kit import CANVAS, COTTON, PLAIN, RUBBER, SKIN, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.390, 0.375, 0.285, 0.275
SHOULDER = V((0.000, 0.215, 0.120))


def paints():
    return {
        **common(),
        "suit": flat("RktSuit", "#7c756f", CANVAS), "suit_low": flat("RktSuitLow", "#565164", CANVAS), "stripe": flat("RktStripe", "#5c6a8c", COTTON), "pad": flat("RktPad", "#5a4250", RUBBER),
        "fur": flat("RktFur", "#cdbfa9", COTTON), "leather": flat("RktLeather", "#70493f", RUBBER), "leather_low": flat("RktLeatherLow", "#4c3138", RUBBER), "skin": flat("RktSkin", "#c68e74", SKIN), "skin_low": flat("RktSkinLow", "#a4685a", SKIN),
        "lens": flat("RktLens", "#6fa0b4", RUBBER), "shine": flat("RktShine", "#dcecf0"), "frame": flat("RktFrame", "#c98038", RUBBER), "scarf": flat("RktScarf", "#a8505c", COTTON), "mitt": flat("RktMitt", "#4c3138", RUBBER), "cuff": flat("RktCuff", "#cdbfa9", COTTON),
        "shoe": flat("RktShoe", "#4a3a44", RUBBER), "sole": flat("RktSole", "#2c2636", RUBBER), "tank": flat("RktTank", "#b0443c", RUBBER), "tank_low": flat("RktTankLow", "#7e2e3a", RUBBER), "steel": flat("RktSteel", "#9a9eb4", RUBBER), "label": flat("RktLabel", "#d8d0c4", PLAIN), "hose": flat("RktHose", "#262234", RUBBER),
        "card": flat("RktCard", "#b08a62", CANVAS), "card_low": flat("RktCardLow", "#86643f", CANVAS), "tape": flat("RktTape", "#a8a4b0", RUBBER), "foam": flat("RktFoam", "#dfe4ee", COTTON), "foam_low": flat("RktFoamLow", "#b4bcd4", COTTON),
    }


def head(f, m, D, p):
    """Кожаный шлем с отстёгнутыми ушами, очки для плавания, нос картошкой и щербатая улыбка."""
    grin = p.get("grin", 0.8)
    f.ball(D, (-0.014, 0, 0.176), (0.168, 0.160, 0.164), m["leather"], detail=36)
    f.ball(D, (0.050, 0, 0.114), (0.130, 0.128, 0.138), m["skin"], detail=32)
    f.ball(D, (0.072, 0, 0.018), (0.092, 0.096, 0.062), m["skin"])  # тяжёлый подбородок
    f.ball(D, (0.150, 0, 0.006), (0.016, 0.020, 0.014), m["skin_low"], line=0, detail=14)
    edge = [D @ V((0.070 + 0.046 * math.sin(q), 0.146 * math.cos(q), 0.168 + 0.098 * math.sin(q))) for q in [math.radians(-14 + 208 * i / 14) for i in range(15)]]
    f.tube(edge, (0.022, 0.022), m["fur"], line=0.010, per=2, sides=12)
    f.tube([D @ V((-0.170, 0, 0.130)), D @ V((-0.130, 0, 0.286)), D @ V((-0.010, 0, 0.334)), D @ V((0.090, 0, 0.288))], (0.014, 0.014), m["leather_low"], line=0, sides=10)  # шов
    for side in (1, -1):  # уши болтаются
        sway = 0.030 * math.sin(math.tau * p.get("phase", 0.0) + side)
        f.tube([D @ V((0.000, side * 0.150, 0.150)), D @ V((-0.004, side * 0.172, 0.070)), D @ V((-0.016 + sway, side * 0.184, -0.020))], (0.056, 0.060, 0.040), m["leather"], squash=0.42, up=D.to_3x3() @ V((0, side, 0.1)), line=0.012)
        f.tube([D @ V((-0.016 + sway, side * 0.188, -0.030)), D @ V((-0.012 + sway * 2, side * 0.186, -0.090))], (0.010, 0.008), m["leather_low"], line=0.006, sides=8)
        f.ball(D, (-0.002, side * 0.184, 0.100), (0.016, 0.010, 0.016), m["steel"], line=0, detail=12)
    f.tube([D @ V((-0.060, -0.165, 0.190)), D @ V((0.100, -0.136, 0.166)), D @ V((0.166, -0.050, 0.158)), D @ V((0.176, 0, 0.154)), D @ V((0.166, 0.050, 0.158)), D @ V((0.100, 0.136, 0.166)), D @ V((-0.060, 0.165, 0.190))], (0.014, 0.014, 0.012, 0.012, 0.012, 0.014, 0.014), m["frame"], line=0.009, sides=10)
    for side in (1, -1):
        glass = D @ place((0.172, side * 0.062, 0.160), yaw=side * 0.42)
        f.ball(glass, (0, 0, 0), (0.030, 0.056, 0.048), m["frame"], line=0.011, detail=24)
        f.ball(glass, (0.016, 0, 0), (0.024, 0.042, 0.035), m["lens"], line=0, detail=22)
        f.ball(glass, (0.037, 0.012, 0.012), (0.006, 0.014, 0.009), m["shine"], line=0, detail=12)
    f.ball(D, (0.196, 0, 0.100), (0.046, 0.042, 0.038), m["skin_low"], line=0.011)
    wide = 0.050 + 0.036 * grin
    lips = [D @ V((0.168 - 1.7 * y * y, y, 0.044 + 3.4 * grin * y * y - 0.004)) for y in [wide * (i / 4 - 1) for i in range(9)]]
    f.tube(lips, (0.012, 0.022, 0.027, 0.022, 0.012), m["dark"], line=0.006, per=2, squash=0.9)
    ahead = D.to_3x3() @ V((0.010, 0, 0.002))
    f.tube([q + ahead for q in lips[:5]], (0.007, 0.015, 0.018, 0.018), m["white"], line=0, per=2, squash=0.9)  # зуба не хватает
    f.tube([q + ahead for q in lips[6:]], (0.016, 0.012, 0.006), m["white"], line=0, per=2, squash=0.9)
    f.tube([D @ V((0.140, 0.092, 0.092)), D @ V((0.126, 0.116, 0.060))], (0.017, 0.017), m["fur"], line=0.006, squash=0.3, up=D.to_3x3() @ V((1, 0.7, 0)), sides=10)  # пластырь


def suit(f, m, H, C):
    rows = [
        (H, 0.000, 0, -0.130, 0.126, 0.158), (H, 0.000, 0, -0.030, 0.146, 0.178), (H, 0.004, 0, 0.080, 0.138, 0.164),
        (C, 0.006, 0, -0.100, 0.146, 0.172), (C, 0.010, 0, 0.000, 0.168, 0.204), (C, 0.002, 0, 0.100, 0.158, 0.212), (C, -0.004, 0, 0.170, 0.112, 0.160), (C, 0.000, 0, 0.215, 0.082, 0.096),
    ]
    f.loft(rows, m["suit"])
    f.tube([H @ V((0.004 + 0.150 * math.cos(a), 0.180 * math.sin(a), -0.040)) for a in [math.tau * k / 24 for k in range(25)]], (0.030, 0.030), m["leather_low"], line=0.010, per=2, squash=0.5, up=H.to_3x3() @ V((1, 0, 0)), caps=False)
    f.box(H, (0.156, 0, -0.040), (0.024, 0.070, 0.058), m["steel"], line=0.010, bevel=0.010)
    f.tube([C @ V((0.090, 0, 0.170)), C @ V((0.170, 0, 0.080)), C @ V((0.176, 0, -0.030)), H @ V((0.146, 0, 0.060))], (0.012, 0.012), m["suit_low"], line=0.006, sides=10)
    for side in (1, -1):  # лямки ранца
        f.tube([C @ V((-0.140, side * 0.100, 0.130)), C @ V((0.000, side * 0.126, 0.194)), C @ V((0.142, side * 0.108, 0.090)), C @ V((0.158, side * 0.090, -0.060)), H @ V((0.140, side * 0.080, 0.000))], (0.024,) * 5, m["pad"], line=0.009, squash=0.35, up=C.to_3x3() @ V((1, 0, 0.5)))
    f.tube([C @ V((0.172, -0.100, 0.020)), C @ V((0.186, 0, 0.020)), C @ V((0.172, 0.100, 0.020))], (0.020, 0.020), m["pad"], line=0.009, squash=0.4, up=C.to_3x3() @ V((1, 0, 0)))
    f.disc(C @ place((0.186, 0, 0.022)), (0, 0, 0), 0.040, 0.026, m["steel"], line=0.010, sides=22)  # манометр
    f.disc(C @ place((0.202, 0, 0.022)), (0, 0, 0), 0.030, 0.006, m["label"], line=0, sides=20)
    f.tube([C @ V((0.210, 0.004, 0.018)), C @ V((0.210, -0.014, 0.036))], (0.005, 0.003), m["tank"], line=0, sides=8)
    for k in range(13):  # меховой воротник
        a = math.tau * k / 13
        f.ball(C, (0.006 + 0.104 * math.cos(a), 0.124 * math.sin(a), 0.196 + 0.008 * math.sin(a * 3)), (0.046, 0.046, 0.042), m["fur"], line=0.011, detail=16)


def pack(f, m, C, p):
    """Ранец: доска, два огнетушителя соплами вниз, картонные крылья на скотче."""
    jet, phase, spread = p.get("jet", 0.0), p.get("phase", 0.0), p.get("spread", 0.5)
    f.box(C, (-0.168, 0, 0.040), (0.030, 0.260, 0.300), m["card_low"], line=0.012, bevel=0.010)
    down = []
    for side in (1, -1):
        y = side * 0.094
        f.tube([C @ V((-0.262, y, 0.210)), C @ V((-0.262, y, 0.170)), C @ V((-0.262, y, -0.110)), C @ V((-0.262, y, -0.150))], (0.050, 0.083, 0.083, 0.058), m["tank"], sides=24)
        f.tube([C @ V((-0.262, y, -0.030)), C @ V((-0.262, y, 0.066))], (0.0855, 0.0855), m["label"], line=0.006, sides=24)
        shape(f, C @ place((-0.350, y, 0.018), yaw=math.pi), [(0.0, 0.034), (0.030, -0.022), (-0.030, -0.022)], 0.006, m["frame"], line=0.005)
        f.tube([C @ V((-0.262, y, 0.205)), C @ V((-0.262, y, 0.250))], (0.026, 0.022), m["steel"], line=0.010, sides=14)
        f.tube([C @ V((-0.300, y, 0.262)), C @ V((-0.200, y * 0.9, 0.276))], (0.014, 0.012), m["hose"], line=0.008, sides=10)
        f.tube([C @ V((-0.250, y, 0.240)), C @ V((-0.190, side * 0.190, 0.190)), C @ V((-0.220, side * 0.205, 0.020)), C @ V((-0.262, y * 1.05, -0.170))], (0.014, 0.015, 0.015, 0.018), m["hose"], line=0.008, sides=12)
        root, way = C @ V((-0.262, y, -0.150)), (C.to_3x3() @ V((-0.20, side * 0.10, -1.0))).normalized()
        f.tube([root, root + way * 0.050, root + way * 0.105], (0.030, 0.034, 0.056), m["hose"], line=0.011, sides=18)
        down.append((root + way * 0.105, way))
        # Крыло: картон со сгибами, край заклеен скотчем.
        span, lift = 0.26 + 0.12 * spread, 0.16 * spread
        tip = [(0.0, 0.090), (span * 0.62, 0.130 + lift), (span, 0.060 + lift), (span * 0.92, -0.030 + lift * 0.6), (span * 0.66, 0.000 + lift * 0.4), (span * 0.52, -0.076 + lift * 0.3), (span * 0.26, -0.036), (0.0, -0.110)]
        wing = C @ place((-0.196, side * 0.120, 0.070), yaw=side * (0.34 - 0.16 * spread))
        shape(f, wing, [(side * a, b) for a, b in tip], 0.018, m["card"], line=0.012)
        for a, b, c, d in ((0.05, 0.085, span * 0.60, 0.118 + lift), (0.05, -0.080, span * 0.46, -0.050 + lift * 0.3)):
            f.tube([wing @ V((-0.012, side * a, b)), wing @ V((-0.012, side * c, d))], (0.012, 0.012), m["tape"], line=0, squash=0.5, sides=8)
            f.tube([wing @ V((0.012, side * a, b)), wing @ V((0.012, side * c, d))], (0.012, 0.012), m["tape"], line=0, squash=0.5, sides=8)
    if jet > 0.02:
        for n, (root, way) in enumerate(down):
            plume(f, m, root, way, jet, phase + n * 0.37)


def plume(f, m, root, way, jet, phase):
    """Струя пены: узкая у сопла, дальше клубится."""
    side = way.cross(V((0.3, 1, 0.1))).normalized()
    other = way.cross(side)
    long = 0.62 * jet
    wave = [0.020 * k * math.sin(math.tau * (phase + k * 0.28)) for k in range(5)]
    spots = [root + way * (long * k / 4) + side * wave[k] * 1.4 for k in range(5)]
    f.tube(spots, [0.030 + 0.030 * k * (0.5 + 0.5 * jet) for k in range(5)], m["foam"], line=0.013, sides=16)
    f.tube([q - way * 0.004 + other * 0.012 for q in spots[:4]], (0.022, 0.030, 0.026, 0.008), m["foam_low"], line=0, sides=12)
    for k in range(5):
        a = math.tau * (phase * 1.3 + k / 5)
        r = (0.050 + 0.018 * math.sin(a * 2)) * (0.5 + 0.6 * jet)
        at = root + way * (long * (0.72 + 0.34 * ((k * 0.37 + phase) % 1.0))) + (side * math.cos(a) + other * math.sin(a)) * 0.080 * jet
        f.ball(place(at), (0, 0, 0), (r, r, r), m["foam"], line=0.012, detail=16)


def scarf(f, m, C, p):
    """Шарф на проволоке: всегда развевается назад, даже когда хозяин стоит."""
    f.tube([C @ V((0.006 + 0.098 * math.cos(a), 0.112 * math.sin(a), 0.236)) for a in [math.tau * k / 18 for k in range(19)]], (0.036, 0.036), m["scarf"], line=0.011, per=2, squash=0.8, caps=False)
    phase = p.get("phase", 0.0)
    wind = V(p.get("wind", (-1.0, 0.0, 0.25))).normalized()
    up = V((0, 0, 1)) if abs(wind.z) < 0.9 else V((1, 0, 0))
    for side, long in ((1, 0.46), (-1, 0.36)):
        root = C @ V((-0.080, side * 0.070, 0.244))
        spots = []
        for k in range(6):
            t = k / 5
            spots.append(root + wind * (long * t) + up * (0.050 * t * math.sin(math.tau * (phase + t * 0.9 + side * 0.13)) + 0.05 * t) + wind.cross(up).normalized() * side * 0.070 * t)
        f.tube(spots, (0.026, 0.036, 0.042, 0.046, 0.048, 0.050), m["scarf"], line=0.011, squash=0.30, up=up, sides=14)
        f.tube([spots[4].lerp(spots[5], 0.20), spots[4].lerp(spots[5], 0.62)], (0.0505, 0.0515), m["fur"], line=0, squash=0.32, up=up, sides=14)


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    turn = H.to_3x3()
    for side, a in p["feet"]:
        hip = H @ V((0.0, side * 0.086, -0.090))
        knee, ankle = bent(hip, a @ V((0, 0, 0)), THIGH, SHIN, turn @ V((1, side * 0.28, 0.0)))
        f.tube([hip, hip.lerp(knee, 0.5), knee, knee.lerp(ankle, 0.5), ankle], (0.112, 0.106, 0.088, 0.088, 0.072), m["suit"])
        out = (turn @ V((0, side, 0))).normalized()
        f.tube([hip.lerp(knee, 0.15) + out * 0.098, hip.lerp(knee, 0.6) + out * 0.090, knee + out * 0.078, knee.lerp(ankle, 0.5) + out * 0.072], (0.020, 0.020, 0.018, 0.014), m["stripe"], line=0, squash=0.5, up=turn @ V((1, 0, 0)))
        pocket = hip.lerp(knee, 0.62) + out * 0.098
        f.box(place(pocket), (0, 0, 0), (0.090, 0.030, 0.100), m["suit_low"], line=0.009, bevel=0.010)
        f.tube([knee.lerp(ankle, 0.50), knee.lerp(ankle, 0.58), ankle], (0.092, 0.096, 0.076), m["shoe"], sides=22)
        f.tube([knee.lerp(ankle, 0.46), knee.lerp(ankle, 0.58)], (0.100, 0.100), m["fur"], line=0.011, sides=22)
        shoe(f, m, a)
    suit(f, m, H, C)
    pack(f, m, C, p)
    f.tube([C @ V((0.010, 0, 0.180)), D @ V((0.010, 0, 0.060))], (0.076, 0.070), m["skin_low"])
    scarf(f, m, C, p)
    for side in (1, -1):
        doing = p["hands"][side]
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
        elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
        f.ball(place(shoulder), (0, 0, 0), (0.094, 0.094, 0.090), m["suit"])
        f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.55), wrist], (0.090, 0.080, 0.074, 0.070, 0.058), m["suit"])
        f.tube([shoulder.lerp(elbow, 0.34), shoulder.lerp(elbow, 0.50)], (0.0885, 0.0845), m["stripe"], line=0.006, sides=22)
        mitt(f, m, wrist, doing["facing"], doing["back"], side > 0, p.get("thumb", 0.3))
    head(f, m, D, p)
    rental_tag(f, m, H @ place((0.168, -0.095, -0.060)), 0.2, 0.95)
    for spot, size in p.get("foam", ()):
        f.ball(place(spot), (0, 0, 0), (size, size, size * 0.8), m["foam"], line=0.014, detail=22)


def portrait():
    """Стоит подбоченясь, дёргает рычаг на груди: сейчас полетит."""
    H = place((-0.02, 0.0, 0.800), pitch=0.04, yaw=-0.10)
    C = H @ place((0.010, 0, 0.240), pitch=0.02, roll=0.03, yaw=-0.06)
    D = C @ place((0.020, 0, 0.215), pitch=-0.10, roll=-0.08, yaw=0.16)
    turn = C.to_3x3()
    return {
        "H": H, "C": C, "D": D, "feet": feet_at(((0.10, 0.150, 0.0, 0.0), (-0.08, -0.160, 0.0, 0.0))), "grin": 1.0, "phase": 0.2, "jet": 0.35, "spread": 0.9, "thumb": 0.3,
        "hands": {1: {"at": C @ V((0.02, 0.33, -0.20)), "pole": turn @ V((-0.5, 1, 0.1)), "facing": turn @ V((0.5, -0.8, -0.3)), "back": turn @ V((0.2, 1, 0))}, -1: {"at": C @ V((0.30, -0.14, 0.00)), "pole": turn @ V((-0.3, -0.9, -0.5)), "facing": turn @ V((-0.2, 0.95, 0.15)), "back": turn @ V((1.0, 0.2, 0.2))}},
    }


CAST = {"rocketeer": (build, portrait)}
