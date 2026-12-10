"""Движения Мясника в бою. act(action, i, count) — поза; дробный i — между кадрами.

walk — тяжёлая походка вразвалку: вес падает с ноги на ногу, пузо и фартук едут следом, тесак на плече;
raise — враг рядом: заносит тесак над головой и замирает; chop — рубит сверху и проваливается за ударом;
hurt — отшатнулся; fall — заваливается на спину и подпрыгивает от удара о землю.
"""

import math

import mathutils
from foe_kit import FIST, REACH, keyed
from hero_kit import V, place, running_foot

GAME = (("walk", 12), ("raise", 4), ("chop", 6), ("hurt", 3), ("fall", 8))
LOOSE = ((0.35, 0.55, 0.45), (0.30, 0.55, 0.45), (0.34, 0.60, 0.45), (0.45, 0.65, 0.50))  # пустая лапа висит
CLENCH = ((0.75, 0.95, 0.60), (0.75, 0.95, 0.60), (0.80, 0.95, 0.60), (0.85, 0.95, 0.60))
REST = {  # таз: место, кивок, крен, разворот; грудь; голова; правая рука от груди и угол тесака; левая рука; ноги
    "hip": (0.0, 0.0, 0.825), "hips": (0.05, 0.0, 0.0), "chest": (0.17, 0.0, 0.0), "neck": (-0.02, 0.0, 0.0),
    "right": (0.21, -0.53, -0.02), "blade": -0.50, "tilt": 0.26, "left": (0.20, 0.47, -0.27), "face": (0.65, -0.10, -0.60), "back": (0.55, 0.75, 0.45), "curl": LOOSE,
    "feet": ((0.10, 0.205, 0.0, 0.0), (-0.10, -0.205, 0.0, 0.0)), "wink": 0.0, "sway": (0.0, 0.0), "flop": (0.0, 0.0), "tip": 0.0, "lift": 0.0,
}


def made(**p):
    """Числа — в позу фигуры. tip — насколько тело завалилось назад, вокруг пяток; lift — отрыв от земли."""
    p = {**REST, **p}
    H = place(p["hip"], pitch=p["hips"][0], roll=p["hips"][1], yaw=p["hips"][2])
    C = H @ place((0.012, 0, 0.375), pitch=p["chest"][0], roll=p["chest"][1], yaw=p["chest"][2])
    D = C @ place((0.105, 0, 0.385), pitch=p["neck"][0], roll=p["neck"][1], yaw=p["neck"][2])
    turn = C.to_3x3()
    a = p["blade"]  # 0 — тесак стоит, плюс — валится вперёд
    up = turn @ V((math.sin(a), -p["tilt"], math.cos(a)))
    edge = turn @ V((math.cos(a), 0.0, -math.sin(a)))
    feet = [(side, V((x, y, 0.135 + z)), pitch, side * 0.32) for side, (x, y, z, pitch) in zip((1, -1), p["feet"])]
    hands = {
        -1: {"at": C @ V(p["right"]), "pole": turn @ V((-0.45, -0.85, -0.45)), "facing": edge, "back": edge.cross(up), "fingers": FIST, "thumb": "wrap", "spread": 0.0},
        1: {"at": C @ V(p["left"]), "pole": turn @ V((-0.6, 0.9, 0.0)), "facing": turn @ V(p["face"]), "back": turn @ V(p["back"]), "fingers": p["curl"], "spread": 0.16},
    }
    if p["tip"] or p["lift"]:
        heel = V((-0.12, 0, 0.0))
        slip = 0.95 * math.sin(p["tip"])  # ноги вылетают вперёд, а середина тела падает там же, где стояла
        fall = mathutils.Matrix.Translation(heel + V((slip, 0, p["lift"]))) @ mathutils.Matrix.Rotation(-p["tip"], 4, "Y") @ mathutils.Matrix.Translation(-heel)
        spin = fall.to_3x3()
        H, C, D = fall @ H, fall @ C, fall @ D
        feet = [(side, fall @ at, pitch - p["tip"], yaw) for side, at, pitch, yaw in feet]
        for hand in hands.values():
            hand.update({"at": fall @ hand["at"], **{name: spin @ hand[name] for name in ("pole", "facing", "back")}})
    return {"H": H, "C": C, "D": D, "feet": feet, "hands": hands, "cleaver": 1.10, "wink": p["wink"], "sway": p["sway"], "flop": p["flop"]}


def walk(k):
    a = math.tau * k
    s, c = math.sin(a - 0.35), math.cos(a)
    late = math.sin(a - 1.15)
    bob = math.cos(2 * a - 0.5)  # дважды за круг: проседает, когда вес упал на ногу
    feet = []
    for side, shift in ((1, 0.0), (-1, 0.5)):
        x, z, pitch = running_foot(k + shift, 0.250, 0.165, 0.56)
        feet.append((x, side * (0.195 + 0.45 * z), z, pitch * 0.75))
    return made(
        hip=(0.0, 0.062 * s, 0.812 - 0.024 * bob), hips=(0.07 + 0.02 * bob, -0.115 * s, -0.17 * c), chest=(0.20 + 0.035 * bob, -0.055 * late, 0.27 * c), neck=(-0.06 - 0.04 * bob, 0.13 * late, -0.10 * c),
        right=(0.21 + 0.035 * c, -0.53, -0.02 - 0.030 * bob), blade=-0.50 + 0.07 * bob, left=(0.12 - 0.21 * c, 0.48, -0.27 + 0.05 * abs(c)), face=(0.62 - 0.30 * c, -0.12, -0.70), back=(0.60, 0.75, 0.40), curl=CLENCH,
        feet=tuple(feet), sway=(-0.030 * bob, -0.050 * late), flop=(0.20 * bob - 0.05, 0.22 * late),
    )


WIDE = ((0.20, 0.215, 0.0, 0.0), (-0.16, -0.215, 0.0, 0.10))  # упор перед ударом
HIGH = {  # тесак над головой, тело выгнуто назад
    "hip": (-0.03, 0.0, 0.815), "hips": (-0.04, 0.02, -0.18), "chest": (-0.10, 0.04, -0.22), "neck": (0.12, -0.05, 0.20), "right": (-0.04, -0.41, 0.66), "blade": -1.15, "tilt": 0.10,
    "left": (0.46, 0.34, 0.06), "face": (0.60, 0.05, 0.75), "back": (-0.75, 0.40, 0.50), "curl": REACH, "feet": WIDE, "sway": (-0.05, 0.0), "flop": (-0.30, 0.0),
}
LOW = {  # тесак внизу, тело переломилось за ударом
    "hip": (0.10, 0.0, 0.770), "hips": (0.24, 0.0, 0.16), "chest": (0.42, -0.03, 0.30), "neck": (-0.34, 0.05, -0.22), "right": (0.61, -0.13, -0.08), "blade": 1.42, "tilt": 0.0,
    "left": (-0.10, 0.52, -0.20), "face": (0.10, 0.45, -0.85), "back": (0.10, 0.90, 0.40), "curl": CLENCH, "feet": WIDE, "sway": (0.09, 0.0), "flop": (0.50, 0.0),
}
RAISE = [
    (0.0, {"feet": WIDE, "hip": (0.02, 0.0, 0.800), "chest": (0.26, 0.0, 0.10), "right": (0.26, -0.50, -0.10), "blade": -0.30}),
    (1.0, {**HIGH, "right": (0.10, -0.54, 0.42), "blade": -0.75, "chest": (0.05, 0.03, -0.12)}),
    (2.0, {**HIGH, "right": (-0.07, -0.39, 0.68), "blade": -1.32, "chest": (-0.15, 0.05, -0.26)}),
    (3.0, HIGH),
]
CHOP = [
    (0.0, {**HIGH, "hip": (0.04, 0.0, 0.830), "right": (0.26, -0.36, 0.52), "blade": -0.25, "chest": (0.08, 0.0, 0.02), "flop": (-0.45, 0.0)}),
    (1.0, {**LOW, "right": (0.58, -0.20, 0.20), "blade": 0.75, "chest": (0.34, -0.02, 0.22), "flop": (-0.20, 0.0)}),
    (2.0, LOW),
    (3.0, {**LOW, "right": (0.60, -0.10, -0.16), "blade": 1.62, "hip": (0.11, 0.0, 0.755), "flop": (0.62, 0.0)}),
    (4.0, {**LOW, "right": (0.48, -0.30, -0.14), "blade": 0.95, "hip": (0.06, 0.0, 0.785), "chest": (0.30, 0.0, 0.16), "hips": (0.14, 0.0, 0.08), "flop": (0.10, 0.0), "sway": (0.0, 0.0)}),
    (5.0, {"feet": WIDE, "hip": (0.02, 0.0, 0.812), "right": (0.27, -0.46, -0.12), "blade": 0.05, "flop": (-0.12, 0.0)}),
]
OUCH = {
    "hip": (-0.09, 0.0, 0.800), "hips": (-0.16, 0.05, 0.12), "chest": (-0.20, 0.06, 0.24), "neck": (-0.24, 0.16, 0.12), "right": (0.10, -0.66, 0.12), "blade": -0.95, "left": (0.26, 0.60, 0.16), "face": (0.35, 0.55, 0.65), "back": (-0.70, 0.55, 0.20), "curl": REACH,
    "feet": ((0.14, 0.215, 0.035, -0.20), (-0.20, -0.215, 0.0, 0.10)), "wink": 0.75, "sway": (0.08, 0.02), "flop": (0.45, 0.20),
}
HURT = [(0.0, OUCH), (1.0, {**OUCH, "hip": (-0.12, 0.0, 0.790), "chest": (-0.12, 0.05, 0.18), "flop": (-0.30, 0.10), "wink": 0.9}), (2.0, {"hip": (-0.05, 0.0, 0.808), "chest": (0.08, 0.02, 0.06), "feet": ((0.12, 0.21, 0.0, 0.0), (-0.16, -0.21, 0.0, 0.0)), "flop": (-0.10, 0.0), "wink": 0.4})]
DOWN = {**OUCH, "wink": 1.0, "chest": (-0.10, 0.03, 0.0), "neck": (-0.10, 0.08, 0.0), "right": (0.02, -0.70, 0.40), "blade": -1.2, "left": (0.06, 0.68, 0.36), "hips": (-0.06, 0.0, 0.0), "hip": (-0.02, 0.0, 0.815)}
FALL = [
    (0.0, OUCH),
    (1.0, {**DOWN, "tip": 0.18, "feet": ((0.06, 0.21, 0.02, -0.25), (-0.06, -0.21, 0.0, -0.10))}),
    (2.0, {**DOWN, "tip": 0.52, "feet": ((0.10, 0.22, 0.10, -0.35), (0.0, -0.22, 0.04, -0.20)), "flop": (0.60, 0.1)}),
    (3.0, {**DOWN, "tip": 1.02, "feet": ((0.13, 0.21, 0.09, -0.40), (0.04, -0.21, 0.04, -0.30)), "flop": (0.70, 0.1)}),
    (4.0, {**DOWN, "tip": 1.50, "lift": 0.20, "feet": ((0.15, 0.21, 0.12, -0.45), (0.08, -0.21, 0.07, -0.35)), "flop": (-0.20, 0.0)}),
    (5.0, {**DOWN, "tip": 1.46, "lift": 0.30, "feet": ((0.12, 0.21, 0.08, -0.30), (0.06, -0.21, 0.04, -0.25)), "flop": (-0.60, 0.0)}),
    (6.0, {**DOWN, "tip": 1.52, "lift": 0.21, "feet": ((0.10, 0.24, 0.06, -0.15), (0.04, -0.24, 0.02, -0.10)), "flop": (0.10, 0.0)}),
    (7.0, {**DOWN, "tip": 1.53, "lift": 0.20, "feet": ((0.04, 0.24, 0.0, -0.05), (0.02, -0.24, 0.0, 0.0)), "flop": (0.0, 0.0)}),
]


def act(action, i, count):
    if action == "walk":
        return walk((i % count) / count)
    return keyed(made, REST, {"raise": RAISE, "chop": CHOP, "hurt": HURT, "fall": FALL}[action], float(i))
