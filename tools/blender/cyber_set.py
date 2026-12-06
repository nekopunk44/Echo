"""Декорации арены «Киберпанк»: крыша небоскрёба с серверами, вывесками и голограммами. Запуск и ракурс — в set_kit.py."""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from set_kit import film_camera, letters, run  # noqa: E402

COLORS = {
    "steel": ("#6a6c9e", 0.45, 0.3),
    "steel_dark": ("#3a3a62", 0.5, 0.3),
    "steel_light": ("#9a9cd0", 0.4, 0.3),
    "plum": ("#7a3a8a", 0.5),
    "navy": ("#2a2c5c", 0.5),
    "hazard": ("#e8b62a", 0.55),
    "copper": ("#b0603c", 0.4, 0.4),
    "cyan": ("#00f0ff", 0.4, 0.0, "#00e8ff", 5.0),
    "pink": ("#ff2e88", 0.4, 0.0, "#ff2e88", 5.5),
    "green": ("#5cff8a", 0.4, 0.0, "#40ff78", 4.5),
    "violet": ("#a05cff", 0.4, 0.0, "#9048ff", 5.0),
    "white": ("#e8f4ff", 0.4, 0.0, "#d8ecff", 3.5),
    "amber": ("#ffb347", 0.4, 0.0, "#ffa030", 6.0),
    "liquid": ("#28d8a0", 0.2, 0.0, "#20ffb0", 1.8),
}


def leds(b, m, rnd, x0, x1, y, rows, names=("cyan", "green", "pink")):
    parts = []
    for z in rows:
        x = x0
        while x < x1:
            if rnd.random() < 0.62:
                parts.append(((0.05, 0.03, 0.035), (x, y, z), rnd.randrange(len(names))))
            x += 0.09
    b.merged("Leds", parts, [m[n] for n in names])


def server_rack(b, m):
    rnd = random.Random(5)
    for x in (-0.52, 0.52):
        b.box("Case", (0.98, 0.9, 2.1), (x, 0, 1.09), m["steel_dark"], bevel=0.03)
        for i in range(7):
            b.box("Unit", (0.84, 0.05, 0.22), (x, -0.46, 0.32 + i * 0.27), m["steel"], bevel=0.015)
        leds(b, m, rnd, x - 0.36, x + 0.36, -0.495, [0.3 + i * 0.27 for i in range(7)])
        b.box("Strip", (0.05, 0.05, 1.9), (x + 0.46, -0.45, 1.1), m["cyan"], bevel=0)
    b.box("Top", (2.1, 0.96, 0.1), (0, 0, 2.18), m["steel"], bevel=0.02)
    for x in (-0.5, 0.45):
        b.cylinder("Vent", 0.26, 0.12, (x, 0, 2.28), m["steel_dark"], segments=18, bevel=0.02)


def vending(b, m):
    b.box("Case", (1.15, 0.86, 2.0), (0, 0, 1.04), m["plum"], bevel=0.05)
    b.box("Window", (0.76, 0.05, 1.1), (-0.12, -0.43, 1.25), m["white"], bevel=0.01)
    names = ["pink", "hazard", "cyan", "green", "copper"]
    rnd = random.Random(6)
    cans = [((0.1, 0.06, 0.18), (-0.42 + i * 0.15, -0.475, z), rnd.randrange(5)) for z in (0.88, 1.22, 1.56) for i in range(5)]
    b.merged("Cups", cans, [m[n] for n in names])
    for z in (0.77, 1.11, 1.45):
        b.box("Shelf", (0.76, 0.08, 0.03), (-0.12, -0.46, z), m["navy"], bevel=0)
    b.box("Pad", (0.18, 0.04, 0.34), (0.42, -0.44, 1.3), m["navy"], bevel=0.01)
    b.box("Button", (0.1, 0.05, 0.05), (0.42, -0.46, 1.4), m["green"], bevel=0)
    b.box("Slot", (0.8, 0.05, 0.2), (-0.1, -0.44, 0.36), m["black"], bevel=0.02)
    b.box("Sign", (1.2, 0.14, 0.38), (0, -0.4, 2.22), m["navy"], bevel=0.04)
    b.text("Word", "РАМЕН", 0.29, (0, -0.48, 2.22), m["pink"], extrude=0.02, bold=0.005)


def antenna(b, m):
    b.box("Foot", (0.8, 0.8, 0.2), (0, 0, 0.1), m["steel_dark"], bevel=0.03)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        leg = b.cylinder("Leg", 0.035, 3.0, (math.cos(a) * 0.15, math.sin(a) * 0.15, 1.65), m["steel"], segments=6)
        leg.rotation_euler = (math.sin(a) * 0.085, -math.cos(a) * 0.085, 0)
    for i in range(6):
        b.torus("Tie", 0.25 - i * 0.035, 0.018, (0, 0, 0.55 + i * 0.44), m["steel_light"], segments=3, sides=5)
    b.cylinder("Tip", 0.02, 0.7, (0, 0, 3.4), m["steel_light"], segments=6)
    b.sphere("Beacon", 0.08, (0, 0, 3.78), m["pink"])
    for z, a in ((2.3, 0.4), (2.75, 2.2)):
        b.cylinder("Dish", 0.24, 0.07, (math.cos(a) * 0.2, -0.2, z), m["steel_light"], axis="Y", top=0.17, segments=18)


def ac_unit(b, m):
    b.box("Case", (1.5, 1.0, 0.95), (0, 0, 0.55), m["steel"], bevel=0.04)
    for x in (-0.6, 0.6):
        b.box("Foot", (0.14, 0.9, 0.12), (x, 0, 0.06), m["steel_dark"], bevel=0.01)
    b.cylinder("Ring", 0.4, 0.06, (-0.22, -0.5, 0.56), m["steel_dark"], axis="Y", segments=26)
    for k in range(5):
        b.box("Blade", (0.12, 0.03, 0.34), (-0.22 + math.sin(2 * math.pi * k / 5) * 0.18, -0.54, 0.56 + math.cos(2 * math.pi * k / 5) * 0.18), m["steel_light"], bevel=0).rotation_euler = (0, 2 * math.pi * k / 5, 0)
    b.cylinder("Hub", 0.08, 0.1, (-0.22, -0.55, 0.56), m["steel_dark"], axis="Y", segments=12)
    for i in range(6):
        b.box("Slat", (0.42, 0.03, 0.05), (0.48, -0.51, 0.3 + i * 0.11), m["steel_dark"], bevel=0)
    b.cylinder("Top", 0.34, 0.08, (0, 0, 1.06), m["steel_dark"], segments=24, bevel=0.02)
    b.box("Led", (0.08, 0.03, 0.05), (0.62, -0.52, 0.92), m["green"], bevel=0)


def pipes(b, m):
    for z, r, name in ((0.22, 0.15, "steel"), (0.56, 0.12, "copper")):
        b.cylinder("Pipe", r, 3.2, (0, 0, z), m[name], axis="X", segments=16)
        for x in (-1.5, -0.5, 0.5, 1.5):
            b.cylinder("Joint", r + 0.045, 0.1, (x, 0, z), m["steel_dark"], axis="X", segments=16)
    for x in (-1.0, 1.0):
        b.box("Stand", (0.1, 0.4, 0.74), (x, 0.06, 0.37), m["steel_dark"], bevel=0.02)
    b.torus("Valve", 0.17, 0.03, (0.0, -0.22, 0.6), m["pink"], axis="Y", segments=20, sides=6)
    b.cylinder("Stem", 0.03, 0.2, (0, -0.14, 0.6), m["steel_light"], axis="Y", segments=8)


def neon_sign(b, m):
    for x in (-1.2, 1.2):
        b.box("Post", (0.12, 0.12, 2.5), (x, 0.12, 1.25), m["steel_dark"], bevel=0.02)
        b.box("Brace", (0.08, 0.9, 0.08), (x, 0.5, 0.7), m["steel_dark"], bevel=0).rotation_euler = (-0.9, 0, 0)
    b.box("Board", (3.0, 0.16, 1.35), (0, 0, 1.95), m["navy"], bevel=0.04)
    b.text("Kino", "КИНО", 0.66, (0, -0.1, 2.17), m["pink"], extrude=0.03, bold=0.01)
    letters(b, "Year", "БУДУЩЕГО", 0.29, (0, -0.1, 1.55), m["cyan"], extrude=0.02, bold=0.005)
    for z in (1.33, 2.57):
        b.box("Tube", (2.86, 0.04, 0.05), (0, -0.1, z), m["violet"], bevel=0)
    for x in (-1.43, 1.43):
        b.box("TubeV", (0.05, 0.04, 1.24), (x, -0.1, 1.95), m["violet"], bevel=0)


def reactor(b, m):
    """Генератор крыши: стеклянный бак со светящейся жидкостью в стальной раме."""
    b.cylinder("Base", 1.25, 0.24, (0, 0, 0.12), m["steel_dark"], segments=8, bevel=0.03)
    b.cylinder("Step", 1.02, 0.24, (0, 0, 0.34), m["steel"], segments=8, bevel=0.03)
    b.cylinder("Tank", 0.66, 1.7, (0, 0, 1.3), m["liquid"], segments=28)
    for z in (0.52, 1.3, 2.1):
        b.torus("Hoop", 0.7, 0.06, (0, 0, z), m["steel_light"], segments=30, sides=8)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.26
        b.box("Rib", (0.12, 0.12, 1.8), (math.cos(a) * 0.76, math.sin(a) * 0.76, 1.32), m["steel_dark"], bevel=0.02)
    b.cylinder("Cap", 0.86, 0.3, (0, 0, 2.3), m["steel"], top=0.64, segments=20, bevel=0.03)
    b.cylinder("Chimney", 0.2, 0.5, (0, 0, 2.66), m["steel_dark"], segments=14)
    b.torus("Halo", 0.24, 0.035, (0, 0, 2.86), m["green"], segments=22, sides=6)
    b.box("Panel", (0.6, 0.24, 0.72), (0, -1.0, 0.72), m["navy"], bevel=0.04)
    b.box("Screen", (0.44, 0.04, 0.3), (0, -1.13, 0.86), m["green"], bevel=0)
    for i in range(3):
        b.box("Key", (0.1, 0.04, 0.07), (-0.14 + i * 0.14, -1.13, 0.56), m["amber" if i else "pink"], bevel=0)
    for x in (-1.0, 1.0):
        b.cylinder("Hose", 0.09, 0.9, (x, 0.2, 0.5), m["copper"], segments=10).rotation_euler = (0, math.copysign(0.7, -x), 0)


def toxic(b, m):
    for x, y, h in ((0, 0, 0.92), (0.6, -0.26, 0.92)):
        b.cylinder("Drum", 0.3, h, (x, y, h / 2), m["hazard"], segments=20, bevel=0.02)
        for z in (0.1, 0.46, 0.82):
            b.torus("Rib", 0.305, 0.025, (x, y, z), m["steel_dark"], segments=22, sides=6)
        b.cylinder("Goo", 0.24, 0.03, (x, y, h + 0.005), m["green"], segments=18)
        b.box("Label", (0.26, 0.03, 0.2), (x, y - 0.3, 0.64), m["black"], bevel=0)
        b.sphere("Mark", 0.055, (x, y - 0.315, 0.64), m["green"], scale=(1, 0.3, 1))
    b.cylinder("Puddle", 0.34, 0.015, (0.12, -0.52, 0.01), m["green"], segments=16)


def spool(b, m):
    for x in (-0.34, 0.34):
        b.cylinder("Disc", 0.58, 0.09, (x, 0, 0.58), m["copper"], axis="X", segments=26, bevel=0.01)
    b.cylinder("Core", 0.42, 0.6, (0, 0, 0.58), m["navy"], axis="X", segments=22)
    for i in range(5):
        b.torus("Wire", 0.43, 0.05, (-0.22 + i * 0.11, 0, 0.58), m["violet" if i == 2 else "steel_dark"], axis="X", segments=26, sides=6)


def tech_crate(b, m):
    for x, y, z, s in ((0, 0, 0.36, 0.72), (0.76, -0.12, 0.28, 0.56), (0.1, 0.02, 0.98, 0.5)):
        b.box("Case", (s, s, s), (x, y, z), m["steel"], bevel=0.04)
        b.box("Lid", (s + 0.05, s + 0.05, s * 0.16), (x, y, z + s * 0.38), m["steel_dark"], bevel=0.02)
        b.box("Line", (s * 0.8, 0.03, 0.045), (x, y - s / 2 - 0.01, z), m["cyan"], bevel=0)
        b.box("Lock", (s * 0.2, 0.05, s * 0.2), (x, y - s / 2 - 0.01, z + s * 0.24), m["hazard"], bevel=0.01)


def neon_rail(b, m):
    for i in range(4):
        x = -1.5 + i
        b.box("Post", (0.12, 0.16, 0.95), (x, 0, 0.47), m["steel_dark"], bevel=0.02)
        b.box("Cap", (0.16, 0.2, 0.06), (x, 0, 0.97), m["steel_light"], bevel=0.01)
    b.box("Rail", (3.1, 0.1, 0.09), (0, 0, 0.86), m["steel"], bevel=0.02)
    b.box("Neon", (3.02, 0.05, 0.055), (0, -0.08, 0.74), m["cyan"], bevel=0)
    b.box("Low", (3.1, 0.07, 0.08), (0, 0, 0.2), m["steel"], bevel=0.01)
    for i in range(3):
        b.box("Panel", (0.86, 0.04, 0.44), (-1.0 + i, 0, 0.46), m["navy"], bevel=0.01)


def dish(b, m):
    b.box("Foot", (0.8, 0.7, 0.16), (0, 0, 0.08), m["steel_dark"], bevel=0.03)
    b.cylinder("Neck", 0.12, 0.7, (0, 0, 0.48), m["steel"], segments=12)
    for i in range(5):  # чаша из колец, раскрыта к зрителю
        r = 0.86 - i * 0.18
        ring = b.torus("Bowl%d" % i, r, 0.1, (0, -0.16 + i * 0.09, 1.15 - i * 0.05), m["steel_light"], axis="Y", segments=30, sides=8)
        ring.rotation_euler = (math.pi / 2 + 0.5, 0, 0)
    arm = b.cylinder("Arm", 0.03, 0.8, (0, -0.42, 1.36), m["steel_dark"], segments=6)
    arm.rotation_euler = (math.pi / 2 - 0.5, 0, 0)
    b.sphere("Eye", 0.1, (0, -0.76, 1.54), m["pink"])


def terminal(b, m):
    b.box("Desk", (1.2, 0.6, 0.84), (0, 0.1, 0.42), m["steel_dark"], bevel=0.04)
    b.box("Keys", (1.0, 0.4, 0.06), (0, -0.24, 0.86), m["navy"], bevel=0.02).rotation_euler = (0.35, 0, 0)
    leds(b, m, random.Random(7), -0.4, 0.42, -0.36, (0.87,), ("cyan", "pink", "amber"))
    for x, a in ((-0.36, 0.25), (0.36, -0.25)):
        b.box("Case", (0.7, 0.1, 0.52), (x, 0.16, 1.24), m["steel"], bevel=0.02).rotation_euler = (0, 0, a)
        b.box("Screen", (0.6, 0.03, 0.42), (x, 0.1, 1.24), m["cyan" if x < 0 else "violet"], bevel=0).rotation_euler = (0, 0, a)
    b.box("Strip", (1.22, 0.03, 0.05), (0, -0.21, 0.6), m["pink"], bevel=0)


def holo(b, m):
    """Проектор голограммы: над площадкой парит светящаяся бобина."""
    b.cylinder("Base", 0.72, 0.18, (0, 0, 0.09), m["steel_dark"], segments=24, bevel=0.03)
    b.cylinder("Lens", 0.5, 0.05, (0, 0, 0.2), m["cyan"], segments=24)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        claw = b.box("Claw", (0.12, 0.14, 0.6), (math.cos(a) * 0.66, math.sin(a) * 0.66, 0.42), m["steel"], bevel=0.03)
        claw.rotation_euler = (math.sin(a) * -0.35, math.cos(a) * 0.35, 0)
    b.torus("Reel", 0.56, 0.045, (0, 0, 1.45), m["cyan"], axis="Y", segments=36, sides=6)
    b.torus("ReelIn", 0.16, 0.035, (0, 0, 1.45), m["cyan"], axis="Y", segments=24, sides=6)
    for k in range(5):
        a = 2 * math.pi * k / 5 + math.pi / 2
        b.torus("Hole", 0.115, 0.025, (math.cos(a) * 0.35, 0, 1.45 + math.sin(a) * 0.35), m["violet"], axis="Y", segments=18, sides=5)
    for i in range(3):
        b.torus("Wave", 0.3 + i * 0.09, 0.012, (0, 0, 0.42 + i * 0.16), m["cyan"], segments=30, sides=5)


def pad(b, m):
    """Посадочная площадка дрона: лежит на полу."""
    b.cylinder("Disc", 1.3, 0.04, (0, 0, 0.02), m["steel_dark"], segments=40)
    b.torus("Ring", 1.14, 0.035, (0, 0, 0.045), m["amber"], segments=44, sides=5)
    for x in (-0.36, 0.36):
        b.box("HV", (0.17, 1.1, 0.02), (x, 0, 0.05), m["steel_light"], bevel=0)
    b.box("HH", (0.6, 0.17, 0.02), (0, 0, 0.05), m["steel_light"], bevel=0)


def grate(b, m):
    """Решётка, из-под которой светит: лежит на полу."""
    b.box("Frame", (1.7, 1.7, 0.04), (0, 0, 0.02), m["steel"], bevel=0.01)
    b.box("Glow", (1.44, 1.44, 0.02), (0, 0, 0.04), m["violet"], bevel=0)
    parts = [((0.07, 1.46, 0.03), (-0.66 + i * 0.165, 0, 0.055), 0) for i in range(9)]
    parts += [((1.46, 0.07, 0.03), (0, y, 0.06), 0) for y in (-0.42, 0.42)]
    b.merged("Bars", parts, [m["steel_dark"]])


ITEMS = [
    server_rack, vending, antenna, ac_unit, pipes, neon_sign, reactor, toxic, spool, tech_crate, neon_rail, dish, terminal,
    holo, pad, grate, film_camera,
]
LOOK = {
    "colors": COLORS,
    "turned": {"antenna": 0.0, "film_camera": -0.2, "toxic": 0.1, "reactor": -0.55, "holo": -0.45},
    "sky": ("#4a4aa0", 0.66),
    "suns": [
        ("Key", "#9ab4ff", 5.9, (0.8, 0.55, -0.9), 0.15),
        ("Rim", "#ff3ca8", 4.1, (-1.0, -0.9, -0.5), 0.3),
    ],
}

if __name__ == "__main__":
    run(ITEMS, LOOK)
