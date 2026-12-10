"""Дрон («Боевик» и «Киберпанк»): старая кинокамера, которую подняли в воздух четыре комнатных вентилятора и моток скотча.
Объектив смотрит, как глаз, шторки над ним — брови, а кусается хлопушкой с нарисованными зубами.

build(f, p): B — корпус (висит в воздухе, x — вперёд); spin — поворот лопастей, reel — поворот бобин; jaw — насколько раскрыта
хлопушка (0–1), brow — насколько сведены шторки (0–1), shut — прикрыт глаз (0–1), look — куда смотрит (вбок, вверх);
flap — фаза хвоста плёнки, wind — насколько его сносит назад (0–1); droop — насколько повисли вентиляторы (по одному на луч);
lost — система передней бобины, когда она отвалилась; is_dead — глаз погас.
"""

import math

import bmesh
import mathutils
from foe_kit import common, rental_tag
from guard import loop, shape
from hero_kit import PLAIN, RUBBER, STEEL, V, flat, place

ARMS = ((1, 1), (1, -1), (-1, 1), (-1, -1))  # луч: передний или задний, левый или правый
FAN = 0.205


def paints():
    return {
        **common(),
        "body": flat("DrBody", "#6a6f9c", RUBBER), "body_low": flat("DrBodyLow", "#3f4170", RUBBER), "panel": flat("DrPanel", "#8b90b8", RUBBER), "steel": flat("DrSteel", "#8d93b6", STEEL), "wire": flat("DrWire", "#b7bbd2", RUBBER), "ink": flat("ButThread", "#2a1030", PLAIN),
        "blade": flat("DrBlade", "#d0913a", RUBBER), "blade_low": flat("DrBladeLow", "#8f5a30", RUBBER), "tape": flat("DrTape", "#cfc8bc", RUBBER), "iris": flat("DrIris", "#ff9a3a"), "iris_low": flat("DrIrisLow", "#c8472e"), "rec": flat("DrRec", "#ff3a3a"), "film": flat("DrFilm", "#4a3a5c", RUBBER), "perf": flat("DrPerf", "#cfc8bc"),
        "slate": flat("DrSlate", "#2c2a48", RUBBER), "chalk": flat("DrChalk", "#ddd6ca", RUBBER), "motor": flat("DrMotor", "#b4483a", RUBBER),
    }


def reel(f, m, hub, radius, turn):
    """Бобина: y — ось. Две щёки с окошками, между ними плёнка."""
    side = hub @ place((0, 0, 0), yaw=math.pi / 2)
    f.disc(side, (0, 0, 0), radius * 0.80, 0.060, m["film"], line=0.010, sides=40)
    for s in (1, -1):
        f.disc(side, (s * 0.038, 0, 0), radius, 0.014, m["steel"], line=0.012, sides=44)
        for k in range(5):
            a = math.tau * k / 5 + turn
            f.disc(side, (s * 0.046, math.cos(a) * radius * 0.58, math.sin(a) * radius * 0.58), radius * 0.215, 0.004, m["ink"], line=0, sides=24)
        f.disc(side, (s * 0.048, 0, 0), radius * 0.20, 0.018, m["motor"], line=0.008, sides=22)


def fan(f, m, B, sx, sy, spin, droop):
    """Комнатный вентилятор лежит на боку: сетка, три лопасти, моторчик снизу."""
    # Передние стоят по бокам, а не в углах: иначе в бою вентилятор закрывал бы глаз.
    root = V((0.060 if sx > 0 else -0.170, sy * 0.120, 0.060))
    end = V((0.090, sy * 0.540, 0.200 - 0.16 * droop) if sx > 0 else (-0.450, sy * 0.330, 0.230 - 0.16 * droop))
    f.tube([B @ root, B @ root.lerp(end, 0.55) + B.to_3x3() @ V((0, 0, 0.020)), B @ end], (0.030, 0.026, 0.028), m["body_low"], line=0.013, sides=18)
    for t in (0.18, 0.30, 0.42):  # скотч
        a, b = root.lerp(end, t), root.lerp(end, t + 0.09)
        lift = V((0, 0, 0.020 * math.sin(math.pi * min(1.0, t / 0.55) / 2)))
        f.tube([B @ (a + lift), B @ (b + lift)], (0.036, 0.036), m["tape"], line=0.008, sides=20, caps=False)
    F = B @ place(end, pitch=0.10 * sx + 0.7 * droop * sx, roll=-0.14 * sy - 0.6 * droop * sy)
    flat_on = F @ place((0, 0, 0), pitch=-math.pi / 2)  # x этой системы смотрит вверх
    f.tube([F @ V((0, 0, -0.075)), F @ V((0, 0, 0.0))], (0.050, 0.058), m["motor"], line=0.013, sides=26)
    for k in range(3):
        a = math.tau * k / 3 + spin
        bm = bmesh.new()
        grid = []
        for i in range(7):
            r = 0.035 + (FAN - 0.060) * i / 6
            half = 0.16 + 0.42 * math.sin(math.pi * min(1.0, 0.25 + 0.62 * i / 6))
            grid.append([bm.verts.new(F @ V((math.cos(a + half * q + 0.20 * i / 6) * r, math.sin(a + half * q + 0.20 * i / 6) * r, 0.060 - 0.024 * q))) for q in (-1, -0.5, 0, 0.5, 1)])
        for near, far in zip(grid, grid[1:]):
            for q in range(4):
                bm.faces.new((near[q], far[q], far[q + 1], near[q + 1]))
        f.mesh(bm, m["blade"], 0.010)
    f.ball(F, (0, 0, 0.066), (0.036, 0.036, 0.026), m["blade_low"], line=0.010, detail=22)
    loop(f, flat_on, 0.050, FAN, 0.0125, m["wire"], line=0.010, turns=40)
    for high, low in ((0.112, 0.062), (0.006, 0.040)):  # сетка сверху и снизу
        loop(f, F @ place((0, 0, high), pitch=-math.pi / 2), 0.0, FAN * 0.40, 0.0050, m["wire"], line=0.0045, turns=28)
        for k in range(9 if high > 0.05 else 5):
            a = math.tau * k / (9 if high > 0.05 else 5) + 0.2
            way = V((math.cos(a), math.sin(a), 0))
            f.tube([F @ (way * 0.030 + V((0, 0, high))), F @ (way * FAN * 0.62 + V((0, 0, high))), F @ (way * FAN + V((0, 0, low)))], (0.0048,) * 3, m["wire"], line=0.0045, sides=8, per=4)
    f.disc(F @ place((0, 0, 0.114), pitch=-math.pi / 2), (0, 0, 0), 0.036, 0.012, m["motor"], line=0.008, sides=22)


def eye(f, m, B, p):
    """Объектив: в глубине горит зрачок, сверху и снизу шторки-веки."""
    shut, brow, look = p.get("shut", 0.0), p.get("brow", 1.0), p.get("look", (0.0, 0.0))
    k = 1.24  # глаз крупный: в бою дрон размером с ладонь, а взгляд должен читаться
    B = B @ place((0.185, 0, 0.034)) @ mathutils.Matrix.Scale(k, 4) @ place((-0.190, 0, -0.020))
    f.tube([B @ V((0.190, 0, 0.020)), B @ V((0.255, 0, 0.020))], (0.112 * k, 0.112 * k), m["body_low"], line=0.013, sides=40, caps=False)
    f.tube([B @ V((0.245, 0, 0.020)), B @ V((0.335, 0, 0.020))], (0.128 * k, 0.136 * k), m["panel"], line=0.014, sides=44, caps=False)
    for n in range(18):  # рифление кольца резкости
        a = math.tau * n / 18
        f.tube([B @ V((0.262, math.cos(a) * 0.131, 0.020 + math.sin(a) * 0.131)), B @ V((0.310, math.cos(a) * 0.135, 0.020 + math.sin(a) * 0.135))], (0.0065, 0.0065), m["body_low"], line=0, sides=8)
    glass = B @ place((0.322, 0, 0.020))
    f.disc(glass, (0, 0, 0), 0.128, 0.010, m["pit"], line=0, sides=44)
    loop(f, glass, 0.012, 0.128, 0.0125, m["body_low"], line=0.010, turns=44)
    f.ball(glass, (-0.030, 0, 0), (0.058, 0.108, 0.108), m["ink"], line=0, detail=34)
    at = V((0.020, look[0] * 0.040, look[1] * 0.040))
    f.ball(glass, at, (0.014, 0.076, 0.076), m["body_low" if p.get("is_dead") else "iris_low"], line=0, detail=30)
    f.ball(glass, at + V((0.005, 0, 0)), (0.013, 0.060, 0.060), m["film" if p.get("is_dead") else "iris"], line=0, detail=30)
    f.ball(glass, at + V((0.011, 0, 0)), (0.012, 0.028, 0.034), m["pit"], line=0, detail=24)
    f.ball(glass, at + V((0.022, -0.030, 0.034)), (0.006, 0.017, 0.017), m["white"], line=0, detail=16)
    f.ball(glass, at + V((0.018, 0.026, -0.036)), (0.005, 0.008, 0.008), m["white"], line=0, detail=12)
    for s in (1, -1):  # верхние шторки сходятся к переносице
        lid = glass @ place((0.050, s * 0.074, 0.128 - 0.105 * shut), roll=s * (0.42 * brow - 0.10), pitch=0.30 + 0.5 * shut)
        f.box(lid, (0, 0, 0), (0.120, 0.150, 0.020), m["body"], line=0.013, bevel=0.007)
        f.box(lid, (0.056, 0, 0.0), (0.014, 0.152, 0.030), m["body_low"], line=0.009, bevel=0.004)
    low = glass @ place((0.040, 0, -0.140 + 0.080 * shut), pitch=-0.28 - 0.4 * shut)
    f.box(low, (0, 0, 0), (0.090, 0.200, 0.018), m["body"], line=0.012, bevel=0.007)


def clapper(f, m, B, jaw):
    """Хлопушка вместо пасти: верхняя планка закреплена, нижняя с доской откидывается."""
    long, wide = 0.390, 0.236
    top = B @ place((-0.020, 0, -0.212))
    low = top @ place((0, 0, -0.030), pitch=0.05 + 0.72 * jaw)
    for frame, z, tooth in ((top, 0.0, -1), (low, -0.030, 1)):
        f.box(frame, (long / 2, 0, z), (long, wide, 0.048), m["slate"], line=0.014, bevel=0.006)
        for s in (1, -1):  # косые полосы по бокам и спереди
            for k in range(4):
                x = 0.030 + k * 0.094
                lean = 0.022 * tooth
                quad = [(x + lean, z + 0.0235), (x + 0.046 + lean, z + 0.0235), (x + 0.046 - lean, z - 0.0235), (x - lean, z - 0.0235)]
                side = frame @ place((0, s * (wide / 2 + 0.001), 0), yaw=-math.pi / 2)  # y этой системы — вперёд
                shape(f, side, quad, 0.004, m["chalk"], line=0)
        for k in range(3):
            y = -wide / 2 + 0.018 + k * 0.080
            shape(f, frame @ place((long + 0.001, 0, 0)), [(y + 0.012 * tooth, z + 0.0235), (y + 0.040 + 0.012 * tooth, z + 0.0235), (y + 0.040 - 0.012 * tooth, z - 0.0235), (y - 0.012 * tooth, z - 0.0235)], 0.004, m["chalk"], line=0)
        edge = z + tooth * 0.024
        spots = [(long - 0.016, -wide / 2 + 0.024 + k * (wide - 0.048) / 3) for k in range(4)] + [(0.120 + 0.082 * k, s * (wide / 2 - 0.016)) for k in range(3) for s in (1, -1)]
        for n, (x, y) in enumerate(spots):  # зубы из картона
            tall = 0.052 if n in (0, 3) else 0.036
            f.tube([frame @ V((x, y, edge - tooth * 0.004)), frame @ V((x + 0.004, y, edge + tooth * tall))], (0.019, 0.002), m["white"], line=0.008, sides=10)
    f.box(low, (long / 2 - 0.010, 0, -0.066), (long - 0.050, wide - 0.020, 0.026), m["body_low"], line=0.012, bevel=0.006)
    for x, wide_line in ((0.10, 0.15), (0.17, 0.15), (0.24, 0.10)):  # строчки мелом на доске, видны снизу
        f.box(low, (x, 0, -0.081), (0.008, wide_line, 0.004), m["chalk"], line=0, bevel=0)
    f.tube([top @ V((0.004, -wide / 2 - 0.012, -0.024)), top @ V((0.004, wide / 2 + 0.012, -0.024))], (0.026, 0.026), m["steel"], line=0.011, sides=18)
    for x in (0.06, 0.24):  # к камере привязана скотчем
        f.box(top, (x, 0, 0.018), (0.046, wide + 0.010, 0.050), m["tape"], line=0.009, bevel=0.006)


def tail(f, m, B, p):
    """Хвост плёнки: вылезла из бобины и волочится следом."""
    wind, flap = p.get("wind", 0.0), p.get("flap", 0.0)
    bm = bmesh.new()
    spots = []
    for i in range(25):
        t = i / 24
        fall = -0.44 * (1 - 0.72 * wind) * t**1.25
        x = -0.300 - (0.17 + 0.42 * wind) * math.sin(t * 1.45)
        wave = math.sin(flap * math.tau - t * 6.5) * 0.050 * t
        spots.append(V((x + wave * (1 - wind) * 0.8, 0.030 * math.sin(flap * math.tau - t * 4.0 + 1.0) * t, 0.215 + fall + wave * (0.4 + wind))))
    rows = []
    for i, q in enumerate(spots):
        way = (spots[min(i + 1, 24)] - spots[max(i - 1, 0)]).normalized()
        side = V((0.10 * math.sin(i * 0.4), 1, 0.20 * math.sin(i * 0.33 + flap * math.tau))).normalized()
        side = (side - way * side.dot(way)).normalized()
        out = way.cross(side)
        rows.append((q, way, side, out))
    rings = [[bm.verts.new(B @ (q + side * y * 0.048 + out * z * 0.005)) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, way, side, out in rows]
    f.skin(bm, rings, True)
    f.mesh(bm, m["film"], 0.011, smooth=False)
    for i in range(1, 24):
        q, way, side, out = rows[i]
        turn = mathutils.Matrix((*zip(way, side, out, q), (0, 0, 0, 1)))
        for s in (1, -1):
            f.box(B @ turn, (0, s * 0.038, 0), (0.011, 0.011, 0.0125), m["perf"], line=0, bevel=0)
        if i % 4 == 2:
            f.box(B @ turn, (0.010, 0, 0), (0.050, 0.050, 0.0120), m["blade"], line=0, bevel=0)


def build(f, p):
    m = paints()
    B = p["B"]
    f.box(B, (0, 0, 0), (0.420, 0.250, 0.300), m["body"], line=0.017, bevel=0.034)
    f.box(B, (-0.020, 0, -0.158), (0.400, 0.232, 0.040), m["body_low"], line=0.012, bevel=0.012)
    for s in (1, -1):
        side = B @ place((-0.030, s * 0.126, 0.010), yaw=s * math.pi / 2)
        f.box(side, (0, 0, 0), (0.014, 0.260, 0.200), m["panel"], line=0.011, bevel=0.012)
        for y, z in ((-0.110, 0.080), (0.110, 0.080), (-0.110, -0.080), (0.110, -0.080)):
            f.disc(side, (0.010, y, z), 0.011, 0.008, m["body_low"], line=0.005, sides=12)
        for k in range(4):  # решётка
            f.box(side, (0.008, -0.045 * s, 0.050 - 0.026 * k), (0.006, 0.090, 0.010), m["ink"], line=0, bevel=0)
    crank = B @ place((-0.030, -0.140, -0.030))  # ручка завода
    a = p.get("reel", 0.0)
    knob = V((math.cos(a) * 0.085, -0.028, math.sin(a) * 0.085))
    f.disc(crank @ place((0, 0, 0), yaw=math.pi / 2), (0, 0, 0), 0.036, 0.030, m["steel"], line=0.009, sides=22)
    f.tube([crank @ V((0, -0.022, 0)), crank @ knob], (0.014, 0.012), m["steel"], line=0.009, sides=12)
    f.tube([crank @ knob, crank @ (knob + V((0, -0.050, 0)))], (0.021, 0.021), m["motor"], line=0.010, sides=16)
    reel(f, m, p.get("lost") or B @ place((0.105, 0, 0.300)), 0.158, a + 0.3)
    reel(f, m, B @ place((-0.200, 0, 0.268)), 0.134, a)
    f.box(B, (-0.040, 0, 0.165), (0.250, 0.110, 0.060), m["body_low"], line=0.013, bevel=0.014)
    f.tube([B @ V((-0.205, 0, 0.060)), B @ V((-0.290, 0, 0.072)), B @ V((-0.315, 0, 0.072))], (0.030, 0.034, 0.048), m["body_low"], line=0.012, sides=24)  # видоискатель
    for n, (sx, sy) in enumerate(ARMS):
        fan(f, m, B, sx, sy, p.get("spin", 0.0) * (1 if sx * sy > 0 else -1) + n * 0.5, p.get("droop", (0.0,) * 4)[n])
    lamp = B @ place((0.165, 0.080, 0.165))
    f.tube([lamp @ V((0, 0, -0.02)), lamp @ V((0, 0, 0.012))], (0.030, 0.030), m["body_low"], line=0.010, sides=18)
    f.ball(lamp, (0, 0, 0.026), (0.028, 0.028, 0.026), m["rec"], line=0.010, detail=20)
    clapper(f, m, B, p.get("jaw", 0.0))
    eye(f, m, B, p)
    tail(f, m, B, p)
    rental_tag(f, m, B @ place((-0.180, -0.142, -0.110), yaw=-1.2), 0.12, 1.15)


def portrait():
    """Завис, прицелился, раскрыл пасть."""
    return {"B": place((0.0, 0.0, 0.95), pitch=0.10, roll=0.04, yaw=0.12), "spin": 0.4, "reel": 0.9, "jaw": 0.55, "brow": 1.0, "look": (-0.2, 0.0), "wind": 0.35, "flap": 0.2}


CAST = {"drone": (build, portrait)}
