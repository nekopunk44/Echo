"""Тень («Ужасы»): длиннорукое чудище крадётся на четвереньках. Это костюм: на спине разошлась молния, под ней футболка в горошек,
на лапе остались часы, в ухе бирка проката.

Тело — сечения вдоль хребта, от хвоста к шее; у каждого своя система: z — вдоль хребта к голове, a = 0 — брюхо, a = pi — спина.
build(f, p): spine — точки хребта; head — система головы (x — вперёд); hands, feet — как у героев.
"""

import math

import bmesh
import mathutils
from foe_kit import common, paw, rental_tag, shell, splat
from guard import on, seat, wrap
from hero_kit import COTTON, PLAIN, RUBBER, SATIN, V, bent, curve, flat, place

UPPER, FORE, THIGH, SHIN = 0.50, 0.52, 0.47, 0.48
# Полуоси сечений: сверху вниз и вбок. Узкий таз, впалое брюхо, широкие лопатки.
GIRTH = ((0.050, 0.060), (0.100, 0.116), (0.092, 0.104), (0.080, 0.092), (0.112, 0.118), (0.158, 0.156), (0.172, 0.182), (0.146, 0.162), (0.104, 0.112), (0.090, 0.096))
PALM = ((0.02, 0.38, 0.35), (-0.04, 0.32, 0.32), (0.0, 0.34, 0.34), (0.06, 0.40, 0.38))  # опирается на пальцы
HOOK = ((0.00, 0.50, 0.62), (-0.18, 0.42, 0.58), (-0.10, 0.46, 0.60), (0.12, 0.56, 0.66))


def paints():
    return {
        **common(),
        "skin": flat("StSkin", "#2c1470", SATIN), "skin_low": flat("StSkinLow", "#1a0a48", SATIN), "paw": flat("StPaw", "#a344ff", SATIN), "stripe": flat("StStripe", "#6d32e8", SATIN), "claw": flat("StClaw", "#dffbff", RUBBER), "gum": flat("StGum", "#ff2e88", RUBBER), "mouth": flat("StMouth", "#7a0f52", PLAIN),
        "tee": flat("StTee", "#fff3cf", COTTON), "dot": flat("StDot", "#ff5a4a", PLAIN), "steel": flat("GuSteel", "#b4c0fa", RUBBER), "lining": flat("StLining", "#ff5fa6", COTTON), "thread": flat("ButThread", "#2a1030", PLAIN),
        "eye": flat("StEye", "#fff44f"), "eye_low": flat("StEyeLow", "#ff9a1e"), "strap": flat("StStrap", "#18d4e8", RUBBER),
    }


def frame_at(at, way):
    z = V(way).normalized()
    y = (V((0, 1, 0)) - z * z.y).normalized()
    return mathutils.Matrix((*zip(y.cross(z), y, z, at), (0, 0, 0, 1)))


def body_rows(spine):
    path, _ = curve(spine, 12)
    rows = []
    for i, (rx, ry) in enumerate(GIRTH):
        k = round(i * (len(path) - 1) / (len(GIRTH) - 1))
        way = path[min(k + 2, len(path) - 1)] - path[max(k - 2, 0)]
        rows.append((frame_at(path[k], way), 0.0, 0.0, rx, ry))
    return tuple(rows)


def zipper(f, m, rows):
    """Разошедшаяся молния: под ней футболка, по краям розовая подкладка и зубцы."""
    low, high = 1.9, 7.2
    wide = lambda t: 0.62 * max(0.0, math.sin(math.pi * (t - low) / (high - low))) ** 0.75  # noqa: E731
    wrap(f, rows, (low + 0.05, high - 0.05), lambda t: math.pi - wide(t), lambda t: math.pi + wide(t), 0.006, m["tee"], line=0, thick=0.010, steps=(40, 20))
    for t, a in ((2.75, 0.05), (3.35, -0.26), (3.55, 0.27), (4.15, 0.02), (4.75, -0.34), (4.85, 0.36), (5.40, 0.03), (6.05, -0.26), (6.10, 0.28), (6.65, 0.02)):
        splat(f, rows, t, math.pi + a, 0.105, 0.17, m["dot"], 0.010, rough=0.0)
    for s in (1, -1):
        edge = lambda g, more: [on(rows, low + (high - low) * k / 26, math.pi + s * (wide(low + (high - low) * k / 26) + more), g) for k in range(27)]  # noqa: E731
        f.tube(edge(0.010, -0.02), (0.020,) * 27, m["lining"], line=0.009, per=2, sides=12)
        f.tube(edge(0.016, 0.07), (0.013,) * 27, m["steel"], line=0.008, per=2, sides=10)
        for k in range(2, 26, 2):  # зубцы
            t = low + (high - low) * k / 26
            tooth = seat(rows, t, math.pi + s * (wide(t) + 0.02), 0.028)
            f.box(tooth, (0, 0, 0), (0.014, 0.030, 0.015), m["steel"], line=0.005, bevel=0.003)
    pull = seat(rows, low - 0.12, math.pi, 0.030)
    f.box(pull, (0, 0, 0.0), (0.030, 0.052, 0.054), m["steel"], line=0.010, bevel=0.008)
    f.tube([pull @ V((0.014, 0, -0.012)), pull @ V((0.044, 0, -0.050)), pull @ V((0.040, 0, -0.098))], (0.011, 0.017, 0.020), m["yellow"], line=0.009, sides=12, squash=0.6)


def tuft(f, m, root, way, long, thick, name="skin", drop=0.0):
    """Клок шерсти: загнутый клин."""
    way = V(way).normalized()
    f.tube([root - way * 0.012, root + way * long * 0.5 + V((0, 0, drop * 0.3)), root + way * long + V((0, 0, drop))], (thick, thick * 0.72, 0.002), m[name], line=0.012, sides=12, squash=0.8)


def bands(f, m, near, far, r0, r1, spots, wide=0.030):
    """Полосы вокруг лапы: по ним видно, где она согнута."""
    way = (far - near).normalized()
    for s in spots:
        at, r = near.lerp(far, s), r0 + (r1 - r0) * s
        f.tube([at - way * wide * 0.5, at + way * wide * 0.5], (r + 0.003, r + 0.003), m["stripe"], line=0, sides=40, caps=False)


def shaggy(f, m, joint, before, after, size=1.0):
    """Лохматый сустав: клочья торчат наружу от сгиба."""
    out = (joint - (before + after) / 2).normalized()
    side = (after - before).normalized()
    for lean, long in ((-0.55, 0.095), (0.0, 0.135), (0.55, 0.100)):
        tuft(f, m, joint + side * lean * 0.055, out + side * lean, long * size, 0.036 * size)


def leg_of(f, m, rows, side, foot, pitch, yaw, pole):
    hip = seat(rows, 1.35, side * 1.45, -0.050).translation
    knee, ankle = bent(hip, foot, THIGH, SHIN, pole)
    way = (ankle - knee).normalized()
    f.tube([hip, hip.lerp(knee, 0.35), hip.lerp(knee, 0.8), knee], (0.094, 0.092, 0.058, 0.056), m["skin"], per=8)
    f.tube([knee, knee.lerp(ankle, 0.30), knee.lerp(ankle, 0.75), ankle], (0.056, 0.062, 0.040, 0.036), m["skin"], per=8)
    bands(f, m, knee, ankle, 0.068, 0.044, (0.22, 0.38, 0.54))
    shaggy(f, m, knee, hip, ankle)
    f.tube([ankle - way * 0.090, ankle], (0.046, 0.046), m["paw"], line=0.013)
    f.tube([ankle - way * 0.100, ankle - way * 0.076], (0.055, 0.057), m["skin"], line=0.013)  # манжета костюма
    a = place(ankle, pitch=pitch, yaw=yaw)
    f.tube([a @ V((-0.030, 0, -0.020)), a @ V((0.050, 0, -0.030)), a @ V((0.125, 0, -0.050))], (0.046, 0.054, 0.052), m["paw"], squash=0.72)
    for y, long in ((-0.040, 0.88), (0.0, 1.0), (0.040, 0.88)):
        tip = V((0.135 + 0.085 * long, y * 1.7, -0.060))
        f.tube([a @ V((0.095, y * 0.9, -0.046)), a @ V((0.130 + 0.040 * long, y * 1.35, -0.042)), a @ tip], (0.026, 0.026, 0.021), m["paw"], line=0.012, sides=16)
        f.tube([a @ (tip - V((0.004, 0, 0))), a @ (tip + V((0.034, y * 0.2, -0.002))), a @ (tip + V((0.070, y * 0.35, -0.018)))], (0.018, 0.013, 0.002), m["claw"], line=0.009, sides=12)


def arm_of(f, m, rows, side, doing):
    shoulder = seat(rows, 6.35, side * 1.45, -0.060).translation
    elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing["pole"])
    way = (wrist - elbow).normalized()
    f.tube([shoulder, shoulder.lerp(elbow, 0.30), shoulder.lerp(elbow, 0.8), elbow], (0.098, 0.078, 0.048, 0.050), m["skin"], per=8)
    f.tube([elbow, elbow.lerp(wrist, 0.28), elbow.lerp(wrist, 0.75), wrist], (0.050, 0.060, 0.042, 0.036), m["skin"], per=8)
    bands(f, m, elbow, wrist, 0.066, 0.045, (0.24, 0.39, 0.54))
    shaggy(f, m, elbow, shoulder, wrist)
    f.tube([wrist - way * 0.105, wrist + way * 0.010], (0.044, 0.046), m["paw"], line=0.013)
    f.tube([wrist - way * 0.116, wrist - way * 0.092], (0.054, 0.056), m["skin"], line=0.013)
    if doing.get("watch"):  # забыл снять часы
        at = wrist - way * 0.150
        f.tube([at - way * 0.018, at + way * 0.018], (0.056, 0.056), m["strap"], line=0.010, sides=30)
        dial = V(doing.get("dial", doing["back"])).normalized()
        dial = (dial - way * dial.dot(way)).normalized()
        face = mathutils.Matrix((*zip(dial, way.cross(dial), way, at + dial * 0.058), (0, 0, 0, 1)))
        f.disc(face, (0, 0, 0), 0.044, 0.022, m["yellow"], line=0.010, sides=30)
        f.disc(face, (0.011, 0, 0), 0.034, 0.008, m["white"], line=0, sides=28)
        f.tube([face @ V((0.017, 0, 0)), face @ V((0.017, 0.004, 0.024))], (0.005, 0.005), m["thread"], line=0, sides=8)
        f.tube([face @ V((0.017, 0, 0)), face @ V((0.017, 0.018, -0.004))], (0.005, 0.005), m["thread"], line=0, sides=8)
    paw(f, wrist + way * 0.014, doing["facing"], doing["back"], m["paw"], doing.get("size", 1.55), side > 0, doing["fingers"], "open", doing.get("spread", 0.34), claws=m["claw"])


def head_rows(D):
    """Морда вдоль взгляда: a = 0 — под подбородком, a = pi — лоб."""
    face = D @ mathutils.Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))
    return tuple((face, x, z, rx, ry) for x, z, rx, ry in (
        (-0.020, -0.160, 0.060, 0.070), (-0.030, -0.115, 0.118, 0.136), (-0.034, -0.030, 0.150, 0.178), (-0.018, 0.055, 0.146, 0.168), (0.012, 0.135, 0.120, 0.134), (0.040, 0.205, 0.090, 0.102), (0.052, 0.255, 0.056, 0.068), (0.054, 0.276, 0.022, 0.028),
    ))


def blot(f, rows, points, material, grow, line=0):
    """Плоская фигура на поверхности по точкам (t, a)."""
    bm = bmesh.new()
    t, a = (sum(q[n] for q in points) / len(points) for n in (0, 1))
    middle = bm.verts.new(on(rows, t, a, grow + 0.002))
    half = [bm.verts.new(on(rows, t + (x - t) * 0.5, a + (y - a) * 0.5, grow + 0.001)) for x, y in points]
    edge = [bm.verts.new(on(rows, x, y, grow)) for x, y in points]
    for k in range(len(points)):
        n = (k + 1) % len(points)
        bm.faces.new((middle, half[k], half[n]))
        bm.faces.new((half[k], edge[k], edge[n], half[n]))
    f.mesh(bm, material, line)


def mouth(f, D, m, rows, grin):
    """Ухмылка от уха до уха: вырез по поверхности морды, внутри темно, зубы сверху и снизу заходят друг за друга."""
    lip = [(1.95, 1.72), (3.00, 1.40), (4.20, 1.14), (5.15, 0.86), (5.72, 0.0), (5.15, -0.86), (4.20, -1.14), (3.00, -1.40), (1.95, -1.72)]
    spots, share = curve([V((t, a, 0)) for t, a in lip], 7)
    core = D @ V((0.03, 0, 0.0))
    line = [on(rows, q.x, q.y, 0.0) for q in spots]
    bed = []  # точка, наружу, вверх по морде, полувысота выреза
    for i, q in enumerate(line):
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        out = (q - core).normalized()
        out = (out - way * out.dot(way)).normalized()
        up = way.cross(out).normalized()
        up = up if up.dot(D.to_3x3() @ V((0, 0, 1))) > 0 else -up
        bed.append((q, out, up, 0.050 * (0.55 + 0.45 * grin) * max(0.0, math.sin(math.pi * share[i])) ** 0.55))
    for more, grow, name in ((0.013, 0.007, "gum"), (0.0, 0.012, "mouth")):
        bm = bmesh.new()
        rings = [[bm.verts.new(q + out * (grow - 0.10 * v * v * (h + more)) + up * v * (h + more)) for v in (-1.0, -0.6, 0.0, 0.6, 1.0)] for q, out, up, h in bed]
        for one, two in zip(rings, rings[1:]):
            for k in range(4):
                bm.faces.new((one[k], one[k + 1], two[k + 1], two[k]))
        f.mesh(bm, m[name], 0.010 if name == "gum" else 0)
    count = 13
    for row, shift in ((1, 0.0), (-1, 0.5)):
        for k in range(count - (row < 0)):
            i = 4 + round((k + shift) * (len(bed) - 9) / (count - 1))
            q, out, up, h = bed[i]
            wide = (bed[min(i + 1, len(bed) - 1)][0] - bed[max(i - 1, 0)][0]).normalized() * 0.0165
            root = q + out * 0.012 + up * row * h * 0.98
            tip = q + out * 0.020 - up * row * h * 0.42
            bm = bmesh.new()
            face = [bm.verts.new(v) for v in (root + wide, root - wide, tip)]
            deep = bm.verts.new((root + tip) / 2 - out * 0.004)
            bm.faces.new(face)
            for one, two in ((0, 1), (1, 2), (2, 0)):
                bm.faces.new((face[two], face[one], deep))
            f.mesh(bm, m["claw"], 0.006, smooth=False)


def head(f, D, m, p):
    rows = head_rows(D)
    turn = D.to_3x3()
    shell(f, rows, 0.0, 7.0, 0.0, m["skin"], steps=40, sides=72)
    grin = p.get("grin", 1.0)
    mouth(f, D, m, rows, p.get("grin", 1.0))
    for s in (1, -1):
        # Глаза — узкие злые щели под нависшей бровью: у переносицы ниже, к уху выше.
        shut = p.get("shut", 0.0)  # зажмурилась
        eye = lambda k: [(3.62 + dt * k * (1 - 0.86 * shut), math.pi - s * (0.84 + da * k)) for dt, da in ((-0.95, 0.50), (-0.40, 0.44), (0.20, 0.30), (0.75, 0.02), (1.05, -0.34), (0.72, -0.30), (0.15, -0.12), (-0.45, 0.16))]  # noqa: E731, B023
        for k, name, lift in ((1.52, "pit", 0.006), (1.22, "eye_low", 0.010), (0.94, "eye", 0.013))[: 1 if shut > 0.8 else 3]:
            blot(f, rows, _round(eye(k)), m[name], lift)
        if shut < 0.5:
            f.ball(seat(rows, 3.76, math.pi - s * 0.86, 0.016), (0, 0, 0), (0.004, 0.010, 0.032), m["pit"], line=0, detail=16)
        f.tube([on(rows, 4.95, math.pi - s * 0.26, 0.002), on(rows, 4.30, math.pi - s * 0.44, 0.012), on(rows, 3.45, math.pi - s * 0.50, 0.018), on(rows, 2.70, math.pi - s * 0.66, 0.006)], (0.006, 0.023, 0.026, 0.004), m["skin"], line=0.012, per=8)
        # Уши летучей мыши, край надорван.
        root = on(rows, 1.9, math.pi - s * 1.02, -0.020)
        ear = [root, root + turn @ V((-0.040, s * 0.080, 0.070)), root + turn @ V((-0.095, s * 0.165, 0.130)), root + turn @ V((-0.170, s * 0.250, 0.200))]
        f.tube(ear, (0.044, 0.066, 0.042, 0.003), m["skin"], squash=0.42, up=turn @ V((0.8, s * 0.3, -0.1)), line=0.015, per=8)
        f.tube([q + turn @ V((0.024, 0, -0.004)) for q in ear[:3]] + [ear[2].lerp(ear[3], 0.5) + turn @ V((0.012, 0, 0))], (0.016, 0.040, 0.024, 0.003), m["paw"], squash=0.36, up=turn @ V((0.8, s * 0.3, -0.1)), line=0, per=8)
        for t, a, long in ((1.5, 1.75, 0.13), (1.9, 1.42, 0.10), (1.3, 2.15, 0.12)):  # бакенбарды
            tuft(f, m, on(rows, t, s * (math.pi - a), -0.01), turn @ V((-0.75, s * 0.80, -0.25)), long, 0.034, drop=-0.02)
        if s > 0:  # бирка проката в ухе, как у коровы
            rental_tag(f, m, place(ear[2] + turn @ V((0.020, 0.010, -0.030)), yaw=p.get("tag", -0.35)), -0.10, 1.0)
        for t, a in ((6.55, 0.42),):  # ноздри
            splat(f, rows, t, math.pi - s * a, 0.22, 0.12, m["pit"], 0.004, rough=0.0)
    for t, a, long in ((2.6, 0.0, 0.10), (2.1, 0.30, 0.13), (2.1, -0.30, 0.13), (1.4, 0.0, 0.17), (1.2, 0.50, 0.15), (1.2, -0.50, 0.15)):  # чуб назад
        tuft(f, m, on(rows, t, math.pi + a, -0.012), turn @ V((-0.85, a * 0.5, 0.62)), long, 0.036, "stripe" if a == 0.0 else "skin")


def _round(points, per=5):
    """Замкнутая гладкая линия через точки (t, a)."""
    n, out = len(points), []
    for i in range(n):
        a, b, c, d = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        for q in range(per):
            t = q / per
            out.append([0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t**3) for j in (0, 1)])
    return out


def build(f, p):
    m = paints()
    rows = body_rows(p["spine"])
    shell(f, rows, 0.0, 9.0, 0.0, m["skin"], steps=60)
    for s in (1, -1):  # грива вдоль молнии и полосы на боках
        for k in range(9):
            t = 1.3 + k * 0.86
            gap = 0.62 * max(0.0, math.sin(math.pi * min(max((t - 1.9) / 5.3, 0.0), 1.0))) ** 0.75 + 0.26
            at = seat(rows, t, math.pi + s * gap, -0.006)
            tuft(f, m, at.translation, at.to_3x3() @ V((0.75, s * -0.30, -0.70)), (0.13, 0.12, 0.085, 0.07, 0.07, 0.075, 0.10, 0.14, 0.15)[k], 0.034)
        for t, wide in ((2.6, 0.16), (3.5, 0.20), (4.45, 0.24), (5.4, 0.24)):
            blot(f, rows, _round([(t - wide, s * 2.05), (t - wide * 0.3, s * 1.55), (t + 0.10, s * 0.95), (t + wide * 0.5, s * 1.50), (t + wide, s * 2.05)]), m["stripe"], 0.003)
    for t in (4.9, 5.8):  # рёбра
        for s in (1, -1):
            f.crease([on(rows, t, s * 1.95, 0.002), on(rows, t + 0.22, s * 1.35, 0.003), on(rows, t + 0.12, s * 0.75, 0.002)], 0.009)
    zipper(f, m, rows)
    for side, foot, pitch, yaw, pole in p["feet"]:
        leg_of(f, m, rows, side, foot, pitch, yaw, pole)
    for side in (1, -1):
        arm_of(f, m, rows, side, p["hands"][side])
    head(f, p["head"], m, p)


def portrait():
    """Раскорячился по-паучьи: колени выше спины, голова у земли, одна лапа занесена когтями вниз."""
    neck = V((0.36, 0.02, 0.660))
    return {
        "spine": [V((-0.46, 0.0, 0.560)), V((-0.32, 0.0, 0.720)), V((-0.08, 0.0, 0.840)), V((0.17, 0.01, 0.790)), neck],
        "head": place(neck + V((0.135, 0.010, -0.050)), pitch=0.10, roll=-0.10, yaw=-0.24),
        "feet": [(1, V((-0.24, 0.43, 0.085)), 0.0, 0.70, V((-0.1, 0.75, 0.95))), (-1, V((-0.50, -0.40, 0.085)), 0.0, -0.65, V((-0.2, -0.75, 0.95)))],
        "hands": {
            1: {"at": V((0.60, 0.42, 0.115)), "pole": V((-0.5, 0.8, 0.9)), "facing": V((0.75, 0.45, -0.20)), "back": V((0.2, 0.05, 1.0)), "fingers": PALM, "watch": True, "dial": V((0.8, -0.4, 0.4))},
            -1: {"at": V((0.22, -0.60, 1.300)), "pole": V((-0.8, -0.8, -0.2)), "facing": V((0.62, 0.70, 0.22)), "back": V((-0.45, 0.10, 0.90)), "fingers": HOOK, "size": 1.8, "spread": 0.50},
        },
    }


CAST = {"stalker": (build, portrait)}
