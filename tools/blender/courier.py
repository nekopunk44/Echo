"""Искра, Курьер: маленькая, быстрая и наглая. Гермес на роликах: на шлеме крылышки, за спиной жёлтый термокороб выше неё
самой, а возит она коробки с плёнкой — и вертит их на пальце. Толстые косы, в которые вплетена бирюзовая прядь, бомбер на
размер больше, жвачка, из которой она надувает пузырь.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, голова; feet, hands — как у героев; face — рот, веки, брови, взгляд;
gum — радиус пузыря; braids — насколько косы отлетели назад и вверх; can — (место, поворот) коробки с плёнкой; bat — где бита,
если она в руках, а не в креплении короба; swoosh — след от удара ею; pack — размер короба.
"""

import math

import bmesh
import mathutils
import montage
from hero_kit import CANVAS, RIB, RUBBER, SATIN, SKIN, TAILOR, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.300, 0.300, 0.205, 0.190
ANKLE = 0.218  # щиколотка над полом: под ней колёса
SHOULDER = V((-0.005, 0.135, 0.085))
GRIP = ((0.95, 1.05), (1.0, 1.05), (1.05, 1.05), (1.05, 1.05))
OPEN = ((0.05, 0.15), (0.0, 0.12), (0.05, 0.15), (0.12, 0.2))


def paints():
    return {
        "skin": flat("IskSkin", "#a9633a", SKIN), "blush": flat("IskBlush", "#d9704a"), "lip": flat("IskLip", "#8a3a34"), "hair": flat("IskHair", "#4a2378", SATIN), "tip": flat("IskTip", "#20e0d0", SATIN),
        "helmet": flat("IskHelmet", "#18d4e8", RUBBER), "trim": flat("IskTrim", "#ffffff", RUBBER), "dark": flat("Dark", "#1c1236", RUBBER), "jacket": flat("IskJacket", "#ff2e88", SATIN), "panel": flat("IskPanel", "#7a3ae0", SATIN),
        "shirt": flat("IskShirt", "#ffffff", RUBBER), "rib": flat("IskRib", "#fff4e0", RIB), "shorts": flat("IskShorts", "#2a1a52", TAILOR), "sock": flat("IskSock", "#fff6ea", RIB), "sock_low": flat("IskSockLow", "#18c8d8", RIB),
        "boot": flat("IskBoot", "#ff3a90", CANVAS), "plate": flat("IskPlate", "#6a3ad8", RUBBER), "wheel": flat("IskWheel", "#ffcf2a", RUBBER), "hub": flat("IskHub", "#22c4ec", RUBBER), "white": flat("White", "#ffffff", RUBBER),
        "pad": flat("IskPad", "#fff4e0", RUBBER), "box": flat("IskBox", "#ffd021", RUBBER), "box_low": flat("IskBoxLow", "#ff9420", RUBBER), "tape": flat("IskTape", "#f4f0ff", RUBBER), "wood": flat("IskWood", "#fff0dc", RUBBER), "gum": flat("IskGum", "#ff86c4", RUBBER),
        "glove": flat("IskGlove", "#fff6e6", RUBBER), "iris": flat("IskIris", "#ffae1a"), "tin": flat("IskTin", "#c9cdee", RUBBER), "shield": flat("IskShield", "#7a3ae0", RUBBER), "violet": flat("IskViolet", "#8a4ae8", SATIN),
    }


def bolt(f, m, frame, size, colour):
    """Молния — её знак: на шлеме, коробе и роликах. Лежит в плоскости yz системы."""
    outline = [(0.10, 0.50), (-0.28, -0.06), (-0.02, -0.06), (-0.12, -0.50), (0.28, 0.12), (0.03, 0.12)]
    for grow, mat, lift in ((1.32, "dark", 0.0), (1.0, colour, 0.004)):
        bm = bmesh.new()
        front = [bm.verts.new(frame @ V((lift, y * size * grow, z * size * grow))) for y, z in outline]
        back = [bm.verts.new(frame @ V((lift - 0.006, y * size * grow, z * size * grow))) for y, z in outline]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        for k in range(6):
            bm.faces.new((front[k], front[(k + 1) % 6], back[(k + 1) % 6], back[k]))
        f.mesh(bm, m[mat], 0, smooth=False)


def skate(f, m, foot, pitch, yaw, leg, side):
    """Ролик: высокий ботинок со шнуровкой и молнией, платформа, четыре жёлтых колеса и тормоз на носке."""
    a = place(foot, pitch=pitch, yaw=yaw) @ mathutils.Matrix.Scale(1.10, 4)
    f.tube([foot + leg * 0.085, foot, a @ V((-0.008, 0, -0.035))], (0.058, 0.056, 0.060), m["boot"])
    f.tube([a @ V((-0.040, 0, -0.048)), a @ V((0.050, 0, -0.050)), a @ V((0.140, 0, -0.060))], (0.058, 0.060, 0.050), m["boot"], squash=0.80)
    f.ball(a, (0.150, 0, -0.066), (0.050, 0.055, 0.036), m["trim"], line=0.010)
    f.tube([foot + leg * 0.092, foot + leg * 0.070], (0.064, 0.063), m["rib"], line=0.011)
    f.tube([a @ V((0.040, 0, 0.060)), a @ V((0.058, 0, 0.018)), a @ V((0.092, 0, -0.012))], (0.026, 0.028, 0.022), m["trim"], squash=0.4, up=(1, 0, 0.6), line=0.008)
    for i in range(4):
        x, z = 0.050 + i * 0.019, 0.044 - i * 0.022
        f.tube([a @ V((x, -0.036, z - 0.010)), a @ V((x + 0.014, 0, z)), a @ V((x, 0.036, z - 0.010))], (0.006, 0.0075, 0.006), m["white"], line=0.004, sides=8)
    for s in (-1, 1):  # бантик
        f.tube([a @ V((0.056, 0, 0.052)), a @ V((0.082, s * 0.036, 0.070)), a @ V((0.070, s * 0.048, 0.040)), a @ V((0.058, 0, 0.050))], (0.006, 0.008, 0.008, 0.006), m["white"], line=0.004, sides=8)
    bolt(f, m, a @ place((-0.010, side * 0.062, -0.012), yaw=side * math.pi / 2), 0.082, "wheel")
    f.box(a, (0.050, 0, -0.100), (0.285, 0.092, 0.022), m["trim"], line=0.010, bevel=0.008)
    f.box(a, (0.050, 0, -0.121), (0.265, 0.070, 0.022), m["plate"], line=0.010, bevel=0.006)
    for x in (-0.050, 0.135):
        f.tube([a @ V((x, -0.070, -0.152)), a @ V((x, 0.070, -0.152))], (0.010, 0.010), m["dark"], line=0.006, sides=8)
        for s in (-1, 1):
            hub = a @ place((x, s * 0.052, -0.152), yaw=math.pi / 2)
            f.disc(hub, (0, 0, 0), 0.046, 0.036, m["wheel"], line=0.012)
            f.disc(hub, (s * 0.018, 0, 0), 0.024, 0.008, m["hub"], line=0.005, sides=20)
            f.disc(hub, (s * 0.022, 0, 0), 0.008, 0.008, m["dark"], line=0, sides=12)
    f.tube([a @ V((0.175, 0, -0.118)), a @ V((0.212, 0, -0.140))], (0.018, 0.020), m["plate"], line=0.008)
    f.ball(a, (0.222, 0, -0.150), (0.032, 0.032, 0.030), m["hub"], line=0.011)


def leg_of(f, m, H, p, side, foot, pitch, yaw):
    turn = H.to_3x3()
    hip = H @ V((0.0, side * 0.074, -0.01))
    aim = turn @ V((1, side * 0.24, 0.05))
    knee, ankle = bent(hip, foot, THIGH, SHIN, p.get("knees") or aim)
    way = (knee - ankle).normalized()
    ahead = turn @ V((1, 0, 0))
    skate(f, m, ankle, pitch, yaw, way, side)
    f.tube([hip, hip.lerp(knee, 0.45), knee, knee.lerp(ankle, 0.45), ankle + way * 0.06], (0.092, 0.080, 0.056, 0.058, 0.046), m["skin"], per=8, up=ahead)
    f.tube([hip, hip.lerp(knee, 0.30), hip.lerp(knee, 0.56)], (0.100, 0.093, 0.084), m["shorts"], up=ahead)
    f.tube([hip.lerp(knee, 0.52), hip.lerp(knee, 0.57)], (0.088, 0.088), m["jacket"], line=0.010, up=ahead)
    # Гетры в полоску, одна сползла.
    top = 0.36 if side > 0 else 0.50
    for k in range(5):
        a, b = top + (0.80 - top) * k / 5, top + (0.80 - top) * (k + 1) / 5
        f.tube([knee.lerp(ankle, a), knee.lerp(ankle, b)], (0.064 - k * 0.0015, 0.063 - k * 0.0015), m["sock_low" if k % 2 else "sock"], line=0.011 if k in (0, 4) else 0.004, up=ahead)
    # Наколенник: щиток с заклёпками на лямке.
    front = (knee - (hip + ankle) / 2)
    front = (front.normalized() if front.length > 0.02 else ahead)
    along = (hip - knee).normalized().lerp((knee - ankle).normalized(), 0.5).normalized()
    x = (front - along * front.dot(along)).normalized()
    pad = mathutils.Matrix((x, along.cross(x), along)).transposed().to_4x4()
    pad.translation = knee + x * 0.018
    f.tube([knee + along * 0.030, knee - along * 0.030], (0.066, 0.065), m["dark"], line=0.010, up=ahead)
    f.box(pad, (0.040, 0, 0.004), (0.036, 0.098, 0.118), m["shield"], line=0.013, bevel=0.017)
    f.box(pad, (0.050, 0, -0.050), (0.030, 0.076, 0.036), m["trim"], line=0.009, bevel=0.012)
    bolt(f, m, pad @ place((0.060, 0, 0.018)), 0.076, "wheel")
    if side > 0:  # пластырь под наколенником
        spot = pad @ V((0.018, 0.018, -0.090))
        f.box(place(spot, yaw=0.4, roll=0.6), (0.012, 0, 0), (0.008, 0.056, 0.020), m["box"], line=0.004, bevel=0.004)


def smiley(f, m, frame, size):
    """Наклейка-рожица."""
    f.disc(frame, (0, 0, 0), size, 0.008, m["hub"], line=0.007)
    for y in (-0.36, 0.36):
        f.ball(frame, (0.005, y * size, 0.28 * size), (0.003, 0.12 * size, 0.20 * size), m["dark"], line=0, detail=10)
    f.tube([frame @ V((0.006, -0.50 * size, -0.10 * size)), frame @ V((0.006, 0, -0.52 * size)), frame @ V((0.006, 0.50 * size, -0.10 * size))], (0.05 * size, 0.10 * size, 0.05 * size), m["dark"], line=0, sides=8)


def tape_sticker(f, m, frame, k):
    """Наклейка-кассета."""
    f.box(frame, (0, 0, 0), (0.008, 0.150 * k, 0.100 * k), m["jacket"], line=0.007, bevel=0.003)
    f.box(frame, (0.005, 0, 0.018 * k), (0.004, 0.120 * k, 0.044 * k), m["trim"], line=0, bevel=0)
    for y in (-0.030, 0.030):
        f.ball(frame, (0.008, y * k, -0.020 * k), (0.003, 0.015 * k, 0.015 * k), m["dark"], line=0, detail=12)


def club(f, m, grip, tip, k=1.0):
    """Бита: белая, в бирюзовых кольцах, рукоять обмотана розовой лентой. k — во сколько раз толще: в бою фигурка мелкая."""
    if montage.worn:
        return montage.swap(f, montage.homerun, grip, tip, k)
    grip, tip = V(grip), V(tip)
    at = lambda s: grip.lerp(tip, s)  # noqa: E731
    f.tube([at(0.0), at(0.30), at(0.55), at(0.80), at(1.0)], [r * k for r in (0.017, 0.019, 0.032, 0.043, 0.041)], m["wood"], line=0.013, per=8)
    f.tube([at(0.02), at(0.30)], (0.021 * k, 0.022 * k), m["jacket"], line=0.009)
    f.ball(place(at(0.0)), (0, 0, 0), (0.030 * k,) * 3, m["wheel"], line=0.010)
    for s, r in ((0.60, 0.036), (0.68, 0.040), (0.90, 0.044)):
        f.tube([at(s - 0.018), at(s + 0.018)], (r * k, r * k), m["helmet"], line=0.007)


def swoosh(f, m, bats, wide=0.46):
    """След от биты: серп, который она смахнула. bats — где она побывала (рукоять, конец), от старого к новому; к началу серп
    сходит на нет. Белый, по внешнему краю бирюзовый — теми же красками, что и бита."""
    if montage.worn and m["helmet"].name != "MonGold":
        return montage.swap(f, swoosh, {**m, "helmet": montage.paints()["gold"]}, bats, wide)
    for near, far, mat, lift in ((0.0, 0.74, "white", 0.0), (0.74, 1.0, "helmet", 0.0)):
        bm = bmesh.new()
        rows = []
        for i, (grip, tip) in enumerate(bats):
            share = i / (len(bats) - 1)
            thick = wide * share**0.8
            inner, outer = tip.lerp(grip, thick * (1 - near)), tip.lerp(grip, thick * (1 - far))
            rows.append([bm.verts.new(q + V((0, 0, z + lift))) for q, z in ((inner, -0.006), (outer, -0.006), (outer, 0.006), (inner, 0.006))])
        for a, b in zip(rows, rows[1:]):
            for k in range(4):
                bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
        f.mesh(bm, m[mat], 0.014, smooth=False)


def bag_frame(C, p):
    """Середина короба. pack — во сколько раз он меньше обычного (в бою), tug — насколько его оттянули от спины назад и вверх."""
    k = p.get("pack", 1.0)
    back, up = p.get("tug", (0.0, 0.0))
    return C @ place((-0.135 - 0.19 * k - back, 0.0, 0.085 - 0.07 * (1 - k) + up), pitch=p.get("bag", 0.0)) @ mathutils.Matrix.Scale(k, 4)


def bag(f, m, C, p):
    """Термокороб: крышка на молнии, углы в резине, карман, наклейки, флажок на антенне; бита — в петлях на дальнем боку."""
    b = bag_frame(C, p)
    if p.get("tug"):  # короб держат сзади: лямки натянулись
        for side in (1, -1):
            f.tube([C @ V((-0.090, side * 0.100, 0.130)), b @ V((0.180, side * 0.110, 0.130))], (0.020, 0.018), m["dark"], squash=0.4, line=0.009)
    f.box(b, (0, 0, 0), (0.38, 0.48, 0.49), m["box"], line=0.018, bevel=0.034)
    f.box(b, (0, 0, 0.262), (0.405, 0.505, 0.066), m["box_low"], line=0.016, bevel=0.026)
    f.box(b, (0, 0, 0.222), (0.392, 0.492, 0.012), m["dark"], line=0, bevel=0)  # молния крышки
    f.box(b, (0.100, -0.250, 0.212), (0.016, 0.014, 0.040), m["tin"], line=0.006, bevel=0.004)
    f.box(b, (0, 0, -0.120), (0.389, 0.489, 0.050), m["tape"], line=0.008, bevel=0.006)
    for x in (-1, 1):
        for y in (-1, 1):
            f.box(b, (x * 0.160, y * 0.210, -0.215), (0.080, 0.080, 0.080), m["dark"], line=0.010, bevel=0.024)
    flank = b @ place((0.0, -0.243, 0.060), yaw=-math.pi / 2)  # ближний бок: рожица, кассета, молния
    f.disc(flank, (0, 0.010, 0.030), 0.112, 0.010, m["white"], line=0.010)
    bolt(f, m, flank @ place((0.010, 0.010, 0.030)), 0.180, "jacket")
    smiley(f, m, flank @ place((0.004, -0.115, -0.105), roll=0.2), 0.044)
    tape_sticker(f, m, flank @ place((0.004, 0.110, -0.100), roll=-0.18), 0.72)
    rear = b @ place((-0.196, 0, 0.055), yaw=math.pi)
    f.disc(rear, (0, 0, 0.030), 0.128, 0.012, m["white"], line=0.012)
    bolt(f, m, rear @ place((0.011, 0, 0.030)), 0.210, "jacket")
    smiley(f, m, rear @ place((0.004, 0.165, -0.095), roll=-0.2), 0.046)
    tape_sticker(f, m, rear @ place((0.004, -0.160, -0.090), roll=0.16), 0.80)
    f.tube([b @ V((0.02, -0.085, 0.290)), b @ V((0.02, -0.060, 0.338)), b @ V((0.02, 0.060, 0.338)), b @ V((0.02, 0.085, 0.290))], (0.014,) * 4, m["dark"], line=0.009)
    wave = p.get("flag", 0.0)
    mast = [b @ V((-0.14, 0.17, 0.27)), b @ V((-0.15 - wave * 0.02, 0.172, 0.45)), b @ V((-0.17 - wave * 0.09, 0.174, 0.63))]
    f.tube(mast, (0.008, 0.007, 0.006), m["white"], line=0.007, sides=8)
    tip, sail = mast[-1], b.to_3x3()
    drift = sail @ V((-0.75, -0.55 + 0.4 * wave, 0.0)).normalized()
    f.tube([tip - V((0, 0, 0.045)), tip - V((0, 0, 0.052)) + drift * 0.090, tip - V((0, 0, 0.040)) + drift * 0.190], (0.052, 0.036, 0.002), m["jacket"], squash=0.10, up=drift.cross(V((0, 0, 1))), line=0.011)
    f.ball(place(tip), (0, 0, 0), (0.014, 0.014, 0.014), m["wheel"], line=0.007)
    if not p.get("bat"):
        club(f, m, b @ V((-0.030, 0.290, 0.500)), b @ V((0.020, 0.290, -0.200)))
        for z in (-0.08, 0.13):
            f.tube([b @ V((0.03, 0.235, z)), b @ V((0.060, 0.290, z)), b @ V((0.0, 0.350, z)), b @ V((-0.060, 0.290, z)), b @ V((-0.02, 0.235, z))], (0.012,) * 5, m["dark"], squash=0.6, line=0.007, sides=10)


def braid(f, m, D, side, sway):
    """Коса ёлочкой: фиолетовые и бирюзовые звенья через одно, у корня толще, внизу резинка и кисточка."""
    back, up = sway
    ends = [D @ V((0.000, side * 0.150, -0.075)), D @ V((-0.010 - back * 0.10, side * 0.215, -0.185 + up * 0.10)), D @ V((0.030 - back * 0.32, side * 0.262, -0.330 + up * 0.28)), D @ V((0.050 - back * 0.56, side * 0.262, -0.480 + up * 0.50))]
    count = 9
    path = []
    for i in range(count + 1):
        t = i / count * 3
        k = min(int(t), 2)
        path.append(ends[k].lerp(ends[k + 1], t - k))
    face = D.to_3x3() @ V((1, 0, 0))
    for i in range(count):
        at, way = path[i], (path[i + 1] - path[i])
        step = way.length
        way = way.normalized()
        across = way.cross(face).normalized()
        out = across.cross(way).normalized()
        size = 0.062 - 0.0030 * i
        for s in (-1, 1):  # два лепестка сходятся углом вниз
            f.tube([at + across * s * size * 0.95 - way * step * 0.35, at + across * s * size * 0.45 + way * step * 0.25, at + way * step * 0.95], (size * 0.40, size * 0.62, size * 0.22), m["tip" if i % 2 else "violet"], line=0.011, sides=16, squash=0.85, up=out)
    end, way = path[-1], (path[-1] - path[-2]).normalized()
    f.tube([end - way * 0.010, end + way * 0.016], (0.034, 0.034), m["wheel"], line=0.010)
    f.tube([end + way * 0.018, end + way * 0.060, end + way * 0.130], (0.024, 0.034, 0.002), m["tip"], line=0.010, sides=14)


def mouth(f, m, D, kind, gum):
    ink = f.stroke()
    if gum > 0:  # пузырь из жвачки
        ball = D @ V((0.128 + gum * 0.88, 0.004, -0.098 + gum * 0.10))
        f.ball(place(ball), (0, 0, 0), (gum, gum, gum * 0.96), m["gum"], line=0.013)
        f.ball(place(ball + D.to_3x3() @ V((gum * 0.62, -gum * 0.38, gum * 0.52))), (0, 0, 0), (gum * 0.14, gum * 0.20, gum * 0.16), m["white"], line=0, detail=12)
        f.tube([D @ V((0.122, -0.026, -0.098)), D @ V((0.138, 0.004, -0.100)), D @ V((0.120, 0.034, -0.096))], (0.004, 0.012, 0.004), m["lip"], line=0.004, sides=10)
        return
    if kind in ("grin", "shout"):
        deep = 0.030 if kind == "shout" else 0.018
        rim = [D @ V((0.132 - abs(y) * 0.42, y, -0.098 + 0.020 * (y / 0.05) ** 2 + 0.10 * y)) for y in (-0.052, -0.030, 0.0, 0.030, 0.056)]
        f.tube(rim, (0.006, deep * 0.9, deep, deep * 0.9, 0.006), ink if kind == "shout" else m["white"], line=0.007, sides=14)
        if kind == "shout":
            f.tube([q + D.to_3x3() @ V((0.010, 0, deep * 0.62)) for q in rim[1:4]], (0.008, 0.010, 0.008), m["white"], line=0, sides=10)
            f.ball(D, (0.142, 0.006, -0.118), (0.012, 0.024, 0.011), flat("Tongue", "#ff5a6e"), line=0, detail=14)
        else:  # щербинка
            f.tube([rim[2] + D.to_3x3() @ V((deep, 0.004, deep * 0.8)), rim[2] + D.to_3x3() @ V((deep * 1.02, 0.004, -deep * 0.8))], (0.0028, 0.0028), ink, line=0, sides=6)
    elif kind == "oh":
        f.ball(D, (0.126, 0.004, -0.104), (0.014, 0.018, 0.022), ink, line=0, detail=20)
    elif kind == "splat":  # пузырь лопнул и облепил нос
        f.ball(D, (0.128, 0.004, -0.072), (0.036, 0.062, 0.060), m["gum"], line=0.011)
        for y, z, r in ((-0.068, -0.045, 0.020), (0.070, -0.090, 0.024), (0.052, -0.026, 0.016), (-0.048, -0.118, 0.022)):
            f.ball(D, (0.122, y, z), (0.022, r, r), m["gum"], line=0.009, detail=16)
    else:  # кривая ухмылка, за щекой жвачка
        f.tube([D @ V((0.128, -0.034, -0.090)), D @ V((0.140, 0.002, -0.108)), D @ V((0.120, 0.048, -0.084))], (0.003, 0.0065, 0.0035), ink, line=0, sides=8)
        f.tube([D @ V((0.120, 0.050, -0.094)), D @ V((0.112, 0.058, -0.078))], (0.004, 0.002), ink, line=0, sides=6)


def eye(f, m, D, side, look, lid, big):
    """Глаз с янтарной радужкой и стрелкой."""
    at = V((0.124, side * 0.070, -0.004))
    wide, tall = 0.043 * big, 0.052 * big
    f.eye(D, at, side * 0.44, wide, tall, look=look, lid=min(lid, 0.6), blink=lid > 0.9, lid_color=m["skin"], pupil=m["iris"], slant=side * -0.14)
    if lid <= 0.9:
        frame = D @ place(at, yaw=side * 0.44, roll=side * -0.14)
        gaze = V((0.0200, look[0] * wide * 0.5, look[1] * tall * 0.4 - tall * 0.08))
        f.ball(frame, gaze, (0.004, wide * 0.30, tall * 0.36), m["dark"], line=0, detail=18)
        f.ball(frame, gaze + V((0.0035, -wide * 0.20, tall * 0.25)), (0.003, wide * 0.17, tall * 0.17), m["white"], line=0, detail=10)
    corner = D @ V((0.100, side * (0.070 + 0.046 * big), 0.016))  # стрелка и две ресницы
    turn = D.to_3x3()
    f.tube([D @ V((0.126, side * (0.070 + 0.022 * big), 0.036 * big - 0.004)), corner, corner + turn @ V((-0.018, side * 0.032, 0.026))], (0.004, 0.0085, 0.0012), f.stroke(), line=0, sides=8)
    f.tube([corner + turn @ V((0.004, side * -0.004, -0.010)), corner + turn @ V((-0.012, side * 0.024, 0.000))], (0.0060, 0.0010), f.stroke(), line=0, sides=6)


def helmet(f, m, D, p):
    """Шлем: купол с белой полосой, вентиляция, молния на лбу и крылышки, как у Гермеса."""
    cap = D @ place((-0.012, 0, 0.026), pitch=-0.13)  # сдвинут на затылок: видны брови
    turn = cap.to_3x3()
    f.loft([
        (cap, -0.012, 0, 0.044, 0.178, 0.178), (cap, -0.012, 0, 0.100, 0.184, 0.184), (cap, -0.014, 0, 0.165, 0.166, 0.165), (cap, -0.016, 0, 0.215, 0.126, 0.125),
        (cap, -0.018, 0, 0.246, 0.070, 0.069), (cap, -0.018, 0, 0.256, 0.020, 0.020),
    ], m["helmet"], sides=56)
    f.loft([(cap, -0.012, 0, 0.034, 0.187, 0.187), (cap, -0.012, 0, 0.060, 0.190, 0.190)], m["trim"], line=0.012, sides=56)

    def on_dome(a, y):  # точка купола: a — от лба к затылку
        r = 0.190 * math.cos(math.asin(min(1.0, abs(y) / 0.190)))
        return V((-0.014 + math.cos(a) * r, y, 0.070 + math.sin(a) * r * 0.985))

    f.tube([cap @ on_dome(a, 0.0) for a in (0.62, 1.0, 1.5, 2.0, 2.6, 3.0)], (0.024,) * 6, m["trim"], squash=0.22, up=turn @ V((0.3, 0, 1)), line=0.006, sides=12)
    for y in (-0.082, 0.082):  # вентиляция: утопленные овалы
        for a in (0.95, 1.50, 2.05):
            spot, near = on_dome(a, y), on_dome(a + 0.1, y)
            out = (spot - V((-0.014, 0, 0.070))).normalized()
            along = (near - spot).normalized()
            frame = cap @ mathutils.Matrix((*zip(out, along, out.cross(along), spot), (0, 0, 0, 1)))
            f.ball(frame, (-0.002, 0, 0), (0.007, 0.034, 0.017), m["dark"], line=0.005, detail=18)
    f.tube([cap @ V((0.130, -0.118, 0.044)), cap @ V((0.205, -0.060, 0.030)), cap @ V((0.216, 0.0, 0.026)), cap @ V((0.205, 0.060, 0.030)), cap @ V((0.130, 0.118, 0.044))], (0.010, 0.026, 0.030, 0.026, 0.010), m["shield"], squash=0.36, up=turn @ V((0.3, 0, 1)), line=0.011)
    bolt(f, m, cap @ place((0.176, 0, 0.116), pitch=-0.30), 0.092, "wheel")
    flap = p.get("wings", 0.0)
    for side in (1, -1):
        root = cap @ V((-0.020, side * 0.182, 0.092))
        for k, long in enumerate((0.235, 0.185, 0.130)):  # перья веером: верхнее самое длинное
            lift = 0.95 - k * 0.42 + flap * (1.0 - k * 0.2)
            way = turn @ V((-math.cos(lift) * 0.92, side * 0.42, math.sin(lift)))
            way.normalize()
            base = root + turn @ V((0.014 - k * 0.018, side * 0.010, 0.016 - k * 0.022))
            f.tube([base, base + way * long * 0.50 + turn @ V((0, 0, 0.012)), base + way * long], (0.026, 0.033, 0.003), m["trim"], squash=0.34, up=turn @ V((0.75, side * 0.65, 0.1)), line=0.011, sides=16)
        f.ball(cap, (-0.016, side * 0.190, 0.090), (0.034, 0.018, 0.034), m["wheel"], line=0.010)
        f.tube([D @ V((0.034, side * 0.164, 0.040)), D @ V((0.050, side * 0.142, -0.060)), D @ V((0.060, side * 0.056, -0.156))], (0.0085,) * 3, m["dark"], squash=0.5, line=0.005, sides=10)
    f.box(D @ place((0.066, 0, -0.163), pitch=0.2), (0, 0, 0), (0.030, 0.050, 0.020), m["wheel"], line=0.007, bevel=0.005)


def head(f, m, D, p):
    kind, lid_left, lid_right, brow_left, brow_right, anger, gaze, big = p["face"]
    turn = D.to_3x3()
    f.tube([D @ V((-0.030, 0, -0.190)), D @ V((-0.004, 0, -0.080))], (0.043, 0.046), m["skin"])
    f.loft([
        (D, 0.058, 0, -0.150, 0.030, 0.026), (D, 0.048, 0, -0.134, 0.064, 0.058), (D, 0.032, 0, -0.092, 0.110, 0.110), (D, 0.016, 0, -0.036, 0.139, 0.144),
        (D, 0.006, 0, 0.040, 0.148, 0.149), (D, -0.004, 0, 0.115, 0.136, 0.138), (D, -0.010, 0, 0.168, 0.090, 0.093), (D, -0.012, 0, 0.188, 0.038, 0.040),
    ], m["skin"], sides=56)
    for side in (1, -1):
        f.ball(D, (-0.014, side * 0.150, -0.034), (0.028, 0.019, 0.038), m["skin"], line=0.011, turn=(0, 0, side * 0.3))
        f.ball(D, (0.112, side * 0.102, -0.066), (0.010, 0.030, 0.016), m["blush"], line=0, turn=(0, 0, side * 0.70))
        eye(f, m, D, side, (-0.15 * side + gaze[0], gaze[1]), lid_left if side > 0 else lid_right, big)
        lift = brow_left if side > 0 else brow_right
        inner = V((0.148, side * 0.032, 0.060 + lift - 0.022 * anger))
        middle = V((0.140, side * 0.074, 0.088 + lift))
        outer = V((0.104, side * 0.118, 0.074 + lift * 0.7 + 0.004 * anger))
        if side > 0:
            f.tube([D @ inner, D @ middle, D @ outer], (0.010, 0.0150, 0.003), m["hair"], line=0, squash=0.6)
        else:  # бровь с прорезью
            f.tube([D @ inner, D @ inner.lerp(middle, 0.6), D @ middle.lerp(outer, 0.10)], (0.010, 0.0150, 0.013), m["hair"], line=0, squash=0.6)
            f.tube([D @ middle.lerp(outer, 0.46), D @ outer], (0.011, 0.003), m["hair"], line=0, squash=0.6)
    f.tube([D @ V((0.158, -0.018, -0.048)), D @ V((0.174, 0.0, -0.055)), D @ V((0.158, 0.018, -0.048))], (0.003, 0.0065, 0.003), flat("IskNose", "#6e3820"), line=0, sides=8)
    mouth(f, m, D, kind, p.get("gum", 0.0))
    # Волосы выбиваются из-под шлема: завиток на лоб и пряди перед ушами.
    f.tube([D @ V((0.128, 0.098, 0.074)), D @ V((0.158, 0.056, 0.062)), D @ V((0.170, 0.010, 0.044)), D @ V((0.168, -0.014, 0.016))], (0.012, 0.020, 0.017, 0.002), m["tip"], squash=0.55, up=turn @ V((1, 0, 0.3)), line=0.010, sides=14)
    f.tube([D @ V((0.112, 0.122, 0.070)), D @ V((0.140, 0.098, 0.054)), D @ V((0.150, 0.066, 0.030))], (0.010, 0.017, 0.002), m["violet"], squash=0.55, up=turn @ V((1, 0, 0.3)), line=0.010, sides=14)
    for side in (1, -1):
        f.tube([D @ V((0.050, side * 0.140, 0.040)), D @ V((0.062, side * 0.150, -0.020)), D @ V((0.080, side * 0.138, -0.066))], (0.018, 0.020, 0.002), m["violet"], squash=0.5, up=turn @ V((0.3, side, 0)), line=0.009, sides=12)
        braid(f, m, D, side, p.get("braids", (0.0, 0.0)))
    helmet(f, m, D, p)


def film_can(f, m, at, spin, tilt=0.0):
    """Коробка с плёнкой: её и доставляет Искра."""
    c = place(at, pitch=tilt) @ place((0, 0, 0), yaw=spin)
    up = c @ mathutils.Matrix.Rotation(-math.pi / 2, 4, "Y")  # диск осью вверх
    f.disc(up, (0, 0, 0), 0.158, 0.052, m["tin"], line=0.014, sides=48)
    f.disc(up, (0.004, 0, 0), 0.161, 0.018, m["jacket"], line=0, sides=48)
    f.disc(up, (0.029, 0, 0), 0.132, 0.008, m["tin"], line=0.006, sides=48)
    f.disc(up, (0.034, 0, 0), 0.054, 0.006, m["wheel"], line=0.006, sides=32)
    f.box(c, (0.0, -0.094, 0.036), (0.130, 0.048, 0.006), m["trim"], line=0.005, bevel=0.002)


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    chest = C.to_3x3()
    for side, foot, pitch, yaw in p["feet"]:
        leg_of(f, m, H, p, side, foot, pitch, yaw)
    f.loft([(H, 0, 0, -0.060, 0.104, 0.132), (H, 0, 0, 0.0, 0.104, 0.130), (H, 0, 0, 0.055, 0.090, 0.108)], m["shorts"])
    if not p.get("bare"):
        bag(f, m, C, p)
    # Белая футболка с молнией, бомбер на резинке: фиолетовые плечи, белый кант, молния на полах, карманы.
    f.loft([(H, 0.0, 0, 0.000, 0.098, 0.116), (H, 0.0, 0, 0.060, 0.096, 0.112), (C, 0.0, 0, -0.080, 0.098, 0.118), (C, 0.0, 0, 0.03, 0.100, 0.128), (C, 0.0, 0, 0.125, 0.056, 0.074)], m["shirt"])
    bolt(f, m, C @ place((0.106, 0.0, -0.020), pitch=-0.06), 0.120, "jacket")
    for side in (1, -1):
        f.loft([(H, -0.012, side * 0.076, 0.030, 0.108, 0.074, 2.4), (H, -0.016, side * 0.090, 0.082, 0.126, 0.088, 2.4), (C, -0.012, side * 0.092, -0.050, 0.126, 0.090, 2.4), (C, -0.010, side * 0.086, 0.045, 0.112, 0.088, 2.3)], m["jacket"])
        f.loft([(C, -0.010, side * 0.086, 0.032, 0.116, 0.091, 2.3), (C, -0.006, side * 0.078, 0.085, 0.098, 0.086, 2.2), (C, -0.006, side * 0.060, 0.130, 0.064, 0.066)], m["panel"], line=0.014)
        f.loft([(C, -0.010, side * 0.086, 0.026, 0.1175, 0.0925, 2.3), (C, -0.010, side * 0.086, 0.043, 0.1165, 0.0915, 2.3)], m["trim"], line=0.006)
        f.loft([(H, -0.012, side * 0.076, z, 0.111, 0.077, 2.4) for z in (-0.006, 0.036)], m["rib"], line=0.012)
        f.tube([H @ V((0.104, side * 0.030, 0.040)), C @ V((0.120, side * 0.036, -0.060)), C @ V((0.108, side * 0.040, 0.050)), C @ V((0.074, side * 0.046, 0.115))], (0.006, 0.007, 0.007, 0.006), m["wheel"], line=0.005, sides=8)
        f.box(H @ place((0.108, side * 0.098, 0.088), yaw=side * 0.45, roll=side * 0.25), (0, 0, 0), (0.012, 0.050, 0.012), m["trim"], line=0.006, bevel=0.004)
        # Лямка короба: через плечо и под мышку.
        f.tube([C @ V((-0.120, side * 0.100, 0.120)), C @ V((-0.010, side * 0.104, 0.168)), C @ V((0.096, side * 0.104, 0.090)), C @ V((0.110, side * 0.120, -0.010)), C @ V((0.050, side * 0.172, -0.075)), C @ V((-0.060, side * 0.170, -0.090))], (0.020, 0.024, 0.022, 0.020, 0.018, 0.018), m["dark"], squash=0.35, up=chest @ V((1, side * 0.5, 0.3)), line=0.009, per=8)
        f.box(C @ place((0.122, side * 0.114, 0.030), yaw=side * 0.40), (0, 0, 0), (0.014, 0.050, 0.034), m["wheel"], line=0.007, bevel=0.005)
    f.tube([C @ V((0.070, 0.060, 0.112)), C @ V((0.0, 0.094, 0.146)), C @ V((-0.080, 0.0, 0.144)), C @ V((0.0, -0.094, 0.146)), C @ V((0.070, -0.060, 0.112))], (0.018, 0.032, 0.040, 0.032, 0.018), m["rib"], squash=0.85)
    # Руки: рукава поддёрнуты до локтя, перчатки с розовой накладкой.
    for side in (1, -1):
        doing = p["hands"][side]
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z + p.get("shrug", 0.0)))
        elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
        way = (wrist - elbow).normalized()
        plane = (elbow - shoulder).cross(wrist - elbow)
        plane = plane.normalized() if plane.length > 1e-4 else chest @ V((0, 0, 1))
        f.tube([elbow, wrist - way * 0.004], (0.037, 0.031), m["skin"], up=plane)
        f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.40)], (0.068, 0.066, 0.058, 0.057), m["jacket"], up=plane, per=10)
        f.tube([shoulder + (shoulder - elbow).normalized() * 0.01, shoulder.lerp(elbow, 0.32)], (0.071, 0.070), m["panel"], up=plane, line=0.013)
        f.tube([elbow.lerp(wrist, 0.36), elbow.lerp(wrist, 0.50)], (0.056, 0.052), m["rib"], line=0.011, up=plane)
        f.tube([wrist - way * 0.034, wrist + way * 0.002], (0.043, 0.044), m["helmet"], line=0.011, up=plane)
        frame = f.hand(wrist + way * 0.014, doing["facing"], doing["back"], m["glove"], size=1.22, reach=1.05, left=(side > 0) != doing.get("swap", False), thumb=doing.get("thumb", 0.7), fingers=doing["fingers"], spread=0.20, fans=doing.get("fans"))
        f.ball(frame, (0.046, 0, 0.030), (0.034, 0.036, 0.014), m["jacket"], line=0.007, detail=18)
    if p.get("can"):
        film_can(f, m, *p["can"])
    if p.get("bat"):
        club(f, m, *p["bat"], p.get("heavy", 1.0))
    if p.get("swoosh"):
        swoosh(f, m, p["swoosh"])
    for row in p.get("sparks", ()):  # искры из-под колёс: (откуда, куда, толщина)
        f.tube([V(row[0]), V(row[0]).lerp(V(row[1]), 0.4), V(row[1])], (0.004, row[2], 0.002), m["wheel"], line=0.010, sides=10)
    head(f, m, D, p)


SMIRK = ("smirk", 0.26, 0.16, 0.002, 0.026, 0.1, (0.05, 0.02), 1.0)
REST = ((0.35, 0.45), (0.35, 0.50), (0.40, 0.50), (0.45, 0.55))
POINT = ((0.02, 0.04), (1.40, 1.45), (1.45, 1.45), (1.50, 1.45))


def portrait():
    """Поза для знакомства: рука в бок, на пальце другой вертится коробка с плёнкой, ролик упёрт носком в пол."""
    H = place((-0.01, -0.035, 0.775), pitch=0.02, roll=0.13, yaw=0.02)
    C = H @ place((0.0, 0.004, 0.245), pitch=-0.03, roll=-0.21, yaw=-0.16)
    D = C @ place((0.040, 0, 0.222), pitch=0.03, roll=0.12, yaw=-0.22)
    wrist = C @ V((0.150, 0.300, 0.170))
    return {
        "H": H, "C": C, "D": D, "feet": [(-1, V((0.03, -0.090, ANKLE)), 0.0, -0.20), (1, V((0.040, 0.250, ANKLE + 0.065)), 0.60, 0.55)],
        "hands": {
            -1: {"at": H @ V((0.035, -0.185, 0.070)), "pole": V((-0.6, -1.0, 0.1)), "facing": V((0.80, 0.30, -0.50)), "back": V((0.25, -0.85, 0.35)), "fingers": REST, "thumb": 0.9},
            1: {"at": wrist, "pole": V((-0.3, 0.8, -0.8)), "facing": V((0.05, 0.05, 1.0)), "back": V((-0.7, 0.7, 0.0)), "fingers": POINT, "thumb": 0.5},
        },
        "can": (wrist + V((0.006, 0.030, 0.208)), 0.5, 0.10), "face": SMIRK, "gum": 0.0, "braids": (0.06, 0.05), "flag": 0.4, "wings": 0.1,
    }


def badge():
    """Фото на бейдж: сдвинула шлем пальцем, подмигнула и выдула пузырь прямо в объектив."""
    H = place((-0.01, -0.035, 0.775), roll=0.06)
    C = H @ place((0.0, 0.004, 0.245), pitch=-0.02, roll=-0.12, yaw=-0.22)
    D = C @ place((0.040, 0, 0.222), pitch=0.02, roll=0.20, yaw=-0.26)
    return {
        "H": H, "C": C, "D": D, "feet": [(-1, V((0.0, -0.09, ANKLE)), 0.0, 0.0), (1, V((0.0, 0.09, ANKLE)), 0.0, 0.0)], "bare": True,
        "hands": {
            -1: {"at": H @ V((0.035, -0.185, 0.070)), "pole": V((-0.6, -1.0, 0.1)), "facing": V((0.80, 0.30, -0.50)), "back": V((0.25, -0.85, 0.35)), "fingers": REST, "thumb": 0.9},
            1: {"at": D @ V((0.090, 0.235, -0.030)), "pole": V((-0.2, 0.9, -0.8)), "facing": V((0.15, -0.35, 0.95)), "back": V((-0.4, 0.85, 0.3)), "fingers": POINT, "thumb": 0.5},
        },
        "face": ("smirk", 0.24, 1.0, 0.020, 0.0, 0.0, (0.0, 0.0), 1.04), "gum": 0.062, "braids": (0.0, 0.06), "wings": 0.25,
    }


FACES = (  # выражения для знакомства
    {"face": ("smirk", 0.28, 1.0, 0.018, 0.0, 0.0, (0.05, 0.0), 1.0), "gum": 0.0},
    {"face": ("smirk", 0.40, 0.40, 0.0, 0.0, 0.0, (-0.1, 0.0), 1.0), "gum": 0.105},
    {"face": ("shout", 0.05, 0.05, 0.016, 0.016, 0.8, (0.0, 0.05), 1.06), "gum": 0.0, "wings": 0.4},
    {"face": ("splat", 0.0, 0.0, 0.032, 0.032, -0.8, (0.0, -0.5), 1.14), "gum": 0.0, "wings": -0.5},
)
