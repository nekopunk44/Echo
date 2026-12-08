"""Фигуры для киноафиш на коробках кассет: маска-луна, наёмник, ноги стрелка, исполинский робот. Собираются из
hero_kit.py, съёмка та же, что у героев (heroes.py); саму афишу рисует tools/art/covers.py.

    blender -b -P tools/blender/covers.py -- <папка> [имя ...] [rough]
"""

import math
import os
import sys

import mathutils

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import heroes  # noqa: E402
from hero_kit import CANVAS, COTTON, DENIM, RUBBER, SATIN, SKIN, V, bent, flat, place  # noqa: E402

FIST = ((1.25, 1.45),) * 4
TRIGGER = ((0.55, 0.6), (1.25, 1.45), (1.25, 1.45), (1.25, 1.45))
heroes.VIEWS["cover"] = (-1.27, -0.10, 900, 1.12, -0.30, 1.70)
heroes.VIEWS["moon"] = (-math.pi / 2 + 0.10, 0.0, 3000, 0.42, -0.24, 0.24)
heroes.VIEWS["behind"] = (math.pi / 2 - 0.12, 0.03, 1500, 0.68, -0.05, 1.17)
SHOTS = {"mask": "moon", "legs": "behind"}


def plate(f, frame, outline, thick, material, line=0.012):
    """Плоская деталь: контур (x, z) толщиной thick вдоль Y."""
    bm = bmesh.new()
    front = [bm.verts.new(frame @ V((x, -thick / 2, z))) for x, z in outline]
    back = [bm.verts.new(frame @ V((x, thick / 2, z))) for x, z in outline]
    uv = bm.loops.layers.uv.new("Flow")
    faces = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
    faces += [bm.faces.new((front[i], back[i], back[(i + 1) % len(back)], front[(i + 1) % len(front)])) for i in range(len(front))]
    for face in faces:
        for corner in face.loops:
            corner[uv].uv = (corner.vert.co.z, corner.vert.co.x + corner.vert.co.y)
    return f.mesh(bm, material, line, smooth=False)


def arm(f, shoulder, wrist, pole, sleeve, skin, facing, back, fingers, left, thick=(0.095, 0.078, 0.070, 0.074, 0.052), size=1.35, thumb=0.8):
    """Рука от плеча к точке. Возвращает систему зажатого в кулаке предмета: Z — вверх из кулака, X — вперёд."""
    elbow, wrist = bent(shoulder, V(wrist), 0.29, 0.27, V(pole))
    f.tube([V(shoulder), V(shoulder).lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.55), wrist], thick, sleeve)
    hand = f.hand(wrist, facing, back, skin, size=size, left=left, thumb=thumb, fingers=fingers, spread=0.24)
    x, y, z = (V(hand.col[i][:3]) for i in range(3))
    up = y * (1 if left else -1)
    held = mathutils.Matrix((x, up.cross(x), up)).transposed().to_4x4()
    return mathutils.Matrix.Translation(hand @ V((0.085 * size, 0, -0.030 * size))) @ held


def mask(f, *_):
    """Хоккейная маска маньяка: на афише она висит в небе вместо луны."""
    D = place((0, 0, 0), pitch=0.04)
    black, shell, blood = flat("ManBlack", "#241238", CANVAS), flat("ManMask", "#fbf4ff", RUBBER), flat("ManBlood", "#ff2e4e", RUBBER)
    f.loft([
        (D, 0.050, 0, -0.205, 0.035, 0.050), (D, 0.045, 0, -0.185, 0.085, 0.082), (D, 0.030, 0, -0.10, 0.130, 0.125), (D, 0.020, 0, 0.0, 0.148, 0.142),
        (D, 0.015, 0, 0.09, 0.145, 0.136), (D, 0.010, 0, 0.155, 0.105, 0.098), (D, 0.010, 0, 0.180, 0.050, 0.05),
    ], shell, sides=60)
    for side in (1, -1):
        f.ball(D, (0.143, side * 0.058, 0.018), (0.022, 0.036, 0.030), black, line=0.005, turn=(side * 0.35, 0, side * 0.40))
        f.ball(D, (0.163, side * 0.052, 0.012), (0.006, 0.008, 0.008), blood, line=0, turn=(0, 0, side * 0.40))
        for y, z in ((0.030, -0.115), (0.062, -0.100), (0.036, -0.150), (0.030, 0.105), (0.066, 0.090), (0.034, 0.140), (0.092, -0.060)):
            depth = 0.022 + 0.147 * math.sqrt(max(0.05, 1 - (y / 0.142) ** 2 - (z / 0.215) ** 2))
            f.ball(D, (depth, side * y, z), (0.007, 0.0085, 0.0085), black, line=0, detail=12)
        f.tube([D @ V((0.156, side * 0.012, 0.075)), D @ V((0.153, side * 0.040, 0.066)), D @ V((0.142, side * 0.066, 0.078))], (0.004, 0.010, 0.003), blood, line=0, squash=0.5, sides=10)
    plate(f, D @ place((0.166, 0, 0.115)), [(0.004, 0.035), (0.0, -0.040), (0.006, -0.040), (0.010, 0.035)], 0.022, blood, line=0)
    f.crease([D @ V((0.172, 0, -0.01)), D @ V((0.176, 0, -0.05)), D @ V((0.168, 0, -0.075))], 0.007)


def legs(f, *_):
    """Стрелок со спины, от бёдер до шпор: дуэль снята у него между сапог."""
    pants, boot, dark = flat("LegPants", "#5a2440", DENIM), flat("LegBoot", "#8a3a34", SATIN), flat("LegDark", "#2a1230", RUBBER)
    steel, belt, skin = flat("BanSteel", "#f3ecff", RUBBER), flat("LegBelt", "#c2602e", SATIN), flat("BanSkin", "#f0a878", SKIN)
    poncho, trim, wood = flat("BanPoncho", "#e08a3e", COTTON), flat("BanTrim", "#ffe2a8", COTTON), flat("BanWood", "#8a3a34", COTTON)
    for side in (1, -1):
        hip, knee, ankle = V((0, side * 0.105, 1.02)), V((0.03, side * 0.205, 0.56)), V((-0.01, side * 0.235, 0.12))
        f.tube([hip, hip.lerp(knee, 0.5), knee, V((0.0, side * 0.215, 0.40))], (0.112, 0.094, 0.074, 0.074), pants)
        f.crease([knee + V((-0.074, -side * 0.03, 0.02)), knee + V((-0.080, 0, -0.005)), knee + V((-0.070, side * 0.035, 0.02))], 0.007)
        f.crease([knee + V((-0.070, -side * 0.035, -0.04)), knee + V((-0.078, side * 0.01, -0.055))], 0.006)
        a = place(ankle, yaw=side * 0.30)
        f.tube([V((0.0, side * 0.215, 0.43)), V((0.0, side * 0.222, 0.30)), ankle], (0.090, 0.078, 0.062), boot)
        f.tube([V((0.0, side * 0.215, 0.425)), V((0.0, side * 0.215, 0.440))], (0.095, 0.095), belt, line=0.009)
        f.tube([a @ V((-0.03, 0, -0.045)), a @ V((0.06, 0, -0.060)), a @ V((0.19, 0, -0.078))], (0.060, 0.056, 0.030), boot, squash=0.8)
        f.loft([(a, 0.065, 0, -0.104, 0.140, 0.052, 2.5), (a, 0.065, 0, -0.090, 0.144, 0.056, 2.5)], dark)
        f.box(a, (-0.050, 0, -0.112), (0.055, 0.070, 0.030), dark, bevel=0.006)
        f.tube([a @ V((0.02, 0.060, -0.035)), a @ V((-0.070, 0, -0.030)), a @ V((0.02, -0.060, -0.035))], (0.010, 0.012, 0.010), steel, line=0.007)  # шпора
        star = a @ place((-0.118, 0, -0.030))
        f.tube([a @ V((-0.070, 0, -0.030)), a @ V((-0.105, 0, -0.030))], (0.009, 0.007), steel, line=0.006)
        points = [(math.cos(k * math.pi / 6) * (0.034 if k % 2 == 0 else 0.015), math.sin(k * math.pi / 6) * (0.034 if k % 2 == 0 else 0.015)) for k in range(12)]
        plate(f, star @ place((0, 0, 0), yaw=0.9), points, 0.008, steel, line=0.006)
        f.crease([V((-0.082, side * 0.200, 0.36)), V((-0.080, side * 0.222, 0.30)), V((-0.066, side * 0.236, 0.22))], 0.006)
    P = place((0, 0, 1.0))
    f.loft([(P, 0, 0, -0.02, 0.135, 0.205), (P, 0, 0, 0.30, 0.14, 0.20)], pants)
    f.loft([(P, 0, 0, 0.035, 0.150, 0.222), (P, 0, 0, 0.085, 0.150, 0.222)], belt, line=0.010)
    for k in range(9):  # патроны на поясе
        a = math.pi - 1.05 + k * 0.26
        f.tube([P @ V((math.cos(a) * 0.158, math.sin(a) * 0.230, 0.035)), P @ V((math.cos(a) * 0.158, math.sin(a) * 0.230, 0.092))], (0.011, 0.009), trim, line=0.006, sides=10)
    # Кобура и рука, застывшая над рукоятью. Правая рука — на снимке справа.
    side = -1
    K = place((-0.02, side * 0.225, 0.90), roll=0.10, pitch=0.05)
    f.loft([(K, 0, 0, -0.20, 0.028, 0.022), (K, 0, 0, -0.10, 0.045, 0.030), (K, 0, 0, 0.04, 0.058, 0.036)], belt, line=0.011)
    f.tube([K @ V((-0.02, 0, 0.04)), K @ V((-0.045, 0, 0.085)), K @ V((-0.085, 0, 0.105))], (0.022, 0.024, 0.022), wood, line=0.010)
    wrist = V((-0.09, side * 0.285, 1.075))
    f.tube([V((-0.02, side * 0.30, 1.32)), V((-0.07, side * 0.31, 1.20)), wrist], (0.060, 0.052, 0.040), poncho)
    f.tube([wrist + V((0, 0, 0.02)), wrist + V((0, 0, -0.005))], (0.047, 0.047), trim, line=0.008)
    f.hand(wrist + V((0, 0, -0.01)), (0.15, 0.12, -1.0), (-0.75, side * 0.6, 0.0), skin, size=1.05, left=False, thumb=0.9, fingers=((0.15, 0.35), (0.05, 0.35), (0.0, 0.4), (0.1, 0.5)), spread=0.26)
    f.loft([(P, 0, 0, 0.145, 0.24, 0.30, 2.0, 1.0), (P, 0, 0, 0.32, 0.20, 0.27, 2.0, 0.4)], poncho, ripple=(11, 0.06, 0.4), sides=80)


def mercenary(f, *_):
    white, orange = flat("MerWhite", "#fff4de", COTTON), flat("MerOrange", "#ff8a00", CANVAS)
    shell, dark, gun = flat("MerShell", "#fffaf0", RUBBER), flat("MerDark", "#2a163a", RUBBER), flat("MerGun", "#e8e0f4", RUBBER)
    glow, glove = flat("MerGlow", "#ffd23a", RUBBER), flat("MerGlove", "#33204a", CANVAS)
    C = place((0, 0, 0.56), pitch=0.06, roll=-0.05, yaw=-0.12)
    D = C @ place((0.05, 0.0, 0.43), pitch=0.05, roll=0.10, yaw=0.10)
    f.loft([(C, 0, 0, -0.66, 0.18, 0.24), (C, 0, 0, -0.30, 0.19, 0.26), (C, 0, 0, 0.0, 0.20, 0.30), (C, 0, 0, 0.16, 0.18, 0.31), (C, 0.0, 0, 0.27, 0.11, 0.17)], white)
    f.loft([(C, 0.01, 0, -0.34, 0.215, 0.275, 2.8), (C, 0.01, 0, -0.05, 0.225, 0.290, 2.8), (C, 0.01, 0, 0.14, 0.205, 0.265, 2.6), (C, 0.01, 0, 0.235, 0.13, 0.20, 2.4)], orange)
    f.tube([C @ V((0.08, 0.14, 0.24)), C @ V((0.0, 0.17, 0.285)), C @ V((-0.10, 0.0, 0.29)), C @ V((0.0, -0.17, 0.285)), C @ V((0.08, -0.14, 0.24))], (0.045,) * 5, orange, squash=0.8)
    for i in range(3):  # подсумки
        spot = C @ place((0.235, -0.165 + i * 0.165, -0.20))
        f.box(spot, (0, 0, 0), (0.07, 0.135, 0.19), orange, line=0.012, bevel=0.02)
        f.box(spot, (0.016, 0, 0.065), (0.055, 0.143, 0.065), glove, line=0.008, bevel=0.012)
    for side in (1, -1):
        f.ball(C, (0.0, side * 0.325, 0.165), (0.12, 0.10, 0.115), shell)
        f.box(C, (0.105, side * 0.345, 0.16), (0.02, 0.05, 0.05), orange, line=0.006, bevel=0.005, turn=(0, 0, side * 0.3))
    # Автомат наискось через грудь.
    R = place((0.44, -0.05, 0.60), yaw=-0.10, roll=0.52)
    f.box(R, (0, 0.02, 0), (0.075, 0.44, 0.105), gun, bevel=0.018)
    f.box(R, (0, 0.33, 0.012), (0.060, 0.24, 0.070), dark, bevel=0.014)
    f.tube([R @ V((0, 0.43, 0.015)), R @ V((0, 0.60, 0.015))], (0.019, 0.019), gun)
    f.tube([R @ V((0, 0.57, 0.015)), R @ V((0, 0.66, 0.015))], (0.031, 0.031), dark)
    f.box(R, (0, 0.03, 0.085), (0.045, 0.26, 0.030), dark, line=0.009, bevel=0.006)
    f.tube([R @ V((0, -0.04, 0.125)), R @ V((0, 0.12, 0.125))], (0.032, 0.032), gun)
    f.ball(R, (0, 0.145, 0.125), (0.027, 0.010, 0.027), glow, line=0.004)
    f.box(R, (0, 0.07, -0.13), (0.050, 0.085, 0.18), dark, bevel=0.012, turn=(-0.20, 0, 0))
    f.box(R, (0, -0.29, -0.012), (0.055, 0.20, 0.115), dark, bevel=0.02)
    for i in range(3):
        f.box(R, (0.040, -0.09 + i * 0.05, 0.005), (0.006, 0.022, 0.060), orange, line=0, bevel=0)
    grip, fore = R @ V((-0.01, -0.12, -0.10)), R @ V((-0.02, 0.30, -0.055))
    arm(f, C @ V((0.0, -0.32, 0.13)), grip + V((-0.02, -0.10, -0.03)), (-0.4, -1, -0.5), white, glove, (0.35, 0.95, 0.25), (0.9, -0.35, -0.1), TRIGGER, False)
    arm(f, C @ V((0.02, 0.32, 0.13)), fore + V((-0.04, 0.02, -0.11)), (0.0, 1.0, -0.9), white, glove, (0.25, -0.35, 1.0), (0.75, 0.65, -0.05), GRASP, True)
    # Шлем с зеркальным забралом.
    f.loft([(D, -0.01, 0, -0.205, 0.12, 0.115), (D, 0.0, 0, -0.14, 0.165, 0.155), (D, 0.0, 0, 0.0, 0.190, 0.178), (D, -0.01, 0, 0.12, 0.165, 0.155), (D, -0.02, 0, 0.19, 0.09, 0.09), (D, -0.02, 0, 0.205, 0.03, 0.03)], shell, sides=60)
    f.loft([(D, 0.052, 0, -0.105, 0.115, 0.110, 2.6), (D, 0.052, 0, -0.08, 0.143, 0.140, 2.6), (D, 0.050, 0, 0.045, 0.149, 0.146, 2.6), (D, 0.045, 0, 0.075, 0.128, 0.124, 2.6)], dark, sides=60)
    f.tube([D @ V((0.196, -0.075, 0.045)), D @ V((0.206, -0.010, 0.058)), D @ V((0.200, 0.045, 0.048))], (0.004, 0.013, 0.003), glow, line=0, squash=0.5)
    f.tube([D @ V((0.200, 0.030, -0.055)), D @ V((0.190, 0.072, -0.046)), D @ V((0.165, 0.105, -0.034))], (0.003, 0.009, 0.003), orange, line=0, squash=0.5)
    for side in (1, -1):
        cup = D @ place((-0.01, side * 0.170, -0.02), yaw=side * math.pi / 2)
        f.disc(cup, (0.012, 0, 0), 0.055, 0.045, dark)
        f.disc(cup, (0.038, 0, 0), 0.030, 0.012, orange, line=0.006)
    f.box(D, (0.115, 0, 0.158), (0.030, 0.10, 0.018), orange, line=0.007, bevel=0.005, turn=(0, 0.85, 0))
    f.box(D, (0.150, 0, -0.155), (0.050, 0.085, 0.045), dark, line=0.010, bevel=0.012)


GRASP = ((0.9, 1.1),) * 4


def robot(f, *_):
    green, white, dark = flat("RobGreen", "#8cff4a", RUBBER), flat("RobWhite", "#fff8ea", RUBBER), flat("RobDark", "#2a1240", RUBBER)
    pink, joint, cyan = flat("RobPink", "#ff2e88", RUBBER), flat("RobJoint", "#5a3a80", RUBBER), flat("RobCyan", "#00f0ff", RUBBER)
    C = place((0, 0, 0.55), pitch=0.10, roll=0.04, yaw=0.05)
    D = C @ place((0.06, 0.0, 0.42), pitch=0.05, roll=-0.10, yaw=-0.05)
    f.loft([(C, 0, 0, -0.66, 0.16, 0.18), (C, 0, 0, -0.40, 0.15, 0.17)], joint)
    f.loft([(C, 0, 0, -0.40, 0.18, 0.21, 2.8), (C, 0, 0, -0.33, 0.23, 0.27, 2.8), (C, 0, 0, 0.02, 0.255, 0.325, 2.8), (C, 0, 0, 0.17, 0.215, 0.285, 2.6), (C, 0, 0, 0.235, 0.13, 0.17, 2.4)], green, sides=60)
    f.box(C, (0.240, 0.02, -0.06), (0.05, 0.27, 0.20), dark, line=0.010, bevel=0.02)
    for i, wide in enumerate((0.20, 0.13, 0.17)):  # строки на экране груди
        f.box(C, (0.268, 0.02 - (0.20 - wide) / 2, -0.01 - i * 0.047), (0.008, wide, 0.018), (cyan, pink, cyan)[i], line=0, bevel=0)
    for side in (1, -1):
        for z in (-0.24, -0.29):
            f.box(C, (0.225, side * 0.13, z), (0.03, 0.11, 0.020), dark, line=0, bevel=0.004)
    f.tube([C @ V((0.03, 0, 0.20)), D @ V((0, 0, -0.10))], (0.075, 0.075), joint)
    for k in range(3):
        f.tube([C @ V((0.035, 0, 0.225 + k * 0.03)), C @ V((0.036, 0, 0.232 + k * 0.03))], (0.090, 0.090), dark, line=0.006)
    for side in (1, -1):
        f.ball(C, (0.0, side * 0.40, 0.11), (0.135, 0.125, 0.135), green)
        f.disc(C @ place((0.105, side * 0.43, 0.12), yaw=side * 0.35), (0, 0, 0), 0.050, 0.03, dark, line=0.008)
    # Правая клешня поднята, левая — пушка прямо в зрителя.
    elbow, wrist = bent(C @ V((0.0, -0.41, 0.08)), V((0.28, -0.36, 0.98)), 0.28, 0.27, V((0.1, -0.9, -0.9)))
    f.tube([C @ V((0.0, -0.41, 0.08)), elbow], (0.050, 0.050), joint)
    f.ball(place(elbow), (0, 0, 0), 0.066, dark)
    f.tube([elbow.lerp(wrist, 0.12), elbow.lerp(wrist, 0.5), wrist], (0.075, 0.100, 0.085), green)
    W = place(wrist, yaw=0.25)
    f.ball(W, (0, 0, 0.055), (0.062, 0.062, 0.055), dark)
    for a in (-0.75, 0.0, 0.75):
        f.tube([W @ V((0.02, a * 0.055, 0.08)), W @ V((0.045, a * 0.125, 0.165)), W @ V((0.085, a * 0.085, 0.235))], (0.027, 0.025, 0.014), white, sides=16)
    gun = place((0.40, 0.23, 0.45), yaw=-0.30, pitch=-0.10)
    f.tube([C @ V((0.0, 0.41, 0.08)), C @ V((0.10, 0.44, -0.08)), gun @ V((-0.16, 0, 0))], (0.050, 0.055, 0.050), joint)
    f.tube([gun @ V((-0.16, 0, 0)), gun @ V((0.0, 0, 0)), gun @ V((0.13, 0, 0))], (0.085, 0.120, 0.112), green, caps=True)
    f.disc(gun, (0.17, 0, 0), 0.125, 0.10, white)
    f.disc(gun, (0.225, 0, 0), 0.095, 0.02, dark, line=0.006)
    f.disc(gun, (0.238, 0, 0), 0.062, 0.02, pink, line=0)
    f.disc(gun, (0.250, 0, 0), 0.032, 0.02, white, line=0)
    # Голова-купол с одним глазом.
    f.loft([(D, 0, 0, -0.115, 0.13, 0.13), (D, 0, 0, -0.085, 0.195, 0.195), (D, 0, 0, 0.02, 0.205, 0.205), (D, 0, 0, 0.12, 0.165, 0.165), (D, 0, 0, 0.18, 0.09, 0.09), (D, 0, 0, 0.195, 0.03, 0.03)], white, sides=60)
    f.loft([(D, 0, 0, -0.092, 0.200, 0.200), (D, 0, 0, -0.060, 0.204, 0.204)], green, line=0.008, sides=60)
    eye = D @ place((0.175, 0.0, 0.035), pitch=-0.12)
    f.disc(eye, (0, 0, 0), 0.108, 0.07, dark, line=0.012, sides=48)
    f.disc(eye, (0.030, 0, 0), 0.085, 0.03, pink, line=0, sides=48)
    f.disc(eye, (0.044, 0, 0), 0.050, 0.02, flat("RobDeep", "#8a0f4e", RUBBER), line=0, sides=40)
    f.disc(eye, (0.054, 0, 0), 0.022, 0.02, white, line=0, sides=30)
    f.ball(eye, (0.050, -0.045, 0.040), (0.008, 0.016, 0.012), white, line=0)
    for side in (1, -1):
        cup = D @ place((0, side * 0.195, 0.0), yaw=side * math.pi / 2)
        f.disc(cup, (0.012, 0, 0), 0.062, 0.05, green)
        f.disc(cup, (0.042, 0, 0), 0.030, 0.012, dark, line=0)
    f.tube([D @ V((-0.03, 0.06, 0.17)), D @ V((-0.04, 0.085, 0.27)), D @ V((-0.05, 0.075, 0.34))], (0.012, 0.010, 0.010), dark)
    f.ball(D, (-0.05, 0.075, 0.365), 0.032, pink)


FIGURES = {"mask": mask, "mercenary": mercenary, "legs": legs, "robot": robot}


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = os.path.abspath(args[0])
    os.makedirs(folder, exist_ok=True)
    ink = heroes.outline_material()
    for name in [n for n in args[1:] if n in FIGURES] or list(FIGURES):
        heroes.HEROES[name] = FIGURES[name]
        heroes.shoot(name, "idle", SHOTS.get(name, "cover"), 0, 1, folder, ink, "rough" in args)


if __name__ == "__main__":  # plate() берёт hero_things.py
    main()
