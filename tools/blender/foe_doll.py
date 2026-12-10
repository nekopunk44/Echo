"""Кукла («Ужасы»): фарфор на шарнирах, дёргается, как в покадровом мультике. Один глаз выпал и болтается на пружине, от глазницы
пошла трещина; в спине заводной ключ с биркой проката, нож не по росту.

build(f, p): H, C, D — таз, грудь, шея; hands, feet — как у героев; key — поворот ключа; eye — куда качнулся глаз на пружине;
curls — насколько локоны отлетели назад; skirt — куда отнесло юбку; pinch — точка подола, который держит левая рука.
"""

import math

import bmesh
from foe_kit import FIST, REACH, common, held, paw, rental_tag, shell, splat
from guard import on, seat, shape, wrap
from hero_kit import CANVAS, HAIR, PLAIN, RUBBER, STEEL, TAILOR, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.240, 0.235, 0.200, 0.200
SHOULDER = V((-0.004, 0.128, 0.098))


def paints():
    return {
        **common(),
        "clay": flat("DoClay", "#fff0f0", RUBBER), "joint": flat("DoJoint", "#c9b0e6", RUBBER), "blush": flat("DoBlush", "#ff9dba", PLAIN), "lip": flat("DoLip", "#e8174a", PLAIN), "crack": flat("ButThread", "#2a1030", PLAIN), "socket": flat("FoePit", "#150a2a"),
        "dress": flat("DoDress", "#ff4f9a", CANVAS), "dress_low": flat("DoDressLow", "#b31c68", CANVAS), "lace": flat("DoLace", "#fff6ff", TAILOR), "lace_low": flat("DoLaceLow", "#d9c2f0", TAILOR), "heart": flat("DoHeart", "#ff2e60", PLAIN),
        "hair": flat("DoHair", "#ff8a1a", HAIR), "hair_low": flat("DoHairLow", "#c4540c", HAIR), "bow": flat("DoBow", "#18cfe0", TAILOR), "bow_low": flat("DoBowLow", "#0b86a8", TAILOR), "iris": flat("DoIris", "#18cfe0", PLAIN), "lid": flat("DoLid", "#e9a8cf", PLAIN),
        "shoe": flat("DoShoe", "#2a1650", RUBBER), "sole": flat("DoSole", "#ff4f9a", RUBBER), "steel": flat("ButSteel", "#c3cdf5", STEEL), "steel_low": flat("ButSteelLow", "#8390d0", STEEL), "handle": flat("DoHandle", "#5a2ab8", RUBBER), "spring": flat("GuSteel", "#b4c0fa", RUBBER),
    }


def dress_rows(H, C, skirt, sit=0.0):
    """Платье: 0 — подол, 3 — талия, 7 — ворот. sit — села: юбка легла на пол кругом."""
    low, far = 1 - 0.62 * sit, 1 + 0.42 * sit
    return (
        (H, -0.012 + skirt, -0.185 * low, 0.282 * far, 0.292 * far), (H, -0.006 + skirt * 0.6, -0.100 * low, 0.246 * far, 0.256 * far), (H, skirt * 0.2, 0.010 * sit, 0.176, 0.184), (H, 0.002, 0.078, 0.104, 0.114),
        (C, 0.004, 0.010, 0.106, 0.122), (C, 0.004, 0.080, 0.106, 0.136), (C, -0.004, 0.142, 0.072, 0.092), (C, -0.006, 0.176, 0.046, 0.050),
    )


def head_rows(D):
    """Голова: 0 — подбородок, 3 — самое широкое место, 7 — макушка. a = 0 — лицо."""
    return tuple((D, x, z + 0.185, rx, ry) for x, z, rx, ry in (
        (0.045, -0.178, 0.050, 0.052), (0.034, -0.150, 0.108, 0.108), (0.014, -0.090, 0.164, 0.166), (0.002, 0.000, 0.194, 0.200), (-0.004, 0.080, 0.190, 0.198), (-0.010, 0.142, 0.152, 0.160), (-0.012, 0.182, 0.092, 0.098), (-0.012, 0.198, 0.034, 0.036),
    ))


def blot(f, rows, points, material, grow):
    """Плоская краска на фарфоре по точкам (t, a)."""
    bm = bmesh.new()
    t, a = (sum(q[n] for q in points) / len(points) for n in (0, 1))
    middle = bm.verts.new(on(rows, t, a, grow + 0.0015))
    half = [bm.verts.new(on(rows, t + (x - t) * 0.55, a + (y - a) * 0.55, grow + 0.001)) for x, y in points]
    edge = [bm.verts.new(on(rows, x, y, grow)) for x, y in points]
    for k in range(len(points)):
        n = (k + 1) % len(points)
        bm.faces.new((middle, half[k], half[n]))
        bm.faces.new((half[k], edge[k], edge[n], half[n]))
    f.mesh(bm, material, 0)


def oval(t, a, tall, wide, tilt=0.0, count=32):
    return [(t + tall * math.sin(q) + tilt * math.cos(q), a + wide * math.cos(q)) for q in [math.tau * k / count for k in range(count)]]


def shoe(f, m, ankle, pitch, yaw, leg):
    """Туфелька с ремешком: круглый нос, розовая подошва, белый носок с кружевом."""
    f.tube([ankle + leg * 0.115, ankle + leg * 0.05, ankle], (0.050, 0.043, 0.044), m["lace"], line=0.012)
    f.tube([ankle + leg * 0.092, ankle + leg * 0.122], (0.052, 0.062), m["lace"], line=0.011, sides=24, caps=False)
    a = place(ankle, pitch=pitch, yaw=yaw)
    f.tube([a @ V((-0.026, 0, -0.030)), a @ V((0.040, 0, -0.032)), a @ V((0.098, 0, -0.038))], (0.046, 0.051, 0.050), m["shoe"], squash=0.80, line=0.013)
    f.outsole(a @ place((0.036, 0, 0)), [(-0.082, 0.0), (-0.079, 0.004), (-0.063, 0.004), (-0.060, 0.0)], m["sole"], length=0.114, width=0.056, line=0.011)
    f.tube([a @ V((0.018, -0.050, -0.024)), a @ V((0.026, -0.030, 0.012)), a @ V((0.028, 0, 0.022)), a @ V((0.026, 0.030, 0.012)), a @ V((0.018, 0.050, -0.024))], (0.012,) * 5, m["shoe"], line=0.008, sides=12)
    f.ball(a, (0.026, 0.044, -0.002), (0.012, 0.009, 0.012), m["yellow"], line=0.006, detail=14)


def ball_joint(f, m, at, r):
    f.ball(place(at), (0, 0, 0), (r, r, r), m["joint"], line=0.011, detail=24)


def legs(f, m, H, p):
    for side, foot, pitch, yaw in p["feet"]:
        hip = H @ V((0.0, side * 0.076, -0.040))
        knee, ankle = bent(hip, foot, THIGH, SHIN, H.to_3x3() @ V((1, side * p.get("knock", -0.25), 0)))
        up, leg = (hip - knee).normalized(), (knee - ankle).normalized()
        f.tube([hip, knee + up * 0.030], (0.062, 0.044), m["clay"], line=0.014)
        ball_joint(f, m, knee, 0.045)
        f.tube([knee - leg * 0.028, ankle + leg * 0.080], (0.043, 0.038), m["clay"], line=0.014)
        shoe(f, m, ankle, pitch, yaw, leg)


def dress(f, m, H, C, p):
    skirt = p.get("skirt", 0.0)
    rows = dress_rows(H, C, skirt, p.get("sit", 0.0))
    pinch = p.get("pinch")
    pleats = lambda t, a: 0.021 * max(0.0, 1 - t / 2.8) ** 0.8 * math.sin(a * 13 + 0.4)  # noqa: E731
    lifted = lambda t, a: pleats(t, a) + (0.120 * max(0.0, 1 - t / 2.0) * math.exp(-(((a - pinch + math.pi) % math.tau - math.pi) / 0.30) ** 2) if pinch is not None else 0.0)  # noqa: E731
    under = tuple((fr, x, z - 0.034 * (1 - 0.7 * p.get("sit", 0.0)), rx * 0.93, ry * 0.93) for fr, x, z, rx, ry in rows[:3])
    shell(f, under, 0.0, 2.0, 0.0, m["lace"], steps=12, sides=120, ripple=lambda t, a: 0.016 * math.sin(a * 17) * max(0.0, 1 - t / 1.6) + 0.8 * (lifted(t, a) - pleats(t, a)))
    shell(f, rows, 0.0, 7.0, 0.0, m["dress"], steps=48, sides=130, ripple=lifted, line=0.015)
    shell(f, rows, 0.16, 0.40, 0.005, m["lace"], steps=3, sides=130, ripple=lifted, line=0, caps=False)
    shell(f, rows, 0.62, 0.72, 0.005, m["dress_low"], steps=2, sides=130, ripple=lifted, line=0, caps=False)
    # Передник с сердцем и лента с бантом сзади.
    side = lambda t: 0.86 - 0.16 * min(t, 3.0) / 3.0  # noqa: E731
    wrap(f, tuple((fr, x, z, rx + 0.022 * max(0.0, 1 - i / 3), ry + 0.022 * max(0.0, 1 - i / 3)) for i, (fr, x, z, rx, ry) in enumerate(rows)), (0.55, 3.05), lambda t: -side(t), side, 0.022, m["lace"], line=0.013, thick=0.020, steps=(24, 36))
    wrap(f, rows, (3.0, 5.35), lambda t: -0.52, lambda t: 0.52, 0.011, m["lace"], line=0.013, thick=0.014, steps=(16, 20))
    heart = [(4.45 + 0.052 * (13 * math.cos(q) - 5 * math.cos(2 * q) - 2 * math.cos(3 * q) - math.cos(4 * q)), 0.0185 * 16 * math.sin(q) ** 3) for q in [math.tau * k / 40 for k in range(40)]]
    blot(f, rows, heart, m["heart"], 0.017)
    shell(f, rows, 2.86, 3.36, 0.013, m["bow"], steps=4, line=0.011)
    shell(f, tuple((fr, x, z, rx, ry) for fr, x, z, rx, ry in ((C, -0.004, 0.128, 0.128, 0.162), (C, -0.004, 0.156, 0.094, 0.112), (C, -0.006, 0.184, 0.050, 0.054))), 0.0, 2.0, 0.0, m["lace"], steps=8, sides=90, ripple=lambda t, a: 0.010 * math.sin(a * 13) * (1 - t / 2), line=0.012)
    f.ball(C, (0.098, 0, 0.142), (0.020, 0.024, 0.022), m["heart"], line=0.009, detail=20)
    return rows


def ribbon_bow(f, L, k, material, low, tails=True):
    """Бант в плоскости yz системы L."""
    turn = L.to_3x3()
    for s in (1, -1):
        f.tube([L @ V(q) for q in ((0, 0, 0), (0.010, s * 0.060 * k, 0.048 * k), (0.006, s * 0.128 * k, 0.040 * k), (0.004, s * 0.130 * k, -0.022 * k), (0.008, s * 0.058 * k, -0.026 * k), (0, 0, 0))], [r * k for r in (0.014, 0.032, 0.026, 0.024, 0.030, 0.014)], material, squash=0.52, up=turn @ V((1, 0, 0)), line=0.012, per=8)
        if tails:
            f.tube([L @ V(q) for q in ((0, 0, 0), (0.004, s * 0.036 * k, -0.070 * k), (0.0, s * 0.062 * k, -0.135 * k))], [r * k for r in (0.014, 0.024, 0.030)], low, squash=0.34, up=turn @ V((1, 0, 0)), line=0.011)
    f.ball(L, (0.012, 0, 0.002), (0.022 * k, 0.026 * k, 0.026 * k), material, line=0.011, detail=20)


def key(f, m, rows, turned):
    K = seat(rows, 4.65, math.pi, -0.01, roll=turned)
    f.tube([K @ V((0, 0, 0)), K @ V((0.105, 0, 0))], (0.017, 0.017), m["yellow"], line=0.010, sides=16)
    f.disc(K, (0.026, 0, 0), 0.030, 0.014, m["yellow"], line=0.009, sides=26)
    for s in (1, -1):
        ring = [K @ V((0.122, s * 0.070 + math.cos(a) * 0.050, math.sin(a) * 0.046)) for a in [math.tau * i / 20 for i in range(21)]]
        f.tube(ring, (0.019, 0.019), m["yellow"], line=0.011, caps=False, per=2, sides=14, up=K.to_3x3() @ V((1, 0, 0)))
    rental_tag(f, m, place(K @ V((0.130, -0.110, -0.010)), yaw=math.pi - 0.5), 0.10, 0.80)


def knife(f, m, L, k=1.0):
    """Кухонный нож: рукоять — ось z, режет по +y."""
    f.tube([L @ V((0, -0.002, -0.070 * k)), L @ V((0, 0, 0.0)), L @ V((0, 0, 0.064 * k))], (0.023 * k, 0.019 * k, 0.021 * k), m["handle"], line=0.012)
    f.box(L, (0, 0.004 * k, 0.078 * k), (0.034 * k, 0.074 * k, 0.020 * k), m["yellow"], line=0.009, bevel=0.005)
    blade = [(-0.028, 0.086), (-0.030, 0.360), (-0.020, 0.430), (0.004, 0.400), (0.032, 0.320), (0.046, 0.220), (0.048, 0.120), (0.040, 0.086)]
    shape(f, L, [(y * k, z * k) for y, z in blade], 0.018 * k, m["steel"], line=0.014)
    shape(f, L, [(y * k, z * k) for y, z in ((0.040, 0.086), (0.048, 0.120), (0.046, 0.220), (0.032, 0.320), (0.004, 0.400), (-0.020, 0.430), (-0.006, 0.380), (0.014, 0.310), (0.026, 0.220), (0.028, 0.110))], 0.024 * k, m["white"], line=0)
    shape(f, L, [(y * k, z * k) for y, z in ((-0.022, 0.100), (-0.024, 0.200), (0.018, 0.150), (0.022, 0.100))], 0.022 * k, m["steel_low"], line=0)


def arms(f, m, C, p):
    for side in (1, -1):
        doing = p["hands"][side]
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
        elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
        high, way = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
        f.tube([shoulder + high * 0.02, elbow - high * 0.022], (0.040, 0.032), m["clay"], line=0.013)
        ball_joint(f, m, elbow, 0.034)
        f.tube([elbow + way * 0.022, wrist - way * 0.012], (0.031, 0.029), m["clay"], line=0.013)
        ball_joint(f, m, wrist, 0.029)
        f.ball(place(shoulder + high * 0.012), (0, 0, 0), (0.074, 0.072, 0.072), m["dress"], line=0.014)  # рукав-фонарик
        f.tube([shoulder + high * 0.066, shoulder + high * 0.086], (0.050, 0.055), m["lace"], line=0.010, sides=24)
        hand = paw(f, wrist + way * 0.024, doing["facing"], doing["back"], m["clay"], 0.98, side > 0, doing["fingers"], doing.get("thumb", "open"), doing.get("spread", 0.10))
        if side < 0 and p.get("knife"):
            knife(f, m, held(hand), p["knife"])


def head(f, m, D, p):
    rows = head_rows(D)
    turn = D.to_3x3()
    f.tube([D @ V((-0.006, 0, -0.075)), D @ V((0, 0, 0.030))], (0.036, 0.038), m["joint"], line=0.012)
    shell(f, rows, 0.0, 7.0, 0.0, m["clay"], steps=40, sides=80, line=0.015)
    hair(f, m, D, rows, p.get("curls", 0.0))
    face(f, m, D, rows, p)
    ribbon_bow(f, place(D @ V((0.030, 0, 0.418)), pitch=-0.25) @ place((0, 0, 0)), 1.15, m["bow"], m["bow_low"], False)
    return turn


def face(f, m, D, rows, p):
    turn = D.to_3x3()
    look = p.get("look", (0.0, 0.0))
    # Целый глаз: стеклянный, с тяжёлым веком и ресницами.
    t, a = 3.05, 0.43
    for tall, wide, name, lift in ((0.86, 0.290, "crack", 0.003), (0.74, 0.250, "white", 0.006)):
        blot(f, rows, oval(t, a, tall, wide), m[name], lift)
    x, y = a - 0.03 + look[0] * 0.08, t - 0.08 + look[1] * 0.2
    for tall, wide, name, lift in ((0.52, 0.165, "crack", 0.009), (0.44, 0.140, "iris", 0.011), (0.24, 0.078, "socket", 0.013)):
        blot(f, rows, oval(y, x, tall, wide), m[name], lift)
    blot(f, rows, oval(y + 0.20, x - 0.055, 0.12, 0.042), m["white"], 0.015)
    lid = p.get("lid", 0.30)
    arc = [(t + 0.80 * math.sin(q), a + 0.275 * math.cos(q)) for q in [math.pi * k / 16 for k in range(17)]]
    edge = [(t + 0.80 * (1 - 2 * lid) * math.sin(q) + 0.05, a - 0.275 * math.cos(q)) for q in [math.pi * k / 16 for k in range(17)]]
    blot(f, rows, arc + edge[1:-1], m["lid"], 0.016)
    f.tube([on(rows, *q, 0.017) for q in edge], (0.004, 0.0085, 0.0085, 0.004), m["crack"], line=0, per=2, sides=10)
    for k in (3, 6, 10, 13):
        root = on(rows, *arc[k], 0.010)
        f.tube([root, root + (root - D @ V((0, 0, 0.185))).normalized() * 0.016 + turn @ V((0, (8 - k) * 0.0040, 0.034))], (0.0075, 0.001), m["crack"], line=0, sides=8)
    # Пустая глазница, трещины от неё и глаз на пружине.
    t, a = 3.05, -0.43
    blot(f, rows, [(q[0] * 1.0 + 0.05 * math.sin(n * 2.1), q[1] + 0.012 * math.cos(n * 3.3)) for n, q in enumerate(oval(t, a, 0.92, 0.305))], m["joint"], 0.003)
    blot(f, rows, oval(t, a, 0.76, 0.250), m["socket"], 0.007)
    for line in ([(3.80, -0.55), (4.20, -0.50), (4.42, -0.66), (4.90, -0.60)], [(2.62, -0.62), (2.25, -0.80), (1.95, -0.74), (1.55, -0.92)], [(2.35, -0.40), (2.05, -0.46), (1.80, -0.36)], [(4.20, -0.50), (4.35, -0.34)], [(2.25, -0.80), (2.30, -1.00)]):
        f.tube([on(rows, *q, 0.003) for q in line], [0.0085 - 0.006 * i / (len(line) - 1) for i in range(len(line))], m["crack"], line=0, per=1, sides=8)
    start = on(rows, t - 0.05, a, -0.010)
    out = turn @ V((math.cos(a - 0.42), math.sin(a - 0.42), 0))
    away = V(p.get("eye", (0.0, 0.0, 0.0)))
    path = [start, start + turn @ V((0.062, -0.030, -0.006)) + away * 0.2, start + out * 0.105 + V((0, 0, -0.072)) + away * 0.6, start + out * 0.112 + V((0, 0, -0.160)) + away]
    coil(f, path, 0.0185, 8.0, 0.0056, m["spring"])
    path = [on_floor(q, 0.020, out) for q in path]
    ball = on_floor(path[-1] + V((0, 0, -0.040)), 0.050, out)
    f.ball(place(ball), (0, 0, 0), (0.050, 0.050, 0.050), m["white"], line=0.012, detail=28)
    front = (out * 0.9 + V((0, 0, 0.25)) + turn @ V((0.3, 0.1, 0))).normalized()
    eye = place(ball) @ front.to_track_quat("X", "Z").to_matrix().to_4x4()
    for r, x, name in ((0.031, 0.040, "crack"), (0.026, 0.0435, "iris"), (0.014, 0.0475, "socket")):
        f.ball(eye, (x, 0, 0), (0.010, r, r), m[name], line=0, detail=22)
    f.ball(eye, (0.056, -0.008, 0.010), (0.003, 0.006, 0.007), m["white"], line=0, detail=12)
    # Нос, румянец кругами, веснушки, рот чревовещателя.
    f.ball(place(on(rows, 2.45, 0.0, 0.002)), (0, 0, 0), (0.013, 0.015, 0.012), m["clay"], line=0.007, detail=18)
    for s in (1, -1):
        blot(f, rows, oval(2.15, s * 0.68, 0.34, 0.150), m["blush"], 0.0025)
        for dt, da in ((0.16, -0.05), (0.02, 0.06), (-0.12, -0.03)):
            blot(f, rows, oval(2.15 + dt, s * (0.68 + da), 0.040, 0.014, count=10), m["lip"], 0.0045)
        f.tube([on(rows, 1.90, s * 0.40, 0.003), on(rows, 1.40, s * 0.42, 0.003), on(rows, 0.75, s * 0.46, 0.003), on(rows, 0.15, s * 0.50, 0.001)], (0.0065, 0.0065, 0.006, 0.004), m["crack"], line=0, per=3, sides=8)
    grin = [(2.30, -0.62), (1.90, -0.42), (1.66, -0.19), (1.60, 0.0), (1.66, 0.19), (1.90, 0.42), (2.30, 0.62)]
    f.tube([on(rows, *q, 0.004) for q in grin], (0.003, 0.0105, 0.0120, 0.0120, 0.0120, 0.0105, 0.003), m["crack"], line=0, per=5, sides=10)
    lips = [(1.62 + 0.0185 * (13 * math.cos(q) - 5 * math.cos(2 * q) - 2 * math.cos(3 * q) - math.cos(4 * q)), 0.0150 * 16 * math.sin(q) ** 3) for q in [math.tau * k / 36 for k in range(36)]]
    blot(f, rows, lips, m["lip"], 0.008)
    f.tube([on(rows, 1.66, -0.21, 0.011), on(rows, 1.60, 0.0, 0.012), on(rows, 1.66, 0.21, 0.011)], (0.002, 0.006, 0.002), m["crack"], line=0, sides=8)


def on_floor(q, high, away):
    """Что свисает ниже пола, ложится на него и съезжает в сторону."""
    sink = max(0.0, high - q.z)
    return q + V((away.x, away.y, 0.0)).normalized() * sink * 0.8 + V((0, 0, sink)) if sink else q


def coil(f, path, radius, turns, thick, material):
    """Пружина вдоль линии."""
    from hero_kit import curve  # noqa: PLC0415

    line, _ = curve(path, 24)
    points = []
    for i, q in enumerate(line):
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        side = way.cross(V((0.3, 0.5, 0.8))).normalized()
        high = side.cross(way)
        a = math.tau * turns * i / (len(line) - 1)
        points.append(q + (side * math.cos(a) + high * math.sin(a)) * radius)
    f.tube(points, (thick, thick), material, line=0.006, per=1, sides=10)


def hair(f, m, D, rows, back):
    turn = D.to_3x3()
    big = tuple((fr, x - 0.006, z, rx + 0.020, ry + 0.020) for fr, x, z, rx, ry in rows)
    open_at = lambda t: (1.18 - 0.10 * (t - 1.15)) * max(0.0, min(1.0, (5.5 - t) / 1.1)) + 0.001  # noqa: E731
    wrap(f, big, (1.15, 6.98), open_at, lambda t: math.tau - open_at(t), 0.0, m["hair"], line=0.015, thick=0.030, steps=(44, 72))
    f.tube([on(big, t, math.pi, 0.004) for t in (6.9, 6.0, 4.8, 3.4, 2.0)], (0.004, 0.007, 0.007, 0.007, 0.003), m["hair_low"], line=0, sides=8)  # пробор
    for a, low, lean in ((-1.02, 3.35, -0.10), (-0.72, 4.15, -0.10), (-0.42, 4.42, -0.08), (-0.14, 4.30, -0.05), (0.14, 4.30, 0.05), (0.42, 4.40, 0.08), (0.72, 4.10, 0.10), (1.02, 3.30, 0.10)):  # чёлка прядями
        path = [on(big, 6.75, a * 0.7, -0.004), on(big, 5.75, a * 0.9, 0.006), on(big, (5.75 + low) / 2, a, 0.010), on(big, low, a + lean, 0.004)]
        f.tube(path, (0.030, 0.040, 0.034, 0.003), m["hair"], squash=0.42, up=seat(big, 5.2, a).to_3x3() @ V((1, 0, 0)), line=0.012, per=8)
    for s in (1, -1):
        root = on(big, 3.55, s * 1.62, 0.018)
        for n, (dx, dy, long, thick) in enumerate(((0.052, 0.030, 0.33, 1.0), (-0.030, 0.052, 0.36, 1.05), (-0.105, 0.020, 0.31, 0.95))):
            line = []
            for i in range(49):
                k = i / 48
                w = k * 4.0 * math.tau * s + n * 2.0
                r = 0.040 * thick * (0.55 + 0.45 * math.sin(math.pi * min(k * 1.4 + 0.12, 1.0))) * (1.0 if k < 0.72 else 1.0 - 0.45 * (k - 0.72) / 0.28)
                line.append(root + turn @ V((dx * (0.35 + k) - back * k * k * 0.30, s * dy * (0.35 + k), 0)) + V((math.cos(w) * r, math.sin(w) * r, 0.02 - long * k)))
                line[-1] = on_floor(line[-1], 0.035 + 0.02 * math.cos(w), turn @ V((0.2 * (n - 1), s, 0)))
            f.tube(line, (0.018, 0.029, 0.029, 0.025, 0.004), m["hair" if n != 2 else "hair_low"], line=0.010, per=1, sides=14)
        ribbon_bow(f, place(root + turn @ V((0.030, s * 0.030, 0.012)), yaw=s * 0.75), 0.62, m["bow"], m["bow_low"])


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    legs(f, m, H, p)
    rows = dress(f, m, H, C, p)
    key(f, m, rows, p.get("key", 0.35))
    ribbon_bow(f, seat(rows, 3.05, math.pi, 0.024), 0.85, m["bow"], m["bow_low"])
    arms(f, m, C, p)
    head(f, m, D, p)


def portrait():
    """Просится на ручки: тянет ладошку, в другой руке нож, голова набок."""
    H = place((0.0, 0.0, 0.545), pitch=0.04, roll=-0.05)
    C = H @ place((0.0, 0, 0.176), pitch=0.05, roll=0.09)
    D = C @ place((0.004, 0, 0.215), pitch=0.06, roll=-0.22, yaw=-0.04)
    return {
        "H": H, "C": C, "D": D, "feet": [(1, V((0.09, 0.075, 0.082)), 0.0, -0.25), (-1, V((-0.07, -0.10, 0.100)), 0.45, 0.30)],
        "hands": {
            -1: {"at": V((0.17, -0.345, 0.905)), "pole": V((-0.5, -0.8, -0.8)), "facing": V((0.87, 0.37, 0.33)), "back": V((0.447, -0.867, -0.205)), "fingers": FIST, "thumb": "wrap", "spread": 0.0},
            1: {"at": V((0.200, 0.330, 0.850)), "pole": V((-0.5, 0.8, -0.8)), "facing": V((0.28, 0.35, 0.88)), "back": V((-0.88, 0.38, 0.22)), "fingers": REACH, "spread": 0.32},
        },
        "knife": 1.0, "look": (0.1, 0.0),
    }


CAST = {"doll": (build, portrait)}
