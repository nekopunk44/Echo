"""Мастерская врагов: то, чего нет у героев. Враги — актёры дешёвого кино: страшные, но реквизит видно.

Одежда и мелочи лежат на поверхности тела: тело — сечения rows, как trunk() у Потапа, точка на нём — on(rows, t, a, grow).
Поэтому полосы, карман, пятна и завязки не висят в воздухе и не проваливаются внутрь.
"""

import math

import bmesh
import mathutils
import tween
from guard import on, seat, shape
from hero_kit import RUBBER, V, along, curve, flat, place

# Сгиб трёх суставов каждого пальца, от указательного к мизинцу.
FIST = ((1.30, 1.55, 0.95), (1.35, 1.55, 0.95), (1.38, 1.55, 0.95), (1.42, 1.55, 0.95))
REACH = ((0.05, 0.50, 0.55), (-0.05, 0.42, 0.50), (0.00, 0.46, 0.55), (0.15, 0.55, 0.60))
FAT = 0.0178


def keyed(made, rest, keys, t):
    """Поза в миг t между ключами [(миг, числа), ...]: чего в ключе нет, то берётся из rest."""
    if t <= keys[0][0]:
        return made(**keys[0][1])
    for (a, one), (b, two) in zip(keys, keys[1:]):
        if t <= b:
            return made(**tween.between({**rest, **one}, {**rest, **two}, (t - a) / (b - a)))
    return made(**keys[-1][1])


def common():
    return {
        "dark": flat("Dark", "#1c1236", RUBBER), "white": flat("White", "#ffffff", RUBBER), "yellow": flat("HoYellow", "#ffd23a", RUBBER), "glow": flat("HoGlow", "#fff44f"), "pit": flat("FoePit", "#150a2a"),
        "ketchup": flat("FoeKetchup", "#d8283e", RUBBER), "ketchup_low": flat("FoeKetchupLow", "#96163a", RUBBER),
    }


def shell(f, rows, t0, t1, grow, material, line=0.016, steps=None, sides=84, ripple=None, caps=True):
    """Кусок одежды вокруг всего тела от сечения t0 до t1; ripple(t, a) — складки, добавка к толщине."""
    bm = bmesh.new()
    steps = steps or max(2, round((t1 - t0) * 7))
    rings, flow, path, last = [], [], 0.0, None
    for i in range(steps + 1):
        t = t0 + (t1 - t0) * i / steps
        spots = [on(rows, t, math.tau * k / sides, grow + (ripple(t, math.tau * k / sides) if ripple else 0.0)) for k in range(sides)]
        middle = sum(spots, V((0, 0, 0))) / sides
        path += (middle - last).length if last else 0.0
        last = middle
        flow.append((path, 1.8))
        rings.append([bm.verts.new(q) for q in spots])
    f.skin(bm, rings, caps, flow=flow)
    return f.mesh(bm, material, line)


def splat(f, rows, t, a, wide, tall, material, grow, seed=0.0, lobes=7, rough=0.22):
    """Плоская клякса на поверхности: wide — полуширина в радианах, tall — полувысота в сечениях."""
    bm = bmesh.new()
    count, rings = 40, []
    for r in (0.0, 0.45, 0.8, 1.0):
        ring = []
        for k in range(count):
            q = math.tau * k / count
            edge = r * (1.0 + (rough * math.sin(q * lobes + seed) + rough * 0.6 * math.sin(q * 3 + seed * 2.3)) * r)
            ring.append(on(rows, t + math.sin(q) * tall * edge, a + math.cos(q) * wide * edge, grow + 0.004 * (1 - r)))
        rings.append(ring)
    centre = bm.verts.new(rings[0][0])
    made = [[bm.verts.new(q) for q in ring] for ring in rings[1:]]
    for k in range(count):
        n = (k + 1) % count
        bm.faces.new((centre, made[0][k], made[0][n]))
        for near, far in zip(made, made[1:]):
            bm.faces.new((near[k], far[k], far[n], near[n]))
    return f.mesh(bm, material, 0)


def frame_at(at, way):
    """Система вдоль направления way: им станет z, а y — примерно влево."""
    z = V(way).normalized()
    y = (V((0, 1, 0)) - z * z.y).normalized()
    return mathutils.Matrix((*zip(y.cross(z), y, z, at), (0, 0, 0, 1)))


def limb_rows(points, radii, per=6):
    """Сечения конечности вдоль плавной линии: на них ложатся пятна, полосы и заплатки, как на туловище."""
    path, share = curve(points, per)
    rows = []
    for i in range(0, len(path), 2):
        way = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        r = along(radii, share[i])
        rows.append((frame_at(path[i], way), 0.0, 0.0, r, r))
    return tuple(rows)


def blot(f, rows, points, material, grow, line=0):
    """Плоская фигура на поверхности по точкам (t, a): глаз, сердце, нашивка."""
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


def oval(t, a, tall, wide, tilt=0.0, count=32):
    return [(t + tall * math.sin(q) + tilt * math.cos(q), a + wide * math.cos(q)) for q in [math.tau * k / count for k in range(count)]]


def grime(f, spot, high, material, seed=0.0, sides=120, rows=4):
    """Грязь по подолу кругом: spot(a, u) — точка ткани на высоте u от края, high — докуда доходит. Верхний край рваный."""
    bm = bmesh.new()
    rings = []
    for i in range(rows + 1):
        ring = []
        for k in range(sides):
            a = math.tau * k / sides
            top = high * (0.62 + 0.24 * math.sin(a * 5 + seed) + 0.20 * math.sin(a * 11 + seed * 2.3) + 0.12 * math.sin(a * 23 + seed))
            ring.append(bm.verts.new(spot(a, max(0.05 * high, top) * i / rows)))
        rings.append(ring)
    f.skin(bm, rings, False)
    return f.mesh(bm, material, 0)


def drip(f, rows, a, high, low, width, material, grow):
    """Потёк вниз по поверхности: сверху узкий, внизу капля."""
    f.tube([on(rows, high + (low - high) * k / 5, a + 0.02 * math.sin(k * 1.7), grow) for k in range(6)], (width, width * 0.8, width * 0.7, width * 0.7, width * 0.9, width * 1.2), material, line=0, squash=0.30, up=seat(rows, (high + low) / 2, a).to_3x3() @ V((1, 0, 0)), sides=12)


def paw(f, wrist, forward, back, material, k, is_left, fingers, thumb="open", spread=0.20, claws=None):
    """Лапа с толстыми пальцами. forward — куда смотрят пальцы, back — тыльная сторона. Большой палец сам встаёт с нужной
    стороны: у левой и правой руки он разный. thumb — "open" (отставлен) или "wrap" (обхватил рукоять). claws — краска когтей, если они есть."""
    x = V(forward).normalized()
    z = V(back)
    z = (z - x * z.dot(x)).normalized()
    y = z.cross(x)
    frame = mathutils.Matrix((*zip(x, y, z, V(wrist)), (0, 0, 0, 1))) @ mathutils.Matrix.Scale(k, 4)
    side = -1.0 if is_left else 1.0
    slim = 0.68 if thumb == "wrap" else 1.0  # в кулаке пальцы лежат рядом: толстые слились бы в варежку
    f.tube([frame @ V(q) for q in ((-0.020, 0, 0), (0.010, 0.002 * side, 0), (0.042, 0, -0.001), (0.060, 0, -0.003 if slim == 1.0 else -0.006))], [r * k for r in (0.036, 0.046, 0.051, 0.046 if slim == 1.0 else 0.043)], material, squash=0.60, up=z)
    for i in range(4):
        at = V((0.060, (0.039 - 0.0262 * i) * side, 0.004 - 0.003 * abs(i - 1.2)))
        fan = (0.039 - 0.0262 * i) * side * spread / 0.039
        spots, bend = [at + V((-0.012, 0, 0)), at], 0.0
        for long, turn in zip((0.040, 0.034, 0.024), fingers[i]):
            bend += turn
            long *= (0.96, 1.06, 1.0, 0.84)[i]
            spots.append(spots[-1] + V((math.cos(bend) * math.cos(fan), math.sin(fan), -math.sin(bend))) * long)
        f.tube([frame @ q for q in spots], [r * k * slim for r in (FAT * 0.92, FAT * 1.04, FAT, FAT * 0.96, FAT * 0.86)], material, line=0.011, sides=16, per=6)
        if claws:
            talon(f, frame, spots[-2], spots[-1], k * slim, claws)
    if thumb == "wrap":
        spots = ((0.004, 0.030, -0.006), (0.026, 0.050, -0.024), (0.050, 0.043, -0.056), (0.058, 0.020, -0.078))
    else:
        spots = ((0.002, 0.028, -0.006), (0.020, 0.058, -0.014), (0.044, 0.082, -0.022), (0.066, 0.092, -0.030))
    f.tube([frame @ V((a, b * side, c)) for a, b, c in spots], [r * k for r in (FAT * 1.15, FAT * 1.18, FAT * 1.05, FAT * 0.92)], material, line=0.011, sides=16, per=6)
    if thumb == "wrap":  # кулак виден со спины: ложбинки между костяшками
        for i in range(3):
            y, up = (0.0259 - 0.0262 * i) * side, 0.006 if i == 1 else 0.001
            f.tube([frame @ V((0.036, y * 0.9, 0.0275)), frame @ V((0.058, y, 0.0195 + up)), frame @ V((0.077 + up * 0.7, y, 0.0030 + up * 0.7)), frame @ V((0.085 + up, y, -0.0200)), frame @ V((0.083 + up, y, -0.0460))], [q * k / 1.75 for q in (0.0006, 0.009, 0.011, 0.011, 0.007)], f.stroke(), line=0, sides=8)
    if claws:
        talon(f, frame, *(V((a, b * side, c)) for a, b, c in spots[-2:]), k, claws)
    if thumb == "open" and not claws:  # складки ладони
        f.crease([frame @ V((0.050, 0.034 * side, -0.0300)), frame @ V((0.030, 0.016 * side, -0.0325)), frame @ V((0.002, 0.012 * side, -0.0290))], 0.0046 * k)
        f.crease([frame @ V((0.050, -0.034 * side, -0.0290)), frame @ V((0.040, -0.004 * side, -0.0325)), frame @ V((0.050, 0.020 * side, -0.0310))], 0.0040 * k)
    return frame


def talon(f, frame, before, tip, k, material):
    """Коготь продолжает палец и загибается вниз."""
    way = (tip - before).normalized()
    f.tube([frame @ (tip - way * 0.004), frame @ (tip + way * 0.026 + V((0, 0, -0.004))), frame @ (tip + way * 0.050 + V((0, 0, -0.018)))], (FAT * 0.74 * k, FAT * 0.52 * k, 0.002), material, line=0.009, sides=12)


def held(hand):
    """Система предмета в кулаке: z — вдоль рукояти к большому пальцу, y — куда смотрят костяшки (режущий край)."""
    turn = hand.to_3x3().normalized()
    y, z = turn @ V((1, 0, 0)), turn @ V((0, 1, 0))
    x = y.cross(z)
    return mathutils.Matrix((*zip(x, y, z, hand @ V((0.050, 0, -0.045))), (0, 0, 0, 1)))


def rental_tag(f, m, at, lean=0.0, k=1.0):
    """Бирка проката на нитке: реквизит взят напрокат и должен вернуться."""
    f.tube([at @ V((0, 0, 0)), at @ V((0.010, 0.006, -0.026 * k)), at @ V((0.012, 0.010, -0.050 * k))], (0.0055, 0.0055), m["white"], line=0.005, sides=8)
    card = at @ place((0.012, 0.010, -0.048 * k), roll=lean)
    shape(f, card, [(y * k, z * k) for y, z in ((-0.034, -0.024), (-0.012, 0.002), (0.012, 0.002), (0.034, -0.024), (0.034, -0.104), (-0.034, -0.104))], 0.010, m["yellow"], line=0.010)
    f.disc(card, (0.006, 0, -0.014 * k), 0.007 * k, 0.004, m["dark"], line=0, sides=14)
    for z, wide in ((-0.046, 0.044), (-0.064, 0.044), (-0.082, 0.026)):
        f.box(card, (0.0065, (0.044 - wide) / 2 * k, z * k), (0.004, wide * k, 0.009 * k), m["dark"], line=0, bevel=0)
