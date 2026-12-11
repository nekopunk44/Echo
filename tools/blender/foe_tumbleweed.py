"""Перекати-поле («Вестерн»): клубок сухих веток, а внутри кто-то сидит. Наружу торчат кеды в полосатых носках и рука в перчатке;
вместо головы — коровий череп из папье-маше, газета видна там, где отвалилась краска. В ветках застряло всё, что попалось по дороге:
подкова, афиша, кусок плёнки. Бирка проката — на роге.

build(f, p): B — клубок (начало в середине, x — вперёд): катится — поворачивается целиком; kick — куда дрыгнулись ноги (−1…1), wave —
куда махнула рука, eyes — горят ли глазницы (0–1), look — куда смотрят; puff — клубы пыли: [(место в мире, размер)];
burst — насколько клубок раздуло (0–1): ветки уходят от середины, skull — система черепа, если он уже сам по себе; legs — ноги стоят
на земле: [(откуда в клубке, щиколотка в мире, наклон стопы)]; scatter — клубок рассыпался (0–1): ветки разлетаются и ложатся на землю,
who — кто сидел внутри: H, C, D — таз, грудь, шея, hands — [(где, куда пальцы, тыльная сторона)], feet — [(щиколотка, куда носок)],
knees — куда колени, daze — глаза: 0 — вытаращены, 1 — идут кругом, 2 — закрыты.
"""

import math
import random

import bmesh
import mathutils
from foe_kit import blot, common, frame_at, limb_rows, oval, paw, rental_tag, shell
from guard import on, seat
from hero_kit import CANVAS, COTTON, HAIR, PLAIN, RUBBER, SKIN, STEEL, V, bent, flat, place

TWIGS = 178
OPENED = ((0.05, 0.25, 0.25), (0.00, 0.20, 0.22), (0.05, 0.24, 0.25), (0.16, 0.32, 0.30))
SKULL = (0.330, 0.0, 0.085)  # где череп в клубке
FEET = ((V((-0.230, 0.150, -0.330)), V((-0.42, 0.34, -0.84))), (V((-0.330, -0.130, -0.220)), V((-0.70, -0.30, -0.62))))  # откуда торчит нога и куда


def paints():
    return {
        **common(),
        "core": flat("TwCore", "#744a3a", PLAIN), "straw": flat("TwStraw", "#dcb06a", RUBBER), "twig": flat("TwTwig", "#ad7748", RUBBER), "pale": flat("TwPale", "#ecd39a", RUBBER), "thorn": flat("TwThorn", "#80503c", RUBBER), "moss": flat("TwMoss", "#a09c68", RUBBER),
        "bone": flat("TwBone", "#f3e2ba", RUBBER), "bone_low": flat("TwBoneLow", "#aa8a66", RUBBER), "horn": flat("TwHorn", "#b58f62", RUBBER), "horn_low": flat("TwHornLow", "#4c3034", RUBBER), "paper": flat("TwPaper", "#a89c88", PLAIN), "ink": flat("ButThread", "#2a1030", PLAIN), "ember": flat("TwEmber", "#ffb03a"), "ember_hot": flat("TwEmberHot", "#fff0a8"),
        "ked": flat("TwKed", "#77804f", CANVAS), "sole": flat("TwSole", "#d8c096", RUBBER), "sock": flat("TwSock", "#d8c096", COTTON), "stripe": flat("TwStripe", "#a2443e", COTTON), "glove": flat("TwGlove", "#a8794e", RUBBER), "cuff": flat("TwCuff", "#a2443e", COTTON),
        "steel": flat("TwSteel", "#ab9480", STEEL), "poster": flat("TwPoster", "#d9c394", CANVAS), "film": flat("TwFilm", "#40272f", RUBBER), "perf": flat("TwPerf", "#d8c096", PLAIN), "frame": flat("TwFrame", "#b5683c", PLAIN), "dust": flat("TwDust", "#c99a7c", PLAIN), "skin": flat("TwSkin", "#dc9f78", SKIN), "blush": flat("TwBlush", "#c4664e", SKIN), "hair": flat("TwHair", "#4c3034", HAIR), "johns": flat("TwJohns", "#a2443e", COTTON), "johns_low": flat("TwJohnsLow", "#74303a", COTTON), "patch": flat("TwPatch", "#c99a5c", CANVAS),
    }


def twigs(f, m, B, burst, scatter=0.0):
    """Ветки: дуги вокруг середины на разной глубине, концы торчат."""
    dice = random.Random(7)
    if scatter < 0.1:
        f.ball(B, (0, 0, 0), (0.335 * (1 - burst), 0.335 * (1 - burst), 0.325 * (1 - burst)), m["core"], line=0, detail=30)
    for n in range(TWIGS):
        z = 1 - 2 * (n + 0.5) / TWIGS
        around = n * 2.39996
        out = V((math.cos(around) * math.sqrt(1 - z * z), math.sin(around) * math.sqrt(1 - z * z), z))
        side = out.cross(V((dice.uniform(-1, 1), dice.uniform(-1, 1), dice.uniform(-1, 1)))).normalized()
        deep = dice.choice((0.345, 0.375, 0.400, 0.420))
        long, wobble = dice.uniform(1.00, 1.90), dice.uniform(-0.13, 0.13)
        if out.x > 0.72 and deep > 0.38:
            deep = 0.350  # лицо не загораживать
        points = []
        for k in range(6):
            a = (k / 5 - 0.5) * long
            rise = 1.0 + (0.16 * max(0.0, abs(k - 2.5) - 1.5)) * (0.4 if out.x > 0.6 else 1.0)  # концы отстают от клубка
            points.append((out * math.cos(a) + side * math.sin(a) + out.cross(side) * wobble * math.sin(a * 3)) * deep * rise)
        push = out * burst * (0.35 + 0.55 * dice.random())
        tone = ("straw", "twig", "straw", "pale", "twig", "thorn", "straw", "moss")[n % 8]
        thick = dice.uniform(0.0095, 0.0150)
        spin = mathutils.Matrix.Rotation(burst * dice.uniform(-2.0, 2.0), 3, side)
        middle = sum(points, V((0, 0, 0))) / 6
        where = [B @ (middle + push + spin @ (q - middle)) for q in points]
        if scatter > 0:
            where = strewn(where, n, scatter)
        f.tube(where, (thick * 0.35, thick, thick * 1.1, thick, thick * 0.35), m[tone], line=0.0040, sides=9, per=4)
        if n % 5 == 0:  # сучок с колючками
            k = dice.choice((1, 4))
            tip = where[k] + (where[k] - B.translation).normalized() * dice.uniform(0.045, 0.085) + (where[k] - where[2]).normalized() * 0.040
            f.tube([where[k], where[k].lerp(tip, 0.5), tip], (thick * 0.9, thick * 0.6, 0.002), m[tone], line=0.0042, sides=8)


def strewn(points, n, s):
    """Ветка летит от клубка и ложится на землю кольцом вокруг того, кто сидел внутри."""
    dice = random.Random(100 + n)
    middle = sum(points, V((0, 0, 0))) / len(points)
    around, far = n * 2.39996 + dice.uniform(-0.4, 0.4), 0.26 + 0.72 * dice.random() ** 0.8
    goal = V((math.cos(around) * far, math.sin(around) * far, 0.030 + 0.09 * dice.random() * (1.1 - far)))
    now = middle.lerp(goal, s) + V((0, 0, (0.7 + 1.5 * dice.random()) * s * (1 - s)))
    turn = mathutils.Matrix.Rotation(s * dice.uniform(-2.5, 2.5), 3, "Z") @ mathutils.Matrix.Rotation(math.sin(math.pi * s) * dice.uniform(-2.0, 2.0), 3, "Y")
    flatten = 1.0 - 0.88 * s
    made = []
    for q in points:
        q = turn @ (q - middle)
        made.append(now + V((q.x, q.y, q.z * flatten)))
    return made


def cow_rows(K):
    """Череп вдоль z: 0 — ноздри, 4 — глазницы, 6 — темя; лицо — +x."""
    return tuple((K, x, z, rx, ry) for x, z, rx, ry in (
        (0.006, -0.262, 0.036, 0.058), (0.012, -0.235, 0.056, 0.082), (0.014, -0.150, 0.060, 0.074), (0.008, -0.050, 0.072, 0.092), (0.000, 0.045, 0.086, 0.142), (-0.008, 0.125, 0.084, 0.134), (-0.016, 0.175, 0.060, 0.104), (-0.018, 0.195, 0.022, 0.040),
    ))


def cow(f, m, K, p):
    rows = cow_rows(K)
    turn = K.to_3x3()
    lit, look = p.get("eyes", 1.0), p.get("look", (0.0, 0.0))
    shell(f, rows, 0.0, 7.0, 0.0, m["bone"], steps=42, sides=80, line=0.017)
    for s in (1, -1):
        horn = [K @ V(q) for q in ((-0.020, s * 0.085, 0.150), (-0.018, s * 0.190, 0.165), (0.000, s * 0.300, 0.185), (0.030, s * 0.372, 0.265), (0.050, s * 0.366, 0.360))]
        f.tube(horn, (0.044, 0.044, 0.037, 0.026, 0.004), m["horn"], line=0.015, sides=20, per=8)
        f.tube([horn[3].lerp(horn[4], 0.15), horn[3].lerp(horn[4], 0.55), horn[4] + (horn[4] - horn[3]) * 0.03], (0.0265, 0.0190, 0.004), m["horn_low"], line=0, sides=18)
        for t in (0.35, 0.60, 0.85):
            q = horn[1].lerp(horn[2], t)
            f.tube([q - (horn[2] - horn[1]) * 0.04, q + (horn[2] - horn[1]) * 0.04], (0.0445 - 0.006 * t, 0.0445 - 0.006 * t), m["bone_low"], line=0, sides=20, caps=False)
        f.tube([K @ V((-0.018, s * 0.088, 0.150)), K @ V((-0.018, s * 0.130, 0.156))], (0.056, 0.053), m["bone"], line=0.012, sides=22)
        socket = [(4.12 + 0.62 * math.sin(q) - 0.14 * math.cos(q), s * 0.86 + s * 0.40 * math.cos(q)) for q in [math.tau * k / 36 for k in range(36)]]
        blot(f, rows, socket, m["pit"], 0.004)
        f.tube([on(rows, *q, 0.004) for q in socket + socket[:1]], (0.011, 0.011), m["bone"], line=0.010, per=1, sides=10, caps=False)
        if lit > 0.3:
            spot = seat(rows, 4.02 + look[1] * 0.2, s * 0.78 + look[0] * 0.12, 0.014)
            f.ball(spot, (0, 0, 0), (0.010, 0.027 * lit, 0.027 * lit), m["ember"], line=0, detail=20)
            f.ball(spot, (0.007, -0.002 * s, 0.003), (0.006, 0.012 * lit, 0.012 * lit), m["ember_hot"], line=0, detail=14)
        f.tube([on(rows, 4.50, s * 0.30, 0.008), on(rows, 4.92, s * 0.80, 0.018), on(rows, 4.95, s * 1.30, 0.012)], (0.012, 0.022, 0.012), m["bone"], line=0.011, sides=12)  # надбровье: сердитое
        blot(f, rows, [(0.45, s * 0.20), (0.75, s * 0.62), (1.55, s * 0.50), (2.30, s * 0.16), (1.40, s * 0.12)], m["pit"], 0.004)  # ноздри
        f.crease([on(rows, 3.4, s * 0.62, 0.003), on(rows, 2.8, s * 0.74, 0.003), on(rows, 2.2, s * 0.86, 0.002)], 0.010)
    f.crease([on(rows, 5.9, 0.05, 0.003), on(rows, 5.2, -0.06, 0.003), on(rows, 4.7, 0.05, 0.003), on(rows, 4.2, -0.03, 0.002)], 0.010)
    # Краска отвалилась: под ней газета.
    hole = [(5.30 + (0.52 + 0.08 * (k % 2)) * math.sin(math.tau * k / 14), 0.46 + (0.25 + 0.04 * (k % 3)) * math.cos(math.tau * k / 14)) for k in range(14)]
    blot(f, rows, hole, m["paper"], 0.005, line=0.007)
    for k in range(5):
        t = 4.98 + 0.15 * k
        f.tube([on(rows, t, 0.30 + 0.02 * (k % 2), 0.0085), on(rows, t, 0.60 - 0.05 * (k % 3), 0.0085)], (0.0042, 0.0042), m["ink"], line=0, sides=6)
    small = [(2.35 + 0.30 * math.sin(math.tau * k / 10), -0.42 + (0.20 + 0.05 * (k % 2)) * math.cos(math.tau * k / 10)) for k in range(10)]
    blot(f, rows, small, m["paper"], 0.005, line=0.007)
    for k in range(3):
        f.tube([on(rows, 2.20 + 0.14 * k, -0.52, 0.0085), on(rows, 2.20 + 0.14 * k, -0.32, 0.0085)], (0.0040, 0.0040), m["ink"], line=0, sides=6)
    horn = K @ V((0.010, -0.312, 0.196))
    rental_tag(f, m, mathutils.Matrix.Translation(horn) @ place((0, 0, -0.030), yaw=-0.4), 0.10, 1.05)


def sneaker(f, m, a):
    """Кед: a — щиколотка, x — носок, z — вверх по голени."""
    f.tube([a @ V((0, 0, 0.055)), a @ V((0, 0, 0.0)), a @ V((0.004, 0, -0.030))], (0.056, 0.054, 0.056), m["ked"], line=0.013, caps=False)
    f.tube([a @ V((-0.030, 0, -0.030)), a @ V((0.055, 0, -0.028)), a @ V((0.120, 0, -0.040))], (0.052, 0.055, 0.050), m["ked"], squash=0.86, line=0.013)
    f.ball(a, (0.140, 0, -0.050), (0.044, 0.054, 0.034), m["sole"], line=0.011)
    f.outsole(a @ place((0.056, 0, 0)), [(-0.100, 0.0), (-0.097, 0.005), (-0.070, 0.005), (-0.067, 0.0)], m["sole"], length=0.140, width=0.060, line=0.011)
    for k in range(3):
        x, z = 0.036 + 0.026 * k, 0.026 - 0.012 * k
        f.tube([a @ V((x, -0.030, z - 0.010)), a @ V((x + 0.005, 0, z)), a @ V((x, 0.030, z - 0.010))], (0.0085,) * 3, m["white"], line=0.005, sides=8)
    f.disc(a, (0.040, 0, -0.103), 0.030, 0.004, m["ked"], line=0, turn=(0, math.pi / 2, 0), sides=18)


def sock(f, m, points):
    rows = limb_rows(points, (0.052, 0.050, 0.044))
    shell(f, rows, 0.0, len(rows) - 1.0, 0.0, m["sock"], steps=10, sides=30, line=0.012)
    for t in (1.6, 3.1, 4.6):
        shell(f, rows, t, t + 0.75, 0.002, m["stripe"], steps=2, sides=30, line=0, caps=False)


def foot_at(ankle, ahead, leg):
    """Стопа: носок — ahead, голень — leg; одно под прямым углом к другому."""
    leg = leg.normalized()
    ahead = (ahead - leg * ahead.dot(leg)).normalized()
    return mathutils.Matrix((*zip(ahead, leg.cross(ahead), leg, ankle), (0, 0, 0, 1)))


def limbs(f, m, B, p):
    turn = B.to_3x3()
    kick = p.get("kick", 0.0)
    for n, (root, way) in enumerate(FEET):
        if p.get("legs"):  # стоит или бежит на своих ногах
            root, b, tilt = p["legs"][n]
            a, b = B @ V(root), V(b)
            way = (b - a).normalized()
            sock(f, m, [a - way * 0.06, a.lerp(b, 0.5), b])
            ahead = V((math.cos(tilt), 0.16 * (1 - 2 * n), -math.sin(tilt)))
            up = V((math.sin(tilt), 0, math.cos(tilt)))  # стопа лежит на земле, а не стоит поперёк голени
            sneaker(f, m, foot_at(b, ahead, up))
            continue
        way = (way + V((0.45 * kick * (1 if n else -1), 0, 0.30 * kick * (1 if n else -1)))).normalized()
        out = 0.45 * p.get("burst", 0.0)  # клубок раздуло — ноги всё равно торчат
        a, b = B @ (root + way * out), B @ (root + way * (0.200 + out))
        sock(f, m, [a - turn @ way * 0.06, a.lerp(b, 0.5), b])
        sneaker(f, m, foot_at(b, turn @ V((0.75, 0.25 if n == 0 else -0.35, 0.10)), -(turn @ way)))
    wave = p.get("wave", 0.0)
    root, way = V((-0.140, 0.300, 0.230)), V((-0.30, 0.72 + 0.2 * wave, 0.62 - 0.5 * wave)).normalized()
    root = root + way * 0.45 * p.get("burst", 0.0)
    a, b = B @ (root - way * 0.05), B @ (root + way * 0.170)
    f.tube([a, a.lerp(b, 0.5), b], (0.050, 0.048, 0.044), m["cuff"], line=0.012)
    f.tube([b - turn @ way * 0.030, b + turn @ way * 0.004], (0.056, 0.050), m["glove"], line=0.011)
    paw(f, b, turn @ way, turn @ V((-0.75, -0.25, 0.25)), m["glove"], 1.12, True, OPENED, "open", 0.24)


def junk(f, m, B, s=0.0):
    """То, что намоталось по дороге; s — насколько всё это уже разлетелось по земле."""
    fly = V((0, 0, 1.6 * s * (1 - s)))
    S = B @ frame_at(V((0.060, -0.395, 0.090)), V((0.05, 0.10, 1.0)))
    if s > 0:
        S = mathutils.Matrix.Translation(fly) @ S.to_quaternion().to_matrix().to_4x4().lerp(place((0, 0, 0), pitch=-math.pi / 2, yaw=0.7), s)
        S.translation = (B @ V((0.060, -0.395, 0.090))).lerp(V((0.520, -0.560, 0.030)), s) + fly
    f.tube([S @ V((-0.012, math.cos(a) * 0.066, math.sin(a) * 0.076)) for a in [-0.95 - math.pi / 2 + 0.95 * 2 + (math.tau - 1.9) * k / 14 for k in range(15)]], (0.0155,) * 15, m["steel"], line=0.011, squash=0.6, per=1, sides=12, up=S.to_3x3() @ V((1, 0, 0)))
    # Афиша «Разыскивается»: физиономия и две строки.
    bm = bmesh.new()
    P = B @ frame_at(V((-0.300, -0.150, 0.270)), V((0.30, 0.10, 1.0)).normalized()) @ place((0, 0, 0), yaw=2.5)
    if s > 0:
        start = P.translation.copy()
        P = P.to_quaternion().to_matrix().to_4x4().lerp(place((0, 0, 0), pitch=-math.pi / 2 + 0.06, yaw=0.5), s)
        P.translation = start.lerp(V((-0.250, -0.720, 0.030)), s) + fly * 1.3
    grid = [[bm.verts.new(P @ V((0.030 * math.sin(u * 3.0) + 0.025 * v * v, (u - 0.5) * 0.200, (v - 0.5) * 0.250))) for u in [k / 6 for k in range(7)]] for v in [k / 8 for k in range(9)]]
    for a, b in zip(grid, grid[1:]):
        for k in range(6):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    f.mesh(bm, m["poster"], 0.011)
    for side in (1, -1):
        f.ball(P, (0.030 + side * 0.010, 0.0, 0.015), (0.006, 0.045, 0.050), m["ink"], line=0, detail=16)
        for z, wide in ((0.095, 0.150), (-0.065, 0.120), (-0.095, 0.080)):
            f.box(P, (0.024 + side * 0.010, 0, z), (0.004, wide, 0.014), m["ink"], line=0, bevel=0)
    if s > 0:
        return
    # Кусок плёнки обмотался вокруг.
    ring = [B @ (V((math.cos(a) * 0.434, math.sin(a) * 0.434 * 0.55, math.sin(a) * 0.434 * 0.83))) for a in [1.15 + 2.6 * k / 26 for k in range(27)]]
    ups = B.to_3x3() @ V((0, 0.83, -0.55))
    f.tube(ring, (0.0055,) * 27, m["film"], line=0.009, squash=6.5, up=ups, per=1, sides=14)
    for k in range(1, 26):
        way = (ring[k + 1] - ring[k - 1]).normalized()
        out = (ring[k] - B.translation).normalized()
        q = mathutils.Matrix((*zip(way, ups, out, ring[k]), (0, 0, 0, 1)))
        for s in (1, -1):
            f.box(q, (0, s * 0.026, 0.004), (0.010, 0.008, 0.006), m["perf"], line=0, bevel=0)
        if k % 3 == 1:
            f.box(q, (0.010, 0, 0.004), (0.036, 0.034, 0.006), m["frame"], line=0, bevel=0)


def johns(H, C):
    """Кальсоны до шеи — на том, кто сидел внутри."""
    return (
        (H, 0.000, -0.085, 0.080, 0.105), (H, 0.000, -0.010, 0.128, 0.152), (H, 0.016, 0.080, 0.130, 0.142), (C, 0.016, -0.090, 0.124, 0.142),
        (C, 0.006, 0.000, 0.122, 0.164), (C, -0.004, 0.080, 0.104, 0.162), (C, -0.010, 0.130, 0.062, 0.084), (C, -0.010, 0.160, 0.054, 0.066),
    )


def face(f, m, D, daze):
    rows = tuple((D, x, z, rx, ry) for x, z, rx, ry in (
        (0.000, -0.040, 0.056, 0.062), (0.016, 0.010, 0.090, 0.094), (0.022, 0.070, 0.118, 0.122), (0.016, 0.140, 0.128, 0.130), (0.004, 0.205, 0.120, 0.122), (-0.004, 0.258, 0.078, 0.082), (-0.004, 0.276, 0.026, 0.028),
    ))
    turn = D.to_3x3()
    shell(f, rows, 0.0, 6.0, 0.0, m["skin"], steps=34, sides=72, line=0.015)
    for s in (1, -1):
        f.ball(seat(rows, 2.9, s * 1.52, 0.004), (0, 0, 0), (0.022, 0.030, 0.038), m["skin"], line=0.011, detail=20)
        f.ball(seat(rows, 2.05, s * 0.72, -0.012), (0, 0, 0), (0.026, 0.050, 0.044), m["blush"], line=0, detail=22)
        eye = oval(3.10, s * 0.40, 0.40, 0.235)
        if daze < 1.5:
            blot(f, rows, eye, m["white"], 0.006)
            f.tube([on(rows, *q, 0.006) for q in eye + eye[:1]], (0.0052, 0.0052), m["ink"], line=0, per=1, sides=8, caps=False)
        if daze < 0.5:
            blot(f, rows, oval(3.10, s * 0.38, 0.12, 0.066), m["ink"], 0.010)
        elif daze < 1.5:  # глаза идут кругом
            f.tube([on(rows, 3.10 + 0.33 * k / 26 * math.sin(k * 0.52), s * 0.40 + 0.19 * k / 26 * math.cos(k * 0.52), 0.011) for k in range(27)], (0.0050, 0.0050), m["ink"], line=0, per=1, sides=8)
        else:
            for sign in (1, -1):
                f.tube([on(rows, 3.10 - 0.26 * sign, s * 0.40 - 0.16, 0.010), on(rows, 3.10 + 0.26 * sign, s * 0.40 + 0.16, 0.010)], (0.0105, 0.0105), m["ink"], line=0, sides=10)
        f.tube([on(rows, 3.72, s * 0.12, 0.012), on(rows, 3.92, s * 0.36, 0.018), on(rows, 3.66, s * 0.66, 0.010)], (0.011, 0.018, 0.006), m["hair"], line=0.007, sides=12)
        # Усы повисли.
        f.tube([on(rows, 2.02, s * 0.02, 0.016), on(rows, 1.98, s * 0.26, 0.026), on(rows, 1.50, s * 0.58, 0.026), on(rows, 0.95, s * 0.66, 0.018)], (0.016, 0.026, 0.019, 0.003), m["hair"], line=0.010, sides=14)
    f.ball(seat(rows, 2.52, 0.0, 0.020), (0, 0, 0), (0.042, 0.036, 0.034), m["blush"], line=0.012, detail=24)
    blot(f, rows, oval(1.36, 0.0, 0.26, 0.24), m["ink"], 0.006)
    if daze > 1.5:
        f.tube([on(rows, 1.34, 0.06, 0.008), on(rows, 1.05, 0.12, 0.030), on(rows, 0.80, 0.14, 0.024)], (0.022, 0.026, 0.020), m["stripe"], line=0.008, squash=0.5, sides=14)
    # Лысина, по бокам волосы, в них застряли ветки.
    for k in range(13):
        a = 1.35 + (math.tau - 2.70) * k / 12
        root = on(rows, 3.75, a, -0.010)
        out = (on(rows, 3.75, a, 0.06) - root).normalized()
        f.tube([root, root + out * 0.040 + turn @ V((0, 0, 0.004)), root + out * 0.062 + turn @ V((0, 0, -0.050 - 0.012 * (k % 2)))], (0.032, 0.030, 0.004), m["hair"], line=0.010, sides=12)
    for t, a, y in ((5.3, 2.2, 0.05), (5.0, -1.7, -0.06), (5.6, 0.6, 0.02)):
        root = on(rows, t, a, -0.004)
        out = (on(rows, t, a, 0.05) - root).normalized()
        tip = root + out * 0.120 + turn @ V((0.0, y, 0.030))
        f.tube([root, root.lerp(tip, 0.5) + turn @ V((0.010, 0, 0)), tip], (0.011, 0.010, 0.003), m["straw"], line=0.008, sides=10)
        f.tube([root.lerp(tip, 0.55), root.lerp(tip, 0.80) + turn @ V((0.030, -y * 0.8, 0.020))], (0.008, 0.002), m["twig"], line=0.006, sides=8)


def sitter(f, m, w):
    """Кто сидел внутри: худой дядька в красных кальсонах. Его за это и взяли — помещается."""
    H, C, D = w["H"], w["C"], w["D"]
    rows = johns(H, C)
    shell(f, rows, 0.0, 7.0, 0.0, m["johns"], steps=36, sides=72, line=0.016)
    shell(f, rows, 6.2, 6.95, 0.007, m["johns_low"], steps=4, sides=60, line=0.010)
    f.tube([on(rows, 1.0 + 0.6 * k, 0.05, 0.004) for k in range(10)], (0.0055, 0.0055), m["johns_low"], line=0, sides=8)
    for k in range(5):
        f.ball(seat(rows, 1.7 + 0.95 * k, 0.0, 0.006), (0, 0, 0), (0.008, 0.014, 0.014), m["white"], line=0.006, detail=14)
    blot(f, rows, [(2.0, 0.55), (2.1, 1.05), (3.2, 1.00), (3.1, 0.50)], m["patch"], 0.006, line=0.008)
    for s, (at, forward, back) in zip((1, -1), w["hands"]):
        shoulder = C @ V((-0.004, s * 0.140, 0.062))
        elbow, hand = bent(shoulder, V(at), 0.180, 0.175, w.get("elbows", V((-0.5, s * 0.6, -0.6))))
        f.tube([shoulder, elbow, hand], (0.062, 0.050, 0.043), m["johns"], line=0.014)
        way = (hand - elbow).normalized()
        f.tube([hand - way * 0.045, hand - way * 0.004], (0.051, 0.050), m["johns_low"], line=0.010)
        paw(f, hand, V(forward), V(back), m["glove"], 0.98, s > 0, OPENED, "open", 0.24)
    for s, (ankle, toe) in zip((1, -1), w["feet"]):
        hip = H @ V((0.020, s * 0.078, -0.020))
        knee, ankle = bent(hip, V(ankle), 0.250, 0.250, V(w.get("knees", (0.2, 0.0, 1.0))) + V((0, s * 0.25, 0)))
        f.tube([hip, hip.lerp(knee, 0.5), knee, knee.lerp(ankle, 0.40)], (0.078, 0.072, 0.060, 0.056), m["johns"], line=0.014)
        sock(f, m, [knee.lerp(ankle, 0.34), knee.lerp(ankle, 0.68), ankle])
        sneaker(f, m, foot_at(ankle, V(toe), knee - ankle))
    face(f, m, D, w.get("daze", 0.0))


def build(f, p):
    m = paints()
    B = p["B"]
    scatter = p.get("scatter", 0.0)
    twigs(f, m, B, p.get("burst", 0.0), scatter)
    junk(f, m, B, scatter)
    if p.get("who"):
        sitter(f, m, p["who"])
    else:
        limbs(f, m, B, p)
    cow(f, m, p.get("skull") or B @ place(SKULL, pitch=-0.10), p)
    for at, size in p.get("puff", ()):
        if size > 0.024:
            for x, y, z, k in ((0, 0, 0, 1.0), (-0.95, 0.35, -0.10, 0.70), (0.85, -0.30, -0.15, 0.62), (-0.15, -0.55, 0.55, 0.60)):  # клуб, а не шарик
                f.ball(place(at), (x * size, y * size, z * size), (size * k, size * k, size * k * 0.88), m["dust"], line=0.010, detail=18)


def portrait():
    """Прикатился и уставился."""
    return {"B": place((0.0, 0.0, 0.560), pitch=-0.06, roll=0.08, yaw=0.05), "kick": 0.3, "wave": 0.1, "look": (0.0, 0.0)}


CAST = {"tumbleweed": (build, portrait)}
