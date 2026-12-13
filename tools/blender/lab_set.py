"""Декорации арены «Ужасы», место четвёртое: лаборатория безумного учёного, в которой снимают кино. Запуск и ракурс — в
set_kit.py. Прутья и щебень — общие с замком (castle_set.py)."""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from castle_set import rod, rubble  # noqa: E402
from crypt_set import skull  # noqa: E402
from set_kit import V, bricks, film_camera, letters, lump, run  # noqa: E402

COLORS = {
    "stone": ("#7f8b9e", 0.7),
    "stone_dark": ("#465068", 0.85),
    "masonry": ("#76839a", 0.7),
    "carve": ("#161b2c", 1.0),
    "steel": ("#8493ac", 0.35, 0.6),
    "steel_dark": ("#4a5570", 0.4, 0.6),
    "white": ("#b4bccb", 0.5),
    "white_low": ("#7d879d", 0.6),
    "copper": ("#b0703c", 0.4, 0.5),
    "wood": ("#6a4a50", 0.8),
    "wood_dark": ("#3c2b3a", 0.85),
    "canvas_sheet": ("#a9b0bd", 0.9),
    "canvas_strap": ("#5c3a34", 0.8),
    "green_board": ("#274a46", 0.9),
    "hazard": ("#c79a2e", 0.6),
    "rust_drum": ("#8a5a36", 0.7),
    "bone": ("#cdc8b8", 0.75),
    "ash": ("#0d1120", 1.0),
    "chalk": ("#d8e0dc", 0.9),
    "flesh": ("#a8566c", 0.5),
    "acid": ("#86b838", 0.3, 0.0, "#7cb02c", 0.75),
    "acid_low": ("#3f6226", 0.3, 0.0, "#3e6420", 0.38),
    "volt": ("#8a7cff", 0.3, 0.0, "#8474ff", 3.2),
    "volt_low": ("#43389c", 0.3, 0.0, "#3c309a", 0.8),
    "rose": ("#a83c78", 0.3, 0.0, "#a23470", 0.55),
    "magenta_dull": ("#9c3a54", 0.6),
    "bulb": ("#f2f6ff", 0.3, 0.0, "#e6eeff", 4.0),
    "amber": ("#ffb347", 0.4, 0.0, "#ffa83a", 3.0),
}


def flask(b, m, x, y, z, k=1.0, liquid="acid", kind=0):
    """Колба: 0 — круглая, 1 — коническая, 2 — пробирка."""
    if kind == 0:
        b.sphere("Flask", 0.10 * k, (x, y, z + 0.10 * k), m[liquid])
        b.cylinder("Neck", 0.030 * k, 0.14 * k, (x, y, z + 0.24 * k), m["white"], segments=12)
    elif kind == 1:
        b.cylinder("Flask", 0.11 * k, 0.17 * k, (x, y, z + 0.085 * k), m[liquid], top=0.045 * k, segments=18)
        b.cylinder("Neck", 0.036 * k, 0.10 * k, (x, y, z + 0.22 * k), m["white"], segments=12)
    else:
        b.cylinder("Tube", 0.032 * k, 0.20 * k, (x, y, z + 0.10 * k), m[liquid], segments=10)
    b.cylinder("Cork", 0.034 * k, 0.04 * k, (x, y, z + (0.32 if kind == 0 else 0.28 if kind == 1 else 0.21) * k), m["wood"], segments=10)


def gauge(b, m, x, y, z, r=0.13, turn=0.6):
    b.cylinder("Rim", r, 0.05, (x, y, z), m["copper"], axis="Y", segments=22)
    b.cylinder("Dial", r * 0.82, 0.055, (x, y - 0.004, z), m["white"], axis="Y", segments=22)
    needle = b.box("Needle", (0.014, 0.012, r * 1.2), (x, y - 0.034, z), m["carve"], bevel=0)
    needle.rotation_euler = (0, turn, 0)


def tesla(b, m):
    """Катушка Теслы: медная обмотка, сверху тор, по нему бегут искры."""
    b.box("Foot", (1.00, 1.00, 0.16), (0, 0, 0.08), m["steel_dark"], bevel=0.03)
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        b.cylinder("Isolator", 0.07, 0.30, (math.cos(a) * 0.44, math.sin(a) * 0.44, 0.30), m["white_low"], segments=12)
        b.sphere("Knob", 0.085, (math.cos(a) * 0.44, math.sin(a) * 0.44, 0.48), m["copper"])
    b.cylinder("Drum", 0.34, 0.34, (0, 0, 0.33), m["wood_dark"], segments=24, bevel=0.02)
    for k in range(4):
        b.torus("Primary", 0.37, 0.028, (0, 0, 0.22 + k * 0.075), m["copper"], segments=32, sides=7)
    b.cylinder("Core", 0.155, 1.55, (0, 0, 1.26), m["wood_dark"], segments=20)
    for k in range(20):
        b.torus("Coil", 0.165, 0.030, (0, 0, 0.56 + k * 0.073), m["copper"], segments=26, sides=6)
    b.cylinder("Collar", 0.10, 0.16, (0, 0, 2.10), m["steel"], segments=16)
    b.torus("Crown", 0.36, 0.125, (0, 0, 2.28), m["steel"], segments=40, sides=14)
    b.sphere("Ball", 0.15, (0, 0, 2.44), m["steel"])
    rnd = random.Random(5)
    for k in range(6):  # разряды
        a = math.tau * k / 6 + 0.4
        at = V((math.cos(a) * 0.46, math.sin(a) * 0.46, 2.30))
        for i in range(4):
            nxt = at + V((math.cos(a) * 0.13 + rnd.uniform(-0.08, 0.08), math.sin(a) * 0.13 + rnd.uniform(-0.08, 0.08), rnd.uniform(-0.20, 0.10)))
            rod(b, "Spark", at, nxt, 0.020 - 0.004 * i, 0.016 - 0.004 * i, m["volt"], 6)
            at = nxt


def tank_base(b, m):
    b.cylinder("Foot", 0.58, 0.20, (0, 0, 0.10), m["steel_dark"], segments=12, bevel=0.03)
    b.cylinder("Ring", 0.50, 0.14, (0, 0, 0.27), m["copper"], segments=28, bevel=0.02)
    for k in range(3):
        a = -math.pi / 2 - 0.7 + 0.7 * k
        b.sphere("Lamp", 0.045, (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.15), m[("amber", "rose", "acid")[k]])
    rod(b, "Pipe", (0.44, 0.26, 0.10), (0.86, 0.50, 0.08), 0.06, 0.06, m["steel"])


def tank(b, m):
    """Бак с питомцем: в зелёной жиже кто-то скрючился и смотрит."""
    tank_base(b, m)
    b.cylinder("Juice", 0.43, 1.50, (0, 0, 1.08), m["acid_low"], segments=36)
    b.cylinder("Glow", 0.10, 1.48, (-0.30, -0.27, 1.08), m["acid"], segments=10)
    # Силуэт прижат к стеклу: он темнее жижи.
    b.sphere("Head", 0.19, (0.02, -0.37, 1.34), m["ash"], scale=(1, 0.75, 1.1))
    b.sphere("Body", 0.24, (0.05, -0.34, 0.92), m["ash"], scale=(0.95, 0.8, 1.3))
    for side in (-1, 1):
        b.sphere("Eye", 0.046, (0.02 + side * 0.080, -0.505, 1.36), m["amber"])
        rod(b, "Arm", (side * 0.22 + 0.03, -0.40, 1.10), (side * 0.13 + 0.03, -0.52, 0.78), 0.060, 0.042, m["ash"])
        for k in range(3):
            rod(b, "Claw", (side * 0.13 + 0.03, -0.52, 0.78), (side * (0.06 + 0.06 * k) + 0.03, -0.53, 0.66), 0.022, 0.010, m["ash"], 6)
    for x, y, z, r in ((-0.20, -0.38, 1.62, 0.035), (0.24, -0.36, 1.56, 0.026), (-0.12, -0.42, 1.74, 0.022), (0.28, -0.32, 0.56, 0.030)):
        b.sphere("Bubble", r, (x, y, z), m["acid"])
    b.cylinder("Ring", 0.50, 0.14, (0, 0, 1.88), m["copper"], segments=28, bevel=0.02)
    b.cylinder("Lid", 0.47, 0.20, (0, 0, 2.04), m["steel"], top=0.30, segments=28)
    b.cylinder("Valve", 0.07, 0.16, (0, 0, 2.20), m["copper"], segments=12)
    for k in range(2):
        b.box("Wheel", (0.34, 0.04, 0.04), (0, 0, 2.30), m["hazard"], bevel=0.01).rotation_euler = (0, 0, math.pi / 2 * k + 0.3)


def tank_broken(b, m):
    """Питомец выбрался: стекло торчит зубьями, жижа вытекла."""
    tank_base(b, m)
    b.cylinder("Juice", 0.43, 0.18, (0, 0, 0.42), m["acid_low"], segments=36)
    for k in range(13):
        a = math.tau * k / 13
        tall = 0.20 + 0.34 * abs(math.sin(k * 2.3))
        tooth = b.cylinder("Glass", 0.085, tall, (math.cos(a) * 0.43, math.sin(a) * 0.43, 0.50 + tall / 2), m["white"], top=0.0, segments=4)
        tooth.rotation_euler = (0, 0, a)
    lump(b, "Spill", (-0.30, -0.78, 0.0), (0.56, 0.36, 0.035), m["acid_low"], 51, 0.28)
    for x, y, t in ((-0.72, -0.60, 0.4), (-0.10, -1.02, 1.2), (0.42, -0.76, 2.2), (-0.50, -1.06, 0.1)):
        b.box("Shard", (0.20, 0.12, 0.02), (x, y, 0.04), m["white"], bevel=0).rotation_euler = (0.2, 0, t)
    lid = b.cylinder("Lid", 0.47, 0.20, (0.66, -0.52, 0.30), m["steel"], top=0.30, segments=28)
    lid.rotation_euler = (1.1, 0.3, 0)


def operating(b, m):
    """Стол для оживления: простыня, ремни, из-под неё торчат ботинки."""
    for y in (-0.62, 0.62):
        b.box("Leg", (0.60, 0.12, 0.62), (0, y, 0.34), m["steel_dark"], bevel=0.02)
        b.box("Foot", (0.82, 0.22, 0.08), (0, y, 0.04), m["steel_dark"], bevel=0.02)
    b.box("Bed", (0.90, 2.10, 0.12), (0, 0, 0.72), m["steel"], bevel=0.03)
    lump(b, "Body", (0, 0.05, 0.84), (0.34, 0.84, 0.17), m["canvas_sheet"], 52, 0.10)
    b.sphere("Head", 0.17, (0, 0.76, 0.93), m["canvas_sheet"], scale=(0.95, 1.05, 0.9))
    for y in (-0.34, 0.30):
        b.box("Strap", (0.92, 0.11, 0.05), (0, y, 1.00), m["canvas_strap"], bevel=0.02)
        b.box("Buckle", (0.13, 0.14, 0.06), (-0.16, y, 1.02), m["copper"], bevel=0.01)
        for side in (-1, 1):
            b.box("Side", (0.04, 0.11, 0.26), (side * 0.46, y, 0.88), m["canvas_strap"], bevel=0.01)
    for side in (-1, 1):  # ботинки монстра
        b.box("Boot", (0.19, 0.17, 0.34), (side * 0.15, -0.98, 0.95), m["wood_dark"], bevel=0.05)
        b.box("Sole", (0.21, 0.06, 0.37), (side * 0.15, -1.08, 0.95), m["steel_dark"], bevel=0.01)
        rod(b, "Bolt", (side * 0.17, 0.72, 0.90), (side * 0.31, 0.72, 0.90), 0.035, 0.035, m["copper"])
        rod(b, "Wire", (side * 0.31, 0.72, 0.90), (side * 0.52, 0.98, 0.30), 0.022, 0.022, m["black"], 7)
    b.box("Hand", (0.11, 0.17, 0.07), (-0.50, 0.02, 0.76), m["acid_low"], bevel=0.03)
    b.box("Arm", (0.10, 0.10, 0.20), (-0.49, 0.06, 0.86), m["canvas_sheet"], bevel=0.03)


def bench(b, m):
    """Лабораторный стол: перегонка, горелка, микроскоп, кружка учёного."""
    b.box("Top", (2.60, 0.86, 0.10), (0, 0, 0.86), m["white"], bevel=0.02)
    for x in (-1.0, 0.0, 1.0):
        b.box("Case", (0.62, 0.70, 0.76), (x, 0.02, 0.42), m["steel_dark"], bevel=0.02)
        for z in (0.26, 0.58):
            b.box("Drawer", (0.52, 0.04, 0.26), (x, -0.335, z), m["steel"], bevel=0.01)
            b.box("Grip", (0.16, 0.05, 0.03), (x, -0.37, z), m["copper"], bevel=0.008)
    flask(b, m, -1.05, 0.06, 0.96, 1.5, "acid", 0)
    rod(b, "Glass", (-1.05, 0.06, 1.42), (-0.62, 0.06, 1.60), 0.022, 0.022, m["white"], 8)
    rod(b, "Glass", (-0.62, 0.06, 1.60), (-0.50, 0.06, 1.16), 0.022, 0.022, m["white"], 8)
    flask(b, m, -0.50, 0.06, 0.91, 1.15, "rose", 1)
    b.cylinder("Burner", 0.05, 0.16, (-1.05, -0.24, 0.98), m["copper"], segments=10)
    b.cylinder("Flame", 0.045, 0.20, (-1.05, -0.24, 1.15), m["volt"], top=0.0, segments=8)
    b.box("Rack", (0.44, 0.14, 0.05), (0.05, 0.16, 1.02), m["wood"], bevel=0.01)
    for k, tone in enumerate(("acid", "volt_low", "rose", "acid", "amber")):
        flask(b, m, -0.12 + k * 0.085, 0.16, 0.93, 1.1, tone, 2)
    b.box("Base", (0.26, 0.34, 0.05), (0.52, -0.06, 0.94), m["black"], bevel=0.02)
    rod(b, "Post", (0.52, 0.08, 0.95), (0.52, 0.06, 1.30), 0.045, 0.045, m["black"])
    rod(b, "Lens", (0.52, -0.02, 1.08), (0.52, -0.10, 1.46), 0.055, 0.05, m["steel"])
    skull(b, m, (0.94, 0.02, 1.07), 0.15)
    b.cylinder("Mug", 0.075, 0.15, (1.16, -0.22, 0.99), m["hazard"], segments=18)
    b.torus("Ear", 0.045, 0.014, (1.245, -0.22, 0.99), m["hazard"], axis="Y", segments=14, sides=6)
    b.box("Notes", (0.30, 0.22, 0.02), (0.22, -0.24, 0.92), m["canvas_sheet"], bevel=0.003).rotation_euler = (0, 0, 0.25)


def cabinet(b, m):
    """Шкаф с банками: мозги, глаза, рука."""
    b.box("Body", (1.60, 0.50, 2.10), (0, 0.04, 1.05), m["steel_dark"], bevel=0.02)
    b.box("Inside", (1.44, 0.30, 1.88), (0, -0.07, 1.08), m["ash"], bevel=0)
    b.box("Top", (1.74, 0.62, 0.10), (0, 0.02, 2.14), m["steel"], bevel=0.02)
    rnd = random.Random(19)
    for row in range(3):
        z = 0.16 + row * 0.64
        b.box("Shelf", (1.46, 0.42, 0.05), (0, -0.05, z), m["steel"], bevel=0.005)
        for col in range(4):
            x = -0.52 + col * 0.35
            tone = ("acid_low", "acid", "rose", "volt_low")[(row * 3 + col) % 4]
            tall = 0.30 + 0.06 * (col % 2)
            b.cylinder("Jar", 0.125, tall, (x, -0.12, z + 0.03 + tall / 2), m[tone], segments=18)
            b.cylinder("Cap", 0.13, 0.06, (x, -0.12, z + 0.05 + tall), m["copper"], segments=18)
            what = (row + col) % 3
            if what == 0:
                for k in range(4):  # мозг
                    b.sphere("Brain", 0.05, (x + (-0.03, 0.03, -0.025, 0.03)[k], -0.215, z + 0.15 + (0.03, 0.03, -0.02, -0.02)[k]), m["flesh"])
            elif what == 1:
                b.sphere("Eyeball", 0.060, (x + rnd.uniform(-0.03, 0.03), -0.215, z + 0.17), m["bone"])
                b.sphere("Iris", 0.026, (x, -0.268, z + 0.17), m["carve"])
    b.box("Sign", (0.30, 0.02, 0.24), (0.0, -0.24, 2.04), m["hazard"], bevel=0.01)
    skull(b, m, (0.50, -0.08, 2.32), 0.13)
    b.box("Case", (0.50, 0.34, 0.20), (-0.44, 0.0, 2.29), m["wood"], bevel=0.02)


def generator(b, m):
    """Динамо-машина с рубильником и трубами."""
    b.box("Base", (2.10, 1.10, 0.18), (0, 0, 0.09), m["steel_dark"], bevel=0.03)
    drum = b.cylinder("Drum", 0.56, 1.24, (-0.20, 0.06, 0.78), m["steel"], axis="X", segments=36, bevel=0.03)
    drum.scale = (1, 1, 1)
    for x in (-0.70, -0.20, 0.30):
        b.cylinder("Hoop", 0.60, 0.09, (x, 0.06, 0.78), m["copper"], axis="X", segments=36)
    for k in range(6):
        a = -math.pi / 2 + (k - 2.5) * 0.32
        b.box("Vent", (0.34, 0.03, 0.05), (-0.45, 0.06 + math.cos(a) * 0.0 - 0.565 * math.cos((k - 2.5) * 0.32), 0.78 + 0.565 * math.sin((k - 2.5) * 0.32)), m["ash"], bevel=0)
    b.box("Board", (0.56, 0.90, 1.34), (0.74, 0.02, 0.85), m["steel_dark"], bevel=0.03)
    gauge(b, m, 0.62, -0.45, 1.26, 0.125, 0.7)
    gauge(b, m, 0.88, -0.45, 1.26, 0.095, -0.5)
    for k, tone in enumerate(("amber", "rose", "acid")):
        b.sphere("Lamp", 0.040, (0.60 + k * 0.14, -0.45, 1.02), m[tone])
    b.box("Plate", (0.22, 0.05, 0.34), (0.74, -0.46, 0.70), m["white_low"], bevel=0.01)
    rod(b, "Lever", (0.74, -0.49, 0.66), (0.74, -0.78, 0.88), 0.026, 0.026, m["steel"])
    b.sphere("Knob", 0.055, (0.74, -0.80, 0.90), m["red"])
    for y in (-0.16, 0.22):
        rod(b, "Pipe", (-0.84, y, 0.90), (-1.02, y, 0.90), 0.07, 0.07, m["copper"])
        rod(b, "Pipe", (-1.02, y, 0.94), (-1.02, y, 0.0), 0.07, 0.07, m["copper"])
    for x in (-0.50, 0.10):
        b.cylinder("Isolator", 0.07, 0.28, (x, 0.06, 1.46), m["white_low"], segments=12)
        b.sphere("Ball", 0.10, (x, 0.06, 1.66), m["copper"])
    at = V((-0.42, 0.06, 1.68))  # дуга между шарами
    for i, (x, z) in enumerate(((-0.32, 1.80), (-0.20, 1.70), (-0.08, 1.82), (0.02, 1.68))):
        rod(b, "Arc", at, (x, 0.06, z), 0.022, 0.020, m["volt"], 6)
        at = V((x, 0.06, z))


def console(b, m):
    """Вычислительная машина: бобины крутятся, лампочки мигают."""
    b.box("Body", (1.90, 0.66, 1.90), (0, 0.06, 0.95), m["steel"], bevel=0.03)
    b.box("Plinth", (1.98, 0.76, 0.14), (0, 0.04, 0.07), m["steel_dark"], bevel=0.02)
    desk = b.box("Desk", (1.80, 0.46, 0.10), (0, -0.40, 0.86), m["steel_dark"], bevel=0.02)
    desk.rotation_euler = (0.30, 0, 0)
    rnd = random.Random(2)
    for row in range(2):
        for col in range(9):
            b.box("Key", (0.10, 0.07, 0.05), (-0.72 + col * 0.18, -0.50 + row * 0.15, 0.88 + row * 0.046), m[rnd.choice(("amber", "rose", "acid", "white", "white", "volt_low"))], bevel=0.01)
    b.box("Panel", (1.70, 0.03, 0.80), (0, -0.28, 1.42), m["ash"], bevel=0.01)
    for x in (-0.50, 0.14):
        b.cylinder("Reel", 0.27, 0.05, (x, -0.31, 1.46), m["white"], axis="Y", segments=30)
        b.cylinder("Hub", 0.075, 0.07, (x, -0.32, 1.46), m["steel_dark"], axis="Y", segments=16)
        for k in range(3):
            a = math.tau * k / 3 + x
            b.cylinder("Hole", 0.062, 0.06, (x + math.cos(a) * 0.16, -0.315, 1.46 + math.sin(a) * 0.16), m["ash"], axis="Y", segments=14)
    for row in range(4):
        for col in range(3):
            b.sphere("Dot", 0.034, (0.52 + col * 0.12, -0.30, 1.18 + row * 0.15), m[rnd.choice(("amber", "rose", "acid", "volt", "carve"))])
    b.box("Paper", (0.30, 0.02, 0.50), (-0.76, -0.40, 0.56), m["canvas_sheet"], bevel=0)
    b.box("Roof", (1.96, 0.74, 0.10), (0, 0.05, 1.93), m["steel_dark"], bevel=0.02)
    rod(b, "Aerial", (0.70, 0.14, 1.96), (0.86, 0.14, 2.50), 0.018, 0.012, m["steel"], 7)
    b.sphere("Tip", 0.045, (0.86, 0.14, 2.52), m["red"])


def drums(b, m):
    """Бочки с отходами: одна протекла."""
    for x, y, z, tip in ((-0.36, 0.14, 0.43, 0), (0.38, 0.26, 0.43, 0)):
        b.cylinder("Drum", 0.31, 0.84, (x, y, z), m["hazard"], segments=26, bevel=0.02)
        for dz in (-0.16, 0.16):
            b.torus("Hoop", 0.315, 0.024, (x, y, z + dz), m["steel_dark"], segments=30, sides=7)
        b.cylinder("Lid", 0.28, 0.03, (x, y, z + 0.43), m["steel_dark"], segments=26)
        b.box("Label", (0.26, 0.02, 0.24), (x, y - 0.312, z), m["black"], bevel=0.01)
        b.sphere("Mark", 0.07, (x, y - 0.325, z), m["hazard"], scale=(1, 0.2, 1))
    fallen = b.cylinder("Fallen", 0.31, 0.84, (0.02, -0.56, 0.31), m["rust_drum"], axis="X", segments=26, bevel=0.02)
    fallen.rotation_euler = (0, math.pi / 2, 0.35)
    b.sphere("Leak", 0.24, (-0.40, -0.72, 0.16), m["acid"], scale=(0.9, 0.8, 0.55))
    lump(b, "Pool", (-0.62, -0.86, 0.0), (0.46, 0.30, 0.04), m["acid"], 53, 0.26)


def cage(b, m):
    """Клетка: внутри темно, только глаза."""
    b.box("Floor", (1.10, 0.90, 0.14), (0, 0, 0.07), m["steel_dark"], bevel=0.02)
    b.box("Dark", (0.92, 0.72, 0.86), (0, 0.02, 0.58), m["ash"], bevel=0.02)
    b.box("Roof", (1.10, 0.90, 0.10), (0, 0, 1.12), m["steel"], bevel=0.02)
    for k in range(7):
        b.cylinder("Bar", 0.024, 0.96, (-0.48 + k * 0.16, -0.41, 0.62), m["steel"], segments=8)
    for k in range(5):
        b.cylinder("Bar", 0.024, 0.96, (0.51, -0.34 + k * 0.17, 0.62), m["steel"], segments=8)
    for x, z, r in ((-0.22, 0.66, 0.050), (-0.08, 0.66, 0.050), (0.16, 0.40, 0.036), (0.26, 0.40, 0.036), (0.22, 0.86, 0.030), (0.30, 0.86, 0.030)):
        b.sphere("Eye", r, (x, -0.35, z), m["acid"])
        b.sphere("Pupil", r * 0.45, (x, -0.35 - r * 0.8, z), m["ash"])
    b.torus("Ring", 0.10, 0.022, (0, 0, 1.26), m["copper"], axis="Y", segments=18, sides=7)
    b.box("Lock", (0.14, 0.07, 0.17), (-0.40, -0.46, 0.62), m["copper"], bevel=0.02)
    b.box("Bowl", (0.24, 0.18, 0.08), (-0.10, -0.62, 0.05), m["copper"], bevel=0.03)


def wall(b, m):
    """Кафельная стена: трубы, манометр, отбитые плитки."""
    b.box("Body", (3.2, 0.40, 2.50), (0, 0.06, 1.25), m["stone_dark"], bevel=0.02)
    rnd = random.Random(61)
    parts = []
    for row in range(8):
        for col in range(11):
            if rnd.random() < 0.07:
                continue
            parts.append(((0.268, 0.05, 0.268), (-1.43 + col * 0.286, -0.15, 0.34 + row * 0.286), 0 if (row > 3) == (rnd.random() < 0.94) else 1))
    b.merged("Tiles", parts, [m["white_low"], m["stone_dark"]], bevel=0.012)
    b.box("Skirt", (3.2, 0.56, 0.20), (0, 0, 0.10), m["steel_dark"], bevel=0.02)
    b.box("Cornice", (3.2, 0.56, 0.12), (0, 0.02, 2.54), m["steel_dark"], bevel=0.02)
    for z, tone in ((2.16, "copper"), (1.96, "steel")):
        rod(b, "Pipe", (-1.6, -0.27, z), (1.6, -0.27, z), 0.062, 0.062, m[tone], 14)
        for x in (-1.1, 0.1, 1.2):
            b.cylinder("Clamp", 0.085, 0.07, (x, -0.27, z), m["steel_dark"], axis="X", segments=14)
    rod(b, "Drop", (-0.62, -0.27, 2.12), (-0.62, -0.27, 0.16), 0.055, 0.055, m["copper"], 12)
    gauge(b, m, -0.62, -0.36, 1.34, 0.17, 0.9)
    b.torus("Valve", 0.13, 0.026, (-0.62, -0.38, 0.84), m["magenta_dull"], axis="Y", segments=20, sides=7)
    b.box("Sign", (0.50, 0.03, 0.42), (0.62, -0.20, 1.30), m["hazard"], bevel=0.02)
    bolt = b.prism("Bolt", [(0.03, 0.17), (-0.09, -0.02), (-0.01, -0.02), (-0.05, -0.17), (0.09, 0.03), (0.01, 0.03)], 0.03, (0.62, -0.24, 1.30), m["black"])
    bolt.rotation_euler = (math.pi / 2, 0, 0)


def wall_low(b, m):
    parts = bricks(random.Random(71), 3.2, 8, 0.44, lambda x: 0.70 + max(0.0, -x) * 0.85 + math.sin(x * 5) * 0.12)
    b.merged("Bricks", parts, [m["stone"], m["stone_dark"]], bevel=0.02)
    b.box("Skirt", (3.2, 0.58, 0.18), (0, 0, 0.09), m["steel_dark"], bevel=0.02)
    rubble(b, m, [(0.4, -0.5, 1.3), (0.8, -0.62, 1.0), (1.2, -0.46, 1.4), (0.62, -0.84, 0.7)], 8)
    rod(b, "Pipe", (-1.5, -0.28, 0.62), (0.2, -0.28, 0.62), 0.06, 0.06, m["copper"], 12)
    rod(b, "Bent", (0.2, -0.28, 0.62), (0.42, -0.40, 0.42), 0.06, 0.05, m["copper"], 12)
    b.sphere("Drip", 0.07, (0.46, -0.44, 0.30), m["acid"], scale=(0.8, 0.8, 1.4))


def arch(b, m):
    """Шлюз: стальная рама с мигалкой, створки заклинило."""
    for x in (-1.05, 1.05):
        b.box("Foot", (0.66, 0.74, 0.24), (x, 0, 0.12), m["steel_dark"], bevel=0.03)
        b.box("Post", (0.46, 0.56, 2.30), (x, 0, 1.36), m["steel"], bevel=0.03)
        for k in range(6):
            b.box("Stripe", (0.47, 0.03, 0.12), (x, -0.285, 0.46 + k * 0.36), m["hazard" if k % 2 else "black"], bevel=0)
        for z in (0.70, 1.50, 2.20):
            b.sphere("Rivet", 0.045, (x + (0.14 if x < 0 else -0.14), -0.29, z), m["steel_dark"])
    b.box("Beam", (2.66, 0.66, 0.44), (0, 0, 2.70), m["steel_dark"], bevel=0.04)
    b.box("Screen", (0.96, 0.05, 0.24), (0, -0.335, 2.70), m["ash"], bevel=0.01)
    letters(b, "Word", "EXIT", 0.22, (0, -0.37, 2.70), m["amber"])
    for x in (-0.72, 0.72):
        b.cylinder("Seat", 0.12, 0.07, (x, 0, 2.95), m["steel"], segments=16)
        b.sphere("Beacon", 0.11, (x, 0, 3.03), m["red"])
    for side, wide in ((-1, 0.34), (1, 0.20)):
        b.box("Door", (wide, 0.14, 2.20), (side * (0.82 - wide / 2), 0.05, 1.32), m["white_low"], bevel=0.02)


def blackboard(b, m):
    """Доска на колёсиках: формулы, схема монстра, сердечко."""
    for x in (-0.72, 0.72):
        b.box("Post", (0.07, 0.07, 1.90), (x, 0, 1.00), m["wood"], bevel=0.01)
        b.box("Foot", (0.08, 0.62, 0.07), (x, 0, 0.09), m["wood"], bevel=0.01)
        for y in (-0.26, 0.26):
            b.sphere("Wheel", 0.055, (x, y, 0.05), m["black"])
    b.box("Frame", (1.56, 0.08, 1.06), (0, 0, 1.36), m["wood"], bevel=0.02)
    b.box("Board", (1.40, 0.04, 0.90), (0, -0.035, 1.36), m["green_board"], bevel=0)
    y = -0.062

    def line(x0, z0, x1, z1, wide=0.018):
        bar = b.box("Chalk", (math.hypot(x1 - x0, z1 - z0), 0.008, wide), ((x0 + x1) / 2, y, (z0 + z1) / 2), m["chalk"], bevel=0)
        bar.rotation_euler = (0, -math.atan2(z1 - z0, x1 - x0), 0)
        bar["plain"] = True

    for pts in ([(-0.50, 1.62), (-0.30, 1.62), (-0.30, 1.42), (-0.50, 1.42), (-0.50, 1.62)], [(-0.40, 1.42), (-0.40, 1.14)], [(-0.58, 1.34), (-0.22, 1.34)], [(-0.40, 1.14), (-0.52, 0.98)], [(-0.40, 1.14), (-0.28, 0.98)], [(-0.45, 1.55), (-0.43, 1.53)], [(-0.37, 1.55), (-0.35, 1.53)], [(-0.45, 1.47), (-0.35, 1.47)]):
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            line(x0, z0, x1, z1)
    line(-0.14, 1.34, 0.02, 1.34)
    line(-0.04, 1.40, 0.02, 1.34)
    line(-0.04, 1.28, 0.02, 1.34)
    for k, (word, size) in enumerate((("E=mc", 0.17), ("2+2=5", 0.17), ("ЖИВИ!", 0.19))):
        letters(b, "Word", word, size, (0.36, y, 1.64 - k * 0.25), m["chalk"])
    b.box("Tray", (1.20, 0.12, 0.04), (0, -0.09, 0.84), m["wood"], bevel=0.01)
    b.box("Duster", (0.18, 0.08, 0.06), (0.30, -0.10, 0.89), m["canvas_strap"], bevel=0.02)


def surgical(b, m):
    """Операционная лампа на штативе."""
    b.cylinder("Foot", 0.34, 0.08, (0, 0, 0.04), m["steel_dark"], segments=24, bevel=0.02)
    rod(b, "Post", (0, 0, 0.06), (0, 0, 1.70), 0.045, 0.040, m["steel"])
    rod(b, "Arm", (0, 0, 1.68), (-0.34, -0.20, 2.06), 0.036, 0.036, m["steel"])
    b.sphere("Joint", 0.065, (0, 0, 1.69), m["copper"])
    b.sphere("Joint", 0.065, (-0.34, -0.20, 2.06), m["copper"])
    dish = b.cylinder("Dish", 0.40, 0.18, (-0.46, -0.34, 1.90), m["white"], top=0.18, segments=30)
    dish.rotation_euler = (0.55, -0.35, 0)
    b.sphere("Bulb", 0.16, (-0.52, -0.44, 1.80), m["bulb"])


def brain(b, m):
    """Мозг в колпаке на постаменте: думает, светится."""
    b.cylinder("Foot", 0.44, 0.16, (0, 0, 0.08), m["steel_dark"], segments=10, bevel=0.03)
    b.cylinder("Post", 0.27, 0.66, (0, 0, 0.48), m["steel"], segments=10, bevel=0.02)
    b.cylinder("Plate", 0.40, 0.12, (0, 0, 0.86), m["copper"], segments=28, bevel=0.02)
    b.sphere("Dome", 0.355, (0, 0.06, 1.18), m["rose"], scale=(1, 0.9, 1.05))
    rnd = random.Random(7)
    for k in range(26):
        a, h = rnd.uniform(-math.pi, 0.0), rnd.uniform(-0.1, 0.9)
        r = 0.27 * math.sqrt(max(0.05, 1 - (h * 0.8) ** 2))
        b.sphere("Fold", 0.085, (math.cos(a) * r, -0.12 + math.sin(a) * r * 0.72, 1.10 + h * 0.24), m["flesh"])
    b.cylinder("Cap", 0.10, 0.08, (0, 0.04, 1.56), m["copper"], segments=16)
    for k, a in enumerate((-2.6, -1.1, -0.3)):
        rod(b, "Wire", (math.cos(a) * 0.36, math.sin(a) * 0.36, 0.92), (math.cos(a) * 0.62, math.sin(a) * 0.62, 0.02), 0.024, 0.024, m["black" if k % 2 else "magenta_dull"], 7)
    gauge(b, m, 0.0, -0.28, 0.54, 0.11, 0.3)


def chair(b, m):
    """Электрический стул с колпаком."""
    b.box("Plate", (0.96, 1.0, 0.10), (0, 0, 0.05), m["steel_dark"], bevel=0.02)
    for x in (-0.28, 0.28):
        b.box("Leg", (0.09, 0.09, 0.50), (x, -0.24, 0.34), m["wood"], bevel=0.01)
        b.box("Post", (0.10, 0.10, 1.66), (x, 0.28, 0.92), m["wood"], bevel=0.01)
        b.box("Arm", (0.11, 0.62, 0.07), (x * 1.10, 0.02, 0.92), m["wood"], bevel=0.02)
        b.box("Stand", (0.08, 0.08, 0.34), (x * 1.10, -0.22, 0.76), m["wood"], bevel=0.01)
        b.box("Cuff", (0.15, 0.10, 0.10), (x * 1.10, -0.14, 0.99), m["canvas_strap"], bevel=0.02)
    b.box("Seat", (0.66, 0.60, 0.09), (0, 0, 0.62), m["wood"], bevel=0.02)
    for k in range(3):
        b.box("Slat", (0.60, 0.05, 0.20), (0, 0.27, 0.90 + k * 0.29), m["wood"], bevel=0.01)
    b.cylinder("Helmet", 0.21, 0.20, (0, 0.04, 1.72), m["copper"], top=0.11, segments=22)
    b.sphere("Dome", 0.12, (0, 0.04, 1.82), m["copper"])
    rod(b, "Wire", (0, 0.04, 1.90), (0.10, 0.34, 2.06), 0.024, 0.024, m["black"], 7)
    rod(b, "Wire", (0.10, 0.34, 2.06), (0.46, 0.52, 0.06), 0.024, 0.024, m["black"], 7)
    for side in (-1, 1):
        rod(b, "Spark", (side * 0.10, -0.02, 1.92), (side * 0.20, -0.06, 2.06), 0.018, 0.010, m["volt"], 6)


def grate_floor(b, m):
    """Решётка в полу, под ней светится."""
    b.box("Glow", (1.50, 1.10, 0.01), (0, 0, 0.004), m["acid_low"], bevel=0)
    for k in range(9):
        b.box("Bar", (0.06, 1.10, 0.022), (-0.72 + k * 0.18, 0, 0.012), m["steel_dark"], bevel=0)
    for y in (-0.55, 0.0, 0.55):
        b.box("Rail", (1.56, 0.08, 0.026), (0, y, 0.014), m["steel"], bevel=0)
    for x in (-0.78, 0.78):
        b.box("Side", (0.08, 1.18, 0.026), (x, 0, 0.014), m["steel"], bevel=0)


def cables(b, m):
    """Кабели по полу."""
    for k, (shift, tone) in enumerate(((0.0, "black"), (0.16, "magenta_dull"), (-0.18, "hazard"))):
        at = V((-1.3, shift, 0.03))
        for i in range(1, 11):
            nxt = V((-1.3 + i * 0.26, shift + 0.20 * math.sin(i * 0.9 + k), 0.03))
            rod(b, "Cable", at, nxt, 0.030, 0.030, m[tone], 7)
            at = nxt
    b.box("Plug", (0.24, 0.20, 0.10), (1.38, 0.02, 0.05), m["white_low"], bevel=0.02)


ITEMS = [
    tesla, tank, tank_broken, operating, bench, cabinet, generator, console, drums, cage, wall, wall_low, arch, blackboard, surgical, brain, chair, film_camera, grate_floor, cables,
]
LOOK = {
    "colors": COLORS,
    "turned": {"film_camera": -0.2, "tesla": -0.3, "tank": -0.5, "tank_broken": -0.5, "drums": -0.4, "surgical": -0.3, "brain": -0.4},
    "sky": ("#4a5a86", 0.60),
    "suns": [
        ("Lamp", "#dbe6ff", 6.4, (0.8, 0.55, -0.9), 0.15),
        ("Rim", "#a6e04a", 2.4, (-1.0, -0.9, -0.5), 0.3),  # отсвет жижи сзади справа
    ],
}

if __name__ == "__main__":
    run(ITEMS, LOOK)
