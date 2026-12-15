"""Декорации арены «Боевик», место четвёртое: крыша небоскрёба перед рассветом, где снимают погоню с вертолётом. Запуск и
ракурс — в set_kit.py. Город за краем — фанера с лампочками, вертолёт висит на верёвках."""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import mathutils  # noqa: E402
from castle_set import rod, rubble  # noqa: E402
from set_kit import V, film_camera, letters, lump, run  # noqa: E402

COLORS = {
    "stone": ("#837c98", 0.9),
    "stone_dark": ("#504a6c", 0.95),
    "masonry": ("#8a5f66", 0.9),
    "ash": ("#120f26", 1.0),
    "white": ("#d2c8cc", 0.5),
    "white_low": ("#9a90a4", 0.6),
    "hazard": ("#d09a3c", 0.6),
    "orange": ("#c8643a", 0.55),
    "rust": ("#8e5044", 0.85),
    "teal": ("#3c7480", 0.5),
    "navy": ("#3a4478", 0.5),
    "plum": ("#86384e", 0.5),
    "green": ("#4e7458", 0.6),
    "steel": ("#8f8fae", 0.35, 0.6),
    "steel_dark": ("#4e4c70", 0.4, 0.6),
    "copper": ("#b07c48", 0.4, 0.5),
    "wood": ("#96705a", 0.8),
    "wood_low": ("#644a48", 0.85),
    "wood_ply": ("#b08c68", 0.8),
    "rope": ("#b0926a", 0.95),
    "canvas": ("#a49aa8", 0.95),
    "canvas_red": ("#9c4450", 0.95),
    "canvas_blue": ("#4a6490", 0.95),
    "mat": ("#35688a", 0.45),
    "mat_low": ("#274a6a", 0.5),
    "glass": ("#26305a", 0.12, 0.3),
    "tyre": ("#1d1a32", 0.8),
    "leaf": ("#4c7a44", 0.9),
    "tomato": ("#cc4434", 0.4),
    "money": ("#86a07a", 0.8),
    "skin": ("#c9a48c", 0.6),
    "city": ("#3a3566", 0.8),
    "city_low": ("#2a2750", 0.8),
    "lamp": ("#ffdf9c", 0.4, 0.0, "#ffd486", 6.0),
    "cold": ("#fff2dc", 0.4, 0.0, "#ffe8c8", 4.0),
    "dawn": ("#e8924a", 0.4, 0.0, "#ff9040", 0.85),
    "red_lamp": ("#ff3040", 0.4, 0.0, "#ff2035", 6.0),
    "blue_lamp": ("#7fb4ff", 0.4, 0.0, "#5a9cff", 4.0),
}


def parapet(b, m):
    """Кирпичный край крыши с бетонной крышкой, на нём голубиный помёт и забытый стаканчик."""
    rnd = random.Random(21)
    for row in range(4):
        for k in range(7):
            x = -1.17 + k * 0.39 + (0.0 if row % 2 else 0.10)
            b.box("Brick", (0.37, 0.34 + rnd.uniform(-0.012, 0.012), 0.155), (min(x, 1.14), 0, 0.085 + row * 0.168), m["masonry" if rnd.random() < 0.72 else "stone"], bevel=0.012)
    b.box("Cap", (2.72, 0.48, 0.11), (0, 0, 0.73), m["stone"], bevel=0.02)
    for x, y, r in ((-0.70, -0.10, 0.07), (-0.52, 0.06, 0.045), (0.60, -0.06, 0.06)):
        b.sphere("Drop", r, (x, y, 0.787), m["white"], scale=(1.0, 0.7, 0.08))
    b.cylinder("Cup", 0.050, 0.14, (0.96, -0.02, 0.86), m["white"], top=0.064, segments=14)
    b.cylinder("Sleeve", 0.060, 0.06, (0.96, -0.02, 0.86), m["plum"], top=0.063, segments=14)


def parapet_low(b, m):
    """Пробитый край: кирпичи вынуты, вместо них лента «не входить»."""
    rnd = random.Random(22)
    for row in range(4):
        for k in range(7):
            x = -1.17 + k * 0.39 + (0.0 if row % 2 else 0.10)
            if x > 0.10 - row * 0.26:
                continue
            b.box("Brick", (0.37, 0.34 + rnd.uniform(-0.012, 0.012), 0.155), (x, 0, 0.085 + row * 0.168), m["masonry" if rnd.random() < 0.72 else "stone"], bevel=0.012)
    b.box("Cap", (0.62, 0.48, 0.11), (-1.04, 0, 0.73), m["stone"], bevel=0.02)
    for x in (0.44, 1.24):
        b.cylinder("Foot", 0.17, 0.07, (x, 0, 0.035), m["tyre"], segments=18, bevel=0.02)
        rod(b, "Post", (x, 0, 0.05), (x, 0, 0.84), 0.034, 0.034, m["orange"], 10)
        b.cylinder("Band", 0.040, 0.12, (x, 0, 0.56), m["white"], segments=12)
    for k in range(8):
        t = (k + 0.5) / 8
        sag = 0.10 * math.sin(t * math.pi)
        b.box("Tape", (0.104, 0.012, 0.085), (0.44 + 0.80 * t, 0, 0.72 - sag), m["hazard" if k % 2 else "black"], bevel=0).rotation_euler = (0, 0.36 * math.cos(t * math.pi), 0)
    rubble(b, m, ((0.30, -0.34, 1.0), (0.74, -0.30, 0.8), (0.16, 0.36, 0.7)), 9)


def exit_booth(b, m):
    """Будка с выходом на крышу: дверь приоткрыта, под ней кирпич, на крыше сирена."""
    b.box("Body", (1.50, 1.30, 1.94), (0, 0, 0.97), m["masonry"], bevel=0.03)
    rnd = random.Random(23)
    for _ in range(26):  # выступающие кирпичи на двух видимых стенах
        z = 0.14 + 0.155 * rnd.randint(0, 11)
        if rnd.random() < 0.5:
            x = rnd.choice((-0.60, -0.56, 0.58, 0.62))
            b.box("Brick", (0.22, 0.03, 0.12), (x, -0.66, z), m["stone" if rnd.random() < 0.3 else "masonry"], bevel=0.008)
        else:
            b.box("Brick", (0.03, 0.26, 0.12), (0.76, rnd.uniform(-0.48, 0.48), z), m["stone" if rnd.random() < 0.3 else "masonry"], bevel=0.008)
    b.box("Frame", (0.92, 0.06, 1.62), (0, -0.66, 0.81), m["steel_dark"], bevel=0.01)
    b.box("Inside", (0.76, 0.03, 1.50), (0, -0.69, 0.77), m["dawn"], bevel=0)
    for k in range(4):  # лестница вниз
        b.box("Step", (0.76, 0.02, 0.05), (0, -0.71, 0.14 + k * 0.17), m["ash"], bevel=0)
    door = b.box("Door", (0.76, 0.06, 1.48), (-0.66, -0.94, 0.77), m["teal"], bevel=0.015)
    door.rotation_euler = (0, 0, 1.05)
    b.box("Stop", (0.20, 0.12, 0.09), (-0.52, -1.20, 0.05), m["orange"], bevel=0.01)
    b.box("Roof", (1.72, 1.52, 0.13), (0, 0, 2.00), m["stone_dark"], bevel=0.03)
    b.box("Sign", (0.80, 0.08, 0.27), (0, -0.72, 1.80), m["green"], bevel=0.02)
    letters(b, "Word", "ВЫХОД", 0.20, (0, -0.768, 1.80), m["dawn"], extrude=0.008, bold=0.008)
    b.cylinder("Siren", 0.11, 0.15, (0.50, -0.40, 2.14), m["red_lamp"], top=0.09, segments=18)
    b.box("Meter", (0.05, 0.26, 0.36), (0.785, -0.24, 1.10), m["white_low"], bevel=0.02)
    rod(b, "Cable", (0.79, -0.24, 1.28), (0.79, -0.24, 1.92), 0.022, 0.022, m["black"], 8)


def coop(b, m):
    """Голубятня на ножках: стены, крыша, сетка гнёзд."""
    for x in (-0.66, 0.66):
        for y in (-0.34, 0.34):
            b.box("Leg", (0.11, 0.11, 0.50), (x, y, 0.25), m["wood_low"], bevel=0.01)
    b.merged("Planks", [((0.155, 0.86, 1.06), (-0.70 + i * 0.16, 0.03, 1.02), 0) for i in range(10)], [m["teal"]])
    b.box("Floor", (1.72, 1.06, 0.08), (0, 0, 0.50), m["wood"], bevel=0.01)
    for side in (-1, 1):
        top = b.box("Roof", (1.84, 0.74, 0.07), (0, side * 0.31, 1.72), m["rust"], bevel=0.01)
        top.rotation_euler = (side * -0.52, 0, 0)
    b.box("Board", (1.00, 0.05, 0.25), (0, -0.62, 1.60), m["white"], bevel=0.01)
    letters(b, "Word", "ГОЛУБИ", 0.17, (0, -0.652, 1.60), m["ash"], extrude=0.006, bold=0.006)
    # Единственный настоящий голубь сидит на коньке.
    b.sphere("Bird", 0.12, (0.48, 0, 2.02), m["white_low"], scale=(1.4, 0.8, 0.85))
    b.sphere("BirdHead", 0.070, (0.60, -0.03, 2.15), m["navy"])
    beak = b.cylinder("Beak", 0.024, 0.08, (0.68, -0.05, 2.14), m["hazard"], top=0.004, segments=8)
    beak.rotation_euler = (0, math.pi / 2, -0.3)
    b.sphere("Eye", 0.018, (0.62, -0.095, 2.17), m["lamp"])
    rod(b, "Tail", (0.34, 0.02, 2.02), (0.20, 0.03, 1.98), 0.06, 0.035, m["steel_dark"], 8)


def nests(b, m, is_full):
    for row in range(2):
        for k in range(4):
            x, z = -0.57 + k * 0.38, 0.78 + row * 0.44
            b.box("Hole", (0.33, 0.03, 0.36), (x, -0.425, z), m["ash"], bevel=0.02)
            b.box("Perch", (0.30, 0.12, 0.03), (x, -0.48, z - 0.19), m["wood"], bevel=0.005)
            if is_full:  # в гнёздах не голуби
                b.box("Drone", (0.20, 0.10, 0.11), (x, -0.46, z - 0.06), m["steel_dark"], bevel=0.03)
                b.sphere("Eye", 0.035, (x, -0.52, z - 0.05), m["red_lamp"])
                for side in (-1, 1):
                    b.cylinder("Rotor", 0.060, 0.012, (x + side * 0.085, -0.46, z + 0.03), m["steel"], segments=14)


def loft(b, m):
    """Голубятня, в гнёздах которой сидят дроны."""
    coop(b, m)
    nests(b, m, True)
    for side in (-1, 1):
        b.box("Hinge", (0.05, 0.06, 1.00), (side * 0.80, -0.42, 1.00), m["wood_low"], bevel=0.01)


def loft_open(b, m):
    """Дроны разлетелись: дверцы висят, на полу перья и гайки."""
    coop(b, m)
    nests(b, m, False)
    for side, lean in ((-1, 0.14), (1, -0.26)):
        door = b.box("Door", (0.60, 0.04, 0.92), (side * 1.06, -0.62, 0.96), m["wood_ply"], bevel=0.01)
        door.rotation_euler = (0, lean, side * -0.55)
    for x, y, turn in ((-0.40, -0.80, 0.4), (0.10, -0.96, 1.6), (0.52, -0.74, 2.5), (-0.10, -0.70, 3.0)):
        b.sphere("Feather", 0.085, (x, y, 0.02), m["white"], scale=(1.0, 0.28, 0.12)).rotation_euler = (0, 0, turn)
    for x, y in ((0.30, -0.92), (-0.26, -1.00), (0.70, -0.96)):
        b.cylinder("Nut", 0.045, 0.03, (x, y, 0.015), m["steel"], segments=6)


def tank(b, m):
    """Деревянная бочка с водой на железных ногах, течь заклеена лейкопластырем."""
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        rod(b, "Leg", (0.56 * math.cos(a), 0.56 * math.sin(a), 0.0), (0.48 * math.cos(a), 0.48 * math.sin(a), 0.94), 0.055, 0.050, m["steel_dark"], 8)
        c = a + math.pi / 2
        rod(b, "Brace", (0.55 * math.cos(a), 0.55 * math.sin(a), 0.12), (0.49 * math.cos(c), 0.49 * math.sin(c), 0.84), 0.022, 0.022, m["steel_dark"], 6)
    b.cylinder("Deck", 0.72, 0.09, (0, 0, 0.96), m["wood_low"], segments=28, bevel=0.01)
    count = 22
    for k in range(count):
        a = math.tau * k / count
        stave = b.box("Stave", (0.06, 0.182, 1.16), (0.62 * math.cos(a), 0.62 * math.sin(a), 1.58), m["wood" if k % 3 else "wood_low"], bevel=0.01)
        stave.rotation_euler = (0, 0, a)
    for z in (1.16, 1.56, 1.98):
        b.torus("Hoop", 0.660, 0.022, (0, 0, z), m["steel_dark"], segments=40, sides=7)
    b.cylinder("Roof", 0.80, 0.52, (0, 0, 2.42), m["rust"], top=0.03, segments=18)
    b.sphere("Ball", 0.06, (0, 0, 2.70), m["steel"])
    for lean in (0.7, -0.7):
        strap = b.box("Plaster", (0.34, 0.02, 0.10), (-0.10, -0.685, 1.40), m["skin"], bevel=0.02)
        strap.rotation_euler = (0, lean, -0.1)
    rod(b, "Pipe", (0.30, -0.44, 0.94), (0.30, -0.44, 0.0), 0.045, 0.045, m["copper"], 10)
    b.torus("Tap", 0.07, 0.018, (0.30, -0.52, 0.56), m["plum"], axis="Y", segments=16, sides=6)
    for z in (0.34, 0.20):
        b.sphere("Drop", 0.026, (0.18, -0.54, z), m["blue_lamp"], scale=(0.8, 0.8, 1.6))


def aircon(b, m):
    """Кондиционер с винтом: к решётке прилипла чья-то шляпа."""
    b.box("Foot", (1.10, 0.90, 0.10), (0, 0, 0.05), m["stone_dark"], bevel=0.02)
    b.box("Body", (1.02, 0.82, 0.78), (0, 0, 0.50), m["white_low"], bevel=0.03)
    b.merged("Slits", [((0.84, 0.02, 0.035), (0, -0.415, 0.24 + i * 0.075), 0) for i in range(5)], [m["ash"]])
    b.merged("Slits", [((0.02, 0.62, 0.035), (0.515, 0, 0.24 + i * 0.075), 0) for i in range(7)], [m["ash"]])
    b.box("Tag", (0.20, 0.02, 0.12), (0.34, -0.42, 0.74), m["hazard"], bevel=0.005)
    b.cylinder("Well", 0.35, 0.05, (0, 0, 0.905), m["ash"], segments=32)
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        blade = b.box("Blade", (0.27, 0.11, 0.015), (0.17 * math.cos(a), 0.17 * math.sin(a), 0.935), m["steel"], bevel=0.005)
        blade.rotation_euler = (0.25, 0, a)
    for r in (0.12, 0.24, 0.35):
        b.torus("Grille", r, 0.012, (0, 0, 0.965), m["steel_dark"], segments=34, sides=6)
    b.cylinder("Brim", 0.20, 0.022, (0.20, -0.16, 0.985), m["plum"], segments=24)
    b.cylinder("Crown", 0.115, 0.13, (0.20, -0.16, 1.06), m["plum"], top=0.10, segments=20, bevel=0.02)
    b.cylinder("Ribbon", 0.120, 0.035, (0.20, -0.16, 1.02), m["black"], segments=20)


def duct(b, m):
    """Вентиляционный короб на подставках: из люка торчат ноги застрявшего шпиона."""
    for x in (-1.06, 0.0, 1.06):
        b.box("Stand", (0.12, 0.60, 0.26), (x, 0, 0.13), m["steel_dark"], bevel=0.01)
    b.box("Duct", (2.72, 0.56, 0.50), (0, 0, 0.51), m["steel"], bevel=0.02)
    for x in (-1.30, -0.66, 0.0, 0.66, 1.30):
        b.box("Flange", (0.06, 0.64, 0.58), (x, 0, 0.51), m["steel_dark"], bevel=0.01)
    b.box("Hole", (0.44, 0.02, 0.34), (-0.33, -0.285, 0.52), m["ash"], bevel=0.01)
    lid = b.box("Lid", (0.44, 0.03, 0.34), (-0.60, -0.46, 0.20), m["steel_dark"], bevel=0.01)
    lid.rotation_euler = (-0.5, 0, 0.3)
    for x, lift in ((-0.42, 0.04), (-0.24, -0.05)):
        rod(b, "Leg", (x, -0.24, 0.55), (x - 0.02, -0.66, 0.52 + lift), 0.085, 0.074, m["canvas_blue"], 14)
        rod(b, "Sock", (x - 0.02, -0.65, 0.52 + lift), (x - 0.02, -0.76, 0.51 + lift), 0.064, 0.060, m["canvas_red"], 14)
        b.box("Shoe", (0.14, 0.11, 0.30), (x - 0.02, -0.82, 0.55 + lift), m["rust"], bevel=0.04)
        b.box("Sole", (0.15, 0.04, 0.31), (x - 0.02, -0.885, 0.55 + lift), m["white_low"], bevel=0.02)


def vents(b, m):
    """Грибки вытяжек: над одним сушится носок."""
    for x, y, tall, r in ((-0.36, 0.16, 0.80, 0.14), (0.10, 0.26, 1.10, 0.16), (0.38, -0.12, 0.56, 0.13)):
        b.cylinder("Flange", r + 0.09, 0.05, (x, y, 0.025), m["steel_dark"], segments=20)
        b.cylinder("Pipe", r, tall, (x, y, tall / 2), m["steel"], segments=20)
        b.cylinder("Hat", r + 0.13, 0.16, (x, y, tall + 0.11), m["steel_dark"], top=0.03, segments=22)
        for k in range(3):
            a = math.tau * k / 3
            rod(b, "Strut", (x + r * math.cos(a), y + r * math.sin(a), tall - 0.02), (x + (r + 0.06) * math.cos(a), y + (r + 0.06) * math.sin(a), tall + 0.06), 0.014, 0.014, m["steel_dark"], 6)
    b.box("Sock", (0.11, 0.05, 0.26), (-0.40, -0.04, 0.72), m["canvas_red"], bevel=0.03)
    b.box("Toe", (0.20, 0.05, 0.10), (-0.35, -0.04, 0.58), m["canvas_red"], bevel=0.03)
    b.box("Band", (0.12, 0.055, 0.05), (-0.40, -0.04, 0.80), m["white"], bevel=0.01)


def skylight(b, m):
    """Стеклянный фонарь крыши: внизу идёт вечеринка, на стекле тени танцующих."""
    b.box("Kerb", (1.84, 1.24, 0.24), (0, 0, 0.12), m["stone_dark"], bevel=0.02)
    for side in (-1, 1):
        pane = b.box("Pane", (1.64, 0.74, 0.03), (0, side * 0.27, 0.46), m["dawn"], bevel=0)
        pane.rotation_euler = (side * -0.66, 0, 0)
        for k in range(5):
            bar = b.box("Bar", (0.045, 0.78, 0.055), (-0.80 + k * 0.40, side * 0.275, 0.465), m["steel_dark"], bevel=0.005)
            bar.rotation_euler = (side * -0.66, 0, 0)
    b.box("Ridge", (1.72, 0.09, 0.08), (0, 0, 0.71), m["steel_dark"], bevel=0.01)
    for x, lean in ((-0.58, 0.3), (0.16, -0.25), (0.62, 0.2)):  # силуэты на ближнем скате
        for dx, dy, size in ((0.0, 0.0, (0.15, 0.24)), (0.02 * lean, 0.19, (0.105, 0.11)), (0.10, 0.10, (0.17, 0.05)), (-0.10, 0.14, (0.17, 0.05))):
            spot = V((x + dx, -0.30 + dy * 0.79 - 0.02, 0.455 + dy * 0.61))
            shade = b.box("Shade", (size[0], size[1], 0.012), spot, m["ash"], bevel=0.0)
            shade.rotation_euler = (0.66, 0, (lean + (0.5 if dx > 0.05 else -0.5 if dx < -0.05 else 0.0)))
            shade["plain"] = True
    for x in (-0.84, 0.84):
        wedge(b, "Gable", x, 0.04, 0.56, 0.22, 0.70, m["glass"])


def wedge(b, name, x, thick, half, low, high, mat):
    """Треугольный торец двускатной крыши поперёк X."""
    bm = bmesh.new()
    sides = [[bm.verts.new((x + dx, y, z)) for y, z in ((-half, low), (half, low), (0, high))] for dx in (-thick / 2, thick / 2)]
    bm.faces.new(sides[0])
    bm.faces.new(list(reversed(sides[1])))
    for k in range(3):
        n = (k + 1) % 3
        bm.faces.new((sides[0][k], sides[0][n], sides[1][n], sides[1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return b._object(name, bm, mat)


def cone(b, name, at, radius, drop, mats, sides=8):
    """Купол зонта: клинья двух цветов вперемежку."""
    for n, mat in enumerate(mats):
        bm = bmesh.new()
        top = at + V((0, 0, 0))
        for k in range(n, sides, len(mats)):
            a, c = math.tau * k / sides, math.tau * (k + 1) / sides
            mid = (a + c) / 2
            rim = [at + V((radius * math.cos(a), radius * math.sin(a), -drop)), at + V((radius * 0.94 * math.cos(mid), radius * 0.94 * math.sin(mid), -drop * 0.96)), at + V((radius * math.cos(c), radius * math.sin(c), -drop))]
            waist = [at + V(((q - at).x * 0.55, (q - at).y * 0.55, -drop * 0.36)) for q in rim]
            tip = bm.verts.new(top)
            high, low = [bm.verts.new(q) for q in waist], [bm.verts.new(q) for q in rim]
            under = [bm.verts.new(q - V((0, 0, 0.02))) for q in rim]
            for i in range(2):
                bm.faces.new((tip, high[i], high[i + 1]))
                bm.faces.new((high[i], low[i], low[i + 1], high[i + 1]))
                bm.faces.new((low[i], under[i], under[i + 1], low[i + 1]))
        b._object(name, bm, mat)


def marquee(b, m):
    """Вывеска на ферме: «КИНО» из лампочек, последняя буква сорвалась и висит на проводе."""
    for x in (-1.10, 0.0, 1.10):
        rod(b, "Post", (x, 0.10, 0.0), (x, 0.10, 1.90), 0.045, 0.045, m["steel_dark"], 8)
        rod(b, "Prop", (x, 0.62, 0.0), (x, 0.12, 1.30), 0.032, 0.032, m["steel_dark"], 8)
    for z in (0.56, 0.80, 1.90):
        b.box("Rail", (2.46, 0.05, 0.05), (0, 0.08, z), m["steel_dark"], bevel=0.005)
    for k in range(9):
        rod(b, "Cross", (-1.10 + k * 0.245, 0.08, 0.56 if k % 2 else 0.80), (-0.86 + k * 0.245, 0.08, 0.80 if k % 2 else 0.56), 0.016, 0.016, m["steel_dark"], 6)
    strokes = {
        "К": [((-0.16, 0.0), (-0.16, 0.9)), ((-0.12, 0.45), (0.18, 0.9)), ((-0.12, 0.45), (0.18, 0.0))],
        "И": [((-0.18, 0.0), (-0.18, 0.9)), ((0.18, 0.0), (0.18, 0.9)), ((-0.18, 0.08), (0.18, 0.82))],
        "Н": [((-0.18, 0.0), (-0.18, 0.9)), ((0.18, 0.0), (0.18, 0.9)), ((-0.18, 0.45), (0.18, 0.45))],
    }
    for word, x in (("К", -0.88), ("И", -0.30), ("Н", 0.28)):
        for one, two in strokes[word]:
            bulbs(b, m, V((x + one[0], -0.02, 0.92 + one[1])), V((x + two[0], -0.02, 0.92 + two[1])))
    ring = [V((0.96 + 0.20 * math.cos(a), -0.02, 0.86 + 0.42 * math.sin(a))) for a in [math.tau * k / 10 + 0.25 for k in range(11)]]
    lean = [V((0.96 + (q.x - 0.96) * 0.92 - (q.z - 0.86) * 0.38, q.y, 0.80 + (q.z - 0.86) * 0.92 + (q.x - 0.96) * 0.38)) for q in ring]
    for one, two in zip(lean, lean[1:]):
        bulbs(b, m, one, two, 1)
    rod(b, "Wire", (1.06, 0.04, 1.90), (0.84, -0.02, 1.20), 0.016, 0.016, m["black"], 6)


def bulbs(b, m, one, two, count=4):
    """Палка буквы и лампочки на ней."""
    rod(b, "Stroke", one, two, 0.085, 0.085, m["canvas_red"], 10)
    for k in range(count):
        b.sphere("Bulb", 0.032, one.lerp(two, (k + 0.5) / count) + V((0, -0.080, 0)), m["lamp"])


def skyline(b, m):
    """Ночной город за краем крыши: фанерные дома на подпорках, окна — лампочки, луна на палке."""
    b.box("Base", (2.72, 0.10, 0.12), (0, 0, 0.06), m["wood_low"], bevel=0.01)
    rnd = random.Random(24)
    houses = ((-1.16, 0.40, 1.10), (-0.78, 0.36, 1.62), (-0.40, 0.42, 0.92), (0.00, 0.38, 1.90), (0.40, 0.42, 1.24), (0.80, 0.38, 1.54), (1.17, 0.36, 0.86))
    for n, (x, wide, tall) in enumerate(houses):
        y = -0.03 * (n % 2)
        b.box("House", (wide, 0.045, tall), (x, y, tall / 2 + 0.04), m["city" if n % 2 else "city_low"], bevel=0.004)
        b.box("Edge", (0.022, 0.050, tall - 0.02), (x + wide / 2, y + 0.004, tall / 2 + 0.04), m["wood_ply"], bevel=0)  # торец фанеры
        for row in range(int((tall - 0.2) / 0.19)):
            for k in range(3):
                if rnd.random() < 0.56:
                    window = b.box("Window", (0.060, 0.012, 0.085), (x - 0.10 + k * 0.10, y - 0.028, 0.22 + row * 0.19), m["lamp" if rnd.random() < 0.7 else "blue_lamp"], bevel=0)
                    window["plain"] = True
    rod(b, "Spire", (0.0, -0.03, 1.90), (0.0, -0.03, 2.22), 0.022, 0.010, m["steel"], 6)
    b.sphere("Beacon", 0.040, (0.0, -0.03, 2.24), m["red_lamp"])
    rod(b, "MoonPole", (-0.44, 0.06, 0.10), (-0.44, 0.06, 1.96), 0.018, 0.018, m["wood"], 6)
    b.cylinder("Moon", 0.20, 0.03, (-0.44, 0.03, 2.06), m["cold"], axis="Y", segments=28)
    for x in (-0.90, 0.20, 1.00):
        rod(b, "Prop", (x, 0.04, 0.90), (x, 0.62, 0.0), 0.030, 0.030, m["wood"], 8)
        b.box("Bag", (0.26, 0.20, 0.12), (x, 0.62, 0.06), m["canvas"], bevel=0.04)


def cushion(b, m):
    """Надувной мат для падений: крест в середине, на нём уже кто-то лежит."""
    for x in (-0.66, 0.0, 0.66):
        b.box("Cell", (0.67, 1.66, 0.44), (x, 0, 0.24), m["mat"], bevel=0.11)
    b.box("Skirt", (2.06, 1.70, 0.14), (0, 0, 0.07), m["mat_low"], bevel=0.05)
    for lean in (0.72, -0.72):
        mark = b.box("Cross", (1.30, 0.15, 0.014), (0, 0, 0.465), m["hazard"], bevel=0.0)
        mark.rotation_euler = (0, 0, lean)
    for x in (-0.94, 0.94):
        b.torus("Grip", 0.08, 0.018, (x, -0.84, 0.26), m["white"], axis="Y", segments=16, sides=6)
    # Манекен в майке: руки в стороны, одна нога отвалилась.
    b.sphere("Chest", 0.20, (-0.06, 0.10, 0.60), m["white"], scale=(0.95, 1.25, 0.62))
    b.sphere("Head", 0.115, (-0.04, 0.48, 0.62), m["skin"])
    b.sphere("Hair", 0.120, (-0.04, 0.52, 0.64), m["wood_low"], scale=(1.0, 0.8, 0.9))
    for side in (-1, 1):
        rod(b, "Arm", (-0.06 + side * 0.17, 0.22, 0.62), (-0.06 + side * 0.58, 0.40, 0.54), 0.055, 0.045, m["skin"], 12)
        b.sphere("Hand", 0.060, (-0.06 + side * 0.60, 0.41, 0.54), m["skin"])
    b.sphere("Hips", 0.17, (-0.06, -0.16, 0.58), m["navy"], scale=(1.0, 0.9, 0.65))
    rod(b, "Leg", (-0.14, -0.20, 0.58), (-0.22, -0.66, 0.53), 0.080, 0.058, m["navy"], 12)
    rod(b, "Lost", (0.34, -0.40, 0.53), (0.66, -0.66, 0.53), 0.075, 0.056, m["navy"], 12)
    b.cylinder("Blower", 0.15, 0.26, (1.20, -0.52, 0.17), m["orange"], axis="X", segments=20, bevel=0.02)
    b.cylinder("Mouth", 0.085, 0.18, (1.02, -0.52, 0.15), m["black"], axis="X", segments=16)


def wind_machine(b, m):
    """Ветродуй на тележке: винт в клетке, на нём ленточки, чтобы ветер было видно."""
    b.box("Cart", (0.72, 1.00, 0.10), (0.08, 0, 0.24), m["steel_dark"], bevel=0.02)
    for x in (-0.20, 0.36):
        for y in (-0.44, 0.44):
            b.cylinder("Wheel", 0.13, 0.07, (x, y, 0.13), m["tyre"], axis="Y", segments=18)
    b.box("Motor", (0.44, 0.36, 0.40), (0.24, 0, 0.94), m["orange"], bevel=0.05)
    for y in (-0.34, 0.34):
        rod(b, "Post", (0.08, y, 0.28), (0.02, y * 1.5, 0.96), 0.040, 0.040, m["steel_dark"], 8)
    for x in (-0.10, 0.10):
        b.torus("Hoop", 0.60, 0.034, (x, 0, 0.96), m["hazard"], axis="X", segments=40, sides=8)
    for k in range(6):
        a = math.tau * k / 6 + 0.2
        blade = b.box("Blade", (0.03, 0.17, 0.46), (0, 0.28 * math.sin(a), 0.96 + 0.28 * math.cos(a)), m["steel"], bevel=0.01)
        blade.rotation_euler = (-a, 0, 0)
    b.sphere("Hub", 0.10, (-0.03, 0, 0.96), m["plum"])
    for k in range(10):
        a = math.tau * k / 10
        rod(b, "Wire", (-0.13, 0.08 * math.sin(a), 0.96 + 0.08 * math.cos(a)), (-0.11, 0.59 * math.sin(a), 0.96 + 0.59 * math.cos(a)), 0.010, 0.010, m["steel_dark"], 5)
    for y, z, tone in ((-0.36, 1.10, "canvas_red"), (-0.10, 1.34, "white"), (0.20, 0.72, "canvas_red"), (0.36, 1.16, "white")):
        at = V((-0.14, y, z))
        for k in range(4):
            to = V((-0.14 - 0.15 * (k + 1), y + 0.05 * math.sin(k * 1.8 + y * 9), z + 0.05 * math.cos(k * 1.6 + y * 7)))
            rod(b, "Ribbon", at, to, 0.020, 0.018, m[tone], 6)
            at = to


def antenna(b, m):
    """Антенна из кухни: вместо тарелки сковорода с яичницей, на концах усов фольга."""
    b.cylinder("Foot", 0.26, 0.20, (0, 0, 0.10), m["stone_dark"], segments=10, bevel=0.02)
    rod(b, "Mast", (0, 0, 0.16), (0, 0, 2.50), 0.050, 0.030, m["steel_dark"])
    for k, (z, wide) in enumerate(((2.32, 0.46), (2.08, 0.60), (1.84, 0.74))):
        rod(b, "Rib", (-wide, 0, z), (wide, 0, z), 0.020, 0.020, m["steel"], 6)
        for side in (-1, 1):
            b.sphere("Foil", 0.055, (side * wide, 0, z), m["white"], scale=(1.1, 0.8, 0.8))
    at = mathutils.Matrix.Translation((-0.02, -0.16, 1.26)) @ mathutils.Matrix.Rotation(-0.30, 4, "X")
    for name, radius, deep, y, tone in (("Pan", 0.36, 0.10, 0.0, "black"), ("Bottom", 0.31, 0.02, -0.055, "steel_dark")):
        b.cylinder(name, radius, deep, (0, y, 0), m[tone], axis="Y", segments=32, bevel=0.01).matrix_world = at @ mathutils.Matrix.Translation((0, y, 0)) @ mathutils.Matrix.Rotation(math.pi / 2, 4, "X")
    b.sphere("Egg", 0.19, at @ V((0.02, -0.075, 0.0)), m["white"], scale=(1.15, 0.12, 0.90))
    b.sphere("Yolk", 0.075, at @ V((0.05, -0.10, 0.02)), m["hazard"], scale=(1, 0.45, 1))
    rod(b, "Handle", at @ V((0.26, 0, 0.26)), at @ V((0.60, 0, 0.60)), 0.040, 0.034, m["wood"], 8)
    b.sphere("Beacon", 0.065, (0, 0, 2.56), m["red_lamp"])
    for a in (0.6, 2.7, 4.6):
        rod(b, "Guy", (0, 0, 1.66), (0.60 * math.cos(a), 0.60 * math.sin(a), 0.02), 0.010, 0.010, m["rope"], 5)


def laundry(b, m):
    """Бельё героя боевика: пять одинаковых порванных маек и трусы в сердечко."""
    for x in (-1.20, 1.20):
        b.cylinder("Foot", 0.18, 0.12, (x, 0, 0.06), m["tyre"], segments=18, bevel=0.03)
        rod(b, "Post", (x, 0, 0.08), (x, 0, 1.56), 0.036, 0.036, m["wood"], 8)
        b.box("Arm", (0.05, 0.50, 0.05), (x, 0, 1.52), m["wood"], bevel=0.005)
    spots = [(-1.20, 1.52)] + [(-0.96 + k * 0.48, 1.44 - 0.05 * math.sin(k / 4 * math.pi)) for k in range(5)] + [(1.20, 1.52)]
    for one, two in zip(spots, spots[1:]):
        rod(b, "Line", (one[0], -0.10, one[1]), (two[0], -0.10, two[1]), 0.012, 0.012, m["rope"], 5)
    for k, x in enumerate((-0.90, -0.46, 0.44, 0.88)):
        z = 1.38 - 0.02 * (k % 2)
        sway = 0.10 * math.sin(k * 2.1)
        shirt = b.box("Vest", (0.34, 0.035, 0.46), (x, -0.12 - 0.03 * (k % 2), z - 0.36), m["white" if k % 2 else "canvas"], bevel=0.015)
        shirt.rotation_euler = (sway, 0, 0)
        for side in (-1, 1):
            b.box("Strap", (0.075, 0.035, 0.18), (x + side * 0.105, -0.11, z - 0.06), m["white" if k % 2 else "canvas"], bevel=0.01)
            b.box("Peg", (0.03, 0.05, 0.09), (x + side * 0.105, -0.11, z + 0.05), m["orange"], bevel=0.005)
        for dx, dz in ((-0.08, 0.10), (0.06, -0.04)):  # дыры от пуль, аккуратно обмётанные
            b.cylinder("Hole", 0.030, 0.05, (x + dx, -0.13 - 0.03 * (k % 2), z - 0.36 + dz), m["ash"], axis="Y", segments=12)
    b.box("Shorts", (0.40, 0.04, 0.20), (-0.01, -0.12, 1.25), m["canvas_red"], bevel=0.015)
    for side in (-1, 1):
        b.box("ShortsLeg", (0.18, 0.04, 0.16), (-0.01 + side * 0.11, -0.12, 1.09), m["canvas_red"], bevel=0.015)
        b.box("Peg", (0.03, 0.05, 0.09), (-0.01 + side * 0.15, -0.11, 1.38), m["orange"], bevel=0.005)
        for z in (1.25, 1.09):
            for dx in (-0.022, 0.022):
                b.sphere("Heart", 0.030, (-0.01 + side * 0.10 + dx, -0.146, z + 0.012), m["white"], scale=(1, 0.3, 1))
            b.sphere("Heart", 0.030, (-0.01 + side * 0.10, -0.146, z - 0.014), m["white"], scale=(1, 0.3, 1.1))
    b.cylinder("Basin", 0.24, 0.20, (0.52, -0.52, 0.10), m["teal"], top=0.31, segments=24)
    lump(b, "Wash", (0.52, -0.52, 0.22), (0.24, 0.24, 0.10), m["canvas"], 5, 0.2)


def deal(b, m):
    """Место сделки: складной столик, чемодан денег (верхние настоящие, ниже газета), две табуретки."""
    for x in (-0.44, 0.44):
        rod(b, "Leg", (x, -0.28, 0.0), (x * 0.9, 0.28, 0.66), 0.026, 0.026, m["steel"], 8)
        rod(b, "Leg", (x, 0.28, 0.0), (x * 0.9, -0.28, 0.66), 0.026, 0.026, m["steel"], 8)
    b.box("Top", (1.10, 0.72, 0.06), (0, 0, 0.69), m["wood_ply"], bevel=0.015)
    b.box("Case", (0.66, 0.44, 0.14), (-0.06, -0.02, 0.79), m["black"], bevel=0.02)
    lid = b.box("Lid", (0.66, 0.08, 0.42), (-0.06, 0.24, 1.04), m["black"], bevel=0.02)
    lid.rotation_euler = (-0.22, 0, 0)
    b.box("Lining", (0.58, 0.02, 0.34), (-0.06, 0.19, 1.04), m["canvas_red"], bevel=0.01).rotation_euler = (-0.22, 0, 0)
    for i in range(3):
        for j in range(2):
            x, y = -0.26 + i * 0.20, -0.12 + j * 0.19
            b.box("Paper", (0.17, 0.16, 0.05), (x, y, 0.875), m["canvas"], bevel=0.004)
            b.box("Money", (0.17, 0.16, 0.022), (x, y, 0.915), m["money"], bevel=0.004)
            b.box("Band", (0.05, 0.165, 0.030), (x, y, 0.916), m["white"], bevel=0.002)
    for x, y, tone in ((-0.84, -0.10, "plum"), (0.82, 0.06, "teal")):
        b.cylinder("Seat", 0.21, 0.07, (x, y, 0.46), m[tone], segments=22, bevel=0.02)
        for k in range(3):
            a = math.tau * k / 3 + 0.5
            rod(b, "StoolLeg", (x + 0.12 * math.cos(a), y + 0.12 * math.sin(a), 0.44), (x + 0.21 * math.cos(a), y + 0.21 * math.sin(a), 0.0), 0.022, 0.022, m["steel"], 7)
    for x, y, turn in ((0.16, -0.58, 0.3), (-0.34, -0.66, 1.2), (0.50, -0.50, 2.2)):
        b.box("Note", (0.19, 0.09, 0.008), (x, y, 0.008), m["money"], bevel=0).rotation_euler = (0, 0, turn)
    b.cylinder("Thermos", 0.065, 0.26, (0.42, 0.18, 0.85), m["canvas_red"], segments=18, bevel=0.01)
    b.cylinder("Cup", 0.060, 0.08, (0.42, 0.18, 1.01), m["steel"], top=0.050, segments=18)


def garden(b, m):
    """Огород сторожа: помидоры в покрышках, пугало в каске."""
    for x, y, tone in ((-0.36, 0.10, "tyre"), (0.38, -0.06, "tyre")):
        for z in (0.10, 0.27):
            b.torus("Tyre", 0.28, 0.095, (x, y, z), m[tone], segments=30, sides=10)
        b.cylinder("Soil", 0.25, 0.10, (x, y, 0.28), m["wood_low"], segments=22)
        rod(b, "Stake", (x, y, 0.28), (x + 0.03, y, 1.10), 0.018, 0.018, m["wood"], 6)
        rnd = random.Random(int(x * 100))
        for k in range(11):
            a, z = rnd.uniform(0, math.tau), 0.46 + 0.055 * k
            r = 0.17 - 0.008 * k
            leaf = b.sphere("Leaf", 0.115, (x + r * math.cos(a), y + r * math.sin(a), z), m["leaf"], scale=(1.15, 0.75, 0.42))
            leaf.rotation_euler = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), a)
        for k in range(5):
            a = -math.pi / 2 + rnd.uniform(-1.3, 1.3)
            b.sphere("Tomato", 0.062, (x + 0.20 * math.cos(a), y + 0.20 * math.sin(a), 0.50 + 0.11 * k), m["tomato"])
    b.cylinder("Can", 0.11, 0.20, (0.02, -0.42, 0.10), m["teal"], segments=18, bevel=0.01)
    rod(b, "Spout", (-0.08, -0.44, 0.06), (-0.26, -0.50, 0.24), 0.026, 0.020, m["teal"], 8)
    b.cylinder("Rose", 0.030, 0.05, (-0.28, -0.505, 0.26), m["teal"], top=0.055, segments=12).rotation_euler = (0, -0.8, 0)


def sunbed(b, m):
    """Шезлонг и зонтик: сторож загорает под прожектором."""
    for y in (-0.28, 0.28):
        rod(b, "Rail", (-0.86, y, 0.28), (0.46, y, 0.28), 0.028, 0.028, m["white"], 8)
        rod(b, "RailUp", (0.40, y, 0.28), (0.92, y, 0.78), 0.028, 0.028, m["white"], 8)
        for x in (-0.74, 0.36):
            rod(b, "Leg", (x, y, 0.28), (x - 0.05, y, 0.0), 0.024, 0.024, m["white"], 8)
    for k in range(7):
        b.box("Strip", (0.17, 0.60, 0.04), (-0.78 + k * 0.19, 0, 0.32), m["canvas_blue" if k % 2 else "white"], bevel=0.015)
    for k in range(4):
        slat = b.box("Strip", (0.18, 0.60, 0.04), (0.50 + k * 0.125, 0, 0.42 + k * 0.118), m["white" if k % 2 else "canvas_blue"], bevel=0.015)
        slat.rotation_euler = (0, -0.76, 0)
    rod(b, "Pole", (0.30, 0.50, 0.0), (0.22, 0.44, 1.72), 0.030, 0.026, m["wood"], 8)
    cone(b, "Shade", V((0.22, 0.44, 1.88)), 0.74, 0.34, (m["canvas_red"], m["white"]))
    b.sphere("Knob", 0.05, (0.22, 0.44, 1.88), m["hazard"])
    for side in (-1, 1):
        b.box("Slipper", (0.24, 0.10, 0.04), (-0.60, -0.50 + side * 0.07, 0.03), m["orange"], bevel=0.015)
    b.box("Radio", (0.14, 0.34, 0.20), (0.10, -0.52, 0.10), m["navy"], bevel=0.02)
    for dy in (-0.09, 0.09):
        b.cylinder("Speaker", 0.060, 0.02, (0.175, -0.52 + dy, 0.10), m["steel"], axis="X", segments=16)
    rod(b, "Aerial", (0.10, -0.38, 0.20), (0.06, -0.26, 0.54), 0.008, 0.008, m["steel"], 5)


def boxes(b, m):
    """Коробки реквизита: «гром», «стекло, сахарное»."""
    for x, y, z, size, tone, turn in ((-0.26, 0.10, 0.0, (0.72, 0.58, 0.50), "wood_ply", 0.0), (0.44, 0.16, 0.0, (0.54, 0.50, 0.42), "wood", 0.2), (-0.20, 0.12, 0.50, (0.56, 0.48, 0.38), "wood_ply", -0.14)):
        box = b.box("Box", size, (x, y, z + size[2] / 2), m[tone], bevel=0.015)
        box.rotation_euler = (0, 0, turn)
        tape = b.box("Tape", (0.09, size[1] + 0.012, size[2] + 0.012), (x, y, z + size[2] / 2), m["canvas"], bevel=0.005)
        tape.rotation_euler = (0, 0, turn)
    letters(b, "Word", "ГРОМ", 0.17, (-0.42, -0.200, 0.25), m["navy"], extrude=0.005, bold=0.005)
    b.box("Sheet", (0.62, 0.02, 0.40), (0.50, -0.42, 0.21), m["steel"], bevel=0.005).rotation_euler = (-0.25, 0, 0.25)  # жесть для грома
    b.box("Megaphone", (0.16, 0.12, 0.10), (-0.12, 0.08, 0.94), m["white"], bevel=0.02)
    horn = b.cylinder("Horn", 0.05, 0.24, (-0.30, 0.04, 0.96), m["orange"], top=0.13, segments=20)
    horn.rotation_euler = (0, -math.pi / 2, 0.22)


def roof_lamp(b, m):
    """Съёмочный прожектор на треноге."""
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        rod(b, "Leg", (0, 0, 0.90), (0.38 * math.cos(a), 0.38 * math.sin(a), 0.0), 0.028, 0.024, m["steel_dark"], 8)
        b.box("Bag", (0.18, 0.13, 0.08), (0.36 * math.cos(a), 0.36 * math.sin(a), 0.07), m["canvas"], bevel=0.03)
    rod(b, "Mast", (0, 0, 0.70), (0, 0, 1.94), 0.034, 0.030, m["steel"], 10)
    b.cylinder("Can", 0.24, 0.34, (0, -0.02, 2.10), m["black"], axis="Y", segments=26, bevel=0.02)
    b.cylinder("Glow", 0.20, 0.03, (0, -0.20, 2.10), m["cold"], axis="Y", segments=26)
    for side, lean in ((-1, 0.5), (1, -0.5)):
        b.box("Flap", (0.05, 0.24, 0.40), (side * 0.30, -0.29, 2.10), m["steel_dark"], bevel=0.01).rotation_euler = (0, 0, -lean)
    b.box("FlapTop", (0.42, 0.24, 0.04), (0, -0.29, 2.38), m["steel_dark"], bevel=0.01).rotation_euler = (-0.5, 0, 0)


def pad_lamp(b, m):
    """Посадочный огонёк в клетке."""
    b.cylinder("Foot", 0.17, 0.08, (0, 0, 0.04), m["hazard"], segments=18, bevel=0.02)
    b.cylinder("Glass", 0.10, 0.17, (0, 0, 0.16), m["blue_lamp"], top=0.075, segments=16)
    for k in range(4):
        a = math.tau * k / 4 + 0.4
        rod(b, "Bar", (0.13 * math.cos(a), 0.13 * math.sin(a), 0.06), (0.09 * math.cos(a), 0.09 * math.sin(a), 0.28), 0.013, 0.013, m["steel"], 6)
    b.torus("Ring", 0.09, 0.014, (0, 0, 0.28), m["steel"], segments=18, sides=6)


def pad_mark(b, m):
    """Посадочный круг, намалёванный валиком: буква Н и потёки краски."""
    for radius, wide, tone in ((1.80, 0.15, "hazard"), (1.50, 0.06, "white")):
        count = 56
        for k in range(count):
            a = math.tau * k / count
            if tone == "hazard" and k % 14 in (0, 1):
                continue
            bit = b.box("Arc", (wide, math.tau * radius / count * 1.03, 0.008), (radius * math.cos(a), radius * math.sin(a), 0.005), m[tone], bevel=0)
            bit.rotation_euler = (0, 0, a)
            bit["plain"] = True
    for size, at in (((0.26, 1.60), (-0.46, 0)), ((0.26, 1.60), (0.46, 0)), ((0.70, 0.26), (0, 0))):
        b.box("Bar", (*size, 0.009), (*at, 0.0055), m["white"], bevel=0)["plain"] = True


def chopper(b, m):
    """Вертолёт из фанеры: винт от люстры рисует игра (fx/chopper.gd), полозья — лыжи, хвост — водосточная труба,
    хвостовой винт — кухонный вентилятор. Носом вдоль X. В сценках не стоит."""
    for y in (-0.42, 0.42):
        rod(b, "Ski", (-0.72, y, 0.05), (0.86, y, 0.05), 0.045, 0.045, m["canvas_red"], 8)
        rod(b, "Tip", (0.86, y, 0.05), (1.10, y, 0.20), 0.043, 0.020, m["canvas_red"], 8)
        for x in (-0.38, 0.44):
            rod(b, "Strut", (x, y, 0.08), (x * 0.9, y * 0.72, 0.46), 0.030, 0.030, m["steel_dark"], 8)
    b.box("Cabin", (1.34, 0.86, 0.84), (0.02, 0, 0.84), m["wood_ply"], bevel=0.10)
    b.sphere("Nose", 0.44, (0.66, 0, 0.74), m["teal"], scale=(0.86, 0.96, 0.78))
    b.box("Stripe", (1.24, 0.885, 0.20), (0.0, 0, 0.62), m["teal"], bevel=0.02)
    for y in (-0.44, 0.44):
        b.box("Window", (0.60, 0.02, 0.40), (0.20, y, 1.00), m["lamp"], bevel=0.02)
        b.box("Patch", (0.34, 0.025, 0.26), (-0.42, y, 0.98), m["steel"], bevel=0.01)
    b.sphere("Windscreen", 0.37, (0.62, 0, 1.00), m["glass"], scale=(0.80, 1.08, 0.74))
    for y in (-0.16, 0.16):
        b.sphere("Shine", 0.07, (0.90, y, 1.06), m["blue_lamp"], scale=(0.3, 0.8, 1.2))
    # Пилот — манекен с усами и в наушниках.
    b.box("Torso", (0.10, 0.024, 0.16), (0.14, -0.452, 0.90), m["ash"], bevel=0.03)
    b.sphere("Pilot", 0.105, (0.16, -0.455, 1.06), m["ash"], scale=(1, 0.12, 1.1))
    b.box("Ear", (0.07, 0.03, 0.10), (0.16, -0.468, 1.06), m["canvas_red"], bevel=0.02)
    for k in range(7):  # скотч крест-накрест
        b.box("Tape", (0.10, 0.02, 0.06), (-0.58 + k * 0.03, -0.452, 0.78 + k * 0.05), m["canvas"], bevel=0).rotation_euler = (0, -1.0, 0)
    rod(b, "Boom", (-0.56, 0, 0.98), (-1.74, 0, 1.16), 0.150, 0.085, m["steel"], 16)
    for t in (0.3, 0.62):
        at = V((-0.56, 0, 0.98)).lerp(V((-1.74, 0, 1.16)), t)
        rod(b, "Joint", at - V((0.03, 0, -0.004)), at + V((0.03, 0, 0.004)), 0.160 - 0.05 * t, 0.158 - 0.05 * t, m["steel_dark"], 16)
    fin = b.box("Fin", (0.30, 0.05, 0.50), (-1.80, 0, 1.36), m["wood_ply"], bevel=0.02)
    fin.rotation_euler = (0, -0.35, 0)
    b.torus("FanRing", 0.24, 0.018, (-1.78, -0.10, 1.20), m["white"], axis="Y", segments=30, sides=7)
    for k in range(4):
        a = math.tau * k / 4 + 0.4
        blade = b.box("FanBlade", (0.09, 0.02, 0.18), (-1.78 + 0.11 * math.sin(a), -0.10, 1.20 + 0.11 * math.cos(a)), m["teal"], bevel=0.01)
        blade.rotation_euler = (0.0, a, 0)
    b.sphere("FanHub", 0.045, (-1.78, -0.13, 1.20), m["white"])
    for k in range(6):
        b.sphere("Garland", 0.032, (-0.62 - k * 0.20, -0.14 + 0.012 * k, 0.94 + k * 0.03 - 0.03 * (k % 2)), m[("red_lamp", "lamp", "blue_lamp")[k % 3]])
    rod(b, "Shaft", (0, 0, 1.24), (0, 0, 1.56), 0.055, 0.045, m["copper"], 12)
    b.sphere("Bowl", 0.13, (0, 0, 1.60), m["copper"], scale=(1, 1, 0.7))
    # Прожектор — настольная лампа под носом.
    rod(b, "LampArm", (0.80, -0.10, 0.50), (0.98, -0.16, 0.36), 0.024, 0.024, m["steel"], 8)
    shade = b.cylinder("LampShade", 0.17, 0.20, (1.04, -0.18, 0.28), m["green"], top=0.06, segments=20)
    shade.rotation_euler = (0, -0.25, 0)
    b.sphere("LampGlow", 0.12, (1.05, -0.18, 0.20), m["cold"], scale=(1, 1, 0.5))


ITEMS = [
    parapet, parapet_low, exit_booth, loft, loft_open, tank, aircon, duct, vents, skylight, marquee, skyline, cushion, wind_machine,
    antenna, laundry, deal, garden, sunbed, boxes, roof_lamp, pad_lamp, pad_mark, film_camera, chopper,
]
LOOK = {
    "colors": COLORS,
    "turned": {"film_camera": -0.2, "aircon": -0.7, "vents": -0.4, "antenna": -0.35, "garden": -0.4, "boxes": -0.5, "roof_lamp": -0.45, "deal": -0.6, "pad_lamp": -0.3, "wind_machine": 0.75},
    "sky": ("#5a4a86", 0.66),
    "suns": [
        ("Moon", "#c4c2ff", 4.8, (0.8, 0.55, -0.9), 0.15),
        ("Rim", "#ff9060", 4.2, (-1.0, -0.8, -0.35), 0.3),  # полоса рассвета за городом
    ],
}

if __name__ == "__main__":
    run(ITEMS, LOOK)
