"""Движения Байкера в бою. act(action, i, count) — поза; дробный i — между кадрами.

walk — несётся: пригнулся к рулю, борода, волосы и вымпел летят назад, из труб дым; wait — газует на месте, мотоцикл трясётся и
подпрыгивает передним колесом; raise — встаёт на дыбы; chop — обрушивает переднее колесо; hurt — вильнул, очки съехали;
fall — мотоцикл ложится набок, ездок летит рядом и растягивается на спине, колёса ещё крутятся.
"""

import math

import mathutils
from foe_biker import REAR, sitting
from foe_kit import REACH, keyed
from hero_kit import V, place

GAME = (("walk", 8), ("wait", 8), ("raise", 4), ("chop", 6), ("hurt", 3), ("fall", 8))
LAP = 9 * math.pi / 4  # столько проходит колесо за круг движения: рисунок спиц совпадает, а глазу видно, что едет вперёд
SPREAD = ((0.12, 0.25, 0.20), (0.08, 0.22, 0.20), (0.10, 0.25, 0.20), (0.18, 0.30, 0.25))
REST = {  # мотоцикл: место, наклон (вверх носом — минус), крен; ездок: подался вперёд, повернул плечи, привстал; голова
    "at": (-0.06, 0.0, 0.0), "tilt": 0.0, "side": 0.0, "lean": 0.12, "twist": 0.0, "up": 0.0, "neck": (0.02, 0.0, 0.0), "steer": 0.0, "roll": 0.0, "wind": 0.15, "flap": 0.0, "howl": 0.3, "brow": 1.0, "slip": 0.0, "puffs": (), "whip": 0.0, "bent": 0.0, "off": None,
}


def made(**p):
    """Числа — в позу фигуры. off — ездок вылетел: (место на земле, завалился назад, отрыв от земли, руки, ноги) — см. thrown()."""
    p = {**REST, **p}
    pivot = V((REAR.x, 0, 0))
    B = mathutils.Matrix.Translation(V(p["at"])) @ mathutils.Matrix.Translation(pivot) @ mathutils.Matrix.Rotation(p["tilt"], 4, "Y") @ mathutils.Matrix.Translation(-pivot)
    if p["side"]:  # падает вокруг приставного колёсика
        edge = V((0, -0.39 if p["side"] > 0 else 0.39, 0))
        B = B @ mathutils.Matrix.Translation(edge) @ mathutils.Matrix.Rotation(p["side"], 4, "X") @ mathutils.Matrix.Translation(-edge)
    pose = {"B": B, **{name: p[name] for name in ("steer", "roll", "wind", "flap", "howl", "brow", "slip", "puffs", "whip", "bent")}}
    if p["off"]:
        return {**pose, **thrown(*p["off"], p["neck"])}
    H, C = sitting(B, p["lean"], p["twist"], -p["up"])
    return {**pose, "H": H, "C": C, "D": C @ place((0.040, 0, 0.270), pitch=p["neck"][0], roll=p["neck"][1], yaw=p["neck"][2])}


def thrown(spot, tip, lift, arms, legs, neck):
    """Ездок без мотоцикла: стоял бы в точке spot, но завалился на tip назад. arms и legs — где кисти (от груди) и щиколотки."""
    H = place((0.0, 0.0, 0.930))
    C = H @ place((0.010, 0, 0.330), pitch=0.06)
    D = C @ place((0.040, 0, 0.270), pitch=neck[0], roll=neck[1], yaw=neck[2])
    middle = V((0, 0, 0.930))
    fall = mathutils.Matrix.Translation(V((spot[0], spot[1], lift))) @ mathutils.Matrix.Rotation(-tip, 4, "Y") @ mathutils.Matrix.Translation(-middle)
    spin = fall.to_3x3()
    hands = {}
    for side, (x, y, z) in zip((1, -1), arms):
        out = V((0.25, side * 0.75, 0.60)).normalized()
        hands[side] = {"at": fall @ (C @ V((x, side * y, z))), "pole": spin @ V((-0.4, side * 0.9, -0.3)), "facing": spin @ out, "back": spin @ V((-0.9, side * 0.1, 0.3)), "fingers": SPREAD if side > 0 else REACH, "thumb": "open", "spread": 0.26}
    feet = [(side, fall @ V((x, side * y, z)), pitch - tip, side * 0.35) for side, (x, y, z, pitch) in zip((1, -1), legs)]
    return {"H": fall @ H, "C": fall @ C, "D": fall @ D, "hands": hands, "feet": feet, "is_off": True}


def smoke(k, count, rush):
    return tuple(((k * rush + n / count) % 1.0) for n in range(count))


def walk(k):
    a = math.tau * k
    jolt = math.sin(2 * a)
    return made(
        at=(-0.04, 0.012 * math.sin(a), 0.014 + 0.014 * jolt), tilt=-0.030 + 0.022 * math.sin(2 * a + 0.8), lean=0.62 + 0.03 * jolt, twist=0.05 * math.sin(a), up=0.012 - 0.018 * math.sin(2 * a - 0.9), neck=(-0.42 - 0.03 * jolt, 0.05 * math.sin(a), 0.0),
        steer=0.05 * math.sin(a + 0.5), roll=LAP * k, wind=1.0, flap=2 * k, howl=0.75 + 0.15 * jolt, puffs=smoke(k, 3, 1),
    )


def wait(k):
    """Дрожит от оборотов; в середине круга газует сильнее, и переднее колесо подскакивает."""
    a = math.tau * k
    kick = max(0.0, math.sin(math.tau * (k - 0.35) / 0.9)) if 0.35 < k < 0.8 else 0.0
    shake = 0.007 if round(k * 8) % 2 else -0.007
    return made(
        at=(-0.06, shake * 0.6, 0.004 + shake * 0.5), tilt=-0.17 * kick, lean=0.16 + 0.22 * kick, twist=-0.10 - 0.06 * kick, up=shake, neck=(0.02 - 0.20 * kick + 0.10 * math.sin(a), 0.10 * math.sin(a), 0.10 + 0.10 * kick),
        steer=0.16 * math.sin(a), wind=0.12 + 0.18 * kick, flap=k, howl=0.25 + 0.7 * kick, puffs=smoke(k, 2, 1),
    )


REAR_UP = {"at": (0.14, 0.0, 0.0), "tilt": -0.60, "whip": 0.85, "lean": 0.62, "neck": (0.10, 0.0, 0.0), "wind": 0.45, "flap": 0.3, "howl": 1.0, "roll": 1.2, "puffs": (0.25, 0.60)}
RAISE = [
    (0.0, {"tilt": 0.03, "lean": 0.50, "up": -0.03, "neck": (-0.20, 0.0, 0.0), "wind": 0.60, "howl": 0.4, "puffs": (0.10,)}),
    (1.0, {**REAR_UP, "at": (0.05, 0.0, 0.0), "tilt": -0.30, "whip": 0.30, "lean": 0.30, "neck": (0.02, 0.0, 0.0), "flap": 0.1, "roll": 0.6, "puffs": (0.05, 0.40)}),
    (2.0, {**REAR_UP, "tilt": -0.66, "whip": 0.70, "flap": 0.2}),
    (3.0, REAR_UP),
]
SLAM = {"at": (0.10, 0.0, 0.0), "tilt": 0.07, "whip": -0.10, "lean": 0.72, "up": 0.02, "neck": (-0.34, 0.0, 0.0), "wind": 0.10, "flap": 0.6, "howl": 1.0, "roll": 1.6, "puffs": (0.45, 0.80)}
CHOP = [
    (0.0, {**SLAM, "at": (0.12, 0.0, 0.0), "tilt": -0.32, "whip": -0.15, "lean": 0.62, "up": 0.07, "neck": (-0.12, 0.0, 0.0), "wind": 0.30, "flap": 0.4}),
    (1.0, {**SLAM, "tilt": 0.02, "up": 0.10, "puffs": (0.35, 0.70)}),
    (2.0, {**SLAM, "tilt": 0.11, "whip": 0.45, "up": -0.02}),
    (3.0, {**SLAM, "tilt": 0.03, "at": (0.07, 0.0, 0.0), "whip": 0.10, "up": -0.04, "lean": 0.60, "flap": 0.8, "puffs": (0.65,)}),
    (4.0, {"at": (0.0, 0.0, 0.0), "tilt": -0.06, "lean": 0.36, "neck": (-0.14, 0.0, 0.0), "flap": 0.9, "howl": 0.6, "roll": 1.8, "puffs": (0.85,)}),
    (5.0, {"at": (-0.03, 0.0, 0.0), "tilt": 0.01, "lean": 0.22, "neck": (-0.04, 0.0, 0.0), "roll": 1.9}),
]
OUCH = {"at": (-0.12, 0.05, 0.0), "tilt": -0.10, "side": 0.17, "lean": -0.22, "twist": 0.25, "up": 0.04, "neck": (-0.18, 0.22, 0.25), "steer": 0.42, "wind": 0.35, "flap": 0.4, "howl": 1.0, "brow": 0.0, "slip": 1.0}
HURT = [(0.0, OUCH), (1.0, {**OUCH, "at": (-0.15, 0.03, 0.0), "side": 0.11, "tilt": -0.03, "lean": -0.10, "neck": (0.12, 0.10, 0.10), "steer": -0.25, "flap": 0.6}), (2.0, {"at": (-0.09, 0.0, 0.0), "side": 0.03, "lean": 0.04, "neck": (0.04, 0.05, 0.05), "steer": 0.10, "slip": 0.5, "brow": 0.5, "howl": 0.6, "flap": 0.8})]
FLAIL = ((0.10, 0.60, 0.40), (0.16, 0.60, 0.34))
STAR = ((-0.02, 0.70, 0.34), (-0.02, 0.70, 0.20))
KICKS = ((0.42, 0.24, 0.42, -0.3), (0.30, 0.26, 0.26, -0.2))
FLOP = ((0.10, 0.26, 0.125, 0.0), (0.05, 0.28, 0.115, 0.0))
DOWN = {"brow": 0.0, "slip": 1.0, "howl": 1.0, "steer": 0.35}
FALL = [
    (0.0, {**OUCH, **DOWN, "at": (0.05, 0.16, 0.0), "side": 0.24}),
    (1.0, {**DOWN, "at": (0.13, 0.34, 0.0), "side": 0.55, "bent": 0.2, "tilt": 0.05, "roll": 0.5, "wind": 0.4, "flap": 0.2, "neck": (-0.10, 0.20, 0.0), "off": ((-0.06, -0.34, 0.0), 0.10, 1.06, FLAIL, KICKS)}),
    (2.0, {**DOWN, "at": (0.19, 0.48, 0.0), "side": 0.95, "bent": 0.6, "tilt": 0.04, "roll": 1.0, "wind": 0.6, "flap": 0.4, "neck": (-0.20, 0.10, 0.0), "off": ((-0.02, -0.52, 0.0), 0.48, 1.08, FLAIL, KICKS)}),
    (3.0, {**DOWN, "at": (0.25, 0.60, 0.0), "side": 1.32, "bent": 0.9, "tilt": 0.02, "roll": 1.5, "wind": 0.5, "flap": 0.7, "neck": (-0.25, 0.0, 0.0), "off": ((-0.02, -0.62, 0.0), 1.02, 0.74, STAR, KICKS)}),
    (4.0, {**DOWN, "at": (0.25, 0.62, 0.0), "side": 1.44, "bent": 1.0, "roll": 1.9, "wind": 0.1, "flap": 0.8, "neck": (0.18, 0.0, 0.0), "off": ((-0.06, -0.70, 0.0), 1.50, 0.215, STAR, ((0.50, 0.26, 0.40, -0.5), (0.40, 0.28, 0.30, -0.4)))}),
    (5.0, {**DOWN, "at": (0.25, 0.63, 0.02), "side": 1.36, "bent": 0.94, "roll": 2.2, "wind": 0.3, "flap": 0.9, "neck": (-0.10, 0.0, 0.0), "off": ((-0.07, -0.71, 0.0), 1.46, 0.330, STAR, ((0.46, 0.26, 0.40, -0.5), (0.36, 0.28, 0.26, -0.4)))}),
    (6.0, {**DOWN, "at": (0.25, 0.63, 0.0), "side": 1.43, "bent": 1.0, "roll": 2.45, "wind": 0.1, "flap": 1.0, "neck": (0.05, 0.15, 0.0), "off": ((-0.07, -0.72, 0.0), 1.52, 0.215, STAR, ((0.26, 0.26, 0.22, -0.2), (0.18, 0.28, 0.16, -0.1)))}),
    (7.0, {**DOWN, "at": (0.25, 0.63, 0.0), "side": 1.42, "bent": 1.0, "roll": 2.6, "wind": 0.05, "flap": 1.0, "neck": (0.02, 0.30, 0.0), "howl": 0.5, "off": ((-0.07, -0.72, 0.0), 1.53, 0.210, STAR, FLOP)}),
]


def act(action, i, count):
    if action in ("walk", "wait"):
        return {"walk": walk, "wait": wait}[action]((i % count) / count)
    return keyed(made, REST, {"raise": RAISE, "chop": CHOP, "hurt": HURT, "fall": FALL}[action], float(i))
