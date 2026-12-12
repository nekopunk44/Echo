"""Прибытие в фильм: на уровне открывается портал, из него вырастает Цензор с героем за шиворот, разглядывает его,
размахивается и вышвыривает. Герой кувырком летит вправо и приземляется, Цензор дважды щёлкает ножницами и уходит вниз.

Герой и Цензор снимаются вместе. Начало координат — середина портала, пол — z = 0; что ниже переднего края портала, прячет
tools/art/hero_sheets.py. Позы героев взяты из их сцен затягивания (LOOKS), здесь только общий ход: hero(name, t) и cen(name, t),
t в кадрах от 0 до COUNT, двенадцать в секунду. С кадра FREE героя рисует уже сама игра, на месте LANDS.
"""

import math

import courier_pull
import guard_pull
import leo_pull
import mathutils
import projectionist_pull
from censor import CALM, CLAW, frame_of
from censor import GRIP as HOLD
from censor import OPEN as PALM
from censor import PINCH as PICK
from courier import bag_frame
from hero_kit import V, place
from leo_act import between, numbers
from leo_pull import CAMERA, at
from projectionist import ANKLE

COUNT = 31
THROW = 17.0  # пальцы разжались
DOWN = 22.0  # коснулся пола
FREE = 25  # дальше героем управляет игрок
LANDS = (1.80, 0.30)  # вправо и к зрителю от портала, метров

HAND = [  # рука, которая держит героя: вправо, к зрителю, вверх
    (0, 0.10, -0.05, -1.60), (4, 0.22, -0.02, -0.55), (6.4, 0.54, 0.02, 1.98), (7.4, 0.60, 0.04, 2.20), (9, 0.62, 0.06, 1.98), (10.5, 0.62, 0.06, 2.06), (12.4, 0.62, 0.06, 2.00), (13.2, 0.60, 0.08, 2.06),
    (14.4, 0.26, 0.22, 1.72), (15.4, -0.22, 0.34, 1.62), (16.2, 0.48, 0.46, 1.86), (THROW, 1.14, 0.40, 2.08), (18.4, 1.20, 0.34, 1.80), (20, 0.78, 0.30, 1.34), (21.4, 0.60, 0.34, 1.52), (22.4, 0.66, 0.34, 1.42), (23.4, 0.60, 0.34, 1.52), (25, 0.72, 0.20, 1.10), (28, 0.62, 0.0, 0.9), (31, 0.3, 0.0, -1.6), (34, 0.3, 0.0, -1.8),
]
SHEARS = [
    (0, -0.60, -0.10, -1.80), (5, -0.64, -0.10, -0.80), (7.4, -0.80, 0.02, 0.86), (9, -0.80, 0.02, 0.74), (13, -0.80, 0.02, 0.76), (15.4, -0.74, 0.00, 0.60), (THROW, -0.86, 0.00, 1.00), (19, -0.76, 0.06, 0.80),
    (21, -0.40, 0.48, 0.98), (26, -0.40, 0.48, 1.00), (28, -0.56, 0.20, 0.96), (31, -0.50, 0.0, -1.60), (34, -0.50, 0.0, -1.80),
]
RISE = [  # как в leo_pull: вправо, к зрителю, вверх (таз), поворот, наклон; грудь: кивок, крен, разворот; голова: то же
    (0, -0.06, -0.10, -2.40, 0.30, 0.00, 0.10, 0.00, 0.00, 0.10, 0.00, 0.00), (4, -0.06, -0.10, -1.30, 0.30, 0.00, 0.10, 0.00, 0.10, 0.10, 0.00, 0.10), (6.8, -0.08, -0.10, 0.66, 0.30, -0.05, -0.04, 0.00, 0.15, -0.06, 0.00, 0.25), (8.6, -0.08, -0.10, 0.46, 0.30, 0.03, 0.12, 0.00, 0.20, 0.12, 0.00, 0.40),
    (10.4, -0.08, -0.10, 0.50, 0.32, 0.03, 0.10, 0.00, 0.22, 0.10, 0.16, 0.46), (12.2, -0.08, -0.10, 0.50, 0.32, 0.03, 0.10, 0.00, 0.22, 0.10, -0.12, 0.46), (13.2, -0.10, -0.10, 0.54, 0.25, -0.04, 0.00, 0.00, 0.10, -0.04, 0.00, 0.30), (15.4, -0.16, -0.06, 0.38, -0.05, 0.10, 0.24, -0.10, -0.55, 0.12, 0.00, 0.20),
    (THROW, 0.04, 0.00, 0.54, 0.45, 0.08, 0.14, 0.14, 0.50, 0.04, 0.00, 0.20), (18.4, 0.06, 0.02, 0.44, 0.50, 0.14, 0.26, 0.14, 0.50, 0.16, 0.06, 0.20), (20.6, -0.06, -0.08, 0.50, 0.25, -0.03, 0.02, 0.00, 0.10, -0.02, 0.00, 0.30), (22.5, -0.06, -0.08, 0.48, 0.22, 0.00, 0.06, 0.00, 0.05, 0.08, 0.10, 0.28), (25.5, -0.06, -0.08, 0.50, 0.22, 0.00, 0.04, 0.00, 0.05, 0.02, -0.06, 0.28),
    (27.4, -0.06, -0.08, 0.62, 0.22, -0.04, -0.02, 0.00, 0.00, -0.06, 0.00, 0.10), (31, -0.06, -0.08, -2.40, 0.22, 0.05, 0.10, 0.00, 0.00, 0.14, 0.00, 0.00), (34, -0.06, -0.08, -2.50, 0.22, 0.05, 0.10, 0.00, 0.00, 0.14, 0.00, 0.00),
]
STILL = (0.05, -0.06, 0.04, 0.0, -0.05)
MOOD = [
    (0, *STILL, 0.0), (9.2, *STILL, 0.0), (10.2, 0.05, -1.63, 0.04, 0.0, 1.52, 0.0), (13, 0.05, -1.63, 1.61, 0.0, 1.52, 0.0), (15.4, 0.40, -1.90, 1.86, 0.0, 1.12, 0.0), (16.4, 0.0, -1.57, 1.57, 0.0, 1.57, 0.46), (17.6, 0.0, -1.60, 1.60, 0.0, 1.52, 0.16), (18.6, 0.0, -1.54, 1.54, 0.0, 1.62, 0.46), (19.6, 0.0, -1.60, 1.60, 0.0, 1.52, 0.16),
    (20.6, 0.0, -1.57, 1.57, 0.0, 1.57, 0.40), (22, 0.05, -1.63, 1.61, 0.0, 1.52, 0.0), (34, 0.05, -1.63, 1.61, 0.0, 1.52, 0.0),
]
EYES = ((0, "wide"), (8.5, "cold"), (12.0, "bored"), (13.4, "angry"), (16.0, "glee"), (21.4, "bored"), (24.6, "shut"), (25.6, "cold"))
SNIP = [(0, 0.0), (6, 0.0), (8, 0.45), (13, 0.45), (15, 0.10), (17, 0.62), (20, 0.10), (21, 0.55), (21.9, 0.04), (22.9, 0.55), (23.8, 0.04), (34, 0.04)]


def scruff_of(body, spot):
    """Точка, за которую держат героя, в осях его корня."""
    return lambda t: body(t)[2] @ V(spot)


def handle(t):
    _, _, C, _, _, bag = courier_pull.body_of(t)
    return bag_frame(C, bag) @ V((-0.110, -0.200, 0.275))


LOOKS = {  # чьи позы: сцена; кадры, пока держат; кадр полёта; кадр приземления; за что держат; где середина тела; поворот
    "clerk": (leo_pull.leo, (18.0, 25.0), 29.6, 3.2, scruff_of(leo_pull.body_of, (-0.120, 0.0, 0.150)), 0.85, -0.08),
    "courier": (courier_pull.hero, (12.6, 18.6), 11.0, 3.0, handle, 0.80, 0.10),
    "guard": (guard_pull.hero, (8.6, 15.0), 6.4, 3.0, scruff_of(guard_pull.body_of, (-0.150, 0.0, 0.300)), 0.90, 0.0),
    "projectionist": (projectionist_pull.hero, (11.0, 12.6), 35.0, 2.6, lambda t: projectionist_pull.body_of(t)[3] @ V((-0.080, -0.060, 0.250)), 1.00, 0.0),
}


def screen_turn(angle):
    """Кувырок в плоскости экрана: плюс — по часовой."""
    return mathutils.Matrix.Rotation(angle, 4, at(0.0, -1.0, 0.0))


def seat(name, t, pose_time):
    """Корень героя, пока его держат: висит под рукой и раскачивается от её рывков."""
    _, _, _, _, scruff, _, yaw = LOOKS[name]
    hand, was = V(at(*numbers(HAND, t))), V(at(*numbers(HAND, max(0.0, t - 1.1))))
    side = at(1.0, 0.0, 0.0).normalized()
    swing = max(-1.1, min(1.1, -(hand - was).dot(side) * 1.5)) + 0.07 * math.sin(t * 1.5)
    turn = screen_turn(-swing if t < 13 else swing) @ place((0, 0, 0), yaw=yaw)
    return mathutils.Matrix.Translation(hand - turn.to_3x3() @ scruff(pose_time)) @ turn, swing


def hero(name, t):
    act, (first, last), fly, land, _, middle, yaw = LOOKS[name]
    if t <= THROW:
        when = first + (last - first) * (0.5 - 0.5 * math.cos(t * 0.62))  # сучит ногами туда и обратно
        p = act(when)
        root, _ = seat(name, t, when)
        hang = 1.0
    elif t < DOWN:
        k = (t - THROW) / (DOWN - THROW)
        p = act(fly)
        start, swing = seat(name, THROW, last)
        up = V((0, 0, middle))
        a, b = start @ up, V(at(LANDS[0], LANDS[1], 0.0)) + up
        spot = a.lerp(b, k) + V((0, 0, 4 * 0.62 * k * (1 - k)))
        from_, to = swing, -2 * math.pi  # ноги пошли вперёд от замаха, туда же и крутит
        root = mathutils.Matrix.Translation(spot) @ screen_turn(from_ + (to - from_) * (k * k * (3 - 2 * k))) @ place((0, 0, 0), yaw=yaw * (1 - k)) @ mathutils.Matrix.Translation(-up)
        hang = 1.0
    else:  # присел от удара и выпрямился
        k = min(1.0, (t - DOWN) / (FREE - DOWN))
        p = act(land * (1 - k) + 0.4 * k)
        root = place(at(LANDS[0], LANDS[1], 0.0), yaw=0.0)
        hang = 0.0
    p["mover"] = root
    p.pop("sparks", None)
    if name == "projectionist" and hang:  # у него в этих кадрах ноги стоят на полу
        p["feet"] = [(side, V((-0.06 + 0.10 * (side > 0) + 0.06 * math.sin(t * 1.9 + side), side * 0.13, ANKLE + 0.05 + 0.05 * (side > 0))), 0.55, side * 0.25) for side in (-1, 1)]
    return p


def cen(t):
    r, toward, z, yaw, hp, cp, cr, cy, dp, dr, dy = numbers(RISE, t)
    H = place(at(r, toward, z), yaw=CAMERA + yaw, pitch=hp)
    C = H @ place((-0.015, 0, 0.385), pitch=cp, roll=cr, yaw=cy)
    D = C @ place((0.035, 0, 0.255), pitch=dp, roll=dr, yaw=dy)
    *twist, jaw = numbers(MOOD, t)
    p = {"H": H, "C": C, "D": D, "feet": [], "hands": {}, "tails": 0.0, "head": {**CALM, "twist": twist, "jaw": jaw, "shed": t / 24.0, "eyes": [e for k, e in EYES if k <= t][-1]}}
    if t < THROW:
        facing, back, fingers, thumb = at(0.60, 0.25, -0.70), at(-0.2, 0.55, 0.8), PICK, 0.5
    elif t < 19.4:
        facing, back, fingers, thumb = at(0.95, 0.20, 0.10), at(-0.1, 0.4, 0.9), PALM, 1.0
    else:  # отряхивает ладонь
        facing, back, fingers, thumb = at(-0.10 + 0.35 * math.sin(t * 2.4), 0.30, 0.95), at(0.35, -0.85, 0.2), PALM if t < 25 else CLAW, 0.8
    p["hands"][1] = {"at": V(at(*numbers(HAND, t))), "pole": at(0.7, -0.3, -0.75), "facing": facing.normalized(), "back": back.normalized(), "fingers": fingers, "thumb": thumb}
    p["hands"][-1] = {"at": V(at(*numbers(SHEARS, t))), "pole": at(-0.9, -0.1, -0.55), "facing": at(0.85, 0.50, 0.05).normalized(), "back": at(-0.35, 0.60, 0.70).normalized(), "fingers": HOLD, "thumb": 0.6}
    grip = p["hands"][-1]["at"] + at(0.07, 0.06, 0.0)
    a, b, k = between([(0, 0.0), (19, 0.0), (21, 1.0), (26, 1.0), (28, 0.0), (34, 0.0)], t)
    aims = a[1] + (b[1] - a[1]) * k  # щёлкает в сторону героя
    lean = (at(-0.10, 0.10, 1.0) * (1 - aims) + at(0.95, 0.40, 0.06) * aims).normalized()
    p["scissors"] = (frame_of(grip + lean * 0.20, lean, at(0.1, 1.0, 0.0)), numbers(SNIP, t)[0], 0.82)
    return p
