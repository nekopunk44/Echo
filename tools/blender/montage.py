"""Монтаж: оружие, собранное из двух. Каждое повторяет размер и место того, из которого вышло, поэтому ложится поверх него и в
правой руке (своё оружие героя), и в левой (left_hand.py). Общие приметы: золото, малиновый и белый свет.

homerun — бита с лампами-вспышками, stopframe — пульт или фонарь с паузой в стекле, rewind — кассета в магните, clearance —
ведёрко попкорна с ценниками.
"""

import math

import guard
import mathutils
from hero_kit import CANVAS, COTTON, RUBBER, V, flat, place

OWN = {"clerk": "rewind", "courier": "homerun", "guard": "stopframe", "projectionist": "stopframe"}  # чем становится своё оружие
worn = False  # снимается проход своего оружия после монтажа: вместо обычного рисуется собранное
drawn = []  # что в этом проходе видно; всё остальное только вырезает


def swap(f, draw, *args):
    """Нарисовать собранное оружие вместо обычного и запомнить его части."""
    before = set(f.scene.objects)
    draw(f, *args)
    drawn.extend(set(f.scene.objects) - before)


def paints():
    return {
        "gold": flat("MonGold", "#ffc21a", RUBBER), "low": flat("MonGoldLow", "#e0820e", RUBBER), "pink": flat("MonPink", "#ff2e88", RUBBER), "violet": flat("MonViolet", "#7a3df0", RUBBER),
        "dark": flat("Dark", "#1c1236", RUBBER), "white": flat("White", "#ffffff", RUBBER), "steel": flat("GuSteel", "#b4c0fa", RUBBER), "red": flat("MonRed", "#ff2f3e", RUBBER),
        "glow": flat("MonGlow", "#fff6c0"), "core": flat("MonCore", "#ffffff"), "cyan": flat("MonCyan", "#2ee6f0", RUBBER),
    }


def homerun(f, grip, tip, k=1.0):
    """Бита и вспышка: золотая, рукоять малиновая, у конца — обойма ламп."""
    m = paints()
    grip, tip = V(grip), V(tip)
    way = (tip - grip).normalized()
    long = (tip - grip).length
    B = place(grip) @ way.to_track_quat("Z", "X").to_matrix().to_4x4()
    at = lambda s: B @ V((0, 0, s * long))  # noqa: E731
    f.tube([at(0.0), at(0.30), at(0.55), at(0.80), at(1.02)], [r * k * 1.12 for r in (0.017, 0.019, 0.033, 0.045, 0.043)], m["gold"], line=0.014, per=8)
    f.tube([at(0.02), at(0.30)], (0.0235 * k, 0.0245 * k), m["pink"], line=0.009)
    for s in (0.08, 0.15, 0.22):
        f.tube([at(s - 0.008), at(s + 0.008)], (0.0255 * k,) * 2, m["white"], line=0)
    f.ball(place(at(0.0)), (0, 0, 0), (0.034 * k,) * 3, m["violet"], line=0.010)
    for s, r, tone in ((0.52, 0.0390, "low"), (0.93, 0.0530, "pink")):
        f.tube([at(s - 0.018), at(s + 0.018)], (r * k,) * 2, m[tone], line=0.008)
    for n in range(4):  # лампы смотрят в четыре стороны: хоть одна видна с любого ракурса
        lamp = B @ place((0, 0, 0.745 * long), yaw=n * math.pi / 2 + 0.4) @ place((0.046 * k, 0, 0))
        f.loft([(lamp @ place((0, 0, 0), pitch=math.pi / 2), 0, 0, x, r, r) for x, r in ((0.0, 0.022 * k), (0.026 * k, 0.048 * k))], m["steel"], line=0.010, sides=28)
        f.disc(lamp, (0.027 * k, 0, 0), 0.039 * k, 0.005, m["glow"], line=0, sides=28)
        f.disc(lamp, (0.031 * k, 0, 0), 0.022 * k, 0.005, m["core"], line=0, sides=20)


def lens(f, m, L, r):
    """Стекло со знаком паузы: светит вдоль +X, r — радиус обода."""
    f.disc(L, (0, 0, 0), r * 0.93, 0.006, m["glow"], line=0, sides=48)
    f.disc(L, (0.003, 0, 0), r * 0.80, 0.006, m["core"], line=0, sides=48)
    for y in (-0.27, 0.27):
        f.box(L, (0.007, y * r, 0), (0.006, 0.26 * r, 0.90 * r), m["pink"], line=0, bevel=0)


def stopframe_torch(f, L, k):
    """Фонарь, в который врезали пульт: золотой, на рукояти кнопки, в стекле пауза. Ось X — куда светит."""
    m = paints()
    L = L @ mathutils.Matrix.Scale(k, 4)
    f.tube([L @ V((-0.152, 0, 0)), L @ V((0.026, 0, 0))], (0.0245 * k,) * 2, m["gold"])
    f.disc(L, (-0.163, 0, 0), 0.029, 0.020, m["pink"])
    for x in (-0.146, -0.016):
        guard.loop(f, L, x, 0.0262, 0.0056 * k, m["violet"])
    f.tube([L @ V((-0.006, 0, 0)), L @ V((0.022, 0, 0)), L @ V((0.040, 0, 0)), L @ V((0.080, 0, 0))], (0.0290 * k, 0.0290 * k, 0.037 * k, 0.053 * k), m["gold"], caps=False)
    guard.loop(f, L, 0.082, 0.0500, 0.0105 * k, m["pink"], line=0.012)
    lens(f, m, L @ place((0.083, 0, 0)), 0.0480)
    f.box(L, (-0.030, 0, 0.0270), (0.075, 0.036, 0.016), m["dark"], line=0.008, bevel=0.004)
    f.disc(L, (-0.012, 0, 0.036), 0.0125, 0.008, m["red"], line=0.006, turn=(0, math.pi / 2, 0), sides=20)
    for x in (-0.036, -0.054):
        f.box(L, (x, 0, 0.036), (0.011, 0.022, 0.006), m["cyan"], line=0, bevel=0)


def stopframe_remote(f, L, k):
    """Пульт с фонарём на носу: корпус золотой, вместо красного глазка — раструб с паузой в стекле. Кнопки на +X, нос — +Z."""
    m = paints()
    f.box(L, (0, 0, 0.010 * k), (0.052 * k, 0.114 * k, 0.330 * k), m["gold"], line=0.015, bevel=0.018)
    f.box(L, (0.024 * k, 0, 0.012 * k), (0.012 * k, 0.092 * k, 0.290 * k), m["dark"], line=0, bevel=0.004)
    s = L @ place((0.031 * k, 0, 0.100 * k))
    f.box(s, (0, 0, 0), (0.010, 0.080 * k, 0.066 * k), m["cyan"], line=0.008, bevel=0.003)
    for y in (-0.014, 0.014):
        f.box(s, (0.006, y * k, 0), (0.004, 0.014 * k, 0.042 * k), m["dark"], line=0, bevel=0)
    f.disc(L, (0.033 * k, 0, 0.034 * k), 0.026 * k, 0.020, m["red"], line=0.010, sides=26)
    for row in range(2):
        for col, tone in enumerate(("pink", "white", "pink")):
            f.box(L, (0.032 * k, (col - 1) * 0.028 * k, (-0.012 - row * 0.026) * k), (0.013, 0.021 * k, 0.017 * k), m[tone], line=0.005, bevel=0.003)
    for z in (-0.092, -0.122):
        f.box(L, (0, 0, z * k), (0.060 * k, 0.120 * k, 0.028 * k), m["violet"], line=0.010, bevel=0.012)
    N = L @ place((0, 0, 0.165 * k), pitch=-math.pi / 2)  # +X раструба — вперёд по пульту
    f.tube([N @ V((0, 0, 0)), N @ V((0.020 * k, 0, 0)), N @ V((0.070 * k, 0, 0))], (0.036 * k, 0.042 * k, 0.072 * k), m["steel"], line=0.014, caps=False)
    guard.loop(f, N, 0.070 * k, 0.069 * k, 0.0105 * k, m["pink"], line=0.011)
    lens(f, m, N @ place((0.071 * k, 0, 0)), 0.066 * k)
    f.tube([L @ V((-0.010 * k, 0.040 * k, 0.176 * k)), L @ V((-0.014 * k, 0.052 * k, 0.302 * k))], (0.008, 0.007), m["steel"], line=0.007, sides=10)
    f.ball(L, (-0.014 * k, 0.052 * k, 0.310 * k), 0.022, m["pink"], line=0.009, detail=16)


def rewind(f, L):
    """Кассета в подкове магнита: корпус лиловый, концы магнита стальные."""
    m = paints()
    f.box(L, (0, 0, 0), (0.042, 0.214, 0.138), m["violet"], line=0.013, bevel=0.012)
    for side in (1, -1):
        f.box(L, (side * 0.022, 0, 0.018), (0.006, 0.176, 0.074), m["gold"], line=0, bevel=0)
        f.box(L, (side * 0.0245, 0, 0.041), (0.006, 0.176, 0.018), m["pink"], line=0, bevel=0)
        f.box(L, (side * 0.0255, 0, 0.006), (0.006, 0.112, 0.036), m["dark"], line=0, bevel=0)
        for y in (-0.034, 0.034):
            f.disc(L, (side * 0.0275, y, 0.006), 0.0150, 0.006, m["white"], line=0, sides=14)
    bend = [(math.cos(a) * 0.128, -0.030 + math.sin(a) * 0.092) for a in (math.pi * (1 + n / 6) for n in range(7))]
    points = [(-0.128, 0.070), *bend, (0.128, 0.070)]
    f.tube([L @ V((0, y, z)) for y, z in points], (0.031, 0.031), m["red"], line=0.014, up=L.to_3x3() @ V((1, 0, 0)), caps=False, sides=16)
    for side in (1, -1):
        f.tube([L @ V((0, side * 0.128, 0.062)), L @ V((0, side * 0.128, 0.112))], (0.0325, 0.0325), m["steel"], line=0.013, up=L.to_3x3() @ V((1, 0, 0)), sides=16)


def clearance(f, frame, tags, corn):
    """Ведёрко попкорна с веером ценников: сами бирки и зёрна — те же, что у обычного оружия."""
    m = paints()
    tags(f, frame @ place((-0.030, 0, 0.055)))
    B = frame @ place((0.0, 0.0, -0.110), yaw=-0.62) @ place((0.055, 0, -0.030)) @ mathutils.Matrix.Scale(1.28, 4)
    white, red = flat("PopWhite", "#fff6e2", CANVAS), m["red"]
    f.loft([(B, 0, 0, z, r, r) for z, r in ((0.0, 0.066), (0.150, 0.098))], white, line=0.014)
    for i in range(7):
        a = math.tau * i / 7
        f.tube([B @ V((r * math.cos(a), r * math.sin(a), z)) for z, r in ((0.002, 0.067), (0.150, 0.099))], (0.015, 0.022), red, line=0, squash=0.18, up=B.to_3x3() @ V((math.cos(a), math.sin(a), 0)), caps=False)
    f.loft([(B, 0, 0, z, r, r) for z, r in ((0.140, 0.102), (0.164, 0.105))], m["gold"], line=0.012)
    warm, light = flat("PopWarm", "#ffd97a", COTTON), flat("PopLight", "#fff3cf", COTTON)
    for i, (x, y, z) in enumerate(((0.055, 0.0, 0.180), (0.0, 0.062, 0.180), (-0.055, 0.0, 0.180), (0.0, -0.062, 0.180), (0.022, 0.012, 0.215))):
        corn(f, B, (x, y, z), 0.044, light if i % 2 else warm)
