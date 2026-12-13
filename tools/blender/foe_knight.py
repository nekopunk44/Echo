"""Рыцарь («Ужасы», замок): пустые доспехи, которые заводят ключом, как игрушку. Ключ торчит из спины и крутится, вместо
глаз две лампочки от карманного фонаря, меч обёрнут фольгой, плюмаж — метёлка для пыли, а на ногах кеды: сапог не нашлось.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, шея; feet — [(сторона, щиколотка, наклон, разворот)]; sword — система меча (z — от
рукояти к острию, y — плоскость клинка); hands — где запястья; key — поворот ключа; eyes — насколько горят лампочки (0 — погасли);
visor — на сколько откинуто забрало; plume — куда отстала метёлка (вперёд, вбок); apart — {имя части: сдвиг-система}: рассыпался.
"""

import math

import mathutils
from foe_kit import FIST, common, paw, rental_tag
from hero_kit import COTTON, PLAIN, RUBBER, SATIN, STEEL, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.355, 0.350, 0.265, 0.255
SHOULDER = V((-0.010, 0.290, 0.145))
GRIP = 1.22  # во сколько раз рукавица больше кисти
SOLE = 0.108  # щиколотка над полом


def paints():
    return {
        **common(),
        "steel": flat("KniSteel", "#5d6590", RUBBER), "steel_low": flat("KniSteelLow", "#3d4270", RUBBER), "mail": flat("KniMail", "#2e2b4c", COTTON), "rust": flat("KniRust", "#7a4c44", PLAIN), "gold": flat("KniGold", "#94713c", RUBBER),
        "foil": flat("KniFoil", "#9aa3c6", STEEL), "foil_low": flat("KniFoilLow", "#6d74a0", STEEL), "card": flat("KniCard", "#a07c52", COTTON), "grip": flat("KniGrip", "#4a2c3c", RUBBER),
        "plume": flat("KniPlume", "#8c2f58", SATIN), "plume_low": flat("KniPlumeLow", "#561a3c", SATIN), "wood": flat("KniWood", "#8a6242", COTTON), "bulb": flat("KniBulb", "#ffd66a"), "hot": flat("KniHot", "#fff6d8"), "dull": flat("KniDull", "#4a4038", RUBBER),
        "shoe": flat("KniShoe", "#96304a", COTTON), "tape": flat("KniTape", "#b8b09c", COTTON),
    }


def sneaker(f, m, foot, pitch, yaw, move):
    """Кед: красная ткань, белый носок и борт."""
    a = move @ place(foot, pitch=pitch, yaw=yaw)
    f.tube([a @ V((-0.004, 0, 0.022)), a @ V((0, 0, 0.0)), a @ V((-0.010, 0, -0.035))], (0.060, 0.062, 0.064), m["shoe"])
    f.tube([a @ V((-0.040, 0, -0.045)), a @ V((0.060, 0, -0.045)), a @ V((0.158, 0, -0.052))], (0.063, 0.066, 0.054), m["shoe"], squash=0.82)
    f.ball(a, (0.176, 0, -0.062), (0.055, 0.062, 0.040), m["white"], line=0.010)
    f.outsole(a @ place((0.062, 0, 0)), [(-0.107, 0.004), (-0.086, 0.007), (-0.076, 0.003)], m["white"], length=0.170, width=0.070)
    for i in range(3):
        x, z = 0.052 + i * 0.026, 0.012 - i * 0.016
        f.tube([a @ V((x, -0.034, z - 0.012)), a @ V((x + 0.012, 0, z)), a @ V((x, 0.034, z - 0.012))], (0.007, 0.008, 0.007), m["white"], line=0.004, sides=8)


def helm(f, m, D, p):
    """Горшковый шлем: прорезь крестом, в ней лампочки; сверху метёлка."""
    D = D @ mathutils.Matrix.Scale(1.20, 4)
    f.loft([(D, 0.010, 0, 0.005, 0.135, 0.125, 2.3), (D, 0.014, 0, 0.060, 0.148, 0.132, 2.3), (D, 0.010, 0, 0.190, 0.150, 0.136, 2.3), (D, 0.004, 0, 0.300, 0.140, 0.128, 2.3), (D, 0.000, 0, 0.345, 0.104, 0.096, 2.3)], m["steel"], sides=56)
    f.loft([(D, 0.014, 0, 0.000, 0.146, 0.138, 2.3), (D, 0.014, 0, 0.032, 0.154, 0.140, 2.3)], m["gold"], line=0.010)
    f.loft([(D, 0.006, 0, 0.286, 0.150, 0.137, 2.3), (D, 0.005, 0, 0.308, 0.147, 0.134, 2.3)], m["gold"], line=0.008)
    face = D @ place((0.158, 0, 0.205), pitch=-0.02)
    f.box(face, (-0.012, 0, 0), (0.030, 0.200, 0.052), m["dark"], line=0.009, bevel=0.008)
    f.box(face, (0.002, 0, 0.0), (0.014, 0.024, 0.230), m["gold"], line=0.008, bevel=0.004)
    f.box(face, (0.002, 0, 0.040), (0.014, 0.216, 0.018), m["gold"], line=0.008, bevel=0.004)
    for side in (-1, 1):
        lit = p.get("eyes", 1.0)
        f.ball(face, (0.006, side * 0.054, -0.004), (0.016, 0.026, 0.026), m["bulb" if lit > 0.35 else "dull"], line=0.006, detail=16)
        if lit > 0.35:
            f.ball(face, (0.018, side * 0.054, 0.000), (0.008, 0.012 * lit, 0.012 * lit), m["hot"], line=0, detail=12)
        for i in range(3):  # дырочки для дыхания, которого нет
            for k in range(2):
                f.ball(D, (0.157 - 0.006 * k, side * (0.044 + 0.028 * k), 0.122 - 0.030 * i), (0.006, 0.0075, 0.0075), m["dark"], line=0, detail=8)
    for a, high, low in ((-1.25, 0.286, 0.205), (-1.05, 0.286, 0.245), (1.35, 0.286, 0.190), (2.6, 0.286, 0.215)):  # потёки ржавчины из-под обруча
        spot = lambda z: D @ V((0.010 + 0.152 * math.cos(a), 0.138 * math.sin(a), z))  # noqa: E731, B023
        f.tube([spot(high), spot((high + low) / 2), spot(low)], (0.011, 0.008, 0.004), m["rust"], line=0, squash=0.5, up=D.to_3x3() @ V((math.cos(a), math.sin(a), 0)))
    f.crease([D @ V((0.090, 0.118, 0.100)), D @ V((0.060, 0.130, 0.130)), D @ V((0.020, 0.138, 0.120))], 0.007)  # вмятина
    back, side = p.get("plume", (0.0, 0.0))
    f.tube([D @ V((-0.010, 0, 0.330)), D @ V((-0.026, 0, 0.425))], (0.016, 0.016), m["wood"], line=0.009)
    f.disc(D @ place((-0.020, 0, 0.392), pitch=math.pi / 2), (0, 0, 0), 0.026, 0.016, m["gold"], line=0.007, sides=16)
    for k, (fan, tall, drop) in enumerate(((0.00, 0.25, 0.20), (0.55, 0.21, 0.17), (-0.55, 0.21, 0.17), (1.15, 0.15, 0.15), (-1.15, 0.15, 0.15), (0.28, 0.27, 0.24), (-0.28, 0.27, 0.24))):
        root = V((-0.028, 0, 0.420))
        top = root + V((-0.050 + back * 0.5, math.sin(fan) * 0.13 + side * 0.5, tall * math.cos(fan * 0.7) * 0.62))
        tip = root + V((-0.190 + back, math.sin(fan) * 0.21 + side, tall * 0.55 - drop * 0.55))
        f.tube([D @ root, D @ top, D @ tip], (0.022, 0.046, 0.010), m["plume" if k % 2 == 0 else "plume_low"], line=0.011, squash=0.55, up=D.to_3x3() @ V((-0.3, 0, 1)))


def chest(f, m, C, p):
    """Кираса с ребром, наплечные ремни, на спине ключ."""
    f.loft([(C, 0.004, 0, -0.165, 0.120, 0.150, 2.2), (C, 0.012, 0, -0.080, 0.150, 0.178, 2.2), (C, 0.020, 0, 0.040, 0.190, 0.228, 2.2), (C, 0.006, 0, 0.140, 0.168, 0.236, 2.2), (C, -0.004, 0, 0.215, 0.110, 0.150, 2.2), (C, -0.004, 0, 0.245, 0.078, 0.090, 2.2)], m["steel"], sides=60)
    f.loft([(C, 0.004, 0, -0.176, 0.130, 0.160, 2.2), (C, 0.006, 0, -0.146, 0.134, 0.164, 2.2)], m["gold"], line=0.010)
    f.tube([C @ V((0.120, 0, -0.140)), C @ V((0.176, 0, -0.060)), C @ V((0.204, 0, 0.040)), C @ V((0.168, 0, 0.140)), C @ V((0.110, 0, 0.205))], (0.007, 0.011, 0.012, 0.010, 0.006), m["steel_low"], line=0.007, squash=0.7, up=C.to_3x3() @ V((1, 0, 0)))
    for side in (-1, 1):
        for x, z in ((0.150, 0.118), (0.168, 0.030), (0.142, -0.060)):
            f.ball(C, (x, side * 0.110, z), (0.008, 0.010, 0.010), m["gold"], line=0.005, detail=10)
    for x, y, z, long in ((0.176, 0.110, 0.020, 0.080), (0.160, -0.110, 0.108, 0.060), (0.150, -0.110, -0.070, 0.050), (-0.150, 0.110, 0.030, 0.090), (-0.140, -0.060, -0.060, 0.060)):
        f.tube([C @ V((x, y, z)), C @ V((x * 1.01, y, z - long * 0.5)), C @ V((x * 0.97, y * 0.98, z - long))], (0.012, 0.010, 0.004), m["rust"], line=0, squash=0.45, up=C.to_3x3() @ V((1, 0, 0)))
    f.loft([(C, 0.000, 0, 0.232, 0.108, 0.112), (C, 0.004, 0, 0.268, 0.098, 0.102), (C, 0.004, 0, 0.300, 0.086, 0.090)], m["steel_low"], line=0.012)
    # Заводной ключ: вал, два уха бабочкой.
    hub = C @ place((-0.168, 0, 0.050), roll=p.get("key", 0.0)) @ mathutils.Matrix.Scale(1.55, 4)
    f.disc(hub, (0.006, 0, 0), 0.050, 0.020, m["steel_low"], line=0.010, sides=24)
    f.tube([hub @ V((0.0, 0, 0)), hub @ V((-0.110, 0, 0))], (0.018, 0.018), m["gold"], line=0.010)
    for side in (-1, 1):
        loop = [hub @ V((-0.122, side * (0.078 - 0.058 * math.cos(t)), 0.060 * math.sin(t))) for t in [math.tau * i / 14 for i in range(15)]]
        f.tube(loop, (0.017, 0.017), m["gold"], line=0.011, caps=False, per=3, squash=0.8, up=hub.to_3x3() @ V((1, 0, 0)))
    f.ball(hub, (-0.122, 0, 0), (0.022, 0.030, 0.024), m["gold"], line=0.009, detail=14)
    f.box(C, (-0.152, -0.112, 0.140), (0.014, 0.110, 0.040), m["tape"], turn=(0.3, 0, -0.5), line=0.008, bevel=0.003)


def skirt(f, m, H):
    """Юбка из трёх подвижных полос."""
    f.loft([(H, 0, 0, -0.110, 0.100, 0.130), (H, 0, 0, 0.080, 0.100, 0.128)], m["mail"])
    for z, rx, ry, mat in ((-0.090, 0.158, 0.192, "steel_low"), (-0.030, 0.146, 0.178, "steel"), (0.030, 0.134, 0.164, "steel_low")):
        f.loft([(H, 0.004, 0, z - 0.040, rx, ry, 2.2), (H, 0.004, 0, z + 0.040, rx - 0.016, ry - 0.018, 2.2)], m[mat], line=0.012)
    f.ball(H, (0.142, 0, 0.040), (0.016, 0.030, 0.026), m["gold"], line=0.008, detail=14)


def blade(f, m, S):
    """Двуручный меч из картона в фольге: кончик замят, фольга на ребре порвалась."""
    f.tube([S @ V((0, 0, -0.170)), S @ V((0, 0, 0.060))], (0.021, 0.021), m["grip"], line=0.010)
    for z in (-0.130, -0.080, -0.030, 0.020):
        f.tube([S @ V((0, 0, z)), S @ V((0, 0, z + 0.012))], (0.0235, 0.0235), m["dark"], line=0, sides=14)
    f.ball(S, (0, 0, -0.195), (0.034, 0.034, 0.034), m["gold"], line=0.010, detail=18)
    f.box(S, (0, 0, 0.078), (0.040, 0.300, 0.040), m["gold"], line=0.011, bevel=0.012)
    for side in (-1, 1):
        f.ball(S, (0, side * 0.156, 0.078), (0.027, 0.027, 0.027), m["gold"], line=0.009, detail=14)
    rows = [(0.090, 0.050, 0.0), (0.400, 0.052, 0.004), (0.720, 0.048, -0.004), (0.900, 0.042, 0.004), (0.985, 0.028, 0.026), (1.030, 0.010, 0.060)]
    f.loft([(S @ place((lean, 0, 0)), 0, 0, z, 0.013, wide, 1.5) for z, wide, lean in rows], m["foil"], line=0.013, sides=28)
    f.box(S, (0.0, 0.0, 0.48), (0.030, 0.012, 0.74), m["foil_low"], line=0, bevel=0.003)
    for z, a in ((0.24, 0.5), (0.37, -0.4), (0.56, 0.6), (0.70, -0.5), (0.83, 0.4)):  # фольга мятая
        for x in (-0.0165, 0.0165):
            f.crease([S @ V((x, -0.044, z - 0.02 * a)), S @ V((x, 0.0, z + 0.02 * a)), S @ V((x, 0.040, z - 0.035 * a))], 0.0045)
    f.ball(S, (0.0, 0.046, 0.640), (0.017, 0.016, 0.050), m["card"], line=0.007, detail=14)


def build(f, p):
    m = paints()
    apart = p.get("apart") or {}
    still = mathutils.Matrix.Identity(4)
    gone = lambda name: apart.get(name, still)  # noqa: E731
    H, C, D = p["H"], p["C"], p["D"]
    whole = not apart
    if whole:  # кольчуга между частями
        f.loft([(H, 0, 0, 0.050, 0.096, 0.118), (C, 0, 0, -0.150, 0.096, 0.118)], m["mail"])
        f.tube([C @ V((0, 0, 0.240)), D @ V((0, 0, 0.060))], (0.076, 0.072), m["mail"])
    skirt(f, m, gone("skirt") @ H)
    chest(f, m, gone("chest") @ C, p)
    helm(f, m, gone("helm") @ D, p)
    turn = H.to_3x3()
    for side, foot, pitch, yaw in p["feet"]:
        name = "l" if side > 0 else "r"
        hip = H @ V((0.0, side * 0.094, -0.060))
        knee, ankle = bent(hip, foot, THIGH, SHIN, turn @ V((1, side * 0.10, 0.0)))
        leg = (knee - ankle).normalized()
        up, low = gone("thigh_" + name), gone("shin_" + name)
        if whole:
            f.tube([hip, knee, ankle], (0.068, 0.056, 0.050), m["mail"], per=4)
        f.tube([up @ hip.lerp(knee, 0.10), up @ hip.lerp(knee, 0.50), up @ hip.lerp(knee, 0.88)], (0.092, 0.090, 0.074), m["steel"], per=6)
        f.tube([low @ knee.lerp(ankle, 0.14), low @ knee.lerp(ankle, 0.42), low @ knee.lerp(ankle, 0.86)], (0.074, 0.084, 0.068), m["steel"], per=6)
        f.tube([low @ knee.lerp(ankle, 0.84), low @ knee.lerp(ankle, 0.90)], (0.076, 0.078), m["gold"], line=0.009)
        cap = low @ place(knee + turn @ V((0.030, 0, 0)))
        f.ball(cap, (0, 0, 0), (0.074, 0.072, 0.080), m["steel_low"], line=0.013)
        f.ball(cap, (0.062, 0, 0), (0.018, 0.018, 0.018), m["gold"], line=0.007, detail=12)
        sneaker(f, m, foot, pitch, yaw, gone("shoe_" + name))
    S = p["sword"]
    for side in (1, -1):
        name = "l" if side > 0 else "r"
        doing = p["hands"][side]
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
        elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
        up, low = gone("arm_" + name), gone("fore_" + name)
        if whole:
            f.tube([shoulder, elbow, wrist], (0.056, 0.048, 0.042), m["mail"], per=4)
        f.tube([up @ shoulder.lerp(elbow, 0.30), up @ shoulder.lerp(elbow, 0.86)], (0.066, 0.060), m["steel_low"])
        f.ball(low @ place(elbow), (0, 0, 0), (0.064, 0.064, 0.064), m["steel"], line=0.013)
        f.tube([low @ elbow.lerp(wrist, 0.20), low @ elbow.lerp(wrist, 0.60), low @ elbow.lerp(wrist, 0.94)], (0.060, 0.064, 0.076), m["steel"])
        f.tube([low @ elbow.lerp(wrist, 0.88), low @ elbow.lerp(wrist, 0.97)], (0.080, 0.084), m["gold"], line=0.009)
        spun = low.to_3x3()
        paw(f, low @ wrist, spun @ doing["facing"], spun @ doing["back"], m["steel_low"], GRIP, side > 0, doing["fingers"], doing.get("thumb", "wrap"), 0.05)
        pad = gone("pad_" + name) @ C @ place((SHOULDER.x, side * (SHOULDER.y + 0.012), SHOULDER.z + 0.020), roll=side * 0.35)
        f.ball(pad, (0, side * 0.030, -0.045), (0.118, 0.108, 0.080), m["steel_low"], line=0.013)
        f.ball(pad, (0, 0, 0), (0.136, 0.130, 0.102), m["steel"], line=0.014)
        f.tube([pad @ V((0.134 * math.cos(t), side * 0.020 + 0.128 * math.sin(t), -0.040)) for t in [math.tau * i / 12 for i in range(13)]], (0.012, 0.012), m["gold"], line=0.008, caps=False, per=3)
    if S is not None:
        blade(f, m, S)
    if whole or p.get("tag"):
        spot = (S @ V((0.0, 0.150, 0.060))) if S is not None else C @ V((0.1, 0.2, 0))
        rental_tag(f, m, place(spot, yaw=p.get("tag_yaw", 0.3)), lean=p.get("tag_lean", 0.15), k=1.1)


def sword_at(grip, way, flat_to):
    """Система меча: grip — середина рукояти, way — куда остриё, flat_to — куда смотрит лезвие ребром."""
    z = V(way).normalized()
    y = V(flat_to)
    y = (y - z * y.dot(z)).normalized()
    m = mathutils.Matrix((*zip(y.cross(z), y, z, V(grip)), (0, 0, 0, 1)))
    return m


def grips(S, turn, out=0.9):
    """Обе кисти на рукояти: правая у гарды, левая у яблока."""
    hands, z = {}, S.to_3x3() @ V((0, 0, 1))
    for side, along in ((-1, 0.010), (1, -0.105)):
        facing = turn @ V((0.85, -side * 0.40, 0.0))  # костяшки вперёд и чуть внутрь
        facing = (facing - z * facing.dot(z)).normalized()
        back = facing.cross(z) * -side  # большой палец к гарде
        hands[side] = {"at": S @ V((0, 0, along)) - (facing * 0.050 - back * 0.045) * GRIP, "facing": facing, "back": back, "pole": turn @ V((-0.35, side * out, -0.50)), "fingers": FIST}
    return hands


def portrait():
    """Сошёл с постамента: меч перед собой, голова набок."""
    H = place((0.0, 0.0, 0.845), pitch=0.02, yaw=-0.05)
    C = H @ place((0.0, 0, 0.330), pitch=0.05, yaw=-0.10)
    D = C @ place((0.012, 0, 0.245), pitch=0.04, roll=0.12, yaw=0.15)
    S = sword_at(C @ V((0.330, -0.060, -0.090)), C.to_3x3() @ V((0.35, 0.28, 0.90)), C.to_3x3() @ V((1, 0, -0.3)))
    return {"H": H, "C": C, "D": D, "feet": [(1, V((0.10, 0.145, SOLE)), 0.0, 0.25), (-1, V((-0.08, -0.145, SOLE)), 0.0, -0.30)], "sword": S, "hands": grips(S, C.to_3x3()), "key": 0.5, "eyes": 1.0}


CAST = {"knight": (build, portrait)}
