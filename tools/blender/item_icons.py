"""Картинки вещей для билетов, HUD и кнопки огня: каждая вещь — объёмная модель вполоборота, как вещи героев.

    blender -b -P tools/blender/item_icons.py -- <папка> [вещь ...] [rough]
Имена — как в weapons/upgrades.gd. Оружие и монтаж берутся те же, что у героев в руках. Рисунок и лист: tools/art/item_icons.py.
"""

import math
import os
import sys

import mathutils

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import courier  # noqa: E402
import guard  # noqa: E402
import hero_things  # noqa: E402
import heroes  # noqa: E402
import left_hand  # noqa: E402
import montage  # noqa: E402
import projectionist  # noqa: E402
from covers import plate  # noqa: E402
from hero_kit import COTTON, RUBBER, SATIN, V, flat, place  # noqa: E402
from hero_things import FACING, ring, scaled  # noqa: E402

heroes.VIEWS["icon"] = (0.0, 0.42, 1520, 0.44, -0.22, 0.22)


def paints():
    return {
        "yellow": flat("ItYellow", "#ffc81e", RUBBER), "gold": flat("ItGold", "#f09a14", RUBBER), "pink": flat("ItPink", "#ff2e88", RUBBER), "red": flat("ItRed", "#f0304a", RUBBER),
        "cyan": flat("ItCyan", "#16cfe6", RUBBER), "blue": flat("ItBlue", "#3f7cf4", RUBBER), "navy": flat("ItNavy", "#26358c", RUBBER), "violet": flat("ItViolet", "#7a45e8", RUBBER),
        "lilac": flat("ItLilac", "#b592ff", RUBBER), "steel": flat("ItSteel", "#c3cdf6", RUBBER), "iron": flat("ItIron", "#7d86c4", RUBBER), "dark": flat("Dark", "#1c1236", RUBBER),
        "white": flat("White", "#ffffff", RUBBER), "cream": flat("ItCream", "#fff1d6", COTTON), "glow": flat("ItGlow", "#fff3b0"), "core": flat("ItCore", "#ffffff"),
    }


def front(yaw=0.0, pitch=0.0, roll=0.0, k=1.0, at=(0, 0, 0)):
    """Система вещи: X к зрителю, Y вправо, Z вверх; дальше — поворот вполоборота."""
    return scaled(place(at, yaw=FACING + yaw, pitch=pitch, roll=roll), k)


def star(f, at, far, near, rays, material, shift=0.0, depth=0.012, line=0.008):
    """Вспышка за вещью: плоская звезда лицом к зрителю."""
    points = [(math.cos(shift + math.pi * i / rays) * (far if i % 2 == 0 else near), math.sin(shift + math.pi * i / rays) * (far if i % 2 == 0 else near)) for i in range(rays * 2)]
    plate(f, place(at), points, depth, material, line=line)


def arc(f, frame, radius, a0, a1, thick, material, line=0.008, squash=1.0):
    """Дуга в плоскости YZ системы frame."""
    points = [frame @ V((0, math.cos(a0 + (a1 - a0) * i / 14) * radius, math.sin(a0 + (a1 - a0) * i / 14) * radius)) for i in range(15)]
    f.tube(points, (thick, thick), material, line=line, squash=squash, up=frame.to_3x3() @ V((1, 0, 0)), sides=12, per=2)


def arrow(f, frame, at, turn, material, size=0.030, line=0.008):
    """Наконечник в плоскости YZ: turn — куда смотрит."""
    c, s = math.cos(turn), math.sin(turn)
    points = [(at[0] + c * y - s * z, at[1] + s * y + c * z) for y, z in ((size, 0), (-size * 0.55, size * 0.95), (-size * 0.55, -size * 0.95))]
    plate(f, frame @ place((0, 0, 0), yaw=math.pi / 2), points, 0.016, material, line=line)


# ---------------------------------------------------------------- оружие


def cassette(f, *_):
    m = paints()
    back = front(at=(0, 0.06, 0))
    for turn in (0.0, math.pi):
        arc(f, back, 0.148, turn + 0.45, turn + 2.35, 0.0125, m["cyan"], squash=0.6)
        arrow(f, back, (math.cos(turn + 0.40) * 0.148, math.sin(turn + 0.40) * 0.148), turn + 0.35 - math.pi / 2, m["cyan"], 0.036)
    hero_things.tape(f, front(0.40, -0.14, 0.16, 0.86, (0, -0.03, 0)))


def bat(f, *_):
    m = paints()
    star(f, (0.070, 0.05, 0.078), 0.092, 0.048, 9, m["yellow"], 0.2)
    star(f, (0.070, 0.035, 0.078), 0.056, 0.030, 9, m["white"], 0.4, line=0)
    courier.club(f, courier.paints(), V((-0.118, -0.02, -0.128)), V((0.088, -0.05, 0.112)), 0.92)


def remote(f, *_):
    m = paints()
    for r in (0.055, 0.088):
        arc(f, front(at=(0.052, 0.03, 0.098)), r, -0.35, 1.75, 0.0095, m["cyan"], squash=0.6)
    projectionist.remote(f, projectionist.paints(), front(0.42, -0.20, 0.34, 0.90, (-0.012, 0, -0.030)), 1.0)


def flashlight(f, *_):
    m = paints()
    way = place((-0.008, 0, -0.012), pitch=-0.72, yaw=-0.42)
    lens = way @ V((0.095, 0, 0))
    beam = [(lens.x - 0.022, lens.z + 0.030), (lens.x + 0.034, lens.z - 0.024), (0.160, 0.070), (0.166, 0.112), (0.148, 0.150), (0.112, 0.166), (0.070, 0.158)]
    plate(f, place((0, 0.10, 0)), beam, 0.006, m["glow"], line=0.007)
    guard.torch(f, guard.paints(), way, 1.0, True)


def bucket(f, a, m):
    """Полосатое ведёрко с горкой зёрен, одно вылетает."""
    f.loft([(a, 0, 0, z, r, r) for z, r in ((-0.130, 0.070), (0.062, 0.104))], m["cream"], line=0.011)
    for i in range(9):
        t = math.tau * i / 9
        f.tube([a @ V((r * math.cos(t), r * math.sin(t), z)) for z, r in ((-0.128, 0.0715), (0.060, 0.1055))], (0.0135, 0.0200), m["red"], line=0, squash=0.18, up=a.to_3x3() @ V((math.cos(t), math.sin(t), 0)), caps=False)
    f.loft([(a, 0, 0, z, r, r) for z, r in ((0.052, 0.110), (0.076, 0.112))], m["yellow"], line=0.009)
    warm, light = flat("PopWarm", "#ffd97a", COTTON), flat("PopLight", "#fff3cf", COTTON)
    for i, (x, y, z) in enumerate(((0.060, -0.040, 0.092), (0.062, 0.036, 0.094), (0.000, -0.076, 0.092), (0.0, 0.076, 0.094), (-0.050, 0.0, 0.100), (0.020, -0.034, 0.128), (0.018, 0.034, 0.130), (0.004, 0.0, 0.160), (0.0, 0.128, 0.150))):
        left_hand.corn(f, a, (x, y, z), 0.032, light if i % 2 else warm)


def popgun(f, *_):
    m = paints()
    star(f, (0.0, 0.07, 0.104), 0.118, 0.066, 11, m["pink"], 0.15)
    a = front(0.30, -0.06, 0.08, 1.04, (0, 0, -0.024))
    bucket(f, a, m)
    light = flat("PopLight", "#fff3cf", COTTON)
    for y, z, size in ((-0.122, 0.150, 0.026), (-0.060, 0.196, 0.022)):
        left_hand.corn(f, a, (0.0, y, z), size, light)


def tag(f, a, face, mark, m):
    """Бирка со скидкой: срезанные углы, люверс с верёвкой, выпуклый процент."""
    plate(f, a @ place((0, 0, 0), yaw=math.pi / 2), [(-0.112, 0.0), (-0.066, 0.062), (0.106, 0.062), (0.106, -0.062), (-0.066, -0.062)], 0.022, face, line=0.011)
    f.disc(a, (0.012, -0.074, 0), 0.0150, 0.004, m["white"], line=0.005, sides=24)
    f.disc(a, (0.015, -0.074, 0), 0.0080, 0.004, m["dark"], line=0, sides=20)
    f.tube([a @ V((0.014, -0.016, -0.036)), a @ V((0.014, 0.066, 0.036))], (0.0095, 0.0095), mark, line=0, sides=12)
    for y, z in ((-0.008, 0.026), (0.058, -0.026)):
        ring(f, a @ place((0, y, z)), 0.014, 0.0135, 0.0062, mark, squash=1.0, line=0, turns=24)
    f.tube([a @ V((0.018, -0.074, 0.0)), a @ V((0.020, -0.112, 0.036)), a @ V((0.0, -0.128, 0.078)), a @ V((-0.012, -0.104, 0.108))], (0.0052,) * 4, m["cream"], line=0.006, sides=10)


def pricetags(f, *_):
    m = paints()
    tag(f, front(0.20, -0.06, -0.36, 1.0, (0.030, 0.05, 0.062)), m["pink"], m["white"], m)
    tag(f, front(0.24, -0.10, 0.20, 1.12, (-0.002, -0.05, -0.046)), m["yellow"], m["red"], m)


def flash(f, *_):
    m = paints()
    star(f, (0.092, 0.05, 0.092), 0.086, 0.040, 8, m["yellow"], 0.1)
    star(f, (0.092, 0.035, 0.092), 0.050, 0.024, 8, m["white"], 0.3, line=0)
    left_hand.camera(f, front(0.40, -0.10, 0.06, 0.70, (-0.014, 0, -0.030)))


# ---------------------------------------------------------------- монтаж


def rewind(f, *_):
    m = paints()
    montage.rewind(f, front(0.40, -0.12, 0.10, 0.98, (0, 0, -0.012)))
    back = front(at=(0, -0.03, 0))
    for side in (-1, 1):  # тяга над полюсами
        for i in range(2):
            f.tube([back @ V((0, side * (0.086 + i * 0.044), 0.118)), back @ V((0, side * (0.082 + i * 0.050), 0.158))], (0.007, 0.007), m["cyan"], line=0.006, sides=10)


def homerun(f, *_):
    m = paints()
    star(f, (0.066, 0.06, 0.072), 0.108, 0.060, 10, m["pink"], 0.1)
    star(f, (0.066, 0.045, 0.072), 0.076, 0.042, 10, m["glow"], 0.3, line=0)
    montage.homerun(f, V((-0.116, -0.03, -0.128)), V((0.074, -0.06, 0.092)), 0.74)


def stopframe(f, *_):
    m = paints()
    for r in (0.112, 0.142):
        arc(f, front(at=(0.040, 0.05, 0.030)), r, 0.30, 2.0, 0.0095, m["cyan"], squash=0.6)
    montage.stopframe_torch(f, front(0.62, -0.30, 0.0, 1.0, (0.028, 0, 0.022)), 1.32)


def clearance(f, *_):
    """Ведёрко попкорна, увешанное золотым ценником."""
    m = paints()
    bucket(f, front(0.30, -0.06, -0.06, 1.0, (0.016, 0.02, 0.006)), m)
    tag(f, front(0.12, -0.08, 0.26, 0.98, (-0.034, -0.14, -0.054)), m["yellow"], m["pink"], m)


# ---------------------------------------------------------------- плёнки


def brightness(f, *_):
    """Лампа проектора: стекло, раскалённая нить, цоколь с резьбой, лучи."""
    m = paints()
    back = front(at=(0, 0.05, 0.030))
    for i in range(9):
        a = math.radians(-22 + i * 28)
        f.tube([back @ V((0, math.cos(a) * 0.108, math.sin(a) * 0.108)), back @ V((0, math.cos(a) * 0.140, math.sin(a) * 0.140))], (0.0095, 0.0075), m["yellow"], line=0.007, sides=10)
    a = front(0.30, -0.10, 0.10, 1.0, (0, 0, 0.0))
    glass = ((-0.052, 0.034), (-0.030, 0.042), (0.000, 0.066), (0.030, 0.080), (0.058, 0.080), (0.084, 0.064), (0.100, 0.036), (0.105, 0.012))
    f.loft([(a, 0, 0, z, r, r) for z, r in glass], flat("ItBulb", "#ffd84a", SATIN), line=0.010)
    f.ball(a, (0.056, -0.006, 0.042), (0.034, 0.048, 0.050), m["glow"], line=0)
    f.tube([a @ V((0.092, y, z)) for y, z in ((-0.022, -0.010), (-0.026, 0.034), (-0.012, 0.018), (0.000, 0.044), (0.012, 0.018), (0.026, 0.034), (0.022, -0.010))], (0.0052,) * 7, flat("ItWire", "#e8480e", RUBBER), line=0, sides=8, per=4)
    f.loft([(a, 0, 0, z, r, r) for z, r in ((-0.112, 0.020), (-0.104, 0.034), (-0.050, 0.037))], m["steel"], line=0.009)
    for k in range(3):
        ring(f, a @ place((0, 0, -0.066 - k * 0.016), pitch=-math.pi / 2), 0, 0.0365, 0.0042, m["iron"], squash=1.0, line=0, turns=36)
    f.ball(a, (0, 0, -0.118), (0.016, 0.016, 0.012), m["dark"], line=0.006)


def highspeed(f, *_):
    """Секундомер на бегу."""
    m = paints()
    for z, x in ((0.050, -0.150), (0.004, -0.172), (-0.042, -0.146)):
        f.tube([V((x, 0.03, z)), V((x + 0.060, 0.03, z))], (0.0085, 0.0085), m["cyan"], line=0.007, sides=10)
    a = front(0.42, -0.12, 0.12, 1.0, (0.026, 0, -0.016))
    f.disc(a, (0, 0, 0), 0.116, 0.050, m["yellow"], line=0.011, sides=72)
    ring(f, a, 0.024, 0.107, 0.0100, m["gold"], squash=0.9, line=0.004, turns=72)
    f.disc(a, (0.026, 0, 0), 0.096, 0.004, m["cream"], line=0, sides=64)
    wedge = [(0.0, 0.0)] + [(math.sin(t) * 0.074, math.cos(t) * 0.074) for t in [i * 1.9 / 14 for i in range(15)]]
    plate(f, a @ place((0.030, 0, 0), yaw=math.pi / 2), wedge, 0.003, m["pink"], line=0)
    for i in range(12):
        t = i * math.pi / 6
        f.box(a, (0.030, math.cos(t) * 0.084, math.sin(t) * 0.084), (0.004, 0.014, 0.0065), m["dark"], line=0, bevel=0, turn=(t, 0, 0))
    f.tube([a @ V((0.036, -0.012, 0.006)), a @ V((0.036, 0.068, -0.026))], (0.0062, 0.0035), m["dark"], line=0, sides=10)
    f.disc(a, (0.037, 0, 0), 0.0125, 0.008, m["red"], line=0.004, sides=24)
    f.tube([a @ V((0, 0, 0.112)), a @ V((0, 0, 0.134))], (0.013, 0.013), m["steel"], line=0.007)
    f.tube([a @ V((0, 0, 0.140)), a @ V((0, 0, 0.152))], (0.023, 0.023), m["red"], line=0.008)
    f.tube([a @ V((0, 0.080, 0.092)), a @ V((0, 0.096, 0.110))], (0.015, 0.015), m["red"], line=0.008)


def wide(f, *_):
    """Объектив: кольца с насечкой, глубокое стекло и стрелки в стороны."""
    m = paints()
    back = front(at=(0, 0.06, 0))
    for i in range(4):
        t = math.pi / 4 + i * math.pi / 2
        c, s = math.cos(t), math.sin(t)
        f.tube([back @ V((0, c * 0.120, s * 0.120)), back @ V((0, c * 0.172, s * 0.172))], (0.0115, 0.0115), m["pink"], line=0.008, squash=0.6, up=back.to_3x3() @ V((1, 0, 0)), sides=12)
        arrow(f, back, (c * 0.186, s * 0.186), t, m["pink"], 0.032)
    a = front(0.46, -0.16, 0.0, 0.94, (-0.012, 0, -0.004))
    f.tube([a @ V((-0.085, 0, 0)), a @ V((-0.030, 0, 0))], (0.088, 0.088), m["violet"], line=0.010, sides=56, caps=False)
    f.tube([a @ V((-0.034, 0, 0)), a @ V((0.030, 0, 0))], (0.104, 0.104), m["navy"], line=0.010, sides=56, caps=False)
    for k in range(30):
        t = k * math.pi / 15
        f.box(a, (-0.004, math.cos(t) * 0.105, math.sin(t) * 0.105), (0.042, 0.008, 0.009), m["dark"], line=0, bevel=0.002, turn=(t, 0, 0))
    f.tube([a @ V((0.026, 0, 0)), a @ V((0.052, 0, 0))], (0.112, 0.114), m["yellow"], line=0.009, sides=56, caps=False)
    ring(f, a, 0.054, 0.104, 0.0115, m["steel"], squash=1.0, line=0.006, turns=64)
    f.disc(a, (0.046, 0, 0), 0.096, 0.004, m["dark"], line=0, sides=56)
    f.disc(a, (0.050, 0, 0), 0.082, 0.004, flat("ItGlass", "#2a5cf0", RUBBER), line=0, sides=56)
    f.disc(a, (0.053, 0.012, -0.012), 0.058, 0.003, flat("ItGlassLow", "#7a3df0", RUBBER), line=0, sides=48)
    f.disc(a, (0.056, 0.020, -0.020), 0.030, 0.003, m["cyan"], line=0, sides=40)
    f.ball(a, (0.056, -0.036, 0.040), (0.004, 0.022, 0.015), m["core"], line=0, turn=(0.7, 0, 0))
    f.ball(a, (0.058, 0.040, -0.044), (0.004, 0.009, 0.008), m["core"], line=0)


def fastrewind(f, *_):
    """Кед сорвался с места: за пяткой ветер."""
    m = paints()
    for z, x, long in ((0.030, -0.168, 0.052), (-0.014, -0.176, 0.044), (-0.060, -0.164, 0.050)):
        f.tube([V((x, 0.04, z)), V((x + long, 0.04, z + 0.004))], (0.0085, 0.0085), m["cyan"], line=0.007, sides=10)
    k = 0.92
    heroes.sneaker(f, V((-0.030, 0.0, 0.040)), -0.12, -0.42, m["pink"], m["yellow"], m["cream"], m["white"], V((-0.10, 0, 1.0)).normalized(), k)
    a = place((-0.030, 0.0, 0.040), pitch=-0.12, yaw=-0.42)
    for shift in (0.0, 0.034):  # ▶▶ на боку
        plate(f, a @ place((-0.020 + shift, -0.0600, -0.030)), [(-0.014, 0.017), (0.016, 0.0), (-0.014, -0.017)], 0.012, m["yellow"], line=0.005)


def magnet(f, *_):
    """Подкова тянет кадрики плёнки."""
    m = paints()
    a = front(0.34, -0.10, 0.10, 1.0, (0, 0, 0.030))
    bend = [(math.cos(t) * 0.078, 0.022 + math.sin(t) * 0.078) for t in [math.pi * i / 8 for i in range(9)]]
    points = [(0.078, -0.052), *bend, (-0.078, -0.052)]
    f.tube([a @ V((0, y, z)) for y, z in points], (0.036, 0.036), m["red"], line=0.011, up=a.to_3x3() @ V((1, 0, 0)), caps=False, sides=20)
    f.tube([a @ V((0.034, math.cos(t) * 0.086, 0.026 + math.sin(t) * 0.086)) for t in [1.9 + i * 0.16 for i in range(6)]], (0.0055,) * 6, flat("ItShine", "#ffb0b8", RUBBER), line=0, sides=8)
    for side in (1, -1):
        f.tube([a @ V((0, side * 0.078, -0.050)), a @ V((0, side * 0.078, -0.082))], (0.0375, 0.0375), m["steel"], line=0.010, up=a.to_3x3() @ V((1, 0, 0)), sides=20)
    for y, z, turn, size in ((-0.092, -0.158, 0.3, 1.0), (0.000, -0.128, -0.15, 1.15), (0.088, -0.160, -0.35, 1.0), (0.0, -0.070, 0.4, 0.8)):
        b = front(0.3, 0, turn, size, (y, -0.02, z + 0.012))
        f.box(b, (0, 0, 0), (0.010, 0.046, 0.036), m["yellow"], line=0.008, bevel=0.003)
        f.box(b, (0.006, 0, 0), (0.003, 0.024, 0.020), m["pink"], line=0, bevel=0)
        for s in (-1, 1):
            for q in (-1, 0, 1):
                f.box(b, (0.006, s * 0.0175, q * 0.011), (0.003, 0.005, 0.005), m["dark"], line=0, bevel=0)


def armor(f, *_):
    """Бронежилет из проката: плиты, ремень с пряжкой, ворот."""
    m = paints()
    a = front(0.38, -0.06, 0.04, 1.0, (0, 0, -0.012))
    blue, low = m["blue"], m["navy"]
    f.loft([(a, 0, 0, z, x, y, p) for z, x, y, p in ((-0.130, 0.062, 0.108, 2.6), (-0.060, 0.068, 0.114, 2.6), (0.010, 0.068, 0.112, 2.6), (0.060, 0.060, 0.096, 2.6), (0.084, 0.050, 0.082, 2.6))], blue, line=0.011, sides=64)
    f.loft([(a, 0, 0, z, x, y, 2.4) for z, x, y in ((0.080, 0.040, 0.046), (0.092, 0.040, 0.046))], m["dark"], line=0, sides=40)
    for s in (1, -1):  # лямки
        f.tube([a @ V((0.046, s * 0.066, 0.050)), a @ V((0.030, s * 0.070, 0.128)), a @ V((-0.030, s * 0.070, 0.128)), a @ V((-0.046, s * 0.066, 0.060))], (0.028, 0.028), low, line=0.009, squash=0.42, up=a.to_3x3() @ V((0, 0, 1)), sides=14)
    f.box(a, (0.066, 0, 0.022), (0.022, 0.142, 0.082), low, line=0.009, bevel=0.010)
    f.box(a, (0.080, 0, 0.022), (0.010, 0.118, 0.058), blue, line=0.005, bevel=0.006)
    star = [(math.cos(math.pi / 2 + i * math.pi / 5) * (0.027 if i % 2 == 0 else 0.012), math.sin(math.pi / 2 + i * math.pi / 5) * (0.027 if i % 2 == 0 else 0.012)) for i in range(10)]
    plate(f, a @ place((0.088, 0, 0.022), yaw=math.pi / 2), star, 0.010, m["yellow"], line=0.005)
    f.loft([(a, 0, 0, z, 0.074, 0.120, 2.6) for z in (-0.066, -0.036)], m["yellow"], line=0.008, sides=64)
    f.box(a, (0.076, 0, -0.051), (0.014, 0.050, 0.040), m["steel"], line=0.007, bevel=0.005)
    f.box(a, (0.084, 0, -0.051), (0.006, 0.024, 0.016), m["dark"], line=0, bevel=0.002)
    for s in (1, -1):
        f.box(a, (0.062, s * 0.058, -0.100), (0.030, 0.066, 0.044), low, line=0.008, bevel=0.008)
        f.box(a, (0.078, s * 0.058, -0.088), (0.008, 0.068, 0.016), blue, line=0.005, bevel=0.004)


def club(f, grip, tip, wood, tape_, m):
    at = lambda s: V(grip).lerp(V(tip), s)  # noqa: E731
    f.tube([at(0.0), at(0.30), at(0.55), at(0.80), at(1.0)], (0.015, 0.017, 0.028, 0.038, 0.036), wood, line=0.010, per=8)
    f.tube([at(0.02), at(0.28)], (0.0195, 0.0205), tape_, line=0.007)
    for s in (0.08, 0.15, 0.22):
        f.tube([at(s - 0.008), at(s + 0.008)], (0.0215, 0.0215), m["white"], line=0)
    f.ball(place(at(0.0)), (0, 0, 0), (0.026, 0.026, 0.026), tape_, line=0.008)


def syncmode(f, *_):
    """Удар вдвоём: твоя бита и бита копии скрестились в один миг."""
    m = paints()
    star(f, (0, 0.08, 0.040), 0.112, 0.054, 9, m["yellow"], 0.35)
    star(f, (0, -0.075, 0.034), 0.046, 0.022, 7, m["white"], 0.1, line=0.006)
    club(f, (0.108, 0.02, -0.140), (-0.082, 0.02, 0.120), m["cyan"], m["navy"], m)
    club(f, (-0.108, -0.04, -0.140), (0.082, -0.04, 0.120), m["pink"], m["violet"], m)


def echoamp(f, *_):
    """Рупор режиссёра: раструб, рукоять, волны голоса."""
    m = paints()
    a = place((-0.030, 0, -0.010), yaw=-0.62, pitch=-0.24)
    side = a @ place((0, 0, 0), pitch=math.pi / 2)
    f.loft([(side, 0, 0, x, r, r) for x, r in ((-0.110, 0.030), (-0.060, 0.034), (0.030, 0.062), (0.090, 0.100))], m["violet"], line=0.011, caps=False)
    f.loft([(side, 0, 0, x, r, r) for x, r in ((-0.040, 0.0405), (-0.022, 0.0465))], m["yellow"], line=0.006)
    ring(f, a, 0.092, 0.100, 0.0125, m["pink"], squash=1.0, line=0.009, turns=56)
    f.disc(a, (0.070, 0, 0), 0.088, 0.004, m["dark"], line=0, sides=48)
    f.disc(a, (0.076, 0, 0), 0.034, 0.030, m["lilac"], line=0.006, sides=36)
    f.tube([a @ V((-0.132, 0, 0)), a @ V((-0.108, 0, 0))], (0.036, 0.034), m["dark"], line=0.009)
    f.tube([a @ V((-0.044, 0, -0.030)), a @ V((-0.056, 0, -0.112))], (0.020, 0.017), m["navy"], line=0.010, squash=0.8)
    f.box(a, (-0.026, 0, -0.060), (0.012, 0.012, 0.032), m["red"], line=0.006, bevel=0.003)
    waves = front(at=(0.052, 0.02, 0.026))
    for r in (0.074, 0.106):
        arc(f, waves, r, -0.52, 0.92, 0.0100, m["lilac"], squash=0.6)


def resonance(f, *_):
    """Камертон гудит: вокруг расходятся волны."""
    m = paints()
    a = front(0.36, -0.06, 0.08, 1.0, (0, 0, 0))
    bend = [(math.cos(t) * 0.044, 0.010 + math.sin(t) * 0.044) for t in [math.pi + math.pi * i / 8 for i in range(9)]]
    f.tube([a @ V((0, y, z)) for y, z in [(-0.044, 0.150), *bend, (0.044, 0.150)]], (0.0190, 0.0190), m["steel"], line=0.010, up=a.to_3x3() @ V((1, 0, 0)), sides=18)
    f.tube([a @ V((0, 0, -0.036)), a @ V((0, 0, -0.086))], (0.018, 0.016), m["steel"], line=0.010)
    f.tube([a @ V((0, 0, -0.084)), a @ V((0, 0, -0.142))], (0.023, 0.026), m["pink"], line=0.010)
    for z in (-0.096, -0.114, -0.132):
        ring(f, a @ place((0, 0, z), pitch=-math.pi / 2), 0, 0.0240, 0.0038, m["white"], squash=1.0, line=0, turns=28)
    back = front(at=(0, 0.04, 0.078))
    for r in (0.100, 0.136):
        for turn in (0.0, math.pi):
            arc(f, back, r, turn - 0.48, turn + 0.48, 0.0095, m["lilac"], squash=0.6)


# ---------------------------------------------------------------- награды


def reel_plate(f, a, radius, m):
    f.disc(a, (0, 0, 0), radius, 0.018, m["steel"], line=0.009, sides=48)
    ring(f, a, 0.008, radius * 0.93, radius * 0.09, m["iron"], squash=0.8, line=0, turns=48)
    for i in range(5):
        t = i * 2 * math.pi / 5 + 0.3
        f.disc(a, (0.0095, math.cos(t) * radius * 0.56, math.sin(t) * radius * 0.56), radius * 0.22, 0.003, m["dark"], line=0, sides=24)
    f.disc(a, (0.012, 0, 0), radius * 0.20, 0.010, m["pink"], line=0.004, sides=24)


def overclock_speed(f, *_):
    """Стабилизатор: камера висит в дуге над рукоятью."""
    m = paints()
    a = front(0.52, -0.08, 0.0, 1.0, (0.0, 0, 0.012))
    f.box(a, (0, 0.0, 0.040), (0.150, 0.092, 0.092), m["violet"], line=0.011, bevel=0.014)
    f.box(a, (0, 0.0, 0.092), (0.100, 0.030, 0.018), m["yellow"], line=0.007, bevel=0.005)
    f.tube([a @ V((0.070, 0, 0.040)), a @ V((0.112, 0, 0.040))], (0.040, 0.044), m["navy"], line=0.009, sides=36, caps=False)
    f.disc(a, (0.108, 0, 0.040), 0.038, 0.004, m["cyan"], line=0, sides=36)
    f.disc(a, (0.112, 0.006, 0.034), 0.018, 0.003, m["dark"], line=0, sides=28)
    f.ball(a, (0.113, -0.014, 0.054), (0.003, 0.008, 0.006), m["core"], line=0)
    f.disc(a, (0.078, 0.034, 0.074), 0.008, 0.006, m["red"], line=0.003, sides=16)
    b = front(0.10, 0, 0, 1.0, (0, 0.0, 0.040))
    f.tube([b @ V((0, math.cos(t) * 0.118, math.sin(t) * 0.118)) for t in [math.pi * (1.0 + i / 8) for i in range(9)]], (0.0115,) * 9, m["steel"], line=0.009, sides=14)
    for s in (1, -1):
        f.ball(b, (0, s * 0.118, 0), (0.020, 0.020, 0.020), m["pink"], line=0.008)
    f.tube([V((0, 0, -0.078)), V((0, 0, -0.150))], (0.020, 0.023), m["dark"], line=0.010)
    f.tube([V((0, 0, -0.096)), V((0, 0, -0.106))], (0.0245, 0.0245), m["yellow"], line=0.004)


def intermission(f, *_):
    """Антракт: стакан газировки с трубочкой."""
    m = paints()
    a = front(0.30, -0.04, 0.10, 1.0, (0, 0, -0.018))
    f.tube([a @ V((0, 0.016, 0.060)), a @ V((0, 0.026, 0.150)), a @ V((0, 0.040, 0.162)), a @ V((0, 0.082, 0.168))], (0.0115,) * 4, m["pink"], line=0.009, sides=14)
    f.loft([(a, 0, 0, z, r, r) for z, r in ((-0.136, 0.058), (0.062, 0.084))], m["cream"], line=0.011)
    f.loft([(a, 0, 0, z, r, r) for z, r in ((-0.082, 0.0665), (0.020, 0.0800))], m["cyan"], line=0.005)
    badge = [(math.cos(math.pi / 2 + i * math.pi / 5) * (0.040 if i % 2 == 0 else 0.018), math.sin(math.pi / 2 + i * math.pi / 5) * (0.040 if i % 2 == 0 else 0.018)) for i in range(10)]
    plate(f, a @ place((0.080, 0, -0.030), yaw=math.pi / 2, pitch=0.0), badge, 0.012, m["yellow"], line=0.005)
    f.loft([(a, 0, 0, z, r, r) for z, r in ((0.056, 0.091), (0.074, 0.091), (0.084, 0.080), (0.088, 0.050))], m["red"], line=0.010)


def overclock_damage(f, *_):
    """Форсаж эмульсии: колба с розовым проявителем кипит."""
    m = paints()
    a = front(0.30, -0.06, -0.10, 1.0, (0, 0, -0.012))
    clear = flat("ItFlask", "#d9f2ff", SATIN)
    f.loft([(a, 0, 0, z, r, r) for z, r in ((-0.026, 0.086), (0.020, 0.054), (0.050, 0.032), (0.112, 0.030))], clear, line=0.010)
    f.loft([(a, 0, 0, z, r, r) for z, r in ((-0.136, 0.096), (-0.124, 0.112), (-0.100, 0.114), (-0.020, 0.086))], m["pink"], line=0.011)
    f.loft([(a, 0, 0, z, r, r) for z, r in ((0.106, 0.040), (0.122, 0.040))], m["yellow"], line=0.008)
    for x, y, z, r in ((0.094, -0.030, -0.082, 0.017), (0.092, 0.036, -0.100, 0.022), (0.086, 0.010, -0.048, 0.012)):
        f.ball(a, (x, y, z), (r * 0.5, r, r), flat("ItFizz", "#ffa6cc", RUBBER), line=0)
    f.tube([a @ V((0.034, -0.012, 0.100)), a @ V((0.036, -0.013, 0.052)), a @ V((0.066, -0.026, 0.006))], (0.006, 0.006, 0.005), m["core"], line=0, sides=8)
    for y, z, r in ((-0.020, 0.150, 0.017), (0.030, 0.158, 0.022), (0.060, 0.120, 0.013), (-0.056, 0.128, 0.011)):
        f.ball(a, (0, y, z), (r, r, r), m["pink"], line=0.008, detail=20)


def overclock_rate(f, *_):
    """Разгон проектора: две бобины, корпус, раструб со светом."""
    m = paints()
    plate(f, place((0, 0.09, 0)), [(0.088, 0.012), (0.088, -0.052), (0.150, -0.092), (0.165, -0.058), (0.168, -0.020), (0.165, 0.018), (0.150, 0.052)], 0.006, m["glow"], line=0.007)
    a = place((-0.024, 0, -0.030), yaw=-0.40)
    f.box(a, (0, 0, 0), (0.150, 0.080, 0.092), m["violet"], line=0.011, bevel=0.012)
    f.box(a, (-0.010, -0.042, 0.0), (0.104, 0.010, 0.060), m["lilac"], line=0.006, bevel=0.004)
    f.disc(a @ place((-0.028, -0.050, 0.0), yaw=-math.pi / 2), (0, 0, 0), 0.021, 0.012, m["yellow"], line=0.005, sides=30)
    for z in (0.014, 0.0, -0.014):
        f.box(a, (0.024, -0.048, z), (0.030, 0.006, 0.006), m["dark"], line=0, bevel=0)
    f.tube([a @ V((0.070, 0, 0.006)), a @ V((0.096, 0, 0.006)), a @ V((0.128, 0, 0.006))], (0.024, 0.028, 0.042), m["yellow"], line=0.010, sides=28, caps=False)
    f.disc(a, (0.126, 0, 0.006), 0.038, 0.004, m["core"], line=0, sides=30)
    for x, z, r in ((-0.066, 0.100, 0.060), (0.050, 0.092, 0.047)):
        reel_plate(f, a @ place((x, -0.022, z), yaw=-math.pi / 2), r, m)
    for x in (-0.052, 0.052):
        f.tube([a @ V((x, 0, -0.044)), a @ V((x * 1.45, -0.01, -0.108))], (0.012, 0.010), m["navy"], line=0.009)


ITEMS = (cassette, bat, remote, flashlight, popgun, pricetags, flash, rewind, homerun, stopframe, clearance, brightness, highspeed, wide, fastrewind, magnet, armor, syncmode, echoamp, resonance, overclock_speed, intermission, overclock_damage, overclock_rate)


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = os.path.abspath(args[0])
    os.makedirs(folder, exist_ok=True)
    ink = heroes.outline_material()
    by_name = {draw.__name__: draw for draw in ITEMS}
    for name in [n for n in args[1:] if n in by_name] or list(by_name):
        heroes.HEROES["item_" + name] = by_name[name]
        heroes.shoot("item_" + name, "idle", "icon", 0, 1, folder, ink, "rough" in args)


if __name__ == "__main__":
    main()
