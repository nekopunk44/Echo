"""Призрак («Ужасы»): простыня с верёвки, под ней кто-то в красных кедах. Дырки вырезаны криво, на макушке прищепка, на подоле
бирка проката.

Простыня — одна поверхность: от макушки она падает на голову, натягивается на поднятые руки и свисает с них. Точка на ней —
Sheet.at(a, s): a — угол от лица к левому боку, s — от макушки (0) до подола (1).

build(f, p): H — таз, head — середина головы, lean — наклон взгляда; hands — {сторона: точка кисти}; feet — как у героев;
wave — фаза складок (по кругу), blow — куда ветром относит подол,
low — высота подола, spread и puff — простыня опала: растеклась по полу и сдулась на макушке; squint — зажмурился; empty — под
простынёй никого, остались одни кеды; peg — куда отлетела прищепка (вперёд, вверх, поворот).
"""

import math

import bmesh
import mathutils
from foe_kit import common, grime, rental_tag
from guard import table
from hero_kit import CANVAS, COTTON, PLAIN, RUBBER, TAILOR, V, bent, flat, place

HEAD = 0.205  # радиус головы под простынёй
COLUMNS, ROWS = 156, 60


def paints():
    return {
        **common(),
        "sheet": flat("PhSheet", "#cdc2b0", TAILOR), "sheet_low": flat("PhSheetLow", "#8a8298", COTTON), "band": flat("PhBand", "#8e4a5c", PLAIN), "band_low": flat("PhBandLow", "#565480", PLAIN), "patch": flat("PhPatch", "#b08a3c", COTTON), "thread": flat("ButThread", "#2a1030", PLAIN),
        "ked": flat("PhKed", "#86303e", CANVAS), "sole": flat("PhSole", "#c4baa8", RUBBER), "sock": flat("PhSock", "#c4baa8", COTTON), "stripe": flat("PhStripe", "#4a7a74", COTTON), "shin": flat("PhShin", "#463a6a", COTTON), "peg": flat("PhPeg", "#a8743c", CANVAS), "spring": flat("PhSpring", "#8f96b8", RUBBER),
        "eye": flat("PhEye", "#4fe6ee"), "dirt": flat("PhDirt", "#75705a", TAILOR), "inside": flat("PhInside", "#3a2a62"),
    }


class Sheet:
    def __init__(self, p):
        self.head, self.hips = V(p["head"]), p["H"].translation
        self.size, self.spread = HEAD * p.get("puff", 1.0), p.get("spread", 0.0)
        self.top = self.head.z + self.size + 0.012
        self.wave, self.blow = p.get("wave", 0.0), V(p.get("blow", (0, 0, 0)))
        self.low = p.get("low", 0.40)
        self.arms = []
        for side, at in p["hands"].items():
            way = V(at) - self.middle(at[2])
            self.arms.append((math.atan2(way.y, way.x), math.hypot(way.x, way.y) + 0.050, at[2] + 0.060))
        self.knees = []
        for knee in p.get("knees", ()):  # колено на ходу толкает ткань изнутри
            way = knee - self.middle(knee.z)
            self.knees.append((math.atan2(way.y, way.x), math.hypot(way.x, way.y) + 0.085, knee.z + 0.110))

    def middle(self, z):
        """Ось простыни: от головы к тазу, а подол относит ветром."""
        k = max(0.0, min(1.0, (self.head.z - z) / 0.55))
        k = k * k * (3 - 2 * k)
        away = max(0.0, (self.hips.z - z) / 0.35)
        return V((self.head.x + (self.hips.x - self.head.x) * k, self.head.y + (self.hips.y - self.head.y) * k, 0)) + self.blow * away

    def pull(self, a):
        """Насколько простыню в этой стороне держит рука."""
        return max((max(0.0, math.cos(a - way)) ** 5 * far for way, far, _ in self.arms), default=0.0)

    def at(self, a, s, grow=0.0):
        held = max(0.0, self.pull(a) - 0.26)
        hem = self.low + 0.62 * held + 0.014 * math.sin(a * 5 + self.wave) + 0.010 * math.sin(a * 3 - self.wave * 2.0)
        z = self.top + (hem - self.top) * s
        under = self.head.z - z  # ниже середины головы
        if under < 0.0:
            base = math.sqrt(max(0.0, 1 - (under / (self.size + 0.012)) ** 2)) * self.size
        else:
            base = table(((0.0, self.size), (0.13, self.size * 0.94), (0.24, 0.212), (0.36, 0.232), (0.60, 0.278), (0.95, 0.350)), under) + 0.44 * self.spread * min(under / max(0.05, (self.head.z - self.low) * 0.92), 1.0) ** 1.3
        reach = 0.0
        for way, far, high in self.arms:
            if z >= high:
                continue
            down = high - z
            open_by = math.sqrt(1 - (1 - min(down / 0.150, 1.0)) ** 2)  # сверху ткань ложится на руку округло
            sharp = 26 - 18 * min(down / 0.50, 1.0) ** 0.7  # у кисти складка узкая, ниже расходится
            reach = max(reach, max(0.0, math.cos(a - way)) ** sharp * far * open_by * (1 - 0.10 * min(down / 0.5, 1.0)))
        for way, far, high in self.knees:
            if z < high:
                reach = max(reach, max(0.0, math.cos(a - way)) ** 5 * far * math.sqrt(1 - (1 - min((high - z) / 0.12, 1.0)) ** 2))
        r = (base**6 + reach**6) ** (1 / 6)
        loose = max(0.0, min(1.0, (under - 0.10) / 0.75))
        loose = max(loose, self.spread * min(max(under, 0.0) / 0.16, 1.0))
        folds = 0.60 * math.sin(a * 9 + self.wave) + 0.40 * math.sin(a * 14 + 1.1 - self.wave) + 0.25 * math.sin(a * 4 + 2.0)
        r += 0.040 * loose**1.25 * folds + grow
        q = self.middle(z)
        return V((q.x + math.cos(a) * r, q.y + math.sin(a) * r, z))

    def seat(self, a, s, grow=0.0, roll=0.0):
        """Система на ткани: +x наружу, +z вверх."""
        up = (self.at(a, s - 0.01, grow) - self.at(a, s + 0.01, grow)).normalized()
        side = self.at(a + 0.02, s, grow) - self.at(a - 0.02, s, grow)
        out = side.cross(up).normalized()
        return mathutils.Matrix((*zip(out, up.cross(out), up, self.at(a, s, grow)), (0, 0, 0, 1))) @ mathutils.Matrix.Rotation(roll, 4, "X")

    def draw(self, f, material, s0=0.0, s1=1.0, grow=0.0, line=0.017):
        bm = bmesh.new()
        rings, flow = [], []
        rows = ROWS if s1 - s0 > 0.5 else 4
        for i in range(rows + 1):
            k = i / rows
            s = s0 + (s1 - s0) * (k if s0 > 0 else 0.004 + 0.996 * (k * 0.7 + 0.3 * k * k))  # у макушки ряды чаще
            rings.append([bm.verts.new(self.at(math.tau * n / COLUMNS, s, grow)) for n in range(COLUMNS)])
            flow.append((s * 1.2, 1.7))
        if s1 == 1.0:  # подол подвёрнут внутрь: у ткани есть толщина, а под ней темно
            for s, sink in ((0.996, 0.014), (0.90, 0.030)):
                rings.append([bm.verts.new(self.at(math.tau * n / COLUMNS, s, -sink)) for n in range(COLUMNS)])
                flow.append((s * 1.2, 1.7))
        f.skin(bm, rings, False, flow=flow)
        if s1 == 1.0:
            for ring, turned in ((rings[0], False), (rings[-1], True)):
                spot = bm.verts.new(sum((v.co for v in ring), V((0, 0, 0))) / COLUMNS + V((0, 0, 0.0 if ring is rings[0] else 0.25)))
                for n in range(COLUMNS):
                    bm.faces.new((ring[n], ring[(n + 1) % COLUMNS], spot))
        return f.mesh(bm, material, line)

    def hole(self, f, a, s, wide, tall, tilt, material, grow, seed):
        """Дырка тупыми ножницами: рваный овал по ткани."""
        bm = bmesh.new()
        ring = []
        for k in range(64):
            q = math.tau * k / 64
            edge = 1 + 0.016 * math.sin(q * 9 + seed) + 0.020 * math.sin(q * 3 + seed * 2)
            x, y = math.cos(q) * wide * edge, math.sin(q) * tall * edge
            ring.append((a + x * math.cos(tilt) - y * 0.55 * math.sin(tilt), s - y - x * 0.8 * math.sin(tilt)))
        middle = bm.verts.new(self.at(a, s, grow + 0.003))
        rings = [[bm.verts.new(self.at(a + (x - a) * part, s + (y - s) * part, grow)) for x, y in ring] for part in (0.25, 0.5, 0.75, 1.0)]
        for k in range(64):
            n = (k + 1) % 64
            bm.faces.new((middle, rings[0][k], rings[0][n]))
            for near, far in zip(rings, rings[1:]):
                bm.faces.new((near[k], far[k], far[n], near[n]))
        f.mesh(bm, material, 0)
        return ring


def ked(f, m, ankle, pitch, yaw, leg, k=1.16):
    """Высокий кед: белый носок и подошва, круглая нашивка на щиколотке, шнурки, язычок."""
    a = place(ankle, pitch=pitch, yaw=yaw) @ mathutils.Matrix.Scale(k, 4)
    way = (a.inverted().to_3x3() @ leg).normalized()
    f.tube([a @ (way * 0.120), a @ (way * 0.050), a @ V((0.004, 0, -0.020))], (0.063 * k, 0.057 * k, 0.062 * k), m["ked"], caps=False)
    f.tube([a @ (way * 0.108), a @ (way * 0.126)], (0.066 * k, 0.067 * k), m["sole"], line=0.010, caps=False)
    f.ball(place(a @ (way * 0.100)), (0, 0, 0), (0.056 * k, 0.056 * k, 0.030 * k), m["pit"], line=0, detail=20)  # пустой кед внутри тёмный
    f.tube([a @ V((-0.042, 0, -0.036)), a @ V((0.050, 0, -0.030)), a @ V((0.130, 0, -0.048))], (0.060 * k, 0.064 * k, 0.056 * k), m["ked"], squash=0.88)
    f.ball(a, (0.152, 0, -0.056), (0.056, 0.064, 0.042), m["sole"], line=0.013)
    f.outsole(a @ place((0.062, 0, 0)), [(-0.108, 0.0), (-0.105, 0.005), (-0.076, 0.005), (-0.073, 0.0)], m["sole"], length=0.166 * 1.0, width=0.072, line=0.013)
    f.outsole(a @ place((0.062, 0, 0)), [(-0.094, 0.007), (-0.087, 0.007)], m["ked"], length=0.166, width=0.072, line=0)
    f.outsole(a @ place((0.062, 0, 0)), [(-0.1105, -0.016), (-0.1075, -0.014)], m["ked"], length=0.166, width=0.072, line=0)  # рисунок подошвы виден, когда пятка в воздухе
    for n, x in enumerate((0.036, 0.066, 0.096)):
        z = 0.036 - n * 0.013
        f.tube([a @ V((x, -0.036, z - 0.012)), a @ V((x + 0.006, 0, z)), a @ V((x, 0.036, z - 0.012))], (0.0095 * k,) * 3, m["white"], line=0.006, sides=10)
    for side in (1, -1):
        f.disc(a, (0.0, side * 0.0605, 0.022), 0.024, 0.008, m["white"], line=0.007, turn=(0, 0, math.pi / 2), sides=24)
        f.disc(a, (0.0, side * 0.0650, 0.022), 0.011, 0.006, m["stripe"], line=0, turn=(0, 0, math.pi / 2), sides=18)
        f.tube([a @ V((0.034, side * 0.010, 0.040)), a @ V((0.050, side * 0.045, 0.036)), a @ V((0.040, side * 0.062, 0.006))], (0.0080 * k,) * 3, m["white"], line=0.006, sides=10)  # бантик


def knee_of(H, side, foot):
    hip = H @ V((0.0, side * 0.085, -0.02))
    return (hip, *bent(hip, foot, 0.31, 0.31, H.to_3x3() @ V((1, side * 0.15, 0))))


def legs(f, m, H, p):
    if p.get("empty"):
        for side, foot, pitch, yaw in p["feet"]:
            ked(f, m, V(foot), pitch, yaw, mathutils.Matrix.Rotation(yaw, 3, "Z") @ mathutils.Matrix.Rotation(pitch, 3, "Y") @ V((0, 0, 1)))
        return
    for side, foot, pitch, yaw in p["feet"]:
        hip, knee, ankle = knee_of(H, side, foot)
        leg = (knee - ankle).normalized()
        f.tube([hip, knee], (0.074, 0.056), m["shin"])
        f.tube([knee, ankle + leg * 0.10], (0.056, 0.044), m["shin"])
        f.tube([ankle + leg * 0.246, ankle + leg * 0.17, ankle + leg * 0.06], (0.071, 0.066, 0.060), m["sock"], line=0.013)
        for s in (0.160, 0.204):
            r = 0.0665 + (s - 0.17) * 0.045
            f.tube([ankle + leg * (s - 0.012), ankle + leg * (s + 0.012)], (r + 0.0015, r + 0.0025), m["stripe"], line=0, sides=40, caps=False)
        ked(f, m, ankle, pitch, yaw, leg)


def face(f, m, sheet, p):
    """Глаза разного размера, рот перекошен в вопле; края дырок в тени."""
    howl = p.get("howl", 1.0)
    look = p.get("look", (0.0, 0.0))
    for side, wide, tall, s, tilt in ((-1, 0.265, 0.066, 0.170, -0.10), (1, 0.235, 0.056, 0.164, 0.12)):
        a = side * 0.46
        tall *= 1 - 0.80 * p.get("squint", 0.0)
        for grow, k, mat in ((0.0045, 1.16, "sheet_low"), (0.008, 1.0, "pit")):
            sheet.hole(f, a, s, wide * k, tall * k, tilt, m[mat], grow, 1.0 + side)
        if p.get("squint", 0.0) > 0.4:
            continue
        eye = sheet.seat(a + look[0] * 0.05 - side * 0.02, s + 0.010 - look[1] * 0.01, 0.010)
        f.ball(eye, (0, 0, 0), (0.007, 0.029, 0.034), m["eye"], line=0, detail=24)
        f.ball(eye, (0.006, -0.007, 0.010), (0.004, 0.010, 0.012), m["white"], line=0, detail=14)
    for grow, k, mat in ((0.0045, 1.18, "sheet_low"), (0.008, 1.0, "pit")):
        sheet.hole(f, 0.03, 0.272 + 0.014 * howl, 0.200 * k, (0.018 + 0.030 * howl) * k, 0.05, m[mat], grow, 4.0)


def patch(f, m, sheet, a0, a1, s0, s1):
    """Заплатка по ткани, пришита крупными стежками."""
    bm = bmesh.new()
    outer, inner = ([[bm.verts.new(sheet.at(a0 + (a1 - a0) * k / 8, s0 + (s1 - s0) * i / 8 + 0.010 * (k / 8 - 0.5), g)) for k in range(9)] for i in range(9)] for g in (0.013, -0.004))
    for i in range(8):
        for k in range(8):
            bm.faces.new((outer[i][k], outer[i + 1][k], outer[i + 1][k + 1], outer[i][k + 1]))
            bm.faces.new((inner[i][k], inner[i][k + 1], inner[i + 1][k + 1], inner[i + 1][k]))
    for line in ([(i, 0) for i in range(9)], [(i, 8) for i in range(9)], [(0, k) for k in range(9)], [(8, k) for k in range(9)]):
        for (i, k), (j, n) in zip(line, line[1:]):
            bm.faces.new((outer[i][k], outer[j][n], inner[j][n], inner[i][k]))
    f.mesh(bm, m["patch"], 0.010)
    for t in (0.22, 0.5, 0.78):
        a, s = a0 + (a1 - a0) * t, s0 + (s1 - s0) * t
        for x in (a0, a1):
            f.tube([sheet.at(x - 0.045, s, 0.016), sheet.at(x + 0.045, s, 0.016)], (0.0062, 0.0062), m["thread"], line=0, sides=8)
        for y in (s0, s1):
            f.tube([sheet.at(a, y - 0.014, 0.018), sheet.at(a, y + 0.014, 0.018)], (0.0062, 0.0062), m["thread"], line=0, sides=8)


def peg(f, m, L):
    """Прищепка: простыню сняли прямо с верёвки. Губки вниз, хвосты вверх."""
    for side in (1, -1):
        f.tube([L @ V((0, side * 0.014, -0.060)), L @ V((0, side * 0.021, 0.010)), L @ V((0, side * 0.050, 0.110))], (0.020, 0.023, 0.018), m["peg"], line=0.009, squash=1.0, sides=8)
    f.tube([L @ V((-0.026, 0, 0.012)), L @ V((0.026, 0, 0.012))], (0.017, 0.017), m["spring"], line=0.010, sides=14)


def build(f, p):
    m = paints()
    knees = () if p.get("empty") else [knee_of(p["H"], side, foot)[1] for side, foot, *_ in p["feet"]]
    sheet = Sheet({**p, "knees": knees})
    legs(f, m, p["H"], p)
    sheet.draw(f, m["sheet"])
    sheet.draw(f, m["band"], 0.900, 0.935, 0.004, 0)
    sheet.draw(f, m["band_low"], 0.955, 0.972, 0.004, 0)
    grime(f, lambda a, u: sheet.at(a, 0.998 - u, 0.006), 0.115, m["dirt"], seed=1.3, sides=COLUMNS)  # волочил подол по земле
    for a, s, wide, tall in ((-1.30, 0.62, 0.22, 0.060), (2.50, 0.48, 0.24, 0.070), (3.60, 0.68, 0.18, 0.050), (0.30, 0.80, 0.12, 0.030)):
        sheet.hole(f, a, s, wide, tall, 0.3, m["dirt"], 0.005, a * 2.0)
    face(f, m, sheet, p)
    patch(f, m, sheet, -0.42, -0.02, 0.56, 0.665)
    away, high, turn = p.get("peg", (0.0, 0.0, 0.0))
    peg(f, m, place(V((sheet.head.x - 0.030 + away, sheet.head.y + 0.035, sheet.top + 0.020 + high)), roll=-0.22, yaw=0.5, pitch=turn))
    rental_tag(f, m, place(sheet.at(0.62, 0.990, 0.004), yaw=-0.30), 0.12, 1.20)


def portrait():
    """Семенит вперёд, раскинул руки под простынёй и воет."""
    H = place((-0.03, 0.0, 0.700), pitch=0.05)
    return {
        "H": H, "head": V((0.050, 0.0, 1.300)), "feet": [(1, V((0.12, 0.10, 0.126)), 0.0, 0.25), (-1, V((-0.13, -0.11, 0.150)), 0.40, -0.25)],
        "hands": {1: V((0.20, 0.50, 1.150)), -1: V((0.30, -0.44, 1.220))}, "wave": 0.6, "blow": (-0.05, 0.0, 0.0), "look": (0.2, 0.0),
    }


CAST = {"phantom": (build, portrait)}
