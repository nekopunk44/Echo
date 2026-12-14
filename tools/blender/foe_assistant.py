"""Лаборант («Ужасы», лаборатория): горбатый ассистент безумного учёного. Халат на три размера больше, волосы дыбом от тока,
огромные очки, хозяйственные жёлтые перчатки, резиновые сапоги, за спиной термос. Вместо колб — коктейли с зонтиком.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, голова; feet — [(сторона, щиколотка, наклон, разворот)]; hands — как у всех;
glass — система бокала (None — брошен), hem — куда отстал подол (вперёд, вбок), hair — насколько волосы встали дыбом, jaw — рот;
empty — халат опустел: 0 — стоит, 1 — лежит кучей; frog — где сидит лягушка, в которую он превратился.
"""

import math
import random

import mathutils
from foe_kit import FIST, REACH, common, paw, rental_tag
from hero_kit import COTTON, HAIR, PLAIN, RUBBER, SKIN, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.190, 0.185, 0.300, 0.310
SHOULDER = V((0.040, 0.235, 0.110))
SOLE = 0.090


def paints():
    return {
        **common(),
        "coat": flat("AstCoat", "#98a4b8", COTTON), "coat_low": flat("AstCoatLow", "#66728c", COTTON), "stain": flat("AstStain", "#5f8a3a", PLAIN), "burn": flat("AstBurn", "#3a3a4c", PLAIN), "shirt": flat("AstShirt", "#7a4a5a", COTTON), "tie": flat("AstTie", "#3a5a4a", COTTON),
        "skin": flat("AstSkin", "#9aa98c", SKIN), "skin_low": flat("AstSkinLow", "#74846c", SKIN), "hair": flat("AstHair", "#b9b6c4", HAIR), "glove": flat("AstGlove", "#b8923a", RUBBER), "boot": flat("AstBoot", "#3f5a4c", RUBBER), "sole": flat("AstSole", "#8a7a4a", RUBBER),
        "brass": flat("AstBrass", "#8f6a3c", RUBBER), "lens": flat("AstLens", "#8fe06a"), "hot": flat("AstHot", "#f0ffd8"), "tooth": flat("AstTooth", "#d8d2b0", PLAIN), "flask": flat("AstFlask", "#a03c58", RUBBER), "cup": flat("AstCup", "#8a94a8", RUBBER),
        "juice": flat("AstJuice", "#86d048"), "straw": flat("AstStraw", "#b84a68", RUBBER), "frog": flat("AstFrog", "#5c8a3c", SKIN), "belly": flat("AstBelly", "#a8b478", SKIN),
    }


def cocktail(f, m, G, full=True):
    """Бокал: основание в начале системы G, вверх по z."""
    G = G @ mathutils.Matrix.Scale(1.35, 4)
    f.disc(G @ place((0, 0, 0.006), pitch=math.pi / 2), (0, 0, 0), 0.046, 0.012, m["cup"], line=0.008, sides=20)
    f.tube([G @ V((0, 0, 0.010)), G @ V((0, 0, 0.075))], (0.011, 0.011), m["cup"], line=0.007)
    f.loft([(G, 0, 0, 0.070, 0.022, 0.022), (G, 0, 0, 0.100, 0.062, 0.062), (G, 0, 0, 0.150, 0.076, 0.076), (G, 0, 0, 0.190, 0.070, 0.070)], m["juice" if full else "cup"], line=0.011, sides=28)
    if not full:
        return
    f.tube([G @ V((0.0, 0.03, 0.17)), G @ V((-0.02, 0.07, 0.285)), G @ V((-0.03, 0.105, 0.30))], (0.009, 0.009, 0.009), m["straw"], line=0.006, sides=8)
    top = G @ place((0.028, -0.034, 0.275), roll=0.45, pitch=0.2)
    f.tube([G @ V((0.010, -0.012, 0.17)), top @ V((0, 0, 0.01))], (0.005, 0.005), m["brass"], line=0.004, sides=6)
    f.loft([(top, 0, 0, -0.022, 0.082, 0.082), (top, 0, 0, 0.006, 0.040, 0.040), (top, 0, 0, 0.022, 0.006, 0.006)], m["flask"], line=0.009, sides=8)
    f.ball(G, (0.055, 0.030, 0.196), (0.028, 0.028, 0.028), m["straw"], line=0.007, detail=12)  # вишенка


def frog(f, m, F):
    """Лягушка в его очках."""
    f.ball(F, (0, 0, 0.085), (0.125, 0.115, 0.085), m["frog"])
    f.ball(F, (0.050, 0, 0.060), (0.085, 0.090, 0.058), m["belly"], line=0)
    for side in (-1, 1):
        f.ball(F, (-0.055, side * 0.105, 0.055), (0.085, 0.040, 0.055), m["frog"])
        f.tube([F @ V((-0.02, side * 0.125, 0.020)), F @ V((0.075, side * 0.155, 0.014))], (0.022, 0.030), m["frog"], line=0.010, squash=0.6)
        f.tube([F @ V((0.085, side * 0.065, 0.070)), F @ V((0.120, side * 0.085, 0.012))], (0.020, 0.026), m["frog"], line=0.010)
        f.ball(F, (0.060, side * 0.058, 0.168), (0.050, 0.050, 0.050), m["brass"], line=0.010, detail=18)
        f.ball(F, (0.094, side * 0.064, 0.176), (0.024, 0.036, 0.036), m["lens"], line=0.005, detail=16)
        f.ball(F, (0.116, side * 0.066, 0.184), (0.007, 0.012, 0.012), m["hot"], line=0, detail=10)
    f.crease([F @ V((0.100, -0.070, 0.092)), F @ V((0.130, 0, 0.082)), F @ V((0.100, 0.070, 0.092))], 0.008)


def head(f, m, D, p):
    """Вытянутая вперёд голова, очки, кривые зубы, волосы во все стороны."""
    f.ball(D, (0.020, 0, 0.090), (0.128, 0.108, 0.122), m["skin"])
    f.ball(D, (0.066, 0, 0.018), (0.090, 0.080, 0.060), m["skin"])  # челюсть
    f.ball(D, (0.150, 0, 0.064), (0.046, 0.030, 0.032), m["skin_low"], line=0.011)  # нос
    for side in (-1, 1):
        f.ball(D, (0.006, side * 0.116, 0.076), (0.022, 0.024, 0.046), m["skin_low"], line=0.010, detail=16)
        big = 0.066 if side > 0 else 0.050
        tube = D @ place((0.118, side * 0.064, 0.120), yaw=side * 0.10)
        f.disc(tube, (0, 0, 0), big * 1.28, 0.074, m["brass"], line=0.012, sides=26)
        f.disc(tube, (0.040, 0, 0), big * 1.02, 0.008, m["lens"], line=0.006, sides=24)
        f.ball(tube, (0.046, 0.010, 0.010), (0.006, big * 0.42, big * 0.42), m["hot"], line=0, detail=12)
        f.ball(tube, (0.051, -0.004, -0.004), (0.004, big * 0.20, big * 0.20), m["dark"], line=0, detail=12)
    f.tube([D @ V((0.128 * math.cos(t), 0.112 * math.sin(t), 0.118)) for t in [0.45 + (math.tau - 0.9) * i / 12 for i in range(13)]], (0.016, 0.016), m["boot"], line=0.008, caps=False, per=3, squash=0.6)
    jaw = p.get("jaw", 0.3)
    f.ball(D, (0.126, 0, 0.000 - jaw * 0.014), (0.034, 0.058, 0.010 + 0.030 * jaw), m["dark"], line=0.008, detail=16)
    for k, y in enumerate((-0.034, -0.010, 0.018, 0.038)):
        f.box(D, (0.152, y, 0.010 + 0.006 * (k % 2)), (0.012, 0.018, 0.024), m["tooth"], line=0.005, bevel=0.003)
    rnd = random.Random(11)
    rise = p.get("hair", 1.0)
    for k in range(15):  # пряди торчат от макушки и висков
        a = math.tau * k / 15 + 0.2
        up = 0.55 + 0.45 * rnd.random()
        root = D @ V((-0.016 + 0.080 * math.cos(a), 0.088 * math.sin(a), 0.168 + 0.016 * (k % 2)))
        way = V((math.cos(a) * 0.9 - 0.25, math.sin(a), up + 0.5 * rise))
        way = (D.to_3x3() @ way).normalized()
        long = (0.13 + 0.07 * rnd.random()) * (0.75 + 0.45 * rise)
        f.tube([root, root + way * long * 0.5 + V((0, 0, 0.014)), root + way * long], (0.034, 0.026, 0.004), m["hair"], line=0.010, sides=10)


def coat(f, m, H, C, p):
    """Халат: горб, широкий подол почти до земли, пятна и прожжённая дыра."""
    sx, sy = p.get("hem", (0.0, 0.0))
    f.loft([
        (H, sx * 1.0, sy * 1.0, -0.390, 0.272, 0.285), (H, sx * 0.7, sy * 0.7, -0.250, 0.240, 0.256), (H, sx * 0.3, sy * 0.3, -0.100, 0.198, 0.216), (H, 0, 0, 0.040, 0.158, 0.185),
        (C, -0.020, 0, -0.110, 0.162, 0.196), (C, -0.030, 0, 0.020, 0.176, 0.222), (C, -0.020, 0, 0.120, 0.150, 0.205), (C, 0.000, 0, 0.180, 0.098, 0.120),
    ], m["coat"], ripple=(8, 0.018, 0.4))
    f.ball(C, (-0.155, 0.050, 0.110), (0.170, 0.185, 0.165), m["coat"])  # горб сбоку
    # Полы запахнуты криво: одна длиннее.
    f.tube([C @ V((0.118, 0.030, 0.130)), C @ V((0.158, 0.010, 0.000)), H @ V((0.166, -0.016, 0.020)), H @ V((0.222 + sx * 0.5, -0.030 + sy * 0.5, -0.190)), H @ V((0.276 + sx, -0.050 + sy, -0.386))], (0.010, 0.012, 0.012, 0.013, 0.012), m["coat_low"], line=0.008, squash=0.5, up=(1, 0, 0))
    for frame, x, y, z in ((C, 0.160, -0.030, 0.020), (H, 0.176, -0.056, 0.030), (H, 0.206, -0.070, -0.110)):
        f.ball(frame, (x, y, z), (0.008, 0.017, 0.017), m["dark"], line=0, detail=10)
    f.tube([C @ V((0.095, 0.100, 0.150)), C @ V((0.150, 0.070, 0.060)), C @ V((0.160, 0.020, 0.000))], (0.040, 0.036, 0.010), m["coat_low"], line=0.010, squash=0.28, up=(1, 0.3, 0.1))
    f.tube([C @ V((0.095, -0.090, 0.150)), C @ V((0.152, -0.060, 0.070)), C @ V((0.162, -0.012, 0.005))], (0.040, 0.036, 0.010), m["coat_low"], line=0.010, squash=0.28, up=(1, -0.3, 0.1))
    f.box(C, (0.168, -0.120, -0.040), (0.014, 0.090, 0.060), m["white"], line=0.008, bevel=0.005, turn=(0.1, 0, -0.35))  # бейдж стажёра
    f.box(C, (0.176, -0.126, -0.032), (0.006, 0.030, 0.030), m["skin"], line=0, bevel=0.002, turn=(0.1, 0, -0.35))
    for k, (x, y, z, a, b) in enumerate(((0.208, 0.100, -0.170, 0.046, 0.056), (0.176, 0.110, -0.070, 0.022, 0.020), (0.244, 0.070, -0.290, 0.030, 0.024))):
        f.ball(H, (x + sx * 0.4, y + sy * 0.4, z), (0.007, a, b), m["stain"], line=0, detail=14)
    # Термос на ремне.
    strap = [C @ V((0.110, -0.150, 0.150)), C @ V((0.160, 0.020, -0.050)), H @ V((0.070, 0.170, 0.050)), C @ V((-0.170, 0.170, -0.080))]
    f.tube(strap, (0.016,) * 4, m["boot"], line=0.008, squash=0.4, up=(1, 0, 0.2))
    flask = C @ place((-0.235, -0.110, 0.000), roll=0.25)
    f.tube([flask @ V((0, 0, -0.130)), flask @ V((0, 0, 0.100))], (0.062, 0.062), m["flask"], line=0.012, sides=24, per=3)
    f.tube([flask @ V((0, 0, 0.100)), flask @ V((0, 0, 0.165))], (0.050, 0.046), m["cup"], line=0.011, sides=22, per=3)


def boot(f, m, foot, pitch, yaw):
    a = place(foot, pitch=pitch, yaw=yaw)
    f.tube([a @ V((-0.004, 0, 0.056)), a @ V((0, 0, 0.020)), a @ V((0, 0, -0.030))], (0.068, 0.066, 0.064), m["boot"])
    f.tube([a @ V((-0.046, 0, -0.045)), a @ V((0.060, 0, -0.042)), a @ V((0.150, 0, -0.048))], (0.062, 0.070, 0.060), m["boot"], squash=0.80)
    f.tube([a @ V((-0.060, 0, -0.082)), a @ V((0.060, 0, -0.082)), a @ V((0.172, 0, -0.080))], (0.062, 0.070, 0.054), m["sole"], squash=0.20, line=0.010)
    f.tube([a @ V((-0.004, 0, 0.056)), a @ V((-0.004, 0, 0.068))], (0.072, 0.072), m["sole"], line=0.008)


def heap(f, m, p):
    """Пустой халат осел, рядом сапоги."""
    k = p["empty"]
    base = place((0, 0, 0))
    f.loft([(base, 0.02, 0, 0.000, 0.36, 0.42, 2.2), (base, 0.00, 0.02, 0.060 + 0.10 * (1 - k), 0.33, 0.38, 2.2), (base, -0.02, 0.0, 0.110 + 0.36 * (1 - k), 0.24, 0.27, 2.2), (base, -0.02, 0.02, 0.150 + 0.50 * (1 - k), 0.11, 0.13, 2.2)], m["coat"], ripple=(7, 0.055, 0.8))
    for side in (1, -1):
        f.tube([V((0.02, side * 0.22, 0.10 + 0.20 * (1 - k))), V((0.16, side * 0.40, 0.07)), V((0.30, side * 0.50, 0.05))], (0.085, 0.078, 0.070), m["coat"], line=0.014)
        f.tube([V((0.30, side * 0.50, 0.05)), V((0.36, side * 0.535, 0.045)), V((0.43, side * 0.55, 0.035))], (0.060, 0.062, 0.040), m["glove"], line=0.011, squash=0.6)
    f.ball(base, (0.20, 0.12, 0.085), (0.10, 0.07, 0.02), m["stain"], line=0, detail=14)


def build(f, p):
    m = paints()
    if p.get("splash"):  # зелёный всплеск под ногами
        r = p["splash"]
        for k in range(11):
            a = math.tau * k / 11 + 0.3
            tall = 0.34 * math.sin(min(1.0, r) * math.pi) * (0.6 + 0.4 * (k % 2)) + 0.03
            at = V((math.cos(a) * 0.30 * r, math.sin(a) * 0.30 * r, 0.0))
            f.tube([at, at * 1.35 + V((0, 0, tall * 0.7)), at * 1.9 + V((0, 0, tall))], (0.055, 0.036, 0.008), m["juice"], line=0.011, sides=10)
        f.ball(place((0, 0, 0)), (0, 0, 0.0), (0.42 * r, 0.36 * r, 0.022), m["juice"], line=0.012)
    for side, foot, pitch, yaw in p["feet"]:
        boot(f, m, foot, pitch, yaw)
    if p.get("empty", 0.0) > 0.0:
        heap(f, m, p)
    else:
        H, C, D = p["H"], p["C"], p["D"]
        turn = H.to_3x3()
        for side, foot, pitch, yaw in p["feet"]:
            hip = H @ V((0.0, side * 0.090, -0.120))
            knee, ankle = bent(hip, foot, THIGH, SHIN, turn @ V((1, side * 0.9, 0.0)))
            f.tube([hip, knee, ankle], (0.066, 0.058, 0.052), m["burn"])
        coat(f, m, H, C, p)
        f.tube([C @ V((0.020, 0, 0.140)), D @ V((0.0, 0, 0.040))], (0.074, 0.070), m["skin_low"])
        f.loft([(C, 0.018, 0, 0.150, 0.104, 0.108), (C, 0.022, 0, 0.196, 0.088, 0.092)], m["shirt"], line=0.011)
        for side in (1, -1):
            doing = p["hands"][side]
            shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
            elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
            f.ball(place(shoulder), (0, 0, 0), (0.092, 0.092, 0.088), m["coat"])
            f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.45)], (0.088, 0.080, 0.078, 0.090), m["coat"])
            f.tube([elbow.lerp(wrist, 0.38), elbow.lerp(wrist, 0.46)], (0.096, 0.097), m["coat_low"], line=0.010)
            f.tube([elbow.lerp(wrist, 0.40), elbow.lerp(wrist, 0.70), wrist], (0.056, 0.056, 0.054), m["glove"])
            f.tube([elbow.lerp(wrist, 0.52), elbow.lerp(wrist, 0.60)], (0.070, 0.072), m["glove"], line=0.010)
            paw(f, wrist, doing["facing"], doing["back"], m["glove"], 1.28, side > 0, doing["fingers"], doing.get("thumb", "open"), 0.20)
        head(f, m, D, p)
    if p.get("glass") is not None:
        cocktail(f, m, p["glass"])
    if p.get("frog") is not None:
        frog(f, m, p["frog"])


def holding(wrist, facing, back):
    """Бокал в щепоти: стоит в ладони над кистью."""
    spot = V(wrist) + V(facing).normalized() * 0.100 - V(back).normalized() * 0.045
    return place(spot - V((0, 0, 0.020)))


def portrait():
    """Крадётся, поднос-рука с коктейлем впереди, вторая поджата."""
    H = place((-0.02, 0.0, 0.560), pitch=0.12, yaw=-0.10)
    C = H @ place((0.010, 0, 0.270), pitch=0.48, roll=0.06, yaw=-0.08)
    D = C @ place((0.140, 0, 0.170), pitch=-0.46, roll=-0.14, yaw=0.20)
    turn = C.to_3x3()
    at, facing, back = C @ V((0.26, -0.42, 0.24)), V((0.75, -0.25, 0.20)), V((0.2, -0.1, -1.0))
    return {
        "H": H, "C": C, "D": D, "feet": [(1, V((0.13, 0.150, SOLE)), 0.0, 0.40), (-1, V((-0.10, -0.150, SOLE)), 0.0, -0.45)], "hair": 1.0, "jaw": 0.7, "hem": (-0.02, 0.0),
        "hands": {1: {"at": C @ V((0.30, 0.20, -0.02)), "pole": turn @ V((-0.5, 0.9, -0.2)), "facing": turn @ V((0.7, -0.5, 0.5)), "back": turn @ V((-0.3, 0.6, 0.8)), "fingers": REACH}, -1: {"at": at, "pole": turn @ V((-0.5, -0.9, -0.3)), "facing": facing, "back": back, "fingers": REACH}},
        "glass": holding(at, facing, back),
    }


CAST = {"assistant": (build, portrait)}
