"""Герои ECHO: разные люди, у каждого своя поза и свой бег. Фигура строится заново на каждый кадр (hero_kit.py).

    blender -b -P tools/blender/heroes.py -- <папка> [герой] [0/3] [game|between|left|throw|leftdraft|throwdraft|camera|popcorn|tags|menu|menu2|movie|photo|test|rough|draft|sketch|jam|jamdraft|censor|censordraft|pull|pulldraft|hunt|meet|meetdraft|lamp]
Здесь только основа рисунка: каждый кадр снимается трижды — плоские цвета с тушью (_ink), карта света (_lit:
красный — освещённость, зелёный — край, синий — в какую сторону край) и карта течения (_flow: вдоль детали, поперёк и
из чего она). Сам рисунок — комикс с фактурой тканей — кладёт tools/art/hero_print.py.
"""

import math
import os
import sys

import mathutils

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import arrival  # noqa: E402
import bpy  # noqa: E402
import between_frames  # noqa: E402
import kit  # noqa: E402
import censor  # noqa: E402
import courier  # noqa: E402
import courier_act  # noqa: E402
import courier_pull  # noqa: E402
import guard  # noqa: E402
import guard_act  # noqa: E402
import guard_pull  # noqa: E402
import jam_frames  # noqa: E402
import left_hand  # noqa: E402
import left_sets  # noqa: E402
import leo_act  # noqa: E402
import leo_booth  # noqa: E402
import leo_jam  # noqa: E402
import leo_pull  # noqa: E402
import montage  # noqa: E402
import projectionist  # noqa: E402
import projectionist_act  # noqa: E402
import projectionist_pull  # noqa: E402
import show_frames  # noqa: E402
from hero_kit import CANVAS, COTTON, DENIM, HAIR, RIB, RUBBER, SATIN, SKIN  # noqa: E402
from hero_kit import SHADOWS, Figure, V, bent, flat, place, running_foot, show  # noqa: E402
from set_kit import outline_material  # noqa: E402

GAME_UNITS = 51.6  # единиц игры в метре: SCALE в actors/hero_sprite.gd
WALK = 8
IDLE = 6
ASIDE = {"jam": 0.26, "pull": -0.32, "arrive": 0.90}  # на сколько метров вправо сдвинут кадр: Лео уходит от кресла к проектору
GAME = (("walk", WALK), ("idle", IDLE), ("toss", 6), ("dash", WALK), ("catch", 5), ("snatch", WALK), ("hurt", 3))  # что герой делает в бою и сколько в этом кадров
VIEWS = {  # разворот героя, высота камеры (тангенс), точек на метр (вдвое больше итоговых), кадр в метрах: ширина, низ, верх
    "menu": (-1.12, 0.06, 800, 2.0, -0.16, 2.10),
    "booth": (math.radians(-135), 0.622, 800, 2.0, -0.70, 1.50),
    "jam": (math.radians(-135), 0.622, 800, 2.7, -0.70, 1.60),
    "pull": (-1.12, 0.06, 800, 2.5, -0.42, 2.36),
    "arrive": (-1.12, 0.40, 440, 4.3, -0.62, 3.05),
    "tall": (-1.12, 0.06, 800, 1.9, -0.16, 2.88),
    "side": (0.0, 0.06, 800, 1.9, -0.16, 2.88),
    "back": (1.95, 0.06, 800, 1.9, -0.16, 2.88),
    "face": (-1.12, 0.06, 1400, 1.05, 1.58, 2.82),
    "near": (-1.12, 0.06, 1400, 1.0, 0.80, 1.74),
    "roll": (-1.12, 0.06, 800, 2.4, -0.16, 2.20),
    "photo_low": (-1.12, 0.05, 1500, 0.90, 0.75, 1.65),
    "photo": (-1.12, 0.05, 1500, 0.90, 0.90, 1.80),
}
# Бой: девять ракурсов через 22,5 градуса, от лица (v0) через правый бок (v4) до спины (v8). Левую половину круга игра
# получает отражением — всего шестнадцать направлений.
TURNS = ["v%d" % i for i in range(9)]
for i, turn_name in enumerate(TURNS):
    VIEWS[turn_name] = (math.radians(-90 + 22.5 * i), 0.40, 300, 2.1, -0.24, 1.94)


# ---------------------------------------------------------------- Клерк


def sneaker(f, foot, pitch, yaw, upper, sole, cap, lace, leg, size=1.0):
    """Высокий кед: верх, белый носок, шнурки, резиновый борт с полоской и карамельная подошва с рубчиком.

    foot — щиколотка, leg — куда уходит голень: голенище идёт за ней и не протыкает штанину.
    """
    k = size
    a = place(foot, pitch=pitch, yaw=yaw)
    f.tube([foot + leg * 0.045 * k, foot, a @ V((-0.010, 0, -0.03 * k))], (0.056 * k, 0.058 * k, 0.060 * k), upper)
    f.tube([a @ V((-0.036 * k, 0, -0.040 * k)), a @ V((0.06 * k, 0, -0.040 * k)), a @ V((0.150 * k, 0, -0.046 * k))], (0.060 * k, 0.061 * k, 0.050 * k), upper, squash=0.82)
    f.ball(a, (0.164 * k, 0, -0.056 * k), (0.053 * k, 0.058 * k, 0.042 * k), cap, line=0.010)
    arc = [a @ V((0.152 * k, 0.0535 * k * math.sin(t), -0.050 * k + 0.0435 * k * math.cos(t))) for t in (-1.75, -1.2, -0.6, 0.0, 0.6, 1.2, 1.75)]
    f.tube(arc, (0.0042 * k,) * 7, f.stroke(), line=0, sides=8)
    base = a @ place((0.058 * k, 0, 0))
    grip = flat("Gum", "#d9822f", RUBBER)
    form = {"length": 0.162 * k, "width": 0.066 * k}
    f.outsole(base, [(-0.108 * k, -0.006 * k), (-0.106 * k, 0.0), (-0.098 * k, 0.001 * k)], grip, **form)
    f.outsole(base, [(-0.098 * k, 0.0), (-0.095 * k, 0.003 * k), (-0.079 * k, 0.003 * k), (-0.075 * k, 0.0)], sole, **form)
    f.outsole(base, [(-0.090 * k, 0.0045 * k), (-0.0845 * k, 0.0045 * k)], upper, line=0, **form)
    f.outsole(base, [(-0.0755 * k, 0.0010 * k), (-0.0725 * k, -0.002 * k)], f.stroke(), line=0, **form)
    for x, half in ((-0.120, 0.034), (-0.085, 0.040), (0.030, 0.046), (0.068, 0.050)):  # рубчик виден, когда нога отталкивается
        f.box(base, (x * k, 0, -0.1085 * k), (0.013 * k, half * 2 * k, 0.003 * k), flat("GumDark", "#9c4f1c", RUBBER), line=0, bevel=0)
    f.tube([a @ V((0.050 * k, 0, 0.040 * k)), a @ V((0.064 * k, 0, 0.012 * k)), a @ V((0.096 * k, 0, -0.012 * k))], (0.026 * k, 0.028 * k, 0.024 * k), cap, squash=0.4, up=(1, 0, 0.6), line=0.008)
    for i in range(3):
        x, z = 0.066 + i * 0.021, 0.020 - i * 0.018
        f.tube([a @ V((x * k, -0.034 * k, (z - 0.010) * k)), a @ V(((x + 0.012) * k, 0, z * k)), a @ V((x * k, 0.034 * k, (z - 0.010) * k))], (0.006 * k, 0.0075 * k, 0.006 * k), lace, line=0.004, sides=8)


def clerk(f, run, phase, blink, act=None, move=None):
    """Лео из проката: длинный, нескладный, рыжие вихры торчат во все стороны, форменная куртка велика.

    В стойке крутит кассету на пальце, вес на одной ноге, другая рука в кармане. Бежит размашисто, куртку раздувает.
    act — кадр сценки для экрана выбора (leo_act.py): поза, лицо, кассета и плёнка берутся оттуда.
    move — (что делает в бою, кадр, вид): бросок или испуг поверх стойки или бега; руки, которые не заняты, живут по-старому.
    """
    skin, blush = flat("LeoSkin", "#ffcfa3", SKIN), flat("LeoBlush", "#ff9d7d")
    hair, under = flat("LeoHair", "#ff7a1c", HAIR), flat("LeoUnder", "#c2440e", HAIR)
    jacket, sleeve, rib = flat("LeoJacket", "#0fae9f", SATIN), flat("LeoSleeve", "#fff0cf", COTTON), flat("LeoRib", "#ff2e88", RIB)
    shirt, pants, cloth = flat("LeoShirt", "#fff8ea", COTTON), flat("LeoPants", "#4a3d86", DENIM), flat("LeoHood", "#ffd23a", COTTON)
    shoe, white, dark = flat("LeoShoe", "#ff4a5a", CANVAS), flat("White", "#ffffff", RUBBER), flat("Dark", "#1c1236", RUBBER)
    s, c = math.sin(phase), math.cos(phase)
    share = phase / (2 * math.pi)
    thigh, shin = 0.335, 0.335
    if run:
        feet = []
        for side, shift in ((1, 0.0), (-1, 0.5)):
            x, z, pitch = running_foot(share + shift, 0.30, 0.24)
            feet.append((side, V((x - 0.02, side * 0.055, 0.125 + z)), pitch, 0.0))
        bounce = 0.035 * math.cos(2 * phase - 0.9)
        H = place((0, 0, 0.735 + bounce), pitch=0.16, roll=0.05 * c, yaw=0.22 * c)
        C = H @ place((0.02, 0, 0.30), pitch=0.16, roll=-0.06 * c, yaw=-0.42 * c)
        D = C @ place((0.055, 0, 0.225), pitch=-0.20 + 0.03 * math.sin(2 * phase), yaw=0.20 * c)
        wind = 1.0
    else:
        feet = [(-1, V((-0.035, -0.075, 0.125)), 0.0, -0.10), (1, V((0.175, 0.135, 0.125)), 0.0, 0.45)]
        H = place((-0.015, -0.035, 0.772), pitch=-0.05, roll=0.11, yaw=0.08)
        C = H @ place((-0.012, 0.006, 0.30 + 0.004 * s), pitch=0.02 + 0.015 * s, roll=-0.17 + 0.012 * s, yaw=-0.12)
        D = C @ place((0.05, 0.0, 0.232), pitch=0.10 + 0.02 * c, roll=0.14 + 0.03 * s, yaw=-0.06)
        wind = 0.0
    shrug = 0.0
    if move:
        act = leo_act.moved(*move, H, C, D, feet)
    if act:
        H, C, D, feet, shrug = act["H"], act["C"], act["D"], act["feet"], act["shrug"]

    # Ноги: широкие штаны гармошкой ложатся на кеды.
    for side, foot, pitch, yaw in feet:
        hip = H @ V((0.0, side * 0.072, -0.01))
        aim = act["knees"] + V((0, side * 0.25, 0)) if act and "knees" in act else H.to_3x3() @ V((1, side * 0.22, 0.05))
        knee, ankle = bent(hip, foot, thigh, shin, aim)
        sneaker(f, ankle, pitch, yaw, shoe, white, white, white, (knee - ankle).normalized(), 1.12)
        low = ankle.lerp(knee, 0.10)
        f.tube([hip, hip.lerp(knee, 0.55), knee, knee.lerp(low, 0.55), low], (0.092, 0.083, 0.072, 0.084, 0.098), pants)
        f.tube([ankle.lerp(knee, 0.30), ankle.lerp(knee, 0.20)], (0.092, 0.100), pants, line=0.010)
        front = (knee - (hip + ankle) / 2)
        front = front.normalized() if front.length > 0.01 else V((1, 0, 0))
        out = V((0, side, 0))
        f.crease([knee + front * 0.070 + out * 0.03, knee + front * 0.078 - V((0, 0, 0.012)), knee + front * 0.068 - out * 0.035], 0.006)
        f.crease([knee - front * 0.066 + out * 0.03 + V((0, 0, 0.02)), knee - front * 0.076, knee - front * 0.060 - out * 0.03], 0.006)
        if side > 0:  # заплатка на колене
            along = (hip - knee).normalized()
            flat_side = (front - along * front.dot(along)).normalized()
            turn = mathutils.Matrix((flat_side, along.cross(flat_side), along)).transposed().to_4x4()
            spot = mathutils.Matrix.Translation(knee + along * 0.070 + flat_side * 0.074) @ turn @ mathutils.Matrix.Rotation(0.12, 4, "Y")
            f.box(spot, (0, 0, 0), (0.030, 0.084, 0.088), cloth, line=0.007, bevel=0.010)
            for y in (-0.018, 0.018):  # стежки крестиком
                f.crease([spot @ V((0.016, y, -0.018)), spot @ V((0.0165, 0, 0)), spot @ V((0.016, -y, 0.018))], 0.004)
        pocket = hip.lerp(knee, 0.62) + out * 0.073
        f.box(place(pocket), (0, 0, 0), (0.095, 0.028, 0.115), pants, turn=(0, math.atan2(knee.x - hip.x, hip.z - knee.z) * -1, 0), line=0.009, bevel=0.01)

    # Футболка видна в распахнутой куртке, куртка держится на резинке у пояса.
    f.loft([(H, 0, 0, -0.045, 0.108, 0.128), (H, 0, 0, 0.03, 0.104, 0.124)], pants)
    f.loft([
        (H, 0.0, 0, 0.005, 0.110, 0.132), (H, 0.0, 0, 0.10, 0.108, 0.130), (C, 0.0, 0, -0.06, 0.112, 0.140), (C, 0.0, 0, 0.06, 0.105, 0.145),
        (C, 0.0, 0, 0.145, 0.060, 0.080),
    ], shirt)
    puff = 0.016 * wind
    for side in (1, -1):  # две полы
        f.loft([
            (H, -0.012 - puff, side * 0.078, 0.022, 0.118, 0.092, 2.4), (H, -0.016 - puff * 2, side * 0.086, 0.085, 0.132 + puff, 0.104, 2.4),
            (C, -0.012 - puff, side * 0.086, -0.05, 0.130, 0.104, 2.4), (C, -0.006, side * 0.082, 0.07, 0.112, 0.100, 2.3), (C, -0.004, side * 0.062, 0.135, 0.070, 0.070),
        ], jacket)
        f.loft([(H, -0.010 - puff, side * 0.078, z, 0.121, 0.094, 2.4) for z in (-0.018, 0.028)], rib)
        f.loft([(H, -0.010 - puff, side * 0.078, z, 0.124, 0.097, 2.4) for z in (0.0, 0.010)], white, line=0)
        f.crease([C @ V((0.108, side * 0.12, 0.01)), C @ V((0.113, side * 0.075, -0.035)), H @ V((0.106, side * 0.085, 0.10))], 0.006)
    # Ворот капюшона и буква клуба на груди.
    f.tube([C @ V((0.075, 0.066, 0.100)), C @ V((0.0, 0.108, 0.150)), C @ V((-0.105, 0.0, 0.135)), C @ V((0.0, -0.108, 0.150)), C @ V((0.075, -0.066, 0.100))], (0.024, 0.042, 0.064, 0.042, 0.024), cloth, squash=0.85)
    for side in (1, -1):
        f.tube([C @ V((0.098, side * 0.050, 0.095)), C @ V((0.120, side * 0.046, 0.03)), C @ V((0.122, side * 0.050, -0.035 + 0.02 * s * wind))], (0.0055, 0.0055, 0.009), white, line=0.0035, sides=8)
    badge = C @ place((0.108, 0.112, 0.035), yaw=0.42, pitch=-0.08)
    for wide, colour in ((0.0, white), (-0.012, rib)):  # буква «Э»: белая подложка и розовый верх
        deep = 0.012 if wide == 0.0 else 0.022
        for at, size in (((0, -0.022, 0), (deep, 0.026, 0.086)), ((0, 0.004, 0.032), (deep, 0.056, 0.026)), ((0, 0.004, 0.0), (deep, 0.046, 0.025)), ((0, 0.004, -0.032), (deep, 0.056, 0.026))):
            f.box(badge, at, (size[0], size[1] + wide, size[2] + wide), colour, line=0, bevel=0.0)

    shell, plastic = flat("LeoTape", "#ffd23a", RUBBER), flat("LeoPlastic", "#ff2e88", RUBBER)
    # Руки.
    for side in (1, -1):
        shoulder = C @ V((-0.005, side * 0.150, 0.095 + shrug))
        doing = act["hands"].get(side) if act else None
        if doing:
            (elbow, wrist), facing, back = doing["arm"], doing["facing"], doing["back"]
        elif run:
            swing = -math.cos(phase) * side * 1.0
            fold = 1.45 + 0.25 * swing
            T = C.to_3x3()
            elbow = shoulder + T @ V((math.sin(swing - 0.25) * 0.215, side * 0.085, -math.cos(swing - 0.25) * 0.205))
            ahead = T @ V((math.sin(swing - 0.25 + fold), -side * 0.22, -math.cos(swing - 0.25 + fold)))
            wrist = elbow + ahead.normalized() * 0.20
            facing, back = ahead, T @ V((0.1, side, 0.3))
        elif side > 0:
            elbow, wrist = bent(shoulder, C @ V((0.235, 0.215, 0.135 + 0.008 * s)), 0.225, 0.205, C.to_3x3() @ V((0.1, 0.55, -1)))
            facing, back = V((0.12, 0.05, 1.0)), V((0.75, 0.75, 0))
        else:
            elbow, wrist = bent(shoulder, H @ V((0.060, -0.150, -0.005)), 0.225, 0.205, C.to_3x3() @ V((-0.9, -0.9, 0.1)))
            facing, back = V((0.35, 0.1, -1.0)), V((0, -1, 0))
        way = (wrist - elbow).normalized()
        f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.6), wrist - way * 0.02], (0.064, 0.058, 0.052, 0.063, 0.054), sleeve)
        f.tube([wrist - way * 0.030, wrist + way * 0.008], (0.050, 0.047), rib, line=0.011)
        inner = (elbow - (shoulder + wrist) / 2)
        inner = inner.normalized() if inner.length > 0.005 else V((-1, 0, 0))
        for lift, wide in ((0.0, 0.020), (0.030, 0.014)):  # гармошка на сгибе локтя
            spot = elbow.lerp(wrist, lift * 6)
            f.crease([spot - inner * 0.048 + V((0, wide, 0.010)), spot - inner * 0.058, spot - inner * 0.044 - V((0, wide, 0.012))], 0.007)
        f.crease([shoulder.lerp(elbow, 0.22) + V((0.055, 0, 0.0)), shoulder.lerp(elbow, 0.40) + V((0.050, side * 0.02, 0.0)), shoulder.lerp(elbow, 0.52) + V((0.030, side * 0.03, 0))], 0.006)
        if doing["hidden"] if doing else not run and side < 0:
            f.tube([wrist, wrist + V((0.01, 0.005, -0.045))], (0.040, 0.034), skin, line=0.011)  # кисть ушла в карман
            f.crease([H @ V((0.092, -0.105, 0.012)), H @ V((0.075, -0.142, -0.012)), H @ V((0.030, -0.152, -0.028))], 0.008)
        elif doing:
            f.hand(wrist + way * 0.012, facing, back, skin, size=1.12, left=(side > 0) != doing.get("swap", False), thumb=doing["thumb"], fingers=doing["fingers"], spread=0.22, fans=doing.get("fans"))
        elif not run:
            hand = f.hand(wrist + way * 0.012, facing, back, skin, size=1.12, left=True, thumb=0.9, fingers=((0.0, 0.05), (1.5, 1.5), (1.6, 1.5), (1.6, 1.5)))
            tip = hand @ V((0.168, 0.040, 0.0))
            spin = place(tip + V((0, 0, 0.055 + 0.006 * math.sin(phase * 2))), yaw=phase, roll=0.16)
            tape(f, spin, shell, dark, white, plastic)
        else:
            f.hand(wrist + way * 0.010, facing, back, skin, curl=(1.15, 1.25), size=1.05, left=side > 0, thumb=0.25)

    if act and "stage" in act:
        act["props"] = set(f.root.children)
        act["stage"](f)
        act["props"] = set(f.root.children) - act["props"]  # остаётся на месте, когда герой ходит по сцене
    if act:
        if act["tape"]:
            tape(f, act["tape"], shell, dark, white, plastic)
        if act["ribbon"]:
            f.tube(act["ribbon"], (0.0205, 0.0205), flat("LeoRibbon", "#a8431f", SATIN), line=0.006, squash=0.16, up=(0.9, -0.44, 0.2), sides=12, per=3, twist=0.9)
        for i, (y, z, long) in enumerate(((0.24, 0.27, 0.09), (0.36, 0.17, 0.08), (0.10, 0.34, 0.08))) if act["alarm"] else ():
            way = V((0.0, y, z)).normalized()
            f.tube([D @ (V((0.05, y, z)) + way * 0.09), D @ (V((0.05, y, z)) + way * (0.09 + long))], (0.013, 0.007), shell, line=0.009, sides=10)
    leo_head(f, D, run, phase, blink, skin, blush, hair, under, plastic, white, dark, act)


def tape(f, frame, shell, dark, white, accent):
    """Кассета: корпус, наклейка, окошко с двумя катушками."""
    if montage.worn:
        return montage.swap(f, montage.rewind, frame)
    f.box(frame, (0, 0, 0), (0.036, 0.205, 0.130), shell, line=0.013, bevel=0.012)
    for side in (1, -1):
        f.box(frame, (side * 0.019, 0, 0.018), (0.006, 0.170, 0.070), white, line=0, bevel=0)
        f.box(frame, (side * 0.0215, 0, 0.040), (0.006, 0.170, 0.016), accent, line=0, bevel=0)
        f.box(frame, (side * 0.0225, 0, 0.006), (0.006, 0.104, 0.030), dark, line=0, bevel=0)
        for y in (-0.034, 0.034):
            f.disc(frame, (side * 0.0245, y, 0.006), 0.0125, 0.006, white, line=0, sides=14)


def leo_mouth(f, D, kind, white):
    """Рот по настроению; smirk — всегдашняя кривая ухмылка."""
    ink = f.stroke()
    if kind == "oh":
        f.ball(D, (0.124, 0.004, -0.106), (0.016, 0.022, 0.027), ink, line=0, detail=20)
        f.ball(D, (0.134, 0.004, -0.119), (0.008, 0.013, 0.010), flat("Tongue", "#ff5a6e"), line=0, detail=14)
    elif kind in ("yikes", "grin"):
        up = 0.016 if kind == "grin" else -0.008  # уголки вверх или вниз
        rim = [D @ V((0.118 - abs(y) * 0.45, y, -0.108 + up * (abs(y) / 0.05) ** 2)) for y in (-0.050, -0.025, 0.0, 0.025, 0.050)]
        f.tube(rim, (0.009, 0.0165, 0.0175, 0.0165, 0.009), white, line=0.0065, sides=14)
        ahead = D.to_3x3() @ V((0.0185, 0, 0))
        f.tube([q + ahead for q in rim], (0.0015, 0.0022, 0.0022, 0.0022, 0.0015), ink, line=0, sides=6)
    elif kind == "cheese":  # во все зубы и набок
        rim = [D @ V((0.139 - abs(y) * 0.42, y, -0.097 + 0.026 * (y / 0.06) ** 2 + 0.16 * y)) for y in (-0.062, -0.040, -0.015, 0.015, 0.040, 0.062)]
        f.tube(rim, (0.007, 0.021, 0.0255, 0.0265, 0.023, 0.008), white, line=0.0075, sides=16)
        ahead = D.to_3x3() @ V((0.026, 0, 0))
        f.tube([q + ahead * k for q, k in zip(rim, (0.4, 0.85, 1.0, 1.02, 0.9, 0.4))], (0.0014, 0.0022, 0.0024, 0.0024, 0.0022, 0.0014), ink, line=0, sides=6)
    elif kind in ("chew", "chew2"):  # набитые щёки ходят туда-сюда
        way = 1 if kind == "chew" else -1
        f.tube([D @ V((0.130, -0.022 + way * 0.006, -0.104)), D @ V((0.140, way * 0.006, -0.107 - way * 0.003)), D @ V((0.131, 0.022 + way * 0.006, -0.103))], (0.003, 0.0055, 0.003), ink, line=0, sides=8)
        for side in (1, -1):
            f.ball(D, (0.092, side * 0.082, -0.098), (0.040, 0.036 + 0.004 * way * side, 0.034), flat("LeoSkin", "#ffcfa3", SKIN), line=0)
    elif kind == "flat":  # неуверенная волна
        f.tube([D @ V((x, y, z)) for x, y, z in ((0.126, -0.032, -0.108), (0.136, -0.012, -0.100), (0.138, 0.008, -0.108), (0.128, 0.032, -0.100))], (0.003, 0.0050, 0.0050, 0.003), ink, line=0, sides=8)
    else:
        f.tube([D @ V((0.128, -0.030, -0.106)), D @ V((0.139, 0.006, -0.112)), D @ V((0.123, 0.046, -0.092))], (0.0025, 0.0055, 0.0030), ink, line=0, sides=8)
        if kind == "tongue":  # старается: кончик языка в углу рта
            f.ball(D, (0.128, 0.034, -0.103), (0.012, 0.013, 0.013), flat("Tongue", "#ff5a6e"), line=0.005, detail=14)


def leo_head(f, D, run, phase, blink, skin, blush, hair, under, rib, white, dark, act=None):
    s = math.sin(phase)
    mouth, lid_left, lid_right, brow_left, brow_right, worry, gaze, big = act["face"] if act else ("smirk", 0.16, 0.24, 0.018, 0.0, 0.0, (0.12, 0.05), 1.0)
    f.tube([D @ V((-0.03, 0, -0.20)), D @ V((0.0, 0, -0.08))], (0.047, 0.050), skin)
    # Голова: узкий подбородок, широкие скулы.
    f.loft([
        (D, 0.052, 0, -0.158, 0.034, 0.030), (D, 0.044, 0, -0.142, 0.068, 0.058), (D, 0.030, 0, -0.095, 0.112, 0.100), (D, 0.016, 0, -0.030, 0.140, 0.134),
        (D, 0.006, 0, 0.045, 0.150, 0.148), (D, -0.004, 0, 0.115, 0.138, 0.140), (D, -0.010, 0, 0.168, 0.092, 0.095), (D, -0.012, 0, 0.190, 0.040, 0.042),
    ], skin, sides=56)
    for side in (1, -1):
        f.ball(D, (-0.012, side * 0.150, -0.022), (0.030, 0.020, 0.043), skin, line=0.011, turn=(0, 0, side * 0.3))
        f.ball(D, (0.122, side * 0.088, -0.062), (0.010, 0.030, 0.016), blush, line=0, turn=(0, 0, side * 0.62))
        for k in range(3):  # веснушки
            f.ball(D, (0.146 - k * 0.008, side * (0.046 + k * 0.017), -0.050 + (k % 2) * 0.012), (0.004, 0.005, 0.005), flat("LeoFreckle", "#e07a48"), line=0, detail=8)
        lid = lid_left if side > 0 else lid_right
        f.eye(D, (0.128, side * 0.066, 0.004), side * 0.42, 0.037 * big, 0.050 * big, look=(-0.15 * side + gaze[0], gaze[1]), lid=min(lid, 0.6), blink=blink or lid > 0.9, lid_color=skin)
        lift = brow_left if side > 0 else brow_right
        inner, outer = 0.022 * max(worry, 0) - 0.012 * max(-worry, 0), -0.020 * max(worry, 0)  # домиком — внутренние концы вверх
        f.tube([D @ V((0.150, side * 0.030, 0.066 + lift + inner)), D @ V((0.146, side * 0.066, 0.088 + lift)), D @ V((0.112, side * 0.108, 0.074 + lift * 0.6 + outer))], (0.010, 0.014, 0.004), flat("LeoBrow", "#a8380c"), line=0, squash=0.6)
    f.ball(D, (0.148, 0, -0.040), (0.034, 0.020, 0.022), skin, line=0, turn=(0, 0.35, 0))  # нос: только нижний штрих
    f.tube([D @ V((0.160, -0.018, -0.052)), D @ V((0.181, 0.0, -0.058)), D @ V((0.162, 0.018, -0.052))], (0.0025, 0.0055, 0.0025), flat("LeoNose", "#d9744a"), line=0, sides=8)
    leo_mouth(f, D, mouth, white)
    if act and act["sweat"] is not None:  # капля пота ползёт по виску
        z = 0.075 - 0.075 * act["sweat"]
        f.tube([D @ V((0.075, -0.150, z + 0.045)), D @ V((0.080, -0.158, z + 0.012)), D @ V((0.082, -0.160, z))], (0.002, 0.012, 0.016), flat("Sweat", "#9ff2ff", RUBBER), line=0.007, sides=14)

    if act and act.get("plaster"):
        strip = D @ place((0.171, 0.002, -0.022), roll=0.30, pitch=-0.12)
        f.box(strip, (0, 0, 0), (0.012, 0.092, 0.027), flat("Plaster", "#ffe3b0", COTTON), line=0.005, bevel=0.005)
        f.box(strip, (0.005, 0, 0), (0.008, 0.032, 0.027), flat("PlasterPad", "#ffc98a", COTTON), line=0, bevel=0)
        for y in (-0.034, -0.026, 0.026, 0.034):
            f.ball(strip, (0.007, y, 0.004 if int(abs(y) * 1000) == 26 else -0.005), (0.002, 0.0022, 0.0022), f.stroke(), line=0, detail=8)

    # Выбритые виски и вихры: каждый — отдельная прядь с острым концом.
    f.loft([
        (D, -0.034, 0, -0.050, 0.118, 0.142), (D, -0.030, 0, 0.030, 0.132, 0.157), (D, -0.020, 0, 0.110, 0.138, 0.151), (D, -0.016, 0, 0.170, 0.098, 0.104),
        (D, -0.014, 0, 0.196, 0.040, 0.042),
    ], under)
    drag = -0.10 if run else 0.0
    flick = 0.022 * math.sin(phase * 2 + 0.6) if run else 0.007 * s
    flick += act["hair"] * 1.6 if act else 0.0
    locks = [  # корень x, y, z; куда растёт; длина; толщина; завиток
        # чёлка ложится набок, а не торчит вперёд
        (0.098, -0.070, 0.120, (0.16, 0.95, 0.34), 0.200, 0.044, (0.0, 0.5, -0.75)), (0.100, -0.030, 0.135, (0.14, 0.90, 0.52), 0.175, 0.044, (0.1, 0.6, -0.5)),
        (0.090, -0.050, 0.140, (0.22, -0.75, 0.75), 0.165, 0.046, (0.1, -0.7, -0.2)), (0.080, 0.030, 0.150, (0.30, 0.45, 1.00), 0.185, 0.050, (0.1, 0.7, 0.0)),
        (0.070, -0.090, 0.095, (0.25, -0.95, 0.20), 0.120, 0.040, (0.0, -0.4, -0.8)), (0.040, 0.085, 0.130, (0.25, 0.85, 0.80), 0.170, 0.050, (0.3, 0.3, -0.4)),
        (0.020, 0.030, 0.165, (0.35, 0.35, 1.00), 0.205, 0.058, (0.45, 0.2, -0.2)), (0.010, -0.045, 0.165, (0.20, -0.50, 1.00), 0.195, 0.056, (0.4, -0.4, -0.2)),
        (-0.045, 0.070, 0.140, (-0.35, 0.80, 0.85), 0.165, 0.050, (-0.2, 0.5, -0.3)), (-0.045, -0.080, 0.135, (-0.30, -0.90, 0.75), 0.165, 0.050, (-0.2, -0.5, -0.3)),
        (-0.070, 0.0, 0.160, (-0.65, 0.05, 1.00), 0.200, 0.058, (-0.6, 0.1, -0.1)), (-0.110, 0.050, 0.100, (-1.00, 0.45, 0.45), 0.150, 0.048, (-0.3, 0.2, -0.6)),
        (-0.110, -0.050, 0.095, (-1.00, -0.45, 0.40), 0.150, 0.048, (-0.3, -0.2, -0.6)), (-0.125, 0.0, 0.040, (-1.00, 0.0, 0.05), 0.125, 0.046, (0.0, 0.0, -0.9)),
        (0.055, 0.0, 0.160, (0.65, 0.10, 1.00), 0.190, 0.055, (0.55, 0.15, -0.35)),
    ]
    for x, y, z, way, long, thick, twist in locks:
        way = V(way).normalized() + V((drag * 2.4, 0, flick))
        way.normalize()
        root = V((x, y, z)) - way * 0.03
        mid = root + way * long * 0.55
        tip = mid + (way * 0.55 + V(twist) * 0.45 + V((drag * 3, 0, flick * 2))).normalized() * long * 0.60
        f.tube([D @ root, D @ mid, D @ tip], (thick, thick * 0.92, 0.002), hair, squash=0.62, up=D.to_3x3() @ V((-way.z, 0.3, way.x)), sides=16)

    # Наушники: дуга поверх вихров, чашки с кольцом.
    arc = [D @ V((-0.012, math.cos(a) * 0.176, 0.012 + math.sin(a) * 0.232)) for a in [math.pi * i / 10 for i in range(11)]]
    f.tube(arc, (0.012, 0.015, 0.015, 0.012), dark, line=0.010, per=2)
    for side in (1, -1):
        cup = D @ place((-0.010, side * 0.176, -0.020), yaw=side * math.pi / 2)
        f.disc(cup, (0, 0, 0), 0.062, 0.044, dark, sides=36)
        f.disc(cup, (0.026, 0, 0), 0.054, 0.026, rib, sides=36)
        f.disc(cup, (0.041, 0, 0), 0.030, 0.008, white, line=0.006, sides=28)
        f.disc(cup, (0.047, 0, 0), 0.013, 0.006, rib, line=0, sides=20)


def flying_tape(f, *_):
    """Кассета Лео в полёте: та же, что у него в руках, лицом к камере и крупнее."""
    turn = place((0, 0, 0.95), yaw=-0.451) @ mathutils.Matrix.Scale(1.7, 4)
    tape(f, turn, flat("LeoTape", "#ffd23a", RUBBER), flat("Dark", "#1c1236", RUBBER), flat("White", "#ffffff", RUBBER), flat("LeoPlastic", "#ff2e88", RUBBER))


HEROES = {"clerk": clerk, "tape": flying_tape}


# ---------------------------------------------------------------- съёмка


ACTS = {"clerk": leo_act}
MEET = {"courier": courier, "guard": guard, "projectionist": projectionist}
OWN = {"courier": (courier, courier_act), "guard": (guard, guard_act), "projectionist": (projectionist, projectionist_act)}
PULLS = {"courier": courier_pull, "guard": guard_pull, "projectionist": projectionist_pull}
SHOW_VIEWS = {"projectionist": ((-1.12, 0.06, 800, 3.0, -0.18, 2.44), 0.36)}  # Кронид выше остальных и валится набок
PULL_VIEWS = {"guard": ((-1.12, 0.06, 800, 2.75, -0.42, 3.04), 0.42), "projectionist": ((-1.12, 0.06, 800, 3.05, -0.42, 2.70), 0.17)}  # свой кадр: Потапа утрамбовывают сверху, а Цензор приходит справа; Кронид высок и отходит вправо
TALLER = {"guard": 0.27, "projectionist": 0.46}
WIDER = {"courier": (2.5, 0.08), "guard": (2.4, 0.10), "projectionist": (2.7, 0.30)}  # в бою не помещаются бита, флажок, камера на плече: ширина кадра и запас сверху и снизу


def moving(hero, figure, act):
    """Герой, который ходит по сцене: сам он едет вместе с системой mover, а предметы из stage остаются на месте."""
    hero(figure, False, 0.0, False, act)
    mover = bpy.data.objects.new("Mover", None)
    figure.scene.collection.objects.link(mover)
    for part in [obj for obj in figure.root.children if obj not in act.get("props", ())]:
        part.parent = mover
    mover.parent = figure.root
    mover.matrix_basis = act["mover"]


def hold(f, p, item, build_hero):
    """Герой и предмет в его левой руке. item: пусто — предмета не видно, имя — виден только он, True — черновик, видно всё."""
    build_hero()
    if p.get("torch"):
        left_hand.mark(f, "glass", p["torch"] @ V((0.085 * p["torch_size"], 0, 0)))
    if p.get("palm"):
        left_hand.mark(f, "hand", p["palm"])
    body = set(f.scene.objects)
    if item and p["item"]:
        what = os.environ.get("ITEM", "camera") if item is True else item
        left_hand.ITEMS[what](f, p["item"], *([True] if what in left_hand.LONG and p.get("shown") else []))
    if item and item is not True:
        for part in body:
            part.is_holdout = True


def shoot(name, action, view, frame, count, folder, ink, rough=False):
    scene = kit.new_scene("Hero")
    for obj in list(bpy.data.objects):
        if obj.users == 0:
            bpy.data.objects.remove(obj)
    figure = Figure(scene, ink)
    phase = 2 * math.pi * frame / max(count, 1)
    action, _, item = action.partition("-")  # aim-camera — проход предмета: герой в нём только вырезает
    is_own = item == "own"  # проход своего оружия после монтажа: оно в правой руке, левой в нём нет
    montage.worn = is_own
    montage.drawn.clear()
    if name in OWN and action in left_hand.NAMES:
        body, acts = OWN[name]
        p = left_hand.pose(body, acts, name, action, left_sets.moment(action, frame), count)
        moving(lambda f, *_: hold(f, p, not is_own and (item or rough), lambda: body.build(f, p)), figure, p)
    elif name in OWN and action in ("show", "walk", "idle", "toss", "dash", "hurt"):  # фигура и движения в своих файлах
        body, acts = OWN[name]
        moving(lambda f, *_: body.build(f, _[-1]), figure, between_frames.pose(acts, name, action, frame, count))
    elif action == "movie":
        HEROES[name](figure, False, 0.0, False, leo_booth.pose(float(frame)))
    elif action == "jam" and frame == leo_jam.COUNT:
        leo_jam.empty(figure)
    elif action == "jam":
        moving(HEROES[name], figure, leo_jam.pose(float(frame)))
    elif action == "pull" and name in OWN:
        body, acts = OWN[name][0], PULLS[name]
        moving(lambda f, *_: body.build(f, _[-1]), figure, acts.hero(float(frame)))
        censor.build(figure, acts.cen(float(frame)))
    elif action == "arrive":
        build = OWN[name][0].build if name in OWN else lambda f, p: HEROES[name](f, False, 0.0, False, p)
        if frame < arrival.FREE:
            moving(lambda f, *_: build(f, _[-1]), figure, arrival.hero(name, float(frame)))
        censor.build(figure, arrival.cen(float(frame)))
    elif action in ("pull", "hunt"):  # hunt — тот же Цензор без Лео: для остальных героев
        if action == "pull":
            moving(HEROES[name], figure, leo_pull.leo(float(frame)))
        censor.build(figure, leo_pull.cen(float(frame)))
    elif action == "photo" and name in OWN:
        OWN[name][0].build(figure, OWN[name][0].badge())
    elif action == "meet":  # знакомство с героем: три стороны и лица
        look = MEET[name].portrait()
        if view == "near":
            look.update(MEET[name].FACES[frame])
        MEET[name].build(figure, look)
    elif action == "censor":
        look = censor.portrait()
        if view == "face":
            look["head"] = censor.FACES[frame]
        censor.build(figure, look)
    elif action == "photo":
        HEROES[name](figure, False, 0.0, False, ACTS[name].portrait())
    elif action == "show":
        act = ACTS[name].pose(float(frame))
        act["ribbon"] = ACTS[name].ribbon(frame)
        HEROES[name](figure, False, 0.0, False, act)
    else:
        run = action in ("walk", "dash", "snatch", "aimdash", "winddash", "throwdash", "hitwind", "hitdash")
        moment = left_sets.moment(action, frame) if action in left_hand.NAMES else frame
        move = (action, moment, view) if name in ACTS and action in ACTS[name].MOVES else None
        blink = action == "idle" and int(frame) == count - 2
        if action in left_hand.NAMES:
            hold(figure, leo_act.LAST, not is_own and (item or rough), lambda: HEROES[name](figure, run, phase if run else 0.0, blink, None, move))
        else:
            HEROES[name](figure, run, phase if run or not move else 0.0, blink, None, move)
    turn, height, density, wide, low, high = VIEWS[view]
    aside = ASIDE.get(view, 0.0)
    if view == "pull" and name in PULL_VIEWS:
        (turn, height, density, wide, low, high), aside = PULL_VIEWS[name]
    if view == "roll" and name in SHOW_VIEWS:
        (turn, height, density, wide, low, high), aside = SHOW_VIEWS[name]
    if view in ("near", "photo_low"):  # лица снимают у головы, а рост у героев разный
        low, high = low + TALLER.get(name, 0.0), high + TALLER.get(name, 0.0)
    if view == "menu" and name == "projectionist":  # бобина за спиной выше головы
        high += 0.24
    density = 200 if rough else density
    if name in WIDER and view in TURNS:
        wide, spare = WIDER[name]
        low, high = low - spare, high + spare
    if action in left_hand.NAMES:
        high += left_sets.BAT_ROOM if action.startswith("hit") or item in left_sets.BATS else left_sets.HEADROOM
        wide += left_sets.ELBOW_ROOM if action.startswith("hit") else 0.0
    figure.root.rotation_euler = (0, 0, turn)
    heading = V((0, -1, height)).normalized()
    turned = (-heading).to_track_quat("-Z", "Y")
    right, up = turned @ V((1, 0, 0)), turned @ V((0, 1, 0))
    if is_own:
        if not montage.drawn:  # оружия в руке нет: брошено или скрылось
            return
        for obj in scene.objects:
            obj.is_holdout = obj not in montage.drawn
    marks = [obj for obj in scene.objects if obj.name.startswith("Mark_") and not is_own]
    label = action + ("-" + item if item else "")
    if marks:
        scene.view_layers[0].update()
        with open(os.path.join(folder, "%s_%s_%s_%02d_marks.txt" % (name, label, view, frame)), "w", encoding="utf-8") as note:
            for obj in marks:
                spot = obj.matrix_world.translation
                note.write("%s %.1f %.1f\n" % (obj.name.split("_")[1].split(".")[0], spot.dot(right) * GAME_UNITS, -spot.dot(up) * GAME_UNITS))
    data = bpy.data.cameras.new("Cam")
    data.type = "ORTHO"
    data.sensor_fit = "HORIZONTAL"
    data.ortho_scale = wide
    cam = bpy.data.objects.new("Cam", data)
    scene.collection.objects.link(cam)
    cam.location = up * ((low + high) / 2) + heading * 20 + right * aside
    cam.rotation_euler = turned.to_euler()
    scene.camera = cam
    render = scene.render
    render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 0
    scene.cycles.transparent_max_bounces = 16
    scene.view_settings.view_transform = "Standard"
    render.film_transparent = True
    render.use_persistent_data = False
    render.resolution_x = round(wide * density)
    render.resolution_y = round((high - low) * density)
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGBA"
    if is_own:  # считается только место вокруг оружия: остальное всё равно пусто
        scene.view_layers[0].update()
        spots = [obj.matrix_world @ V(corner) - cam.location for obj in montage.drawn for corner in obj.bound_box]
        render.use_border = True
        for axis, size, side in ((right, wide, "x"), (up, high - low, "y")):
            reach = [spot.dot(axis) / size + 0.5 for spot in spots]
            setattr(render, "border_min_" + side, max(0.0, min(reach) - 0.06 / size))
            setattr(render, "border_max_" + side, min(1.0, max(reach) + 0.06 / size))
    for which, ending, samples in (("Paint", "ink", 8), ("Light", "lit", 4), ("Flow", "flow", 1))[: 1 if rough else 3]:
        show(which)
        if SHADOWS["far"] > 0:  # свет считается без обводки: её оболочка загораживала бы предмету всё небо
            for obj in scene.objects:
                if "Ink" in obj.modifiers:
                    obj.modifiers["Ink"].show_render = which != "Light"
        scene.cycles.samples = 3 if rough else samples
        scene.cycles.filter_width = 1.2 if which != "Flow" else 0.01  # карту течения нельзя смазывать на границах
        render.image_settings.color_depth = "16" if which == "Flow" else "8"
        scene.view_settings.view_transform = "Standard" if which == "Paint" else "Raw"
        render.filepath = os.path.join(folder, "%s_%s_%s_%02d_%s.png" % (name, label, view, frame, ending))
        bpy.ops.render.render(write_still=True, scene=scene.name)
    if is_own and not rough:  # силуэт вместе с героем: цветная кайма оружия на самого героя не ложится
        show("Paint")
        for obj in scene.objects:
            obj.is_holdout = False
        scene.cycles.samples, render.image_settings.color_depth = 2, "8"
        render.filepath = os.path.join(folder, "%s_%s_%s_%02d_body.png" % (name, label, view, frame))
        bpy.ops.render.render(write_still=True, scene=scene.name)


def lamps(name):
    """Куда в каждом кадре сценки светит фонарь героя: ui/hero_lamps.gd. Сам луч рисует игра — он прозрачный."""
    act = OWN[name][1]
    turn, height = VIEWS["roll"][:2]
    heading = V((0, -1, height)).normalized()
    turned = (-heading).to_track_quat("-Z", "Y")
    right, up = turned @ V((1, 0, 0)), turned @ V((0, 1, 0))
    spin = mathutils.Matrix.Rotation(turn, 4, "Z")

    def row_of(scene, moment):
        frame, light = scene.lamp(moment)
        mover = act.show(moment)["mover"] if scene is act else scene.body_of(moment)[0]
        frame = spin @ mover @ frame
        glass, way = frame @ V((0.182, 0, 0)), frame.to_3x3() @ V((1, 0, 0))
        return "\t\t[%s]" % ", ".join(str(round(v, 3)) for v in (glass.dot(right), -glass.dot(up), way.dot(right), -way.dot(up), way.dot(heading), light))

    scenes = {name: [row_of(act, t) for t in act.FRAMES], name + "_pull": [row_of(PULLS[name], float(t)) for t in range(PULLS[name].COUNT)]}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ui", "hero_lamps.gd")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "extends RefCounted\n## Фонари героев по кадрам сценок: выбор (hero_shows.gd) и портал (pull_cells.gd). Руками не правится, пишет\n## tools/blender/heroes.py -- ui guard lamp\n"
            "## Кадр: стекло от точки между ступнями (x, y в метрах, вниз — плюс), куда светит (x, y), насколько на зрителя, яркость.\n\n"
        )
        f.write("const LAMPS := {\n%s\n}\n" % ",\n".join('\t"%s":\n\t[\n%s\n\t]' % (key, ",\n".join(rows)) for key, rows in scenes.items()))


def glasses(name):
    """Где в бою стекло фонаря, по видам и кадрам: actors/hero_glass.gd. Луч игра начинает оттуда."""
    act = OWN[name][1]
    rows = []
    for action, count in act.GAME:
        if action not in ("toss", "dash", "hurt"):
            continue
        for view in TURNS:
            turn, height = VIEWS[view][:2]
            turned = V((0, 1, -height)).to_track_quat("-Z", "Y")
            right, up = turned @ V((1, 0, 0)), turned @ V((0, 1, 0))
            spots = []
            for i in range(count):
                p = act.act(action, i, count)
                glass = mathutils.Matrix.Rotation(turn, 4, "Z") @ p["mover"] @ p["torch"] @ V((0.085 * p["torch_size"], 0, 0))
                spots.append("[%.1f, %.1f]" % (glass.dot(right) * GAME_UNITS, -glass.dot(up) * GAME_UNITS))
            rows.append('\t\t"%s_%s": [%s]' % (action, view, ", ".join(spots)))
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "actors", "hero_glass.gd")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "extends RefCounted\n## Где у героя с фонарём стекло в каждом кадре боя: оттуда идёт луч (weapons/beam.gd). Руками не правится, пишет\n"
            "## tools/blender/heroes.py -- actors guard lamp. Место — от точки между ступнями, в единицах игры, вниз — плюс.\n\n"
        )
        f.write('const GLASS := {\n\t"%s":\n\t{\n%s\n\t}\n}\n' % (name, ",\n".join(rows)))


LEFT = {**left_sets.SHEETS, **left_sets.ITEMS, "leftdraft": left_sets.SHEETS["left"], "throwdraft": left_sets.SHEETS["throw"], "hitdraft": left_sets.SHEETS["hit"]}


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = os.path.abspath(args[0])
    os.makedirs(folder, exist_ok=True)
    if args[-1] == "lamp":
        lamps(args[1])
        glasses(args[1])
        return
    names = [args[1]] if len(args) > 1 and args[1] in {**HEROES, **MEET} else list(ACTS)
    part = args[-1] if args[-1] in ("game", "between", *LEFT, *left_sets.WORN, "menu", "menu2", "movie", "photo", "test", "rough", "draft", "sketch", "jam", "jamdraft", "censor", "censordraft", "pull", "pulldraft", "hunt", "arrive", "arrivedraft") else "all"
    share = [int(n) for n in args[-2].split("/")] if "/" in args[-2] else (0, 1)  # 0/3 — каждый третий кадр: сценку снимают вразбивку
    ink = outline_material()
    for name in names:
        if args[-1] in ("meet", "meetdraft"):
            jobs = [("meet", view, 0, 0) for view in ("menu", "side", "back")] + [("meet", "near", i, 0) for i in range(len(MEET[name].FACES))]
            for action, view, frame, count in jobs[share[0] :: share[1]]:
                shoot(name, action, view, frame, count, folder, ink, args[-1] == "meetdraft")
            continue
        if part in LEFT:  # левая рука: сам герой или предмет в ней
            tail = "-" + part if part in left_sets.ITEMS else ""
            jobs = [(action + tail, view, i, count) for action, i, count in left_sets.jobs(LEFT[part]) for view in TURNS]
            for action, view, frame, count in jobs[share[0] :: share[1]]:
                if os.path.exists(os.path.join(folder, "%s_%s_%s_%02d_ink.png" % (name, action, view, frame))):
                    continue  # снятое не переснимать
                shoot(name, action, view, frame, count, folder, ink, part.endswith("draft"))
            continue
        if part in left_sets.WORN:  # своё оружие после монтажа, отдельным слоем поверх готовых кадров
            fight = OWN[name][1].GAME if name in OWN else GAME
            if part == "own_fight":
                rows = [(action, i, count) for action, count in fight for i in range(count)]
            elif part == "own_between":
                rows = [(action, i, count) for action, count in fight for i in between_frames.moments(name, action, count)]
            else:
                rows = left_sets.jobs(left_sets.SHEETS[part[4:]])
            jobs = [(action + "-own", view, i, count) for action, i, count in rows for view in TURNS]
            for action, view, frame, count in jobs[share[0] :: share[1]]:
                if not os.path.exists(os.path.join(folder, "%s_%s_%s_%02d_body.png" % (name, action, view, frame))):
                    shoot(name, action, view, frame, count, folder, ink)
            continue
        if part == "between":  # промежуточные кадры боя, второй лист
            fight = OWN[name][1].GAME if name in OWN else GAME
            jobs = [(action, view, i, count) for action, count in fight for view in TURNS for i in between_frames.moments(name, action, count)]
            for action, view, frame, count in jobs[share[0] :: share[1]]:
                shoot(name, action, view, frame, count, folder, ink, os.environ.get("ROUGH") == "1")
            continue
        if part in ("arrive", "arrivedraft"):  # Цензор вышвыривает героя на уровень
            for frame in range(arrival.COUNT)[share[0] :: share[1]]:
                shoot(name, "arrive", "arrive", frame, 0, folder, ink, part == "arrivedraft")
            continue
        if name in OWN:
            jobs = [(action, view, i, count) for action, count in OWN[name][1].GAME for view in TURNS for i in range(count)] if part in ("game", "draft") else []
            jobs += [("photo", "photo_low", 0, 0)] if part == "photo" else []
            jobs += [("show", "roll", i, 0) for i in OWN[name][1].FRAMES] if part in ("menu", "rough") else []
            jobs += [("show", "roll", i, 0) for i in show_frames.REST[name]] if part == "menu2" else []
            jobs += [("pull", "pull", i, 0) for i in range(PULLS[name].COUNT)] if part in ("pull", "pulldraft") else []
            for action, view, frame, count in jobs[share[0] :: share[1]]:
                shoot(name, action, view, frame, count, folder, ink, part in ("rough", "draft", "pulldraft"))
            continue
        if name not in ACTS:  # предмет: один кадр
            shoot(name, "idle", "menu", 0, 1, folder, ink)
            continue
        jobs = []
        if part in ("game", "draft", "all"):
            fight = [(action, view, i, count) for action, count in GAME for view in TURNS for i in range(count)]
            jobs += fight[share[0] :: share[1]]
        if part in ("menu", "all"):
            jobs += [("show", "menu", i, ACTS[name].COUNT) for i in range(ACTS[name].COUNT)][share[0] :: share[1]]
        if part == "rough":  # быстрый прогон сценки: только тушь, мелко
            jobs = [("show", "menu", i, ACTS[name].COUNT) for i in range(ACTS[name].COUNT)]
        if part in ("movie", "sketch"):  # стартовый экран: Лео в кресле; sketch — черновик
            jobs = [("movie", "booth", i, leo_booth.COUNT) for i in range(leo_booth.COUNT)][share[0] :: share[1]]
        if part in ("jam", "jamdraft"):  # заело плёнку; последний кадр — пустое кресло
            jobs = [("jam", "jam", i, leo_jam.COUNT) for i in (*jam_frames.FRAMES, leo_jam.COUNT)][share[0] :: share[1]]
        if part in ("pull", "pulldraft", "hunt"):  # Цензор утаскивает героя в портал
            jobs = [("hunt" if part == "hunt" else "pull", "pull", i, leo_pull.COUNT) for i in range(leo_pull.COUNT)][share[0] :: share[1]]
        if part in ("censor", "censordraft"):  # знакомство с Цензором: три стороны и лица
            jobs = [("censor", view, 0, 0) for view in ("tall", "side", "back")] + [("censor", "face", i, 0) for i in range(len(censor.FACES))]
            jobs = jobs[share[0] :: share[1]]
        if part == "photo":
            jobs = [("photo", "photo", 0, 1)]
        if part == "test":
            jobs = [("show", "menu", 0, ACTS[name].COUNT), ("walk", "v2", 1, WALK), ("walk", "v2", 5, WALK), ("walk", "v6", 1, WALK)]
        for action, view, frame, count in jobs:
            shoot(name, action, view, frame, count, folder, ink, part in ("rough", "draft", "sketch", "jamdraft", "censordraft", "pulldraft"))


if __name__ == "__main__":  # covers.py берёт отсюда съёмку
    main()
