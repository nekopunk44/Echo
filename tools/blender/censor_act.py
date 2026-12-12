"""Цензор в бою: ключевые позы. Пока черновик для обсуждения — каждая поза одна картинка.

    blender -b -P tools/blender/censor_act.py -- <папка> [rough]
Оси фигуры: X — куда смотрит, Y — влево от него, Z — вверх. Камера боя смотрит под тем же углом, что на героев.
"""

import math
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import censor  # noqa: E402
import heroes  # noqa: E402
from censor import CALM, CLAW, GRIP, OPEN, PINCH, frame_of  # noqa: E402
from hero_kit import V, place  # noqa: E402

heroes.VIEWS["boss"] = (math.radians(-55), 0.40, 520, 4.2, -0.75, 2.95)
FOOT = 0.115


def figure(hips, chest, neck, feet, left, right, shears, gap, twist=(0.05, -0.06, 0.04, 0.0, -0.05), eyes="cold", jaw=0.0, film=None, tails=0.05):
    """hips: (вперёд, вбок, вверх, кивок, крен, поворот); chest, neck: (кивок, крен, поворот); feet: левая и правая
    (вперёд, вбок, вверх, наклон, разворот); left, right: (место, куда пальцы, тыльная сторона, пальцы); shears — направление лезвий от правой кисти."""
    H = place(hips[:3], pitch=hips[3], roll=hips[4], yaw=hips[5])
    C = H @ place((-0.015, 0, 0.385), pitch=chest[0], roll=chest[1], yaw=chest[2])
    D = C @ place((0.035, 0, 0.255), pitch=neck[0], roll=neck[1], yaw=neck[2])
    p = {"H": H, "C": C, "D": D, "tails": tails, "hands": {}, "head": {**CALM, "twist": twist, "eyes": eyes, "jaw": jaw, "shed": 0.4}}
    p["feet"] = [(side, V((x, y, z)), pitch, yaw) for side, (x, y, z, pitch, yaw) in ((1, feet[0]), (-1, feet[1]))]
    for side, (at, facing, back, fingers) in ((1, left), (-1, right)):
        p["hands"][side] = {"at": V(at), "pole": V((-0.5, side * 0.9, -0.3)), "facing": V(facing).normalized(), "back": V(back).normalized(), "fingers": fingers, "thumb": 0.7}
    if shears:
        way = V(shears).normalized()
        p["scissors"] = (frame_of(V(right[0]) + way * 0.26, way, (0, 0, 1) if abs(way.z) < 0.8 else (1, 0, 0)), gap, 1.0)
    if film:
        p["film"] = [V(q) for q in film]
    return p


STAND = ((0.10, 0.16, FOOT, 0.0, 0.35), (-0.10, -0.16, FOOT, 0.0, -0.35))
POSES = {
    # Крадётся: ножницы волочит по полу, голова вперёд
    "stalk": lambda: figure((0.0, 0.0, 1.02, 0.10, 0.0, 0.0), (0.34, 0.0, 0.15), (0.05, 0.0, -0.1), ((0.34, 0.12, FOOT, 0.0, 0.1), (-0.34, -0.12, FOOT + 0.06, 0.5, -0.1)), ((0.42, 0.34, 1.12), (0.7, 0.1, -0.4), (0, 0.5, 0.8), CLAW), ((-0.22, -0.40, 0.86), (0.3, -0.4, -0.8), (0.2, -0.9, 0.2), GRIP), (-0.72, -0.20, -0.52), 0.05),
    # Прицеливается вдоль линии отреза
    "aim": lambda: figure((-0.08, 0.0, 0.92, 0.05, 0.0, -0.3), (0.20, 0.0, -0.45), (0.0, 0.10, 0.75), ((0.36, 0.20, FOOT, 0.0, 0.1), (-0.40, -0.16, FOOT, 0.0, -0.7)), ((0.62, 0.20, 1.42), (1.0, 0.0, 0.1), (0, 0.3, 1.0), OPEN), ((-0.20, -0.46, 1.38), (0.9, 0.0, 0.1), (0, -0.4, 0.9), GRIP), (1.0, 0.18, -0.04), 0.70, eyes="angry"),
    # Рывок с щелчком: распластался вперёд
    "lunge": lambda: figure((0.24, 0.0, 0.72, 0.62, 0.0, 0.1), (0.34, 0.0, 0.35), (-0.70, 0.0, -0.3), ((0.62, 0.16, FOOT, 0.0, 0.0), (-0.72, -0.10, FOOT + 0.05, 0.9, -0.1)), ((-0.20, 0.62, 1.20), (-0.6, 0.6, 0.4), (0, 0.3, 0.9), OPEN), ((0.92, -0.16, 0.94), (1.0, 0.0, 0.0), (0, -0.5, 0.8), GRIP), (1.0, 0.04, -0.06), 0.06, twist=(0.42, -0.34, 0.26, 0.0, -0.42), eyes="angry", jaw=0.40, tails=0.30),
    # Ножницы застряли в полу: открыт для ударов
    "stuck": lambda: figure((0.02, 0.0, 0.94, 0.42, 0.0, 0.0), (0.44, 0.10, 0.0), (0.20, 0.0, 0.25), ((0.30, 0.24, FOOT, 0.0, 0.3), (-0.22, -0.26, FOOT, 0.0, -0.4)), ((0.60, 0.06, 0.92), (0.4, -0.3, -0.8), (0.6, 0.7, 0.2), GRIP), ((0.62, -0.10, 0.98), (0.4, 0.3, -0.8), (0.6, -0.7, 0.2), GRIP), (0.30, 0.04, -0.95), 0.10, twist=(0.60, -0.50, 0.40, 0.0, -0.60), eyes="wide", jaw=0.30),
    # Хлещет плёнкой
    "whip": lambda: figure((0.02, 0.0, 0.98, 0.05, 0.0, 0.25), (0.12, 0.0, 0.50), (0.0, 0.0, -0.55), ((0.30, 0.18, FOOT, 0.0, 0.2), (-0.30, -0.16, FOOT, 0.2, -0.4)), ((0.60, 0.30, 1.62), (0.9, 0.0, 0.5), (-0.2, 0.7, 0.6), GRIP), ((-0.30, -0.40, 1.00), (0.0, -0.4, -0.9), (-0.3, -0.9, 0.1), GRIP), (-0.55, -0.25, -0.70), 0.05, eyes="glee", jaw=0.35, film=[(0.62, 0.30, 1.66), (0.95, 0.10, 2.10), (1.35, -0.20, 1.60), (1.70, -0.10, 0.80), (2.05, 0.10, 0.55), (2.30, 0.0, 0.85)]),
    # Вырезает кадр: рамка из пальцев и ножниц над головой
    "frame": lambda: figure((0.0, 0.0, 1.06, -0.12, 0.0, 0.0), (-0.16, 0.0, 0.0), (-0.20, 0.0, 0.0), STAND, ((0.18, 0.52, 1.98), (0.1, -0.5, 0.9), (-0.9, 0.2, 0.1), PINCH), ((0.18, -0.52, 1.92), (0.1, 0.4, 0.9), (-0.9, -0.2, 0.1), GRIP), (0.05, 0.75, 0.65), 0.55, twist=(0.0, -1.57, 1.57, 0.0, 1.57), eyes="glee", jaw=0.46),
}


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = os.path.abspath(args[0])
    os.makedirs(folder, exist_ok=True)
    ink = heroes.outline_material()
    for name, make in POSES.items():
        heroes.HEROES["boss_" + name] = lambda f, *_, make=make: censor.build(f, make())
        heroes.shoot("boss_" + name, "idle", "boss", 0, 1, folder, ink, "rough" in args)


if __name__ == "__main__":
    main()
