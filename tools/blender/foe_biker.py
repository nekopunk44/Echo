"""Байкер («Боевик»): каскадёр на настоящем чоппере, только с приставными колёсиками. Выхлоп — две трубы из духового оркестра,
на голове бандана, шипы на плечах — дорожные конусы, а на спине грозный знак банды: котик.

build(f, p): B — мотоцикл (начало на земле, x — вперёд); таз, грудь и шея H, C, D — в мире; roll — на сколько повернулись колёса,
steer — руль, wind — насколько всё летит назад (0–1), flap — фаза трепета лент и вымпела,
whip — насколько прут вымпела хлестнуло вперёд, bent — загнуло назад при падении. feet и hands — как у героев: если их не
задать, ноги стоят на подножках, а руки держат руль. slip — насколько съехали очки (0–1), howl — открыт рот, brow — насуплен (0–1),
is_off — вылетел из седла: ноги и руки сами по себе;
puffs — клубы дыма из труб, возраст каждого (0–1).
"""

import math

import bmesh
import mathutils
from foe_kit import FIST, blot, common, limb_rows, oval, paw, rental_tag, shell
from guard import loop, on, seat, wrap
from hero_kit import CANVAS, COTTON, HAIR, PLAIN, RUBBER, SKIN, STEEL, V, bent, curve, flat, place

THIGH, SHIN, UPPER, FORE = 0.440, 0.420, 0.300, 0.290
SHOULDER = V((-0.010, 0.245, 0.120))
PAW = 1.45
REAR, FRONT = V((-0.620, 0.0, 0.335)), V((0.830, 0.0, 0.290))  # оси колёс
HEAD = V((0.400, 0.0, 0.900))  # рулевая колонка
GRIP = V((-0.150, 0.385, 0.300))  # ручка руля от колонки
PEG = V((0.330, 0.235, 0.330))
SEAT = V((-0.240, 0.0, 0.660))
SMALL, TINY = 0.8, 8 / 3  # переднее и приставные крутятся быстрее; числа такие, чтобы круг движения замыкался без скачка


def paints():
    return {
        **common(),
        "tyre": flat("BkTyre", "#2a2744", RUBBER), "tread": flat("BkTread", "#4c4a74", RUBBER), "steel": flat("BkSteel", "#a9aec8", STEEL), "steel_low": flat("BkSteelLow", "#6a6e98", RUBBER), "iron": flat("BkIron", "#3f3d66", RUBBER), "red": flat("BkRed", "#a4343c", RUBBER), "red_low": flat("BkRedLow", "#6a2234", RUBBER),
        "flame": flat("BkFlame", "#d98a34", RUBBER), "brass": flat("BkBrass", "#a8814c", RUBBER), "brass_low": flat("BkBrassLow", "#5c3f34", RUBBER), "smoke": flat("BkSmoke", "#9a96b4", PLAIN), "lamp": flat("BkLamp", "#ffe9a8"), "seat": flat("BkSeat", "#5c3a30", RUBBER), "pink": flat("BkPink", "#d8cfc2", RUBBER), "cyan": flat("BkCyan", "#8a8fb4", RUBBER), "flag": flat("BkFlag", "#cf5f32", COTTON),
        "skin": flat("BkSkin", "#d48f70", SKIN), "nose": flat("BkNose", "#d0604c", SKIN), "ink": flat("ButThread", "#2a1030", PLAIN), "beard": flat("BkBeard", "#a44c2a", HAIR), "beard_low": flat("BkBeardLow", "#7c3428", HAIR), "beard_top": flat("BkBeardTop", "#c46c38", HAIR), "bandana": flat("BkBandana", "#8e2f3a", COTTON), "bandana_low": flat("BkBandanaLow", "#5e1f30", COTTON), "cone": flat("BkCone", "#d8602f", RUBBER), "rim": flat("BkRim", "#cf3448", RUBBER), "glass": flat("BkGlass", "#241a3c", RUBBER),
        "leather": flat("BkLeather", "#403c68", RUBBER), "leather_low": flat("BkLeatherLow", "#2a2748", RUBBER), "shirt": flat("BkShirt", "#d3c8ba", COTTON), "jeans": flat("BkJeans", "#66709c", CANVAS), "jeans_low": flat("BkJeansLow", "#434a74", CANVAS), "boot": flat("BkBoot", "#6e4a3a", RUBBER), "boot_low": flat("BkBootLow", "#45302e", RUBBER), "sole": flat("BkSole", "#2b2644", RUBBER),
    }


# ---------------------------------------------------------------- мотоцикл


def wheel(f, m, hub, radius, thick, roll, count, wide=1.0):
    """hub — система, у которой x — ось колеса."""
    f.tube([hub @ V((0, math.cos(math.tau * k / 40) * (radius - thick), math.sin(math.tau * k / 40) * (radius - thick))) for k in range(41)], (thick, thick), m["tyre"], line=0.015, squash=wide, up=hub.to_3x3() @ V((1, 0, 0)), sides=18, per=1, caps=False)
    for s in (1, -1):
        loop(f, hub, s * thick * wide * 0.72, radius - thick * 1.45, thick * 0.24, m["white"], line=0.006, turns=40)
    loop(f, hub, 0.0, radius - thick * 2.0, thick * 0.34, m["steel"], line=0.009, turns=40)
    for k in range(count * 2):  # грунтозацепы: по ним видно, что колесо крутится
        a = math.tau * k / (count * 2) + roll
        ends = [hub @ V((x * thick * wide, math.cos(a + abs(x) * 0.10) * (radius - thick * (1 - (1 - (x * 0.8) ** 2) ** 0.5) + 0.002), math.sin(a + abs(x) * 0.10) * (radius - thick * (1 - (1 - (x * 0.8) ** 2) ** 0.5) + 0.002))) for x in (-0.75, 0.0, 0.75)]
        f.tube(ends, (0.011, 0.013, 0.011), m["tread"], line=0, sides=8, per=3)
    for k in range(count):
        a = math.tau * k / count + roll
        f.tube([hub @ V((0, math.cos(a) * 0.03, math.sin(a) * 0.03)), hub @ V((0, math.cos(a) * (radius - thick * 2), math.sin(a) * (radius - thick * 2)))], (0.012, 0.010), m["steel"], line=0.007, sides=10)
    f.disc(hub, (0, 0, 0), 0.050, thick * wide * 1.5, m["brass"], line=0.010, sides=24)


def fender(f, m, hub, radius, half, start, stop):
    marks = [start + (stop - start) * k / 16 for k in range(17)]
    f.tube([hub @ V((0, math.cos(a) * radius, math.sin(a) * radius)) for a in marks], (0.020,) * 17, m["red"], line=0.014, squash=half / 0.020, up=hub.to_3x3() @ V((1, 0, 0)), per=1, sides=20)


def tank(f, m, B):
    """Бак каплей, от носа назад лижут языки пламени."""
    rows = limb_rows([B @ V(q) for q in ((0.385, 0, 0.815), (0.340, 0, 0.810), (0.200, 0, 0.800), (0.040, 0, 0.760), (-0.080, 0, 0.710))], (0.040, 0.104, 0.140, 0.112, 0.050))
    end = len(rows) - 1.0
    shell(f, rows, 0.0, end, 0.0, m["red"], steps=36, sides=60, line=0.016)
    shell(f, rows, 0.0, 2.6, 0.004, m["flame"], steps=12, sides=60, line=0, caps=False)
    for a, long, wide in ((0.75, 6.4, 0.34), (1.45, 8.6, 0.36), (2.15, 6.8, 0.34), (2.80, 7.8, 0.32), (-0.75, 6.4, 0.34), (-1.45, 8.6, 0.36), (-2.15, 6.8, 0.34), (-2.80, 7.8, 0.32)):
        up = 0.16 if a > 0 else -0.16
        blot(f, rows, [(2.3, a - wide), (3.4, a - wide * 0.85), (2.3 + (long - 2.3) * 0.62, a - wide * 0.30 + up), (long, a + up * 1.8), (2.3 + (long - 2.3) * 0.55, a + wide * 0.45 + up), (3.4, a + wide * 0.85), (2.3, a + wide)], m["flame"], 0.005)
    f.disc(B @ place((0.250, 0, 0.945), pitch=-1.45), (0, 0, 0), 0.036, 0.022, m["steel"], line=0.010, sides=22)


def engine(f, m, B):
    f.tube([B @ V((0.10, -0.125, 0.345)), B @ V((0.10, 0.125, 0.345))], (0.118, 0.118), m["iron"], line=0.015, sides=30)
    for s in (1, -1):
        f.disc(B @ place((0.10, s * 0.232, 0.345), yaw=math.pi / 2), (0, 0, 0), 0.080, 0.022, m["steel"], line=0.011, sides=30)
        f.disc(B @ place((0.10, s * 0.245, 0.345), yaw=math.pi / 2), (0, 0, 0), 0.040, 0.022, m["red"], line=0.008, sides=24)
    for x, lean in ((-0.075, -0.40), (0.245, 0.40)):  # два цилиндра буквой V, на них рёбра
        base = B @ place((0.085 + (x - 0.085) * 0.45, 0, 0.440), pitch=lean)
        f.tube([base @ V((0, 0, 0)), base @ V((0, 0, 0.215))], (0.066, 0.066), m["steel_low"], line=0.012, sides=26, caps=False)
        for k in range(4):
            z = 0.045 + 0.042 * k
            f.tube([base @ V((0, 0, z)), base @ V((0, 0, z + 0.017))], (0.094, 0.094), m["steel"], line=0.009, sides=30, caps=False)
            for edge, turn in ((z, -1), (z + 0.017, 1)):
                f.disc(base @ place((0, 0, edge - turn * 0.002), pitch=math.pi / 2), (0, 0, 0), 0.094, 0.003, m["steel"], line=0, sides=30)
        f.ball(base, (0, 0, 0.222), (0.082, 0.082, 0.036), m["steel"], line=0.012, detail=26)
    for s in (1, -1):  # выхлоп — трубы из оркестра, с клапанами
        for high, long, k in ((0.0, -0.80, 1.0), (0.112, -0.62, 0.86)):
            y = 0.190 + 0.012 * (k < 1)
            path = [B @ V((0.300 - 0.10 * (k < 1), s * 0.070, 0.560)), B @ V((0.390 - 0.12 * (k < 1), s * 0.150, 0.430)), B @ V((0.300 - 0.10 * (k < 1), s * y, 0.235 + high)), B @ V((0.0, s * (y + 0.050), 0.215 + high)), B @ V((-0.30, s * (y + 0.045), 0.225 + high))]
            f.tube(path, (0.026 * k,) * 5, m["brass"], line=0.012, caps=False, sides=18)
            bell = [B @ V((x, s * (y + 0.045 + 0.02 * n), z + high)) for n, (x, z) in enumerate(((-0.29, 0.225), (-0.29 + (long + 0.29) * 0.55, 0.250), (-0.29 + (long + 0.29) * 0.85, 0.290), (long, 0.315)))]
            f.tube(bell, (0.027 * k, 0.034 * k, 0.062 * k, 0.118 * k), m["brass"], line=0.014, caps=False, sides=34)
            line, _ = curve(bell, 6)
            way = (line[-1] - line[-2]).normalized()
            mouth = mathutils.Matrix.Translation(bell[-1]) @ way.to_track_quat("X", "Z").to_matrix().to_4x4()
            f.disc(mouth, (0.002, 0, 0), 0.116 * k, 0.006, m["brass_low"], line=0, sides=34)
            f.disc(mouth, (0.006, 0, 0), 0.074 * k, 0.006, m["pit"], line=0, sides=30)
            loop(f, mouth, 0.004, 0.118 * k, 0.010, m["brass"], line=0.010, turns=34)
        for x in (-0.09, -0.035, 0.02):  # клапаны
            f.tube([B @ V((x, s * 0.246, 0.350)), B @ V((x, s * 0.246, 0.420))], (0.017, 0.017), m["brass"], line=0.009, sides=14)
            f.tube([B @ V((x, s * 0.246, 0.420)), B @ V((x, s * 0.246, 0.448))], (0.010, 0.018), m["white"], line=0.007, sides=14)


def frame_of(f, m, B):
    pipe = lambda points, r, tint="iron", **more: f.tube([B @ V(q) for q in points], (r,) * len(points), m[tint], line=0.012, sides=16, **more)  # noqa: E731
    pipe([HEAD, (0.385, 0, 0.560), (0.300, 0, 0.215), (0.0, 0, 0.195), (-0.280, 0, 0.210), (-0.380, 0, 0.420), SEAT + V((0, 0, -0.03))], 0.028)
    pipe([HEAD, (0.10, 0, 0.700), (-0.30, 0, 0.600)], 0.030)
    for s in (1, -1):
        pipe([(-0.300, s * 0.050, 0.240), (REAR.x, s * 0.125, REAR.z)], 0.024, "steel")
        pipe([(-0.360, s * 0.080, 0.600), (REAR.x, s * 0.130, REAR.z)], 0.024, "steel")
        for k in range(5):  # пружина
            a, b = V((-0.392, s * 0.112, 0.560)), V((-0.560, s * 0.140, 0.390))
            f.tube([B @ a.lerp(b, 0.12 + k * 0.16), B @ a.lerp(b, 0.20 + k * 0.16)], (0.043, 0.043), m["flame"], line=0.009, sides=20, caps=False)
        pipe([(0.330, s * 0.040, 0.330), (0.330, s * 0.300, 0.330)], 0.020, "steel")  # подножка
        pipe([(0.330, s * 0.210, 0.330), (0.330, s * 0.310, 0.330)], 0.031, "ink")
        # Приставное колёсико на кронштейне.
        pipe([(REAR.x, s * 0.110, REAR.z), (REAR.x, s * 0.300, REAR.z - 0.01), (REAR.x - 0.01, s * 0.345, 0.200), (REAR.x - 0.01, s * 0.350, 0.115)], 0.018, "white")
    f.tube([B @ V(q) for q in ((0.020, 0, 0.680), (-0.140, 0, 0.660), (-0.300, 0, 0.665), (-0.440, 0, 0.760), (-0.480, 0, 0.830))], (0.060, 0.120, 0.160, 0.130, 0.070), m["seat"], line=0.015, squash=0.46, up=B.to_3x3() @ V((0.35, 0, 1)), sides=26)
    for s in (1, -1):  # спинка сиденья
        pipe([(-0.420, s * 0.085, 0.640), (-0.560, s * 0.090, 0.860), (-0.600, s * 0.060, 1.030), (-0.606, 0, 1.055)], 0.015, "steel")
    f.ball(B @ place((-0.560, 0, 0.930), pitch=-0.20), (0, 0, 0), (0.034, 0.080, 0.074), m["seat"], line=0.013, detail=26)


def handlebar(f, m, B, p):
    """Вилка с фарой и высокий руль; возвращает систему руля."""
    S = B @ place(HEAD, yaw=p.get("steer", 0.0))
    turn = S.to_3x3()
    for s in (1, -1):
        f.tube([S @ V((0.000, s * 0.090, 0.080)), S @ (FRONT - HEAD + V((0, s * 0.090, 0)))], (0.027, 0.024), m["steel"], line=0.012, sides=18)
        f.tube([S @ (V((0, s * 0.090, 0)) + (FRONT - HEAD) * t) for t in (0.50, 0.98)], (0.036, 0.034), m["red"], line=0.012, sides=18)
        f.tube([S @ V(q) for q in ((0.0, 0, 0.075), (0.012, s * 0.120, 0.110), (0.010, s * 0.235, 0.270), (-0.050, s * 0.330, 0.330), (GRIP.x, s * GRIP.y, GRIP.z))], (0.021,) * 5, m["steel"], line=0.012, sides=16)
        out = (V((GRIP.x, s * GRIP.y, GRIP.z)) - V((-0.050, s * 0.330, 0.330))).normalized()
        end = V((GRIP.x, s * GRIP.y, GRIP.z)) + out * 0.075
        f.tube([S @ (end - out * 0.165), S @ end], (0.031, 0.031), m["ink"], line=0.011, sides=18)
        f.ball(place(S @ end), (0, 0, 0), (0.034, 0.034, 0.034), m["pink"], line=0.010, detail=20)
        streamers(f, m, S @ end, turn @ out, p, s)
    f.box(S, (0.0, 0, 0.060), (0.090, 0.250, 0.045), m["steel_low"], line=0.013, bevel=0.016)
    f.box(S, (0.045, 0, -0.080), (0.070, 0.240, 0.040), m["steel_low"], line=0.012, bevel=0.014)
    f.tube([S @ V((0.050, 0, 0.0)), S @ V((0.110, 0, -0.004)), S @ V((0.175, 0, -0.012))], (0.060, 0.112, 0.122), m["steel"], line=0.015, sides=34, caps=False)  # фара
    f.ball(S, (0.176, 0, -0.012), (0.036, 0.112, 0.112), m["lamp"], line=0.0, detail=30)
    loop(f, S @ place((0.178, 0, -0.012)), 0.0, 0.120, 0.013, m["brass"], line=0.010, turns=34)
    wheel(f, m, S @ place(FRONT - HEAD, yaw=math.pi / 2), 0.290, 0.050, p.get("roll", 0.0) * SMALL, 10)
    fender(f, m, S @ place(FRONT - HEAD, yaw=math.pi / 2), 0.316, 0.070, 0.30, 1.95)
    bell = S @ V((0.022, 0.215, 0.292))
    f.ball(place(bell), (0, 0, 0), (0.044, 0.044, 0.030), m["cyan"], line=0.011, detail=24)  # звонок
    rental_tag(f, m, S @ place((0.030, -0.180, 0.180), yaw=-0.35), 0.10, 1.40)
    return S


def streamers(f, m, at, out, p, s):
    """Обрывки заградительной ленты на ручках, как ленточки у трёхколёсного."""
    wind, flap = p.get("wind", 0.0), p.get("flap", 0.0)
    back = p["B"].to_3x3() @ V((-1, 0, 0))
    for k, tint in enumerate(("shirt", "rim", "shirt", "rim", "shirt")):
        fan = (k - 2) * 0.42
        side = p["B"].to_3x3() @ V((0.35 * math.sin(fan * 2), s * (0.35 + 0.2 * math.cos(k)), 0))
        way = (V((0, 0, -1)) * (1.0 - 0.85 * wind) + back * wind * 1.2 + side * 0.55 + V((0, 0, 1)) * fan * wind + back * fan * (1 - wind) * 0.8).normalized()
        wave = [side * 0.030 * math.sin(flap * math.tau + k * 1.7 + n * 1.5) * n / 3 for n in range(4)]
        f.tube([at + out * 0.020 + way * 0.066 * n + wave[n] for n in range(4)], (0.012, 0.015, 0.015, 0.012), m[tint], line=0.006, squash=0.35, up=p["B"].to_3x3() @ V((0.6, s, 0.2)), sides=10)


def pennant(f, m, B, p):
    """Оранжевый вымпел на пруте: чтобы детей на велосипеде было видно из-за машин."""
    wind, flap, whip = p.get("wind", 0.0), p.get("flap", 0.0), p.get("whip", 0.0)
    pole = [V((-0.600, 0.075, 0.420)), V((-0.660 + 0.08 * whip, 0.078, 0.95)), V((-0.700 - 0.06 * wind + 0.40 * whip, 0.080, 1.45)), V((-0.740 - 0.20 * wind + 0.85 * whip, 0.080, 1.86 - 0.12 * whip))]
    bent = p.get("bent", 0.0)  # мотоцикл упал — прут загнулся назад
    pole = [q.lerp(V(low), bent) for q, low in zip(pole, ((-0.600, 0.075, 0.420), (-0.700, 0.078, 0.700), (-0.920, 0.080, 0.760), (-1.200, 0.080, 0.620)))]
    f.tube([B @ q for q in pole], (0.013, 0.012, 0.010, 0.009), m["white"], line=0.009, sides=12)
    f.ball(place(B @ pole[-1]), (0, 0, 0), (0.022, 0.022, 0.022), m["flame"], line=0.008, detail=16)
    bm = bmesh.new()
    top, low = pole[-1] - V((0, 0, 0.02)), pole[-1].lerp(pole[-2], 0.62)
    grid = []
    for i in range(11):
        t = i / 10
        drop = (1 - wind) * 0.16 * t**1.4
        shift = V((-0.37 * t, 0.045 * math.sin(flap * math.tau - t * 5.0) * t + 0.02, -drop))
        middle = top.lerp(low, 0.5)
        grid.append([bm.verts.new(B @ (middle + (q - middle) * (1 - t * 0.97) + shift)) for q in [top.lerp(low, k / 4) for k in range(5)]])
    for a, b in zip(grid, grid[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    f.mesh(bm, m["flag"], 0.013)


def bike(f, m, p):
    B = p["B"]
    roll = p.get("roll", 0.0)
    wheel(f, m, B @ place(REAR, yaw=math.pi / 2), 0.335, 0.078, roll, 8, 1.25)
    fender(f, m, B @ place(REAR, yaw=math.pi / 2), 0.372, 0.120, 0.55, 3.05)
    for s in (1, -1):
        hub = B @ place((REAR.x - 0.01, s * 0.378, 0.105), yaw=math.pi / 2)
        f.disc(hub, (0, 0, 0), 0.105, 0.050, m["cyan"], line=0.013, sides=34)
        f.disc(hub, (s * 0.024, 0, 0), 0.070, 0.012, m["white"], line=0.006, sides=30)
        for k in range(3):
            a = math.tau * k / 3 + roll * TINY
            f.disc(hub, (s * 0.032, math.cos(a) * 0.040, math.sin(a) * 0.040), 0.013, 0.006, m["pink"], line=0, sides=14)
    frame_of(f, m, B)
    engine(f, m, B)
    tank(f, m, B)
    pennant(f, m, B, p)
    for n, age in enumerate(p.get("puffs", ())):
        for s in (1, -1):
            at = B @ V((-0.86 - 0.52 * age, s * (0.262 + 0.05 * math.sin(n * 2.1)), 0.330 + 0.22 * age + 0.03 * math.sin(n * 1.7)))
            size = 0.045 + 0.075 * math.sin(math.pi * min(1.0, 0.15 + age * 0.85))
            f.ball(place(at), (0, 0, 0), (size, size, size * 0.92), m["smoke"], line=0.012, detail=18)
            f.ball(place(at), (-size * 0.7, s * size * 0.35, size * 0.45), (size * 0.62,) * 3, m["smoke"], line=0.012, detail=16)
    return handlebar(f, m, B, p)


# ---------------------------------------------------------------- ездок


def trunk(H, C):
    return (
        (H, 0.000, -0.120, 0.140, 0.190), (H, 0.010, -0.010, 0.170, 0.205), (H, 0.030, 0.100, 0.190, 0.205), (C, 0.024, -0.120, 0.186, 0.215),
        (C, 0.014, 0.000, 0.182, 0.245), (C, -0.002, 0.110, 0.155, 0.250), (C, -0.014, 0.190, 0.110, 0.180), (C, -0.016, 0.240, 0.078, 0.094),
    )


def head_rows(D):
    return tuple((D, x, z, rx, ry) for x, z, rx, ry in (
        (0.000, -0.060, 0.092, 0.100), (0.016, 0.000, 0.104, 0.112), (0.034, 0.075, 0.146, 0.146), (0.028, 0.165, 0.160, 0.158), (0.014, 0.250, 0.150, 0.150), (0.002, 0.315, 0.100, 0.102), (0.000, 0.340, 0.030, 0.032),
    ))


def boot(f, m, ankle, pitch, yaw, leg):
    a = place(ankle, pitch=pitch, yaw=yaw)
    f.tube([ankle + leg * 0.215, ankle + leg * 0.09, ankle - leg * 0.01], (0.096, 0.082, 0.080), m["boot"], caps=False)
    f.tube([ankle + leg * 0.196, ankle + leg * 0.226], (0.104, 0.105), m["boot_low"], line=0.012)
    f.tube([a @ V((-0.038, 0, -0.038)), a @ V((0.062, 0, -0.034)), a @ V((0.150, 0, -0.044))], (0.074, 0.082, 0.076), m["boot"], squash=0.86)
    f.outsole(a @ place((0.062, 0, 0)), [(-0.120, 0.0), (-0.116, 0.006), (-0.084, 0.006), (-0.080, 0.0)], m["sole"], length=0.180, width=0.090, line=0.013)
    f.tube([ankle + leg * 0.052, ankle + leg * 0.080], (0.092, 0.092), m["boot_low"], line=0.010, sides=28, caps=False)
    f.disc(place(ankle + leg * 0.066, yaw=yaw), (0.088, 0, 0), 0.026, 0.016, m["steel"], line=0.009, sides=20)


def legs(f, m, H, p):
    turn = H.to_3x3()
    for side, foot, pitch, yaw in p["feet"]:
        hip = H @ V((0.0, side * 0.105, -0.060))
        knee, ankle = bent(hip, foot, THIGH, SHIN, turn @ V((0.6, side * 0.55, 0.8)) if not p.get("is_off") else turn @ V((1, side * 0.3, 0)))
        leg = (knee - ankle).normalized()
        rows = limb_rows([hip, hip.lerp(knee, 0.5), knee, knee.lerp(ankle, 0.45), ankle + leg * 0.170], (0.132, 0.116, 0.096, 0.094, 0.074))
        shell(f, rows, 0.0, len(rows) - 1.0, 0.0, m["jeans"], steps=40, sides=48)
        frame = rows[6][0]
        out = frame.inverted().to_3x3() @ ((knee - hip).normalized() - (ankle - knee).normalized())
        a = math.atan2(out.y, out.x)
        blot(f, rows, [(6.0 + (0.72 if k % 2 else 0.46) * math.sin(math.tau * k / 22), a + (0.62 if k % 2 else 0.44) * math.cos(math.tau * k / 22)) for k in range(22)], m["skin"], 0.004, line=0.008)
        for t in (5.86, 6.14):  # нитки поперёк дыры
            f.tube([on(rows, t, a + d, 0.007) for d in (-0.42, 0.0, 0.42)], (0.0055,) * 3, m["shirt"], line=0, sides=8)
        for t, d in ((2.6, 0.9), (3.4, -1.0)):
            f.crease([on(rows, t, a + d - 0.3, 0.003), on(rows, t + 0.3, a + d, 0.003), on(rows, t + 0.1, a + d + 0.35, 0.003)], 0.008)
        boot(f, m, ankle, pitch, yaw, leg)


def jacket(f, m, rows):
    """Косуха без рукавов нараспашку; на спине котик."""
    shell(f, rows, 0.0, 2.4, 0.0, m["jeans"], steps=14)
    shell(f, rows, 1.9, 7.0, 0.0, m["shirt"], steps=34)
    shell(f, rows, 1.55, 2.05, 0.012, m["boot"], steps=5, line=0.012)
    buckle = seat(rows, 1.80, 0.0, 0.018)
    f.ball(buckle, (0, 0, 0), (0.022, 0.062, 0.048), m["brass"], line=0.012, detail=26)
    side = lambda t: 0.34 + 0.05 * math.sin(t * 1.3) if t < 5.4 else 0.34 + 0.36 * (t - 5.4)  # noqa: E731
    wrap(f, rows, (1.95, 6.45), side, lambda t: math.tau - side(t), 0.026, m["leather"], line=0.016, thick=0.030, steps=(30, 60))
    f.tube([on(rows, 2.12, 0.42 + (math.tau - 0.84) * k / 30, 0.030) for k in range(31)], (0.020,) * 31, m["leather_low"], line=0.010, per=1, sides=12)
    for s in (1, -1):
        blot(f, rows, [(6.35, s * 0.72), (5.95, s * 0.60), (5.0, s * 0.36), (4.55, s * 0.62), (5.25, s * 0.86), (5.45, s * 0.74), (5.95, s * 0.98)], m["leather_low"], 0.040, line=0.011)  # отворот
        f.tube([on(rows, 2.2 + 0.37 * k, s * side(2.2 + 0.37 * k), 0.034) for k in range(7)], (0.010,) * 7, m["steel"], line=0.006, sides=10)
        f.tube([on(rows, 3.30, s * 0.66, 0.032), on(rows, 3.75, s * 1.12, 0.032)], (0.010, 0.010), m["steel"], line=0.007, sides=10)  # косой карман на молнии
        for t in (2.9, 3.3, 3.7, 4.1):  # заклёпки
            f.ball(seat(rows, t, s * 1.95, 0.032), (0, 0, 0), (0.014, 0.014, 0.014), m["steel"], line=0.006, detail=14)
    cat = lambda t, a: (4.35 + t, math.pi + a)  # noqa: E731
    blot(f, rows, [cat(1.22 * math.sin(math.tau * k / 40), 0.62 * math.cos(math.tau * k / 40)) for k in range(40)], m["bandana"], 0.030, line=0.010)
    for s in (1, -1):
        blot(f, rows, [cat(0.30, s * 0.14), cat(0.95, s * 0.34), cat(0.10, s * 0.42)], m["shirt"], 0.034, line=0.007)
    blot(f, rows, [cat(-0.14 + 0.62 * math.sin(math.tau * k / 30), 0.43 * math.cos(math.tau * k / 30)) for k in range(30)], m["shirt"], 0.036, line=0.007)
    for s in (1, -1):
        blot(f, rows, [cat(-0.05 + 0.13 * math.sin(math.tau * k / 14), s * 0.17 + 0.052 * math.cos(math.tau * k / 14)) for k in range(14)], m["ink"], 0.041)
        f.tube([on(rows, *cat(-0.30, 0.0), 0.042), on(rows, *cat(-0.44, s * 0.07), 0.042), on(rows, *cat(-0.34, s * 0.14), 0.042)], (0.006,) * 3, m["ink"], line=0, sides=8)
        for d in (-0.02, -0.16):
            f.tube([on(rows, *cat(-0.24 + d * 0.4, s * 0.28), 0.042), on(rows, *cat(-0.20 + d, s * 0.56), 0.044)], (0.0055, 0.0055), m["ink"], line=0, sides=8)
    f.ball(seat(rows, 4.12, math.pi, 0.042), (0, 0, 0), (0.007, 0.016, 0.012), m["red"], line=0, detail=16)


def heart(t, a, k):
    """Сердечко на поверхности: точки (сечение, угол)."""
    out = []
    for n in range(34):
        q = math.tau * n / 34
        y = 16 * math.sin(q) ** 3 / 17
        z = (13 * math.cos(q) - 5 * math.cos(2 * q) - 2 * math.cos(3 * q) - math.cos(4 * q)) / 15
        out.append((t + z * 0.58 * k, a + y * 0.33 * k))
    return out


def head(f, m, D, p):
    rows = head_rows(D)
    turn, base = D.to_3x3(), p["B"].to_3x3()
    wind, flap, howl, brow, slip = (p.get(key, value) for key, value in (("wind", 0.0), ("flap", 0.0), ("howl", 0.3), ("brow", 1.0), ("slip", 0.0)))
    shell(f, rows, 0.0, 6.0, 0.0, m["skin"], steps=36, sides=80)
    for s in (1, -1):
        blot(f, rows, oval(3.12, s * 0.34, 0.34, 0.175), m["white"], 0.006, line=0.006)
        blot(f, rows, oval(3.10, s * 0.31, 0.15, 0.075), m["ink"], 0.010)
    back, down = base @ V((-1, 0, 0)), V((0, 0, -1))
    beard(f, m, rows, turn, back, wind, flap)
    t = 1.96 - 0.10 * howl
    mouth = [(t + (0.16 + 0.30 * howl) * math.sin(q), 0.34 * math.cos(q)) for q in [math.tau * k / 30 for k in range(30)]]
    blot(f, rows, mouth, m["ink"], 0.026, line=0.008)
    f.tube([on(rows, t + 0.07 + 0.20 * howl, a, 0.030) for a in (-0.24, 0.0, 0.24)], (0.013, 0.016, 0.013), m["white"], line=0.006, sides=12)
    for s in (1, -1):  # усы
        f.tube([on(rows, 2.42, s * 0.03, 0.022), on(rows, 2.40, s * 0.30, 0.034), on(rows, 2.10, s * 0.62, 0.040), on(rows, 1.72, s * 0.80, 0.044)], (0.022, 0.036, 0.028, 0.004), m["beard_top"], line=0.013, sides=16)
    f.ball(seat(rows, 2.72, 0.0, 0.006), (0, 0, 0), (0.050, 0.052, 0.046), m["nose"], line=0.013, detail=24)  # нос обгорел на солнце
    # Очки-сердечки: в драке съезжают на нос.
    low = 3.30 - 0.66 * slip
    for s in (1, -1):
        edge = heart(low, s * 0.43, 1.32)
        blot(f, rows, edge, m["glass"], 0.030)
        f.tube([on(rows, *q, 0.030) for q in edge + edge[:1]], (0.0135, 0.0135), m["rim"], line=0.009, per=1, sides=12, caps=False)
        f.tube([on(rows, low + 0.32, s * 0.43 - 0.17, 0.036), on(rows, low + 0.04, s * 0.43 - 0.24, 0.036)], (0.014, 0.008), m["white"], line=0, sides=10, squash=0.5, up=seat(rows, low, s * 0.37).to_3x3() @ V((1, 0, 0)))
        f.tube([on(rows, low + 0.20, s * 0.86, 0.028), on(rows, 3.30, s * 1.30, 0.014)], (0.011, 0.010), m["rim"], line=0.008, sides=10)
        inner, outer = 4.02 - 0.12 * brow, 3.98 + 0.28 * brow
        f.tube([on(rows, inner, s * 0.09, 0.026), on(rows, (inner + outer) / 2 + 0.06, s * 0.36, 0.034), on(rows, outer, s * 0.66, 0.026)], (0.022, 0.029, 0.008), m["beard_low"], line=0.010, sides=14)
    f.tube([on(rows, low + 0.10, a, 0.034) for a in (-0.08, 0.0, 0.08)], (0.011,) * 3, m["rim"], line=0.008, sides=10)
    hair(f, m, rows, turn, back, p)


def lock(f, points, radii, material, line=0.012, flat_to=None):
    """Прядь: толстая у корня, на конце остриё."""
    f.tube(points, radii, material, line=line, sides=18, per=7, squash=0.62 if flat_to else 1.0, up=flat_to or (0, 0, 1))


def beard(f, m, rows, turn, back, wind, flap):
    """Борода лопатой: один гладкий объём, по нему складки, снизу острые концы. Ветер сносит низ."""
    D = rows[0][0]
    low = D.inverted().to_3x3() @ (back * wind) + V((0, 0.030 * wind * math.sin(flap * math.tau), 0))
    shapes = ((0.034, 0.128, 0.152, 0.156, 0.0), (0.046, 0.075, 0.170, 0.168, 0.0), (0.064, -0.010, 0.158, 0.160, 0.10), (0.080, -0.095, 0.128, 0.136, 0.30), (0.092, -0.175, 0.090, 0.098, 0.62), (0.096, -0.225, 0.052, 0.058, 0.90))
    whole = tuple((D @ place((low.x * k * 0.16, low.y * k, low.z * k * 0.16 + 0.05 * wind * k)), x, z, rx, ry) for x, z, rx, ry, k in shapes)
    for k in range(7):  # концы
        a = (k - 3) * 0.46
        t = 4.55 - 0.20 * abs(k - 3)
        root = on(whole, t, a, -0.022)
        fall = (turn @ V((0.10, -math.sin(a) * 0.30, -1)) + back * 0.55 * wind).normalized()
        lock(f, [root, root + fall * 0.050, root + fall * (0.135 - 0.014 * abs(k - 3))], (0.040, 0.034, 0.003), m["beard_low" if k % 2 else "beard"], 0.013)
    wrap(f, whole, (0.0, 5.0), lambda t: -1.72, lambda t: 1.72, 0.0, m["beard"], line=0.015, thick=0.030, steps=(26, 44))
    for a, t0, t1 in ((-1.10, 1.3, 3.6), (-0.66, 2.0, 4.7), (-0.26, 1.7, 3.9), (0.12, 2.4, 4.9), (0.50, 1.8, 4.2), (0.92, 1.4, 4.5), (1.34, 1.2, 3.2)):
        f.crease([on(whole, t0 + (t1 - t0) * q, a * (1 - 0.10 * q) + 0.05 * math.sin(q * 5 + a * 7), 0.003) for q in (0.0, 0.35, 0.7, 1.0)], 0.0085)


def hair(f, m, rows, turn, back, p):
    """Длинные волосы до плеч, сверху бандана узлом назад."""
    wind, flap = p.get("wind", 0.0), p.get("flap", 0.0)
    down, side = turn @ V((0, 0, -1)), turn @ V((0, 1, 0))
    for tint, count, start, long, lift, width in (("beard_low", 8, 1.10, 0.200, 0.004, 0.056), ("beard", 9, 1.45, 0.165, 0.024, 0.052)):  # концы прядей
        for k in range(count):
            a = 1.30 + (math.tau - 2.60) * k / (count - 1)
            out = (seat(rows, 2.4, a).to_3x3() @ V((1, 0, 0))).normalized()
            root = on(rows, start + 0.35, a, lift - 0.026)
            fall = (down * (1 - 0.72 * wind) + back * (0.06 + 0.95 * wind) + out * 0.24).normalized()
            size = long * (0.88 + 0.16 * math.sin(k * 2.1)) * (1.0 + 0.75 * wind)
            sway = side * 0.045 * wind * math.sin(flap * math.tau + k * 0.8)
            lock(f, [root - down * 0.040, root + fall * size * 0.40 + out * 0.012, root + fall * size * 1.10 + sway], (width * 0.9, width, 0.003), m[tint], 0.013)
    wrap(f, rows, (1.25, 4.5), lambda t: 1.24 + 0.05 * math.sin(t * 2), lambda t: math.tau - 1.24 - 0.05 * math.sin(t * 2), 0.030, m["beard"], line=0.015, thick=0.036, steps=(18, 60))
    for k in range(8):
        a = 1.45 + (math.tau - 2.90) * k / 7
        f.crease([on(rows, 3.9 - 0.5 * (k % 2), a, 0.032), on(rows, 2.8, a + 0.06, 0.033), on(rows, 1.7 - 0.3 * (k % 3), a - 0.02, 0.032)], 0.0085)
    # Бандана.
    shell(f, rows, 4.34, 6.0, 0.036, m["bandana"], steps=14, sides=80, line=0.016)
    f.tube([on(rows, 4.36 + 0.16 * math.cos(math.tau * k / 40), math.tau * k / 40, 0.042) for k in range(41)], (0.022, 0.022), m["bandana_low"], line=0.012, per=1, sides=14, caps=False)
    for t, count, shift, r in ((4.80, 11, 0.0, 0.022), (5.22, 7, 0.4, 0.019)):  # горох
        for k in range(count):
            f.ball(seat(rows, t, math.tau * k / count + shift, 0.036), (0, 0, 0), (0.004, r, r), m["shirt"], line=0, detail=16)
    knot = seat(rows, 4.22, math.pi, 0.058)
    f.ball(knot, (0, 0, 0), (0.030, 0.040, 0.034), m["bandana"], line=0.013, detail=22)
    for s, long in ((1, 0.210), (-1, 0.255)):
        at = knot.translation
        way = (down * (1 - 0.80 * wind) + back * (0.35 + 0.9 * wind) + side * s * 0.34).normalized()
        wave = turn @ V((0, 0, 1)) * 0.040 * math.sin(flap * math.tau + s)
        f.tube([at, at + way * long * 0.45 + wave * 0.5, at + way * long * 0.8 - wave * 0.4, at + way * long + wave], (0.020, 0.040, 0.046, 0.030), m["bandana"], line=0.012, squash=0.30, up=back, sides=16)


def arms(f, m, C, p, S):
    for side in (1, -1):
        natural = {}
        if not p.get("is_off"):
            grip = V((GRIP.x, side * GRIP.y, GRIP.z))
            out = S.to_3x3() @ (grip - V((-0.050, side * 0.330, 0.330))).normalized()
            facing = S.to_3x3() @ V((0.90, 0, -0.10))
            facing = (facing - out * facing.dot(out)).normalized()
            back = out.cross(facing) * (1 if (out.cross(facing)).z > 0 else -1)
            natural = {"at": S @ grip - facing * 0.050 * PAW + back * 0.045 * PAW, "facing": facing, "back": back}
        doing = {**natural, **(p.get("hands") or {}).get(side, {})}
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
        elbow, wrist = bent(shoulder, doing["at"], UPPER, FORE, doing.get("pole") or C.to_3x3() @ V((-0.35, side * 0.9, -0.45)))
        way = (wrist - elbow).normalized()
        rows = limb_rows([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.40), wrist], (0.098, 0.102, 0.076, 0.084, 0.056))
        shell(f, rows, 0.0, len(rows) - 1.0, 0.0, m["skin"], steps=30, sides=44)
        out = rows[3][0].inverted().to_3x3() @ (C.to_3x3() @ V((0.55, side * 0.8, 0)))
        a = math.atan2(out.y, out.x)
        ink = [(3.1 + (t - 3.1), q) for t, q in heart(3.1, a, 1.9)]
        blot(f, rows, [(6.2 - t, q) for t, q in ink], m["red"], 0.003, line=0)  # переводная татуировка
        f.tube([on(rows, 2.45, a - 0.62, 0.005), on(rows, 3.75, a + 0.62, 0.005)], (0.007, 0.007), m["ink"], line=0, sides=8)
        f.tube([wrist - way * 0.105, wrist - way * 0.030], (0.076, 0.068), m["leather"], line=0.013)
        cuff = limb_rows([wrist - way * 0.105, wrist - way * 0.030], (0.076, 0.068))
        for k in range(7):  # браслет с шипами
            q = seat(cuff, 1.5, math.tau * k / 7, 0.0)
            f.tube([q @ V((-0.004, 0, 0)), q @ V((0.030, 0, 0))], (0.015, 0.003), m["steel"], line=0.007, sides=10)
        paw(f, wrist + way * 0.008, doing["facing"], doing["back"], m["skin"], PAW, side > 0, doing.get("fingers", FIST), doing.get("thumb", "wrap"), doing.get("spread", 0.0))
        # Плечо косухи.
        cap = mathutils.Matrix.Translation(shoulder) @ C.to_3x3().to_4x4()
        f.ball(cap, (0.0, side * 0.004, 0.012), (0.116, 0.112, 0.104), m["leather"], line=0.015, detail=30)
        for x, y, z, k in ((0.34, 0.40, 0.86, 1.0), (-0.46, 0.50, 0.74, 0.92), (-0.04, 0.98, 0.24, 0.86)):  # дорожные конусы, прикручены вместо шипов
            way_out = V((x, side * y, z)).normalized()
            spike = mathutils.Matrix.Translation(cap @ (way_out * 0.112 + V((0, 0, 0.012)))) @ (cap.to_3x3() @ way_out).to_track_quat("Z", "X").to_matrix().to_4x4()
            f.box(spike, (0, 0, 0), (0.116 * k, 0.116 * k, 0.022), m["cone"], line=0.012, bevel=0.008)
            f.tube([spike @ V((0, 0, 0.008)), spike @ V((0, 0, 0.170 * k))], (0.044 * k, 0.013 * k), m["cone"], line=0.012, sides=22)
            for t in (0.30, 0.62):
                r = 0.0460 * k * (1 - t * 0.70)
                f.tube([spike @ V((0, 0, 0.170 * k * t)), spike @ V((0, 0, 0.170 * k * (t + 0.15)))], (r, r * 0.86), m["shirt"], line=0, sides=22, caps=False)


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    S = bike(f, m, p)
    if "feet" not in p:
        tilt = p["B"].to_euler("XYZ")
        p = {**p, "feet": [(s, p["B"] @ V((PEG.x + 0.010, s * PEG.y, PEG.z + 0.155)), tilt.y - 0.12, tilt.z + s * 0.12) for s in (1, -1)]}
    rows = trunk(H, C)
    legs(f, m, H, p)
    jacket(f, m, rows)
    arms(f, m, C, p, S)
    head(f, m, D, p)


def sitting(B, lean=0.0, twist=0.0, drop=0.0):
    """Посадка: таз на сиденье; lean — подался вперёд, twist — повернул плечи."""
    H = B @ place((SEAT.x, 0, SEAT.z + 0.195 - drop), pitch=-0.10 + lean * 0.5)
    C = H @ place((0.020, 0, 0.330), pitch=0.06 + lean * 0.5, yaw=twist)
    return H, C


def portrait():
    """Газует на месте: сейчас рванёт."""
    B = place((-0.05, 0.0, 0.0), yaw=0.42)
    H, C = sitting(B, 0.10, 0.0)
    D = C @ place((0.040, 0, 0.270), pitch=0.02, yaw=-0.42, roll=0.05)
    return {"B": B, "H": H, "C": C, "D": D, "steer": -0.20, "wind": 0.25, "flap": 0.2, "howl": 0.5}


CAST = {"biker": (build, portrait)}
