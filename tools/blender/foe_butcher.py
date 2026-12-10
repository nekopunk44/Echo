"""Мясник («Ужасы»): гора в полосатом свитере, на голове мешок из-под картошки. Фартук в кетчупе — бутылка торчит из кармана,
тесак взят напрокат, на нём бирка.

build(f, p) — фигура в позе p: H, C, D — таз, грудь, шея; feet — [(сторона, щиколотка, наклон, разворот)]; hands — как у героев;
cleaver — во сколько раз увеличен тесак в правой руке (0 — нет). wink — прикрытый глаз. sway — куда отстал подол фартука
(вперёд, вбок), flop — куда мотнуло уши мешка (вперёд, вбок).
"""

import math

import bmesh
from foe_kit import FIST, REACH, common, drip, held, paw, rental_tag, shell, splat
from guard import on, seat, shape, wrap
from hero_kit import CANVAS, COTTON, DENIM, PLAIN, RUBBER, SKIN, STEEL, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.36, 0.34, 0.345, 0.335
SHOULDER = V((-0.040, 0.335, 0.150))
PAW = 1.75  # во сколько раз кисть больше обычной


def paints():
    return {
        **common(),
        "sack": flat("ButSack", "#bd9b6c", CANVAS), "sack_low": flat("ButSackLow", "#7a583c", CANVAS), "rope": flat("ButRope", "#5e3a2a", CANVAS), "thread": flat("ButThread", "#2a1030", PLAIN),
        "meat": flat("ButMeat", "#cf8b72", SKIN), "knit": flat("ButKnit", "#5f5492", COTTON), "knit_low": flat("ButKnitLow", "#352d60", COTTON), "apron": flat("ButApron", "#d6cab6", CANVAS), "apron_low": flat("ButApronLow", "#a3959a", CANVAS),
        "pants": flat("ButPants", "#2b2550", DENIM), "boot": flat("ButBoot", "#5a4a44", RUBBER), "boot_low": flat("ButBootLow", "#3a2f34", RUBBER), "sole": flat("ButSole", "#8c7044", RUBBER),
        "steel": flat("ButSteel", "#a6adc8", STEEL), "steel_low": flat("ButSteelLow", "#6a70a0", STEEL), "dirt": flat("ButDirt", "#6c6654", CANVAS), "patch": flat("ButPatch", "#96566a", COTTON),
    }


def trunk(H, C):
    """Сечения туловища снизу вверх: 0–3 от таза, 4–8 от груди."""
    return (
        (H, 0.000, -0.150, 0.215, 0.260), (H, 0.030, -0.010, 0.300, 0.330), (H, 0.080, 0.120, 0.372, 0.378), (H, 0.078, 0.250, 0.372, 0.390),
        (C, 0.036, -0.010, 0.338, 0.396), (C, -0.004, 0.120, 0.285, 0.385), (C, -0.036, 0.225, 0.214, 0.318), (C, -0.046, 0.300, 0.140, 0.195), (C, -0.046, 0.340, 0.110, 0.140),
    )


def sack_rows(D):
    """Мешок на голове: 0 — бахрома под верёвкой, 1 — верёвка, 7 — узел на макушке."""
    return (
        (D, 0.004, -0.150, 0.196, 0.208), (D, 0.004, -0.090, 0.142, 0.156), (D, 0.036, 0.005, 0.214, 0.222), (D, 0.044, 0.110, 0.240, 0.246), (D, 0.034, 0.215, 0.230, 0.238),
        (D, 0.012, 0.305, 0.176, 0.186), (D, -0.006, 0.362, 0.078, 0.084), (D, -0.012, 0.392, 0.050, 0.054),
    )


def boot(f, m, ankle, pitch, yaw, leg):
    """Резиновый сапог: голенище с манжетой ниже колена, круглый нос, жёлтая подошва."""
    a = place(ankle, pitch=pitch, yaw=yaw)
    f.tube([ankle + leg * 0.225, ankle + leg * 0.10, ankle - leg * 0.02], (0.112, 0.098, 0.092), m["boot"], caps=False)
    f.tube([ankle + leg * 0.200, ankle + leg * 0.240], (0.121, 0.122), m["boot_low"], line=0.013)
    f.tube([a @ V((-0.045, 0, -0.045)), a @ V((0.075, 0, -0.040)), a @ V((0.180, 0, -0.048))], (0.088, 0.096, 0.090), m["boot"], squash=0.86)
    f.outsole(a @ place((0.074, 0, 0)), [(-0.134, 0.0), (-0.130, 0.006), (-0.096, 0.006), (-0.092, 0.0)], m["sole"], length=0.212, width=0.106, line=0.014)
    f.outsole(a @ place((0.074, 0, 0)), [(-0.097, 0.010), (-0.084, 0.010)], m["boot_low"], length=0.208, width=0.103, line=0.009)


def legs(f, m, H, p):
    """Ноги; возвращает, насколько колени выставлены вперёд от таза: они толкают подол фартука."""
    turn, ahead = H.to_3x3(), 0.0
    rows = trunk(H, H)
    shell(f, rows, 0.0, 1.35, -0.010, m["pants"])
    for side, foot, pitch, yaw in p["feet"]:
        hip = H @ V((0.005, side * 0.135, -0.090))
        knee, ankle = bent(hip, foot, THIGH, SHIN, turn @ V((1, side * 0.35, 0.0)))
        leg = (knee - ankle).normalized()
        f.tube([hip, hip.lerp(knee, 0.55), knee, knee.lerp(ankle, 0.45), ankle + leg * 0.16], (0.172, 0.150, 0.130, 0.112, 0.090), m["pants"], per=8)
        boot(f, m, ankle, pitch, yaw, leg)
        ahead = max(ahead, (H.inverted() @ knee).x, (H.inverted() @ (ankle + leg * 0.22)).x)
    return ahead


def apron(f, m, H, C, rows, sway=(0.0, 0.0)):
    """Фартук одним куском: подол от таза, нагрудник сужается; лямки крест-накрест, сзади бант."""
    low, mid = (H @ place((sway[0] * k, sway[1] * k, 0.0)) for k in (1.0, 0.6))
    long = ((low, 0.118, -0.420, 0.316, 0.376), (mid, 0.112, -0.290, 0.334, 0.384), (H, 0.104, -0.150, 0.348, 0.388), (H, 0.094, -0.010, 0.360, 0.388), *rows[2:])  # с пуза падает ровно
    side = lambda t: 1.02 if t < 4.6 else 1.02 - 0.50 * min(1.0, (t - 4.6) / 1.5)  # noqa: E731
    wrap(f, long, (0.0, 7.05), lambda t: -side(t), side, 0.030, m["apron"], line=0.017, thick=0.026, steps=(56, 44))
    for t in (0.22, 6.88):  # подшитый край
        f.tube([on(long, t, a, 0.032) for a in [side(t) * (0.97 * (k / 12 - 1)) for k in range(25)]], (0.006,) * 25, m["apron_low"], line=0, sides=8, per=2)
    for s in (1, -1):
        path = [(4.92, 0.50), (5.75, 0.70), (6.55, 1.00), (6.75, 1.70), (6.10, 2.40), (5.0, 2.86), (3.9, 3.30), (2.95, 3.55)]
        f.tube([on(rows, t, s * a, 0.020) for t, a in path], (0.026,) * 8, m["apron"], line=0.011, squash=0.34, up=C.to_3x3() @ V((0.2, 0, 1)), per=5)
        f.disc(seat(rows, 4.88, s * 0.50, 0.046), (0, 0, 0), 0.021, 0.014, m["yellow"], line=0.008, sides=20)
        knot = seat(rows, 2.82, math.pi, 0.034)  # бант: петля и хвост
        f.tube([knot @ V((0, 0, 0)), knot @ V((0.020, s * 0.085, 0.052)), knot @ V((0.020, s * 0.150, 0.004)), knot @ V((0.012, s * 0.080, -0.022)), knot @ V((0, 0, 0))], (0.014, 0.026, 0.028, 0.024, 0.014), m["apron"], line=0.012, squash=0.45, up=knot.to_3x3() @ V((1, 0, 0)))
        f.tube([knot @ V((0, 0, 0)), knot @ V((0.010, s * 0.046, -0.090)), knot @ V((0.000, s * 0.066, -0.190))], (0.014, 0.024, 0.028), m["apron"], line=0.012, squash=0.36, up=knot.to_3x3() @ V((1, 0, 0)))
    f.ball(seat(rows, 2.82, math.pi, 0.046), (0, 0, 0), (0.024, 0.030, 0.028), m["apron"], line=0.012)
    wrap(f, rows, (2.62, 2.96), lambda t: 0.96, lambda t: math.tau - 0.96, 0.017, m["apron"], line=0.011, thick=0.016, steps=(3, 60))  # завязки
    stains(f, m, long)
    pocket(f, m, long)


def stains(f, m, rows):
    g = 0.035
    for t, a, wide, tall in ((0.30, -0.72, 0.20, 0.34), (0.22, -0.25, 0.26, 0.22), (0.30, 0.30, 0.24, 0.34), (0.24, 0.78, 0.18, 0.40), (1.10, -0.86, 0.10, 0.50), (3.0, 0.72, 0.09, 0.40)):  # земля с кладбища
        splat(f, rows, t, a, wide, tall, m["dirt"], g - 0.002, seed=t * 4 + a, lobes=5, rough=0.16)
    splat(f, rows, 5.85, -0.20, 0.27, 0.95, m["ketchup"], g, seed=0.6, lobes=7, rough=0.16)
    for a, low, wide in ((-0.38, 4.15, 0.021), (-0.22, 3.75, 0.026), (-0.05, 4.40, 0.019)):
        drip(f, rows, a, 5.6, low, wide, m["ketchup"], g)
    splat(f, rows, 6.35, -0.30, 0.050, 0.16, m["white"], g + 0.006, lobes=2, rough=0.1)  # блик: ещё не засох
    for t, a, r in ((6.55, 0.20, 0.046), (6.10, 0.36, 0.030), (4.9, 0.30, 0.036), (1.15, -0.62, 0.050), (0.85, -0.45, 0.026), (2.0, -0.80, 0.034)):
        splat(f, rows, t, a, r, r * 2.6, m["ketchup"], g, seed=t, lobes=5, rough=0.12)
    # Вытер ладонь о фартук: пятерня на бедре.
    splat(f, rows, 1.35, 0.52, 0.120, 0.32, m["ketchup"], g, seed=2.0, lobes=4, rough=0.08)
    for k in range(4):
        a, high = 0.40 + 0.080 * k, (2.10, 2.28, 2.24, 2.02)[k]
        f.tube([on(rows, 1.55, a, g), on(rows, high, a + (k - 1.5) * 0.030, g)], (0.021, 0.019), m["ketchup"], line=0, squash=0.28, up=seat(rows, 1.8, a).to_3x3() @ V((1, 0, 0)), sides=12)
    f.tube([on(rows, 1.30, 0.41, g), on(rows, 1.66, 0.29, g)], (0.021, 0.018), m["ketchup"], line=0, squash=0.28, up=seat(rows, 1.5, 0.35).to_3x3() @ V((1, 0, 0)), sides=12)


def pocket(f, m, rows):
    """Накладной карман, из него торчит бутылка кетчупа."""
    b = seat(rows, 3.55, 0.09, 0.040, roll=-0.14)
    f.tube([b @ V((0, 0, -0.12)), b @ V((0, 0, 0.055)), b @ V((0, 0, 0.078))], (0.052, 0.052, 0.040), m["ketchup"], line=0.014)
    f.ball(b, (0.046, 0, 0.020), (0.014, 0.034, 0.028), m["yellow"], line=0.006, detail=20)
    f.tube([b @ V((0, 0, 0.084)), b @ V((0, 0, 0.104))], (0.043, 0.041), m["white"], line=0.011)
    f.tube([b @ V((0, 0, 0.112)), b @ V((0, 0, 0.140)), b @ V((0, 0, 0.182))], (0.032, 0.024, 0.009), m["white"], line=0.011)
    wrap(f, rows, (2.12, 3.25), lambda t: -0.42, lambda t: 0.22, 0.100, m["apron"], line=0.018, thick=0.050, steps=(12, 16))
    f.tube([on(rows, 3.13, -0.39 + 0.58 * k / 8, 0.102) for k in range(9)], (0.0065,) * 9, m["apron_low"], line=0, sides=8, per=2)


def head(f, D, m, wink=0.0, flop=(0.0, 0.0)):
    rows = sack_rows(D)
    turn = D.to_3x3()
    pleat = lambda t, a: 0.014 * math.sin(a * 11 + 0.7) * (max(0.0, 1.6 - t) / 1.6 + max(0.0, t - 4.6) / 2.4) + 0.010 * math.sin(a * 2 + 1.3) * math.sin(t * 1.2)  # noqa: E731
    shell(f, rows, 0.0, 7.0, 0.0, m["sack"], steps=44, sides=110, ripple=pleat)
    for k in range(9):  # складки сходятся к узлу и к верёвке
        a = math.tau * k / 9 + 0.35
        f.crease([on(rows, 6.2, a, 0.004), on(rows, 5.6, a + 0.05, 0.004), on(rows, 5.0 - 0.25 * (k % 3), a + 0.02, 0.003)], 0.008)
        f.crease([on(rows, 1.15, a + 0.3, 0.004), on(rows, 1.7 + 0.2 * (k % 2), a + 0.34, 0.004)], 0.007)
    for t, thick in ((1.0, 0.021), (6.55, 0.017)):
        for shift in (0.0, 0.16 if t < 2 else 0.0):
            f.tube([on(rows, t + shift, math.tau * k / 30, 0.010) for k in range(31)], (thick, thick), m["rope"], line=0.010, sides=12, per=2, caps=False)
    knot = seat(rows, 1.05, 0.62, 0.026)
    f.ball(knot, (0, 0, 0), (0.030, 0.034, 0.032), m["rope"], line=0.010)
    for y, z in ((0.040, -0.140), (-0.030, -0.110)):
        f.tube([knot @ V((0.004, 0, -0.01)), knot @ V((0.028, y * 0.7, z * 0.5)), knot @ V((0.010, y, z))], (0.014, 0.014, 0.017), m["rope"], line=0.009, sides=10)
    top = D @ place((-0.012, 0, 0.385), pitch=flop[0], roll=-flop[1])
    for side, lean, long in ((1, 0.10, 0.215), (-1, -0.05, 0.185)):  # уголки мешка торчат, как уши; левый завалился
        points = [top @ V((0, side * 0.010, 0.0)), top @ V((0.004, side * 0.070, 0.090)), top @ V((-0.010 + lean * 0.3, side * 0.150, long * 0.72)), top @ V((-0.030, side * (0.200 + lean * 0.3), long * (0.70 if side > 0 else 1.0)))]
        f.tube(points, (0.034, 0.066, 0.050, 0.006), m["sack"], squash=0.42, up=turn @ V((1, 0, 0)), line=0.015, per=8)
        for y in (0.35, 0.75):
            f.crease([points[0].lerp(points[1], 0.4) + turn @ V((0.026, side * 0.012 * y, 0)), points[1].lerp(points[2], y * 0.6) + turn @ V((0.026, 0, 0.012 - 0.03 * y))], 0.007)
    face(f, rows, m, wink)
    wrap(f, rows, (4.30, 5.20), lambda t: 0.28, lambda t: 0.80, 0.012, m["patch"], line=0.010, thick=0.016, steps=(10, 12))
    for t, a, is_side in ((4.30, 0.40, False), (4.30, 0.66, False), (5.20, 0.42, False), (5.20, 0.66, False), (4.55, 0.28, True), (4.92, 0.28, True), (4.55, 0.80, True), (4.92, 0.80, True)):
        ends = [on(rows, t, a - 0.075, 0.018), on(rows, t, a + 0.075, 0.018)] if is_side else [on(rows, t - 0.16, a, 0.018), on(rows, t + 0.16, a, 0.018)]
        f.tube(ends, (0.0085, 0.0085), m["thread"], line=0, sides=8)
    for k in range(8):  # шов на затылке
        t = 1.7 + k * 0.52
        f.tube([on(rows, t - 0.12, math.pi - 0.075, 0.008), on(rows, t + 0.12, math.pi + 0.075, 0.008)], (0.009, 0.009), m["thread"], line=0, sides=8)


def face(f, rows, m, wink):
    """Одна дырка, в ней горит глаз; на месте второго — крест; рот — кривой шов до ушей."""
    hole = lambda grow, k: [on(rows, 3.32 + 0.66 * k * math.sin(q) * (1 + 0.07 * math.sin(q * 5)), -0.37 + 0.300 * k * math.cos(q) * (1 + 0.07 * math.sin(q * 5)), grow) for q in [math.tau * i / 36 for i in range(36)]]  # noqa: E731
    for grow, k, mat in ((0.010, 1.16, "sack_low"), (0.014, 1.0, "pit")):
        fan(f, hole(grow, k), m[mat])
    eye = seat(rows, 3.30, -0.35, 0.018)
    f.ball(eye, (0, 0, 0), (0.014, 0.046, 0.050 * (1 - wink)), m["glow"], line=0)
    f.ball(eye, (0.013, 0.010, -0.006), (0.006, 0.015, 0.020 * (1 - wink)), m["pit"], line=0, detail=16)
    f.ball(eye, (0.015, -0.014, 0.018), (0.004, 0.009, 0.010 * (1 - wink)), m["white"], line=0, detail=12)
    f.tube([on(rows, 4.02, -0.70, 0.016), on(rows, 3.86, -0.38, 0.022), on(rows, 3.56, -0.08, 0.016)], (0.010, 0.024, 0.008), m["sack_low"], line=0.008)  # складка-бровь: хмурый
    for s in (1, -1):
        f.tube([on(rows, 3.35 + s * 0.50, 0.24, 0.014), on(rows, 3.35, 0.44, 0.018), on(rows, 3.35 - s * 0.50, 0.64, 0.014)], (0.019, 0.021, 0.019), m["thread"], line=0, squash=0.6)
    rim = [(-0.78, 2.72), (-0.52, 2.28), (-0.24, 2.10), (0.04, 2.08), (0.32, 2.20), (0.58, 2.46), (0.82, 2.90)]
    f.tube([on(rows, t, a, 0.010) for a, t in rim], (0.008, 0.017, 0.019, 0.019, 0.019, 0.017, 0.008), m["thread"], line=0, squash=0.6)
    for k in range(8):
        s = 0.35 + k * 0.76
        i = min(int(s), 5)
        a, t = (rim[i][n] + (rim[i + 1][n] - rim[i][n]) * (s - i) for n in (0, 1))
        lean = 0.035 * math.sin(k * 2.4)
        f.tube([on(rows, t - 0.27, a - lean, 0.016), on(rows, t + 0.27, a + lean, 0.016)], (0.012, 0.012), m["thread"], line=0, sides=10, squash=0.6)


def fan(f, ring, material, line=0):
    bm = bmesh.new()
    middle = bm.verts.new(sum(ring, V((0, 0, 0))) / len(ring) + (ring[0] - ring[len(ring) // 2]).cross(ring[len(ring) // 4] - ring[-len(ring) // 4]).normalized() * 0.010)
    edge = [bm.verts.new(q) for q in ring]
    for k in range(len(edge)):
        bm.faces.new((middle, edge[k], edge[(k + 1) % len(edge)]))
    f.mesh(bm, material, line)


def cleaver(f, m, L, k=1.0):
    """Тесак: рукоять — ось z, режет по +y. Край в кетчупе, на обухе дырка, в ней бирка."""
    f.tube([L @ V((0, -0.004, -0.115 * k)), L @ V((0, 0, 0.0)), L @ V((0, -0.002, 0.110 * k))], (0.035 * k, 0.029 * k, 0.032 * k), m["rope"], line=0.014, squash=0.85, up=L.to_3x3() @ V((0, 1, 0)))
    for z in (-0.080, 0.080):
        for s in (1, -1):
            f.disc(L, (s * 0.030 * k, 0, z * k), 0.010 * k, 0.008, m["yellow"], line=0.005, sides=14)
    f.box(L, (0, 0.006 * k, 0.128 * k), (0.052 * k, 0.090 * k, 0.028 * k), m["yellow"], line=0.011, bevel=0.006)
    blade = [(y * k, z * k) for y, z in ((-0.050, 0.140), (-0.052, 0.455), (-0.030, 0.482), (0.180, 0.500), (0.232, 0.470), (0.262, 0.320), (0.250, 0.165), (0.205, 0.138))]
    shape(f, L, blade, 0.030 * k, m["steel"], line=0.017)
    edge = [(y * k, z * k) for y, z in ((0.205, 0.138), (0.250, 0.165), (0.262, 0.320), (0.232, 0.470), (0.180, 0.500), (0.196, 0.440), (0.216, 0.320), (0.210, 0.200))]
    shape(f, L, edge, 0.036 * k, m["white"], line=0)
    shape(f, L, [(y * k, z * k) for y, z in ((-0.036, 0.155), (-0.038, 0.300), (0.110, 0.215), (0.150, 0.155))], 0.034 * k, m["steel_low"], line=0)  # тень внизу полотна
    for s in (1, -1):  # кетчуп стекает с края, по обе стороны
        side = L @ place((s * 0.0195 * k, 0, 0))
        smear = [(0.262, 0.330), (0.240, 0.462), (0.186, 0.494), (0.120, 0.494), (0.128, 0.430), (0.116, 0.352), (0.132, 0.338), (0.148, 0.400), (0.164, 0.396), (0.168, 0.270), (0.186, 0.256), (0.198, 0.280), (0.204, 0.350), (0.224, 0.352), (0.236, 0.300)]
        shape(f, side, [(y * k, z * k) for y, z in smear], 0.004, m["ketchup"], line=0)
        f.ball(side, (0, 0.176 * k, 0.236 * k), (0.004, 0.012 * k, 0.016 * k), m["ketchup"], line=0, detail=14)
        f.disc(side, (0, -0.008 * k, 0.440 * k), 0.022 * k, 0.005, m["pit"], line=0, sides=24)
    rental_tag(f, m, L @ place((0.024 * k, -0.008 * k, 0.432 * k)), -0.16, 1.15 * k)


def arm(f, m, C, side, doing, p):
    shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
    elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
    way, high = (wrist - elbow).normalized(), (elbow - shoulder).normalized()
    f.tube([shoulder - high * 0.03, shoulder.lerp(elbow, 0.45), elbow, elbow + way * 0.055], (0.158, 0.138, 0.114, 0.108), m["knit"], per=10)
    for s in (0.24, 0.60):  # полосы свитера идут и по рукаву
        r = 0.158 - 0.040 * s
        f.tube([shoulder.lerp(elbow, s), shoulder.lerp(elbow, s + 0.17)], (r + 0.004, r - 0.002), m["knit_low"], line=0, sides=40, caps=False)
    f.tube([elbow + way * 0.040, elbow + way * 0.095], (0.120, 0.118), m["knit"], line=0.014)  # закатан
    f.tube([elbow + way * 0.080, elbow.lerp(wrist, 0.50), wrist - way * 0.015], (0.094, 0.104, 0.074), m["meat"])
    f.tube([wrist - way * 0.050, wrist - way * 0.020], (0.079, 0.077), m["rope"], line=0.009)
    hand = paw(f, wrist + way * 0.016, doing["facing"], doing["back"], m["meat"], PAW, side > 0, doing["fingers"], doing.get("thumb", "open"), doing.get("spread", 0.20))
    if side < 0 and p.get("cleaver"):
        cleaver(f, m, held(hand), p["cleaver"])


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    rows = trunk(H, C)
    knee = legs(f, m, H, p)
    shell(f, rows, 0.80, 8.0, 0.0, m["knit"], steps=54)
    shell(f, rows, 0.72, 1.02, 0.012, m["knit_low"], line=0.014)  # резинка по низу
    for t in (1.55, 2.45, 3.40, 4.40, 5.35, 6.25):
        shell(f, rows, t, t + 0.42, 0.005, m["knit_low"], line=0, caps=False)
    shell(f, rows, 7.30, 7.95, 0.016, m["knit_low"], line=0.012)  # горловина
    ahead, aside = p.get("sway", (0.0, 0.0))
    apron(f, m, H, C, rows, (max(ahead, knee - 0.215), aside))
    for side in (1, -1):
        arm(f, m, C, side, p["hands"][side], p)
    head(f, D, m, p.get("wink", 0.0), p.get("flop", (0.0, 0.0)))


def portrait():
    """Стоит вразвалку, тесак у плеча, свободная лапа тянется вперёд."""
    H = place((0.0, 0.0, 0.830), pitch=0.05, roll=0.03, yaw=-0.05)
    C = H @ place((0.015, 0, 0.375), pitch=0.20, roll=-0.05, yaw=0.10)
    D = C @ place((0.110, 0, 0.390), pitch=-0.04, roll=0.13, yaw=-0.16)
    return {
        "H": H, "C": C, "D": D, "feet": [(1, V((0.12, 0.20, 0.135)), 0.0, 0.40), (-1, V((-0.06, -0.20, 0.135)), 0.0, -0.50)],
        "hands": {
            -1: {"at": V((0.18, -0.70, 1.22)), "pole": V((-0.6, -0.8, -0.7)), "facing": V((0.87, 0.37, 0.33)), "back": V((0.447, -0.867, -0.205)), "fingers": FIST, "thumb": "wrap", "spread": 0.0},
            1: {"at": V((0.44, 0.50, 1.10)), "pole": V((-0.5, 1.0, -0.6)), "facing": V((0.30, 0.30, 0.90)), "back": V((-0.90, 0.35, 0.25)), "fingers": REACH, "spread": 0.30},
        },
        "cleaver": 1.10,
    }


CAST = {"butcher": (build, portrait)}
