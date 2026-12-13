"""Декорации арены «Ужасы», место третье: склеп под замком, в котором снимают кино. Запуск и ракурс — в set_kit.py.
Свечи, прутья и щебень — общие с замком (castle_set.py)."""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
from castle_set import candle, rod, rubble  # noqa: E402
from set_kit import V, bricks, film_camera, lump, run, slab  # noqa: E402

COLORS = {
    "stone": ("#6f8288", 0.9),
    "stone_dark": ("#3f5058", 0.95),
    "masonry": ("#65777e", 0.9),
    "carve": ("#16232a", 1.0),
    "moss": ("#3d7a5c", 1.0),
    "earth": ("#3a3338", 1.0),
    "wood": ("#6b5048", 0.8),
    "wood_dark": ("#3c2e34", 0.85),
    "bone": ("#c9c4b0", 0.75),
    "bone_low": ("#948f86", 0.8),
    "copper": ("#9a7a42", 0.45, 0.5),
    "steel": ("#8796a4", 0.35, 0.6),
    "steel_dark": ("#4c5a6c", 0.4, 0.6),
    "canvas_wine": ("#6c2440", 0.9),
    "wax": ("#dccfb6", 0.6),
    "ash": ("#0c1418", 1.0),
    "clay": ("#8a6450", 0.85),
    "clay_low": ("#5c4440", 0.9),
    "water": ("#1f5a50", 0.15, 0.0, "#1c6a58", 0.35),
    "fire": ("#ffb347", 0.5, 0.0, "#ffae3d", 7.0),
    "ember": ("#ff7a2a", 0.5, 0.0, "#ff6a1c", 3.0),
    "ghost": ("#58e0a0", 0.5, 0.0, "#4adc98", 3.2),
    "gloom": ("#16523e", 0.5, 0.0, "#1a5c44", 0.40),
}


def skull(b, m, at, r=0.12, face=-math.pi / 2, mat="bone"):
    """Череп лицом в сторону face (угол на земле)."""
    x, y, z = at
    c, s = math.cos(face), math.sin(face)
    b.sphere("Skull", r, (x, y, z), m[mat], scale=(1, 1, 0.95))
    b.box("Jaw", (r * 1.05, r * 1.05, r * 0.62), (x + c * r * 0.38, y + s * r * 0.38, z - r * 0.72), m[mat], bevel=r * 0.22).rotation_euler = (0, 0, face)
    for side in (-1, 1):
        a = face + side * 0.44
        b.sphere("Eye", r * 0.30, (x + math.cos(a) * r * 0.86, y + math.sin(a) * r * 0.86, z + r * 0.02), m["carve"])
    b.sphere("Nose", r * 0.13, (x + c * r * 1.0, y + s * r * 1.0, z - r * 0.28), m["carve"])


def bone(b, m, a, c, r=0.028, mat="bone"):
    rod(b, "Bone", a, c, r, r, m[mat], 8)
    for end in (a, c):
        b.sphere("Knob", r * 1.7, end, m[mat], scale=(1.15, 1.15, 0.9))


def tomb(b, m, lid_turn=0.0, shift=(0, 0), lit=False):
    """Каменный гроб с лежащей фигурой на крышке."""
    b.box("Step", (1.24, 2.34, 0.14), (0, 0, 0.07), m["stone_dark"], bevel=0.03)
    b.box("Body", (0.96, 2.04, 0.58), (0, 0, 0.43), m["masonry"], bevel=0.03)
    for side in (-1, 1):  # арочки по бокам
        for k in range(4):
            arch = slab(b, "Niche", 0.30, 0.40, 0.05, m["carve"], loc=(0, 0, 0))
            arch.rotation_euler = (0, 0, math.pi / 2)
            arch.location = (side * 0.475, -0.72 + k * 0.48, 0.20)
    for side in (-1, 1):
        arch = slab(b, "End", 0.44, 0.42, 0.05, m["carve"], loc=(0, side * 1.015, 0.20))
        arch.rotation_euler = (0, 0, 0)
    if shift != (0, 0):
        b.box("Pit", (0.78, 1.84, 0.03), (0, 0, 0.715), m["gloom" if lit else "ash"], bevel=0)
    top = b.empty("Lid", (shift[0], shift[1], 0.72))
    top.rotation_euler = (0, 0.20 if shift != (0, 0) else 0.0, lid_turn)
    b.box("Plate", (1.06, 2.14, 0.13), (0, 0, 0.065), m["stone"], parent=top, bevel=0.03)
    b.box("Bed", (0.84, 1.90, 0.05), (0, 0, 0.15), m["stone_dark"], parent=top, bevel=0.02)
    b.sphere("Torso", 0.24, (0, 0.12, 0.20), m["stone"], parent=top, scale=(1.0, 1.7, 0.55))
    b.sphere("Legs", 0.20, (0, -0.52, 0.18), m["stone"], parent=top, scale=(0.95, 2.1, 0.48))
    b.sphere("Head", 0.145, (0, 0.66, 0.24), m["stone"], parent=top, scale=(0.95, 1.1, 0.95))
    b.box("Pillow", (0.44, 0.34, 0.08), (0, 0.68, 0.16), m["stone_dark"], parent=top, bevel=0.03)
    b.box("Sword", (0.05, 0.92, 0.04), (0, -0.16, 0.345), m["steel_dark"], parent=top, bevel=0.01)
    b.box("Guard", (0.24, 0.05, 0.045), (0, 0.30, 0.35), m["steel_dark"], parent=top, bevel=0.01)
    for side in (-1, 1):
        b.sphere("Arm", 0.085, (side * 0.15, 0.24, 0.29), m["stone"], parent=top, scale=(1.3, 1.5, 0.8))
    b.sphere("Feet", 0.10, (0, -0.90, 0.22), m["stone"], parent=top, scale=(1.5, 0.8, 1.2))


def sarcophagus(b, m):
    tomb(b, m)
    lump(b, "Moss", (0.40, -0.80, 0.84), (0.20, 0.24, 0.05), m["moss"], 41)
    lump(b, "MossLow", (-0.50, 0.50, 0.16), (0.12, 0.34, 0.07), m["moss"], 42)


def sarcophagus_open(b, m):
    """Крышка сдвинута, изнутри зеленоватый свет."""
    tomb(b, m, 0.30, (0.50, -0.10), True)
    rubble(b, m, [(-0.72, -0.9, 0.8), (-0.80, 0.3, 0.6)], 3)


def niches(b, m):
    """Стена катакомб: ниши с костями в два ряда."""
    b.box("Wall", (3.2, 0.40, 2.30), (0, 0.08, 1.15), m["masonry"], bevel=0.03)
    b.box("Plinth", (3.2, 0.62, 0.18), (0, 0, 0.09), m["stone_dark"], bevel=0.02)
    b.box("Cornice", (3.2, 0.60, 0.14), (0, 0.02, 2.34), m["stone_dark"], bevel=0.02)
    for x in (-1.48, -0.50, 0.50, 1.48):
        b.box("Pier", (0.22, 0.58, 2.10), (x, 0.0, 1.22), m["stone"], bevel=0.03)
    b.box("Shelf", (2.9, 0.54, 0.10), (0, 0, 1.22), m["stone_dark"], bevel=0.02)
    for row, z in enumerate((0.28, 1.32)):
        for col, x in enumerate((-0.99, 0.0, 0.99)):
            b.box("Dark", (0.70, 0.04, 0.78), (x, -0.13, z + 0.42), m["ash"], bevel=0)
            kind = (row * 3 + col * 2) % 5
            if kind in (0, 2):
                for k in range(3):
                    skull(b, m, (x - 0.21 + k * 0.21, -0.20, z + 0.10), 0.095, mat="bone" if k % 2 else "bone_low")
                for k in range(2):
                    skull(b, m, (x - 0.10 + k * 0.21, -0.18, z + 0.28), 0.09, -math.pi / 2 + 0.3 * k)
            elif kind in (1, 4):
                for k in range(5):
                    bone(b, m, (x - 0.28, -0.20 + 0.03 * (k % 2), z + 0.04 + k * 0.06), (x + 0.28, -0.20, z + 0.05 + k * 0.06), 0.026, "bone" if k % 2 else "bone_low")
                skull(b, m, (x, -0.20, z + 0.44), 0.10)
            else:
                candle(b, m, x - 0.12, -0.20, 0.26, z)
                candle(b, m, x + 0.06, -0.18, 0.16, z)
                skull(b, m, (x + 0.22, -0.18, z + 0.10), 0.09)


def wall_low(b, m):
    parts = bricks(random.Random(61), 3.2, 8, 0.44, lambda x: 0.55 + max(0.0, x + 0.3) * 0.85 + math.sin(x * 6) * 0.12)
    b.merged("Bricks", parts, [m["stone"], m["stone_dark"]], bevel=0.02)
    b.box("Plinth", (3.2, 0.60, 0.16), (0, 0, 0.08), m["stone_dark"], bevel=0.02)
    rubble(b, m, [(-0.5, -0.5, 1.3), (-0.9, -0.62, 1.0), (-1.25, -0.46, 1.4), (-0.7, -0.84, 0.7)], 6)
    lump(b, "Moss", (0.9, -0.12, 1.50), (0.40, 0.22, 0.09), m["moss"], 43)
    skull(b, m, (-0.2, -0.44, 0.12), 0.12)


def arch(b, m):
    """Низкий круглый свод на столбах из черепов."""
    for x in (-1.05, 1.05):
        b.box("Foot", (0.74, 0.74, 0.22), (x, 0, 0.11), m["stone_dark"], bevel=0.03)
        b.box("Core", (0.44, 0.44, 1.36), (x, 0, 0.88), m["ash"], bevel=0.02)
        for row in range(6):
            for k in range(3):
                for side, face in ((-1, -math.pi / 2), (1, 0.0)):
                    off = -0.20 + k * 0.20
                    spot = (x + off, -0.24, 0.32 + row * 0.215) if side < 0 else (x + 0.24, off, 0.32 + row * 0.215)
                    skull(b, m, spot, 0.098, face, "bone" if (row + k) % 3 else "bone_low")
        b.box("Cap", (0.72, 0.72, 0.16), (x, 0, 1.66), m["stone_dark"], bevel=0.03)
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        block = b.box("Vault", (0.36, 0.54, 0.42), (math.cos(a) * 1.05, 0, 1.74 + math.sin(a) * 0.95), m["stone" if i % 2 else "masonry"], bevel=0.04)
        block.rotation_euler = (0, math.pi / 2 - a, 0)
    b.box("Key", (0.40, 0.62, 0.46), (0, 0, 2.76), m["stone_dark"], bevel=0.05)
    skull(b, m, (0, -0.34, 2.78), 0.17)


def ossuary(b, m):
    """Колонна, сложенная из черепов и костей."""
    b.box("Foot", (0.96, 0.96, 0.20), (0, 0, 0.10), m["stone_dark"], bevel=0.03)
    b.cylinder("Core", 0.26, 2.3, (0, 0, 1.35), m["ash"], segments=16)
    for row in range(9):
        z = 0.34 + row * 0.235
        if row % 3 == 2:  # пояс из костей
            for k in range(12):
                a = math.tau * k / 12
                bone(b, m, (math.cos(a) * 0.31, math.sin(a) * 0.31, z - 0.10), (math.cos(a) * 0.31, math.sin(a) * 0.31, z + 0.10), 0.030, "bone_low" if k % 2 else "bone")
            continue
        for k in range(9):
            a = math.tau * (k + 0.5 * (row % 2)) / 9
            skull(b, m, (math.cos(a) * 0.30, math.sin(a) * 0.30, z), 0.115, a, "bone" if (k + row) % 3 else "bone_low")
    b.box("Cap", (0.86, 0.86, 0.18), (0, 0, 2.50), m["stone_dark"], bevel=0.03)
    candle(b, m, -0.16, -0.14, 0.26, 2.59)
    candle(b, m, 0.10, 0.02, 0.38, 2.59)
    candle(b, m, 0.20, -0.20, 0.16, 2.59)


def fire(b, m, at, tall, mats=("ember", "fire"), k=1.0):
    x, y, z = at
    for dx, dy, h, mat in ((-0.10, 0.03, 0.72, 0), (0.09, 0.05, 0.80, 0), (0.0, -0.02, 1.0, 0), (-0.05, -0.07, 0.55, 1), (0.06, -0.06, 0.62, 1)):
        tongue = b.cylinder("Flame", (0.105 if mat == 0 else 0.068) * k, h * tall, (x + dx * k, y + dy * k, z + h * tall / 2), m[mats[mat]], top=0.0, segments=9)
        tongue.rotation_euler = (0, 0.14 * math.sin(dx * 40), 0)


def torch(b, m):
    """Факел на кованой стойке."""
    for k in range(3):
        a = math.tau * k / 3 + 0.5
        rod(b, "Leg", (0, 0, 0.34), (math.cos(a) * 0.30, math.sin(a) * 0.30, 0.0), 0.034, 0.028, m["iron"])
    rod(b, "Pole", (0, 0, 0.28), (0, 0, 1.36), 0.036, 0.036, m["iron"])
    b.cylinder("Cup", 0.07, 0.26, (0, 0, 1.44), m["iron"], top=0.15, segments=10)
    for k in range(5):
        a = math.tau * k / 5
        rod(b, "Claw", (math.cos(a) * 0.13, math.sin(a) * 0.13, 1.44), (math.cos(a) * 0.17, math.sin(a) * 0.17, 1.66), 0.018, 0.012, m["iron"], 6)
    b.cylinder("Rag", 0.10, 0.16, (0, 0, 1.54), m["wood_dark"], segments=10)
    fire(b, m, (0, 0, 1.56), 0.62)


def brazier(b, m):
    """Чаша с зелёным колдовским огнём; под ней баллон — спецэффекты."""
    for k in range(4):
        a = math.tau * k / 4 + 0.4
        rod(b, "Leg", (math.cos(a) * 0.20, math.sin(a) * 0.20, 0.66), (math.cos(a) * 0.40, math.sin(a) * 0.40, 0.0), 0.034, 0.030, m["copper"])
    b.cylinder("Bowl", 0.20, 0.24, (0, 0, 0.74), m["copper"], top=0.42, segments=24)
    b.torus("Rim", 0.42, 0.035, (0, 0, 0.86), m["copper"], segments=28, sides=8)
    b.cylinder("Coal", 0.38, 0.05, (0, 0, 0.85), m["ash"], segments=20)
    fire(b, m, (0, 0, 0.86), 0.86, ("gloom", "ghost"), 1.9)
    skull(b, m, (-0.30, -0.24, 0.96), 0.095)
    tank = b.cylinder("Tank", 0.10, 0.44, (0.10, 0.0, 0.16), m["canvas_wine"], axis="X", segments=16, bevel=0.03)
    tank.rotation_euler = (0, math.pi / 2, 0.5)
    rod(b, "Hose", (0.0, -0.06, 0.20), (0.0, 0.0, 0.64), 0.018, 0.018, m["black"], 8)


def urns(b, m):
    """Погребальные сосуды: один разбит, из него сыплется попкорн."""
    def jar(x, y, k, mat, head=True):
        b.cylinder("Foot", 0.10 * k, 0.08 * k, (x, y, 0.04 * k), m[mat], top=0.09 * k, segments=18)
        b.sphere("Body", 0.25 * k, (x, y, 0.34 * k), m[mat], scale=(1, 1, 1.15))
        b.cylinder("Neck", 0.13 * k, 0.16 * k, (x, y, 0.66 * k), m[mat], top=0.12 * k, segments=18)
        b.torus("Lip", 0.13 * k, 0.03 * k, (x, y, 0.74 * k), m[mat], segments=20, sides=8)
        b.torus("Band", 0.245 * k, 0.018 * k, (x, y, 0.42 * k), m["copper"], segments=24, sides=6)
        if head:
            skull(b, m, (x, y, 0.86 * k), 0.12 * k)

    jar(-0.34, 0.12, 1.15, "clay")
    jar(0.30, 0.22, 0.90, "clay_low")
    broken = b.sphere("Half", 0.25, (0.28, -0.36, 0.20), m["clay"], scale=(1, 1, 0.8))
    broken.rotation_euler = (0.9, 0.3, 0)
    b.sphere("Hole", 0.19, (0.20, -0.52, 0.22), m["ash"], scale=(1, 0.5, 0.8))
    rnd = random.Random(8)
    b.blobs("Corn", [((0.12 + rnd.uniform(-0.28, 0.20), -0.72 + rnd.uniform(-0.14, 0.16), 0.045), rnd.uniform(0.032, 0.055), 0) for _ in range(22)], [m["wax"]])


def bone_heap(b, m):
    """Куча костей, сверху корона."""
    rnd = random.Random(21)
    lump(b, "Heap", (0, 0, 0.02), (0.72, 0.56, 0.30), m["bone_low"], 44, 0.20)
    for k in range(16):
        a, r = rnd.uniform(0, math.tau), rnd.uniform(0.15, 0.72)
        x, y = math.cos(a) * r, math.sin(a) * r * 0.8
        z = 0.34 * (1 - r) + 0.10
        t = rnd.uniform(0, math.tau)
        bone(b, m, (x - math.cos(t) * 0.18, y - math.sin(t) * 0.18, z), (x + math.cos(t) * 0.18, y + math.sin(t) * 0.18, z + rnd.uniform(-0.05, 0.08)), 0.027)
    for x, y, z, r, face in ((-0.34, -0.34, 0.20, 0.13, -1.9), (0.26, -0.40, 0.16, 0.12, -1.2), (0.02, -0.18, 0.40, 0.15, -1.6), (0.48, 0.02, 0.16, 0.12, -0.5), (-0.54, 0.10, 0.14, 0.12, -2.6)):
        skull(b, m, (x, y, z), r, face)
    b.cylinder("Crown", 0.125, 0.07, (0.02, -0.16, 0.55), m["copper"], segments=14)
    for k in range(7):
        a = math.tau * k / 7
        b.cylinder("Tooth", 0.026, 0.09, (0.02 + math.cos(a) * 0.115, -0.16 + math.sin(a) * 0.115, 0.62), m["copper"], top=0.0, segments=6)


def angel(b, m):
    """Плачущий ангел: закрыл лицо ладонями, крылья сложены."""
    b.box("Foot", (0.98, 0.98, 0.24), (0, 0, 0.12), m["stone_dark"], bevel=0.03)
    b.box("Step", (0.74, 0.74, 0.20), (0, 0, 0.34), m["stone"], bevel=0.03)
    robe = b.cylinder("Robe", 0.36, 1.15, (0, 0, 1.0), m["stone"], top=0.19, segments=11)
    for poly in robe.data.polygons:
        poly.use_smooth = False
    b.sphere("Chest", 0.23, (0, 0, 1.58), m["stone"], scale=(1.1, 0.85, 1.0))
    b.sphere("Head", 0.165, (0, -0.06, 1.92), m["stone"], scale=(1, 1.05, 1.15))
    b.sphere("Hair", 0.185, (0, 0.0, 1.97), m["stone_dark"], scale=(1.02, 1.0, 1.05))
    for side in (-1, 1):
        rod(b, "Upper", (side * 0.23, 0.0, 1.68), (side * 0.24, -0.26, 1.58), 0.085, 0.070, m["stone"])
        rod(b, "Fore", (side * 0.24, -0.26, 1.58), (side * 0.06, -0.26, 1.88), 0.070, 0.050, m["stone"])
        b.sphere("Palm", 0.075, (side * 0.062, -0.235, 1.93), m["stone"], scale=(0.85, 0.5, 1.2))
        bm = bmesh.new()
        ring = [(0.10, 1.62), (0.30, 2.28), (0.52, 2.42), (0.58, 2.02), (0.54, 1.60), (0.46, 1.18), (0.34, 0.86), (0.22, 1.20)]
        face = bm.faces.new([bm.verts.new((side * x, 0.22 + x * 0.16, z)) for x, z in ring])
        bmesh.ops.solidify(bm, geom=[face], thickness=0.09)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b._object("Wing", bm, m["stone"])
        for k in range(5):  # перья
            feather = b.box("Feather", (0.035, 0.03, 0.44 - k * 0.03), (side * (0.24 + k * 0.065), 0.16 + k * 0.01, 1.42 + k * 0.10), m["stone_dark"], bevel=0.008)
            feather.rotation_euler = (0, side * -0.12, 0)
    for side in (-1, 1):  # слёзы светятся
        b.sphere("Tear", 0.024, (side * 0.07, -0.30, 1.80), m["ghost"], scale=(0.8, 0.8, 1.7))
    lump(b, "Moss", (0.26, -0.28, 0.46), (0.18, 0.14, 0.07), m["moss"], 45)


def coffins(b, m):
    """Простые гробы, составленные у стены; из нижнего торчит рука."""
    def box(k, at, turn, mat):
        ring = [(-0.22, -0.95), (0.22, -0.95), (0.40, 0.40), (0.24, 0.95), (-0.24, 0.95), (-0.40, 0.40)]
        bm = bmesh.new()
        low = [bm.verts.new((x * k, y * k, 0.0)) for x, y in ring]
        top = [bm.verts.new((x * k, y * k, 0.36 * k)) for x, y in ring]
        bm.faces.new(list(reversed(low)))
        bm.faces.new(top)
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new((low[i], low[j], top[j], top[i]))
        obj = b._object("Coffin", bm, m[mat])
        obj.location, obj.rotation_euler = at, turn
        b._bevel(obj, 0.02)

    box(1.0, (0, 0, 0.0), (0, 0, 0.0), "wood_dark")
    box(0.96, (0.06, -0.05, 0.37), (0, 0, 0.16), "wood")
    box(0.92, (-0.05, 0.10, 0.72), (0, 0, -0.14), "wood_dark")
    for z, t in ((0.74, 0.16), (1.06, -0.14)):
        b.box("CrossV", (0.07, 0.80, 0.02), (0.0, 0.05, z), m["copper"], bevel=0.004).rotation_euler = (0, 0, t)
        b.box("CrossH", (0.34, 0.07, 0.02), (0.0, 0.26, z), m["copper"], bevel=0.004).rotation_euler = (0, 0, t)
    for k in range(4):
        rod(b, "Finger", (-0.42, -0.10 + k * 0.05, 0.36), (-0.56, -0.12 + k * 0.06, 0.24), 0.020, 0.014, m["bone"], 6)
    candle(b, m, 0.06, 0.62, 0.26, 1.06)


def grate(b, m):
    """Кованая решётка с цепью и замком."""
    for x in (-1.45, 1.45):
        b.box("Pier", (0.34, 0.42, 2.0), (x, 0, 1.0), m["masonry"], bevel=0.03)
        b.box("Cap", (0.46, 0.54, 0.14), (x, 0, 2.06), m["stone_dark"], bevel=0.03)
    for z in (0.22, 1.0, 1.72):
        b.box("Rail", (2.6, 0.06, 0.07), (0, 0, z), m["iron"], bevel=0.01)
    for i in range(11):
        x = -1.2 + i * 0.24
        bar = b.cylinder("Bar", 0.028, 1.86, (x, 0, 0.95), m["iron"], segments=8)
        if i in (6, 7):  # кто-то уже выбирался
            bar.rotation_euler = (0, 0.12 if i == 7 else -0.12, 0)
        b.cylinder("Spike", 0.055, 0.18, (x, 0, 1.95), m["iron"], top=0.0, segments=6)
    for k in range(7):
        b.torus("Link", 0.065, 0.020, (-0.30 + k * 0.10, -0.07, 1.02 - 0.10 * math.sin(k / 6 * math.pi)), m["steel_dark"], axis="Y" if k % 2 else "X", segments=12, sides=5)
    b.box("Lock", (0.17, 0.08, 0.20), (0.0, -0.10, 0.82), m["copper"], bevel=0.03)


def altar(b, m):
    """Каменный алтарь: раскрытая книга, чаша, свечи."""
    b.box("Step", (1.9, 1.20, 0.16), (0, 0, 0.08), m["stone_dark"], bevel=0.03)
    b.box("Body", (1.35, 0.66, 0.74), (0, 0, 0.52), m["masonry"], bevel=0.03)
    b.box("Top", (1.62, 0.88, 0.14), (0, 0, 0.95), m["stone"], bevel=0.03)
    b.box("Cloth", (0.56, 0.90, 0.02), (0, 0, 1.03), m["canvas_wine"], bevel=0.004)
    b.box("Hang", (0.56, 0.02, 0.42), (0, -0.45, 0.83), m["canvas_wine"], bevel=0.004)
    skull(b, m, (0, -0.36, 0.52), 0.15)
    for side in (-1, 1):
        page = b.box("Page", (0.24, 0.32, 0.03), (side * 0.12, -0.06, 1.09), m["bone"], bevel=0.006)
        page.rotation_euler = (0, side * -0.18, 0)
        for k in range(4):
            line = b.box("Line", (0.16, 0.012, 0.004), (side * 0.12, -0.16 + k * 0.06, 1.113), m["carve"], bevel=0)
            line.rotation_euler = (0, side * -0.18, 0)
    b.cylinder("Foot", 0.08, 0.04, (0.48, -0.12, 1.04), m["copper"], segments=14)
    b.cylinder("Rod", 0.025, 0.14, (0.48, -0.12, 1.12), m["copper"], segments=8)
    b.cylinder("Cup", 0.06, 0.16, (0.48, -0.12, 1.26), m["copper"], top=0.11, segments=16)
    b.cylinder("Drink", 0.095, 0.01, (0.48, -0.12, 1.335), m["ghost"], segments=16)
    for x, y, tall in ((-0.62, 0.14, 0.40), (-0.50, -0.14, 0.24), (0.66, 0.20, 0.32), (-0.68, -0.18, 0.16)):
        candle(b, m, x, y, tall, 1.02)


def grave_slab(b, m):
    """Плита с крестом, вделанная в пол."""
    b.box("Frame", (1.02, 1.86, 0.02), (0, 0, 0.01), m["stone_dark"], bevel=0)
    b.box("Plate", (0.90, 1.74, 0.03), (0, 0, 0.016), m["stone"], bevel=0.006)
    b.box("CrossV", (0.10, 1.10, 0.008), (0, 0.16, 0.034), m["carve"], bevel=0)
    b.box("CrossH", (0.50, 0.10, 0.008), (0, 0.42, 0.034), m["carve"], bevel=0)
    for k in range(3):
        b.box("Line", (0.52 - k * 0.1, 0.045, 0.008), (0, -0.50 - k * 0.11, 0.034), m["carve"], bevel=0)


def puddle(b, m):
    """Лужа: вода капает со свода и светит зеленью."""
    lump(b, "Water", (0, 0, 0.0), (0.86, 0.62, 0.025), m["water"], 48, 0.28)
    for r in (0.20, 0.36):
        b.torus("Ripple", r, 0.010, (0.12, -0.04, 0.02), m["gloom"], segments=30, sides=5)


def bones_flat(b, m):
    for a, c in (((-0.5, 0.1, 0.03), (-0.1, 0.24, 0.03)), ((0.1, -0.2, 0.03), (0.44, 0.0, 0.03)), ((-0.3, -0.3, 0.03), (0.0, -0.36, 0.03))):
        bone(b, m, a, c)
    skull(b, m, (0.34, 0.26, 0.11), 0.12, -2.0)
    for k in range(5):  # рёбра
        b.torus("Rib", 0.14 + 0.012 * k, 0.014, (-0.36 + k * 0.075, -0.06, 0.02), m["bone_low"], axis="X", segments=18, sides=5)


def hand(b, m, seed, lean):
    """Костяная рука по локоть из пола: пальцы растопырены и хватают."""
    rnd = random.Random(seed)
    wrist = V((lean * 0.30, -0.06, 0.66))
    for off in (-0.05, 0.05):
        bone(b, m, (off, 0, -0.06), (wrist.x + off * 0.7, wrist.y, wrist.z), 0.034)
    b.sphere("Palm", 0.13, wrist + V((lean * 0.05, -0.02, 0.10)), m["bone"], scale=(1.1, 0.5, 1.05))
    for k in range(5):
        fan = (k - 2) * 0.42 + lean * 0.4
        at = wrist + V((math.sin(fan) * 0.13, -0.02, 0.10 + 0.09 * math.cos(fan)))
        bend = -0.30
        for long in (0.155, 0.125, 0.095):
            bend += rnd.uniform(0.12, 0.30)
            nxt = at + V((math.sin(fan) * math.cos(bend), -math.sin(bend) * 0.9, math.cos(fan) * math.cos(bend))) * long
            rod(b, "Finger", at, nxt, 0.030, 0.022, m["bone"], 7)
            b.sphere("Knuckle", 0.034, nxt, m["bone"])
            at = nxt


def hand_a(b, m):
    hand(b, m, 3, 0.35)


def hand_b(b, m):
    hand(b, m, 5, -0.45)


def hand_c(b, m):
    hand(b, m, 9, 0.05)


ITEMS = [
    sarcophagus, sarcophagus_open, niches, wall_low, arch, ossuary, torch, brazier, urns, bone_heap, angel, coffins, grate, altar, film_camera, grave_slab, puddle, bones_flat,
]
HANDS = [hand_a, hand_b, hand_c]  # в лист не входят: их выпускает fx/grave_hands.gd
LOOK = {
    "colors": COLORS,
    "turned": {"film_camera": -0.2, "torch": -0.3, "brazier": -0.3, "urns": -0.3, "bone_heap": -0.3, "puddle": 0.2, "bones_flat": 0.3, "hand_a": -0.2, "hand_b": -0.2, "hand_c": -0.2},
    "sky": ("#38606a", 0.55),
    "suns": [
        ("Moon", "#b8e0e6", 5.6, (0.8, 0.55, -0.9), 0.15),
        ("Rim", "#ff8a4a", 2.6, (-1.0, -0.9, -0.5), 0.3),  # отсвет факелов сзади справа
    ],
}

if __name__ == "__main__":
    if any(a.startswith("hand_") for a in sys.argv):
        ITEMS.extend(HANDS)
    run(ITEMS, LOOK)
