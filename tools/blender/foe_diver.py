"""Водолаз («Боевик», порт): медный шлем с тремя иллюминаторами, прорезиненный костюм колоколом, свинцовые башмаки, на плече
рыба-пассажир. Вместо гарпуна — вантуз на верёвке, воздух качает детский насос: шланг с гармошкой уходит за спину.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, шлем; feet — [(сторона, система стопы)]; hands — {сторона: {at, pole, facing,
back, fingers}}; gun — система вантузного ружья (x — куда целит, z — вверх); cup — на месте ли вантуз; glow — насколько горит окно;
eyes — куда смотрят глаза в окне (вбок, вверх); drops — капли: [(место, размер)]; puddle — лужа под ним, 0–1; swell — надут воздухом; sunk — ещё стоит в воде: всё, что ниже пола, срезано, вокруг пена;
empty — из костюма вышел воздух: 0 — стоит, 1 — лежит блином; rider — где сидит рыба, если костюм пуст.
"""

import math

import bmesh
from foe_kit import common, paw, rental_tag
from hero_kit import CANVAS, COTTON, PLAIN, RUBBER, SKIN, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.270, 0.255, 0.290, 0.280
SHOULDER = V((0.010, 0.255, 0.130))
SOLE = 0.120
CLASP = ((0.62, 1.10, 0.85), (0.62, 1.10, 0.85), (0.66, 1.10, 0.85), (0.74, 1.10, 0.85))
GRIP, PUMP = V((-0.060, 0.0, -0.090)), V((0.270, 0.0, -0.040))  # где держат ружьё


def paints():
    return {
        **common(),
        "suit": flat("DivSuit", "#7c8a7c", CANVAS), "suit_low": flat("DivSuitLow", "#55645e", CANVAS), "patch": flat("DivPatch", "#a8603c", COTTON), "cuff": flat("DivCuff", "#3c4a58", RUBBER),
        "brass": flat("DivBrass", "#a07848", RUBBER), "brass_low": flat("DivBrassLow", "#6e5038", RUBBER), "pane": flat("DivPane", "#ffd98a"), "pane_low": flat("DivPaneLow", "#3a5a68", RUBBER), "lead": flat("DivLead", "#5c667a", RUBBER), "lead_low": flat("DivLeadLow", "#3c4458", RUBBER),
        "hand": flat("DivHand", "#b87c60", SKIN), "rope": flat("DivRope", "#b4976a", CANVAS), "cup": flat("DivCup", "#a8404a", RUBBER), "cup_low": flat("DivCupLow", "#6e2a3a", RUBBER), "wood": flat("DivWood", "#a87c50", PLAIN), "steel": flat("DivSteel", "#8e98ac", RUBBER),
        "hose": flat("DivHose", "#a84c3c", RUBBER), "fish": flat("DivFish", "#7fa0b4", RUBBER), "fish_low": flat("DivFishLow", "#c8d2d4", RUBBER), "weed": flat("DivWeed", "#4c7a58", COTTON), "water": flat("DivWater", "#6fb0c0"), "water_low": flat("DivWaterLow", "#2c6478"),
    }


def helmet(f, m, D, p):
    """Шар из меди: окно спереди светится, в нём глаза; сбоку решётчатые окошки, сверху барашек и клапан."""
    f.ball(D, (0, 0, 0.170), (0.212, 0.212, 0.220), m["brass"], detail=40)
    f.loft([(D, 0, 0, -0.060, 0.205, 0.235), (D, 0, 0, 0.000, 0.190, 0.215), (D, 0, 0, 0.050, 0.170, 0.180)], m["brass_low"], line=0.013)
    for k in range(8):  # болты воротника
        a = math.tau * k / 8 + 0.2
        f.ball(D, (0.200 * math.cos(a), 0.225 * math.sin(a), -0.030), (0.022, 0.022, 0.020), m["brass"], line=0.007, detail=12)
    f.tube([D @ V((0, 0.214 * math.cos(a), 0.170 + 0.222 * math.sin(a))) for a in [math.radians(-20 + 220 * k / 14) for k in range(15)]], (0.013, 0.013), m["brass_low"], line=0.007, per=2, sides=10)
    window = D @ place((0.178, 0, 0.190), pitch=-0.08)
    f.disc(window, (0, 0, 0), 0.136, 0.090, m["brass_low"], line=0.014, sides=32)
    f.disc(window, (0.050, 0, 0), 0.112, 0.012, m["pane" if p.get("glow", 1.0) > 0.4 else "pane_low"], line=0.008, sides=32)
    look = p.get("eyes", (0.0, 0.0))
    for side in (1, -1) if p.get("glow", 1.0) > 0.4 else ():  # внутри никого — окно тёмное
        big = 0.040 if side > 0 else 0.033
        f.ball(window, (0.060, side * 0.042, 0.018), (0.006, big, big), m["white"], line=0.006, detail=18)
        f.ball(window, (0.067, side * 0.042 + look[0] * 0.018, 0.018 + look[1] * 0.018), (0.005, 0.015, 0.015), m["dark"], line=0, detail=12)
    f.tube([window @ V((0.060, -0.050, -0.052)), window @ V((0.064, 0.0, -0.036 - 0.03 * p.get("howl", 0.0))), window @ V((0.060, 0.050, -0.052))], (0.008, 0.010, 0.008), m["dark"], line=0, sides=8)
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        f.ball(window, (0.050, 0.124 * math.cos(a), 0.124 * math.sin(a)), (0.016, 0.016, 0.016), m["brass"], line=0.006, detail=12)
    for side in (1, -1):
        port = D @ place((0.030, side * 0.190, 0.200), yaw=side * math.pi / 2)
        f.disc(port, (0, 0, 0), 0.078, 0.070, m["brass_low"], line=0.012, sides=24)
        f.disc(port, (0.038, 0, 0), 0.060, 0.010, m["pane_low"], line=0.006, sides=24)
        for y in (-0.026, 0.0, 0.026):
            f.tube([port @ V((0.048, y, -0.054)), port @ V((0.048, y, 0.054))], (0.007, 0.007), m["brass"], line=0.004, sides=8)
    f.tube([D @ V((0, 0, 0.375)), D @ V((0, 0, 0.440))], (0.034, 0.028), m["steel"], line=0.011, per=3)
    f.tube([D @ V((0, -0.060, 0.445)), D @ V((0, 0.060, 0.445))], (0.020, 0.020), m["steel"], line=0.010, per=3, sides=12)
    # Водоросль сползла с макушки.
    f.tube([D @ V((-0.020, 0.050, 0.392)), D @ V((0.090, 0.130, 0.350)), D @ V((0.110, 0.190, 0.250)), D @ V((0.090, 0.215, 0.120))], (0.020, 0.030, 0.026, 0.006), m["weed"], line=0.010, squash=0.35, up=D.to_3x3() @ V((0.4, 0.6, 0.6)))


def fish(f, m, at, wag=0.0):
    """Рыба-пассажир: сидит на плече и смотрит."""
    f.ball(at, (0, 0, 0.060), (0.120, 0.048, 0.062), m["fish"], line=0.012)
    f.ball(at, (0.020, 0, 0.040), (0.090, 0.042, 0.042), m["fish_low"], line=0)
    f.tube([at @ V((-0.090, 0, 0.060)), at @ V((-0.150, 0.03 * wag, 0.090)), at @ V((-0.190, 0.06 * wag, 0.140))], (0.030, 0.016, 0.044), m["fish"], line=0.010, squash=0.35, up=at.to_3x3() @ V((0, 1, 0)))
    for side in (1, -1):
        f.ball(at, (0.072, side * 0.042, 0.078), (0.024, 0.014, 0.024), m["white"], line=0.006, detail=14)
        f.ball(at, (0.078, side * 0.054, 0.080), (0.010, 0.005, 0.010), m["dark"], line=0, detail=10)
    f.ball(at, (0.116, 0, 0.050), (0.018, 0.024, 0.014), m["cup"], line=0.007, detail=12)


def suit(f, m, H, C, p):
    """Костюм колоколом: складки у пояса, грудь под воротник, свинцовый ремень, заплатка, грузы на груди."""
    k = 1.0 + 0.17 * p.get("swell", 0.0)
    f.loft([
        (H, 0.000, 0, -0.190, 0.170 * k, 0.215 * k), (H, 0.000, 0, -0.100, 0.222 * k, 0.262 * k), (H, 0.010, 0, 0.000, 0.232 * k, 0.268 * k), (H, 0.006, 0, 0.100, 0.205 * k, 0.242 * k),
        (C, 0.006, 0, -0.060, 0.205 * k, 0.250 * k), (C, 0.000, 0, 0.060, 0.205 * k, 0.262 * k), (C, 0.000, 0, 0.150, 0.170, 0.225), (C, 0.000, 0, 0.215, 0.140, 0.165),
    ], m["suit"], ripple=(6, 0.018, 0.7))
    f.tube([H @ V((0.008 + 0.240 * k * math.cos(a), 0.276 * k * math.sin(a), 0.035)) for a in [math.tau * i / 28 for i in range(29)]], (0.030, 0.030), m["cuff"], line=0.011, per=2, squash=0.5, up=H.to_3x3() @ V((1, 0, 0)), caps=False)
    for a in (-0.62, 0.0, 0.62, 2.3, 3.9):  # свинец на ремне
        f.box(H @ place((0.008 + 0.252 * k * math.cos(a), 0.290 * k * math.sin(a), 0.035), yaw=a), (0, 0, 0), (0.050, 0.090, 0.090), m["lead"], line=0.011, bevel=0.014)
    for side in (1, -1):  # лямки с грузами
        f.tube([C @ V((-0.110, side * 0.120, 0.170)), C @ V((0.060, side * 0.130, 0.190)), C @ V((0.196, side * 0.100, 0.060)), C @ V((0.206, side * 0.088, -0.080))], (0.020,) * 4, m["cuff"], line=0.009, squash=0.4, up=C.to_3x3() @ V((1, 0, 0.5)))
    f.box(C, (0.224, 0, 0.010), (0.060, 0.170, 0.120), m["lead"], line=0.013, bevel=0.022)
    f.ball(C, (0.258, 0, 0.010), (0.008, 0.034, 0.034), m["brass"], line=0.006, detail=16)
    f.box(H @ place((0.190, 0.140, -0.105), yaw=0.62, pitch=-0.20), (0.022, 0, 0), (0.014, 0.110, 0.100), m["patch"], line=0.008, bevel=0.006, turn=(0.15, 0, 0))
    # Шланг гармошкой уходит за спину.
    spots = [C @ V((-0.120, 0.060, 0.270)), C @ V((-0.290, 0.090, 0.230)), C @ V((-0.330, 0.120, 0.020)), C @ V((-0.240, 0.150, -0.150))]
    f.tube(spots, (0.036,) * 4, m["hose"], line=0.011, sides=16)
    f.tube([C @ V((-0.210, -0.080, -0.100)), C @ V((-0.220, -0.080, 0.110))], (0.086, 0.086), m["steel"], line=0.013, per=3, sides=24)  # баллон
    f.tube([C @ V((-0.220, -0.080, 0.110)), C @ V((-0.220, -0.080, 0.165))], (0.036, 0.030), m["brass"], line=0.010, per=3)


def lead_boot(f, m, a):
    f.tube([a @ V((-0.010, 0, 0.100)), a @ V((-0.006, 0, 0.030)), a @ V((-0.006, 0, -0.030))], (0.096, 0.090, 0.086), m["cuff"])
    f.tube([a @ V((-0.060, 0, -0.045)), a @ V((0.070, 0, -0.040)), a @ V((0.160, 0, -0.056))], (0.082, 0.092, 0.080), m["lead"], squash=0.82)
    f.outsole(a @ place((0.050, 0, 0)), [(-0.118, 0.006), (-0.110, 0.014), (-0.074, 0.014), (-0.066, 0.006)], m["lead_low"], length=0.160, width=0.092, line=0.014)
    f.ball(a, (0.168, 0, -0.045), (0.050, 0.070, 0.044), m["brass"], line=0.011)  # медный носок
    f.tube([a @ V((0.030, -0.096, -0.010)), a @ V((0.046, 0, 0.044)), a @ V((0.030, 0.096, -0.010))], (0.016, 0.017, 0.016), m["hose"], line=0.007, sides=10)


def plunger(f, m, at):
    """Вантуз: чашка на конце палки, x — куда летит."""
    f.tube([at @ V((-0.260, 0, 0)), at @ V((0.040, 0, 0))], (0.019, 0.019), m["wood"], line=0.009, sides=12)
    f.loft([(at @ place((0, 0, 0), pitch=math.pi / 2), 0, 0, z, r, r) for z, r in ((0.030, 0.034), (0.060, 0.070), (0.110, 0.096), (0.150, 0.104), (0.165, 0.094))], m["cup"], line=0.013, sides=30)
    f.disc(at, (0.160, 0, 0), 0.078, 0.014, m["cup_low"], line=0, sides=26)


def gun(f, m, L, has_cup):
    """Ружьё: труба, деревянный приклад, катушка с верёвкой снизу, насос-ручка."""
    up = L.to_3x3() @ V((0, 0, 1))
    f.tube([L @ V((-0.300, 0, -0.050)), L @ V((-0.170, 0, -0.022)), L @ V((-0.080, 0, 0.0))], (0.054, 0.044, 0.040), m["wood"], line=0.013, squash=1.25, up=up)
    f.tube([L @ V((-0.100, 0, 0.0)), L @ V((0.400, 0, 0.0))], (0.046, 0.046), m["brass"], line=0.013, sides=22)
    f.tube([L @ V((0.380, 0, 0.0)), L @ V((0.430, 0, 0.0))], (0.058, 0.062), m["brass_low"], line=0.011, per=3, sides=22)
    f.tube([L @ V((0.190, 0, -0.045)), L @ V((0.350, 0, -0.045))], (0.036, 0.036), m["wood"], line=0.011, per=3)
    f.tube([L @ V(GRIP + V((0.010, 0, 0.060))), L @ V(GRIP + V((-0.010, 0, -0.040)))], (0.030, 0.028), m["wood"], line=0.011, per=3)
    reel = L @ place((0.080, 0, -0.100), yaw=math.pi / 2)
    f.disc(reel, (0, 0, 0), 0.074, 0.070, m["rope"], line=0.010, sides=26)
    for x in (-0.045, 0.045):
        f.disc(reel, (x, 0, 0), 0.088, 0.014, m["steel"], line=0.009, sides=26)
    f.ball(L, (0.100, 0, 0.062), (0.034, 0.022, 0.022), m["steel"], line=0.008, detail=16)
    if has_cup:
        plunger(f, m, L @ place((0.440, 0, 0)))


def heap(f, m, p):
    """Костюм сдулся: складки блином, сверху шлем с пустым окном и рыба, по бокам башмаки и ружьё."""
    k = p["empty"]
    base = place((0, 0, 0))
    f.loft([(base, 0.0, 0, 0.000, 0.40, 0.46, 2.2), (base, 0.0, 0.01, 0.060 + 0.12 * (1 - k), 0.37, 0.42, 2.2), (base, -0.02, 0.0, 0.110 + 0.30 * (1 - k), 0.28, 0.32, 2.2), (base, -0.02, 0.0, 0.150 + 0.44 * (1 - k), 0.18, 0.20, 2.2)], m["suit"], ripple=(8, 0.060, 0.6))
    for side in (1, -1):
        f.tube([V((0.02, side * 0.30, 0.10 + 0.14 * (1 - k))), V((0.16, side * 0.48, 0.07)), V((0.32, side * 0.56, 0.05))], (0.110, 0.095, 0.080), m["suit"], line=0.014, squash=0.7)
        lead_boot(f, m, place((0.44, side * 0.26, SOLE), yaw=side * 0.5))
    D = p["D"]
    helmet(f, m, D, p)
    gun(f, m, place((0.20, -0.62, 0.075), roll=1.3, yaw=-0.5), False)
    fish(f, m, p["rider"], p.get("wag", 0.0))
    for spot, size in p.get("drops", ()):
        f.tube([V(spot) + V((0, 0, size * 1.1)), V(spot)], (size * 0.25, size * 0.62), m["water"], line=0.007, per=3, sides=12)


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    turn = H.to_3x3()
    fat = 1.0 + 0.09 * p.get("swell", 0.0)
    if p.get("puddle", 0.0) > 0.02:
        r = p["puddle"]
        f.ball(place((0.02, 0, -0.004)), (0, 0, 0), (0.46 * r, 0.40 * r, 0.012), m["water_low"], line=0.010, detail=36)
        f.ball(place((-0.04, 0.05, 0.004)), (0, 0, 0), (0.30 * r, 0.24 * r, 0.010), m["water"], line=0, detail=30)
    if p.get("empty", 0.0) > 0.0:
        heap(f, m, p)
        return
    for side, a in p["feet"]:
        hip = H @ V((0.0, side * 0.115, -0.130))
        knee, ankle = bent(hip, a @ V((0, 0, 0.040)), THIGH, SHIN, turn @ V((1, side * 0.5, 0.0)))
        f.tube([hip, knee, knee.lerp(ankle, 0.6), ankle], (0.150, 0.124 * fat, 0.118 * fat, 0.094), m["suit"])
        f.tube([hip.lerp(knee, 0.80), hip.lerp(knee, 0.95)], (0.134, 0.132), m["suit_low"], line=0.008)
        lead_boot(f, m, a)
    suit(f, m, H, C, p)
    L = p.get("gun")
    for side in (1, -1):
        doing = p["hands"][side]
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
        elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
        f.ball(place(shoulder), (0, 0, 0), (0.118, 0.118, 0.112), m["suit"])
        f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.6), wrist], (0.108, 0.100 * fat, 0.096 * fat, 0.092 * fat, 0.068), m["suit"])
        f.tube([elbow.lerp(wrist, 0.74), elbow.lerp(wrist, 0.90)], (0.082, 0.078), m["cuff"], line=0.011)
        paw(f, wrist, doing["facing"], doing["back"], m["hand"], 1.35, side > 0, doing["fingers"], doing.get("thumb", "open"), 0.20)
    helmet(f, m, D, p)
    fish(f, m, C @ place((0.010, 0.240, 0.245), yaw=0.35), p.get("wag", 0.0))
    if L is not None:
        gun(f, m, L, p.get("cup", True))
    rental_tag(f, m, H @ place((0.268, -0.130, -0.010), yaw=-0.45), 0.15, 1.0)
    for spot, size in p.get("drops", ()):
        f.tube([V(spot) + V((0, 0, size * 1.1)), V(spot)], (size * 0.25, size * 0.62), m["water"], line=0.007, per=3, sides=12)
    if p.get("sunk", 0.0) > 0.08:
        cut_water(f, m, 0.32 if p["sunk"] > 0.3 else 0.36)


def cut_water(f, m, r):
    """Срезать всё, что под водой, и обвести пеной то, что торчит."""
    for obj in list(f.root.children):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
        bm.to_mesh(obj.data)
        bm.free()
    f.tube([V((r * (1.0 + 0.06 * math.sin(5 * a)) * math.cos(a), r * 1.1 * math.sin(a), 0.0)) for a in [math.tau * k / 24 for k in range(25)]], (0.026, 0.026), m["fish_low"], line=0.010, per=2, squash=0.5, sides=12, caps=False)


def feet_at(spots):
    """Стопы: ((вперёд, вбок, вверх, наклон), ...) левая и правая."""
    return [(side, place((x, y, SOLE + z), pitch=pitch, yaw=side * 0.34)) for side, (x, y, z, pitch) in zip((1, -1), spots)]


def holding(L, turn):
    """Руки на ружье: правая на рукояти, левая на цевье."""
    way = L.to_3x3()
    return {
        -1: {"at": L @ (GRIP + V((-0.055, -0.030, -0.040))), "pole": turn @ V((-0.5, -0.9, -0.5)), "facing": way @ V((0.75, 0.45, 0.45)), "back": way @ V((-0.3, -1.0, 0.1)), "fingers": CLASP, "thumb": "wrap"},
        1: {"at": L @ (PUMP + V((-0.060, 0.045, -0.060))), "pole": turn @ V((-0.2, 0.9, -0.7)), "facing": way @ V((0.80, -0.50, 0.30)), "back": way @ V((-0.1, 0.5, -1.0)), "fingers": CLASP, "thumb": "wrap"},
    }


def portrait():
    """Стоит вразвалку, ружьё наперевес."""
    H = place((-0.02, 0.0, 0.640), pitch=0.04, yaw=-0.10)
    C = H @ place((0.006, 0, 0.250), pitch=0.06, roll=0.03, yaw=-0.08)
    D = C @ place((0.010, 0, 0.240), pitch=0.02, roll=-0.08, yaw=0.18)
    L = C @ place((0.270, -0.140, -0.020), pitch=-0.06, yaw=0.34)
    return {"H": H, "C": C, "D": D, "feet": feet_at(((0.12, 0.165, 0.0, 0.0), (-0.10, -0.165, 0.0, 0.0))), "gun": L, "hands": holding(L, C.to_3x3()), "eyes": (-0.4, 0.0), "drops": [((0.10, 0.30, 0.52), 0.035), ((0.22, -0.20, 0.34), 0.030)], "puddle": 0.7}


CAST = {"diver": (build, portrait)}
