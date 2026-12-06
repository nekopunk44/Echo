"""Декорации арены «Вестерн»: городок на закате, построенный для съёмок. Запуск и ракурс — в set_kit.py."""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
from set_kit import film_camera, grass, letters, lump, run  # noqa: E402

COLORS = {
    "wood": ("#a8694a", 0.85),
    "wood_light": ("#c98f5e", 0.85),
    "wood_dark": ("#6a3f3c", 0.9),
    "roof": ("#7a3a4a", 0.85),
    "canvas": ("#e6cfae", 0.9),
    "hay": ("#d9a441", 0.95),
    "rope": ("#b8895a", 0.9),
    "rock": ("#8a5f66", 0.95),
    "rock_dark": ("#64434f", 0.95),
    "water": ("#4fa0a8", 0.15),
    "bone": ("#f0dfc8", 0.7),
    "moss": ("#8a8a4a", 1.0),
    "paper": ("#ead7a8", 0.9),
    "ink": ("#3a2230", 1.0),
    "sand": ("#c07a58", 1.0),
    "lamp": ("#ffc868", 0.4, 0.0, "#ffb84a", 7.0),
    "fire": ("#ffb347", 0.5, 0.0, "#ff9a30", 8.0),
    "carve": ("#3a2230", 1.0),
}


def planks(b, name, size, loc, mats, across=0.24, seed=1):
    """Дощатый щит в плоскости XZ: доски разного тона с щелями."""
    rnd = random.Random(seed)
    count = max(1, round(size[2] / across))
    tall = size[2] / count
    parts = []
    for i in range(count):
        parts.append(((size[0], size[1], tall - 0.02), (loc[0], loc[1], loc[2] - size[2] / 2 + (i + 0.5) * tall), rnd.randrange(len(mats))))
    return b.merged(name, parts, mats, bevel=0.01)


def saloon(b, m):
    woods = [m["wood"], m["wood"], m["wood_light"]]
    b.box("Porch", (3.7, 3.0, 0.2), (0, 0, 0.1), m["wood_dark"], bevel=0.02)
    b.box("Step", (1.2, 0.34, 0.1), (0, -1.62, 0.05), m["wood_dark"], bevel=0.02)
    planks(b, "Front", (3.3, 1.9, 2.3), (0, 0.45, 1.35), woods, seed=4)
    planks(b, "False", (3.5, 0.16, 1.15), (0, -0.5, 2.85), woods, seed=5)
    b.box("Crown", (3.7, 0.26, 0.14), (0, -0.5, 3.46), m["wood_dark"], bevel=0.02)
    b.box("CrownTop", (1.7, 0.24, 0.3), (0, -0.5, 3.6), m["roof"], bevel=0.05)
    b.box("Board", (2.7, 0.08, 0.62), (0, -0.62, 2.96), m["roof"], bevel=0.02)
    b.text("Name", "САЛУН", 0.5, (0, -0.68, 2.96), m["lamp"], extrude=0.02, bold=0.008)
    awning = b.box("Awning", (3.8, 1.15, 0.09), (0, -1.0, 2.2), m["roof"], bevel=0.02)
    awning.rotation_euler = (0.17, 0, 0)
    for x in (-1.72, -0.62, 0.62, 1.72):
        b.box("Post", (0.13, 0.13, 1.95), (x, -1.38, 1.14), m["wood_dark"], bevel=0.02)
    for x in (-1.17, 1.17):
        b.box("Rail", (1.0, 0.07, 0.08), (x, -1.38, 0.78), m["wood_light"], bevel=0.01)
        for i in range(4):
            b.box("Rod", (0.05, 0.05, 0.5), (x - 0.36 + i * 0.24, -1.38, 0.5), m["wood_light"], bevel=0)
    b.box("Inside", (0.95, 0.06, 1.55), (0, -0.52, 0.98), m["lamp"], bevel=0)
    for x in (-0.24, 0.24):
        b.box("Swing", (0.44, 0.07, 0.8), (x, -0.6, 0.98), m["wood_dark"], bevel=0.02)
        for i in range(4):
            b.box("Slat", (0.34, 0.03, 0.09), (x, -0.65, 0.7 + i * 0.18), m["wood_light"], bevel=0)
    for x in (-1.12, 1.12):
        b.box("Pane", (0.62, 0.06, 0.8), (x, -0.52, 1.34), m["lamp"], bevel=0)
        b.box("BarV", (0.05, 0.05, 0.84), (x, -0.57, 1.34), m["wood_dark"], bevel=0)
        b.box("BarH", (0.66, 0.05, 0.05), (x, -0.57, 1.34), m["wood_dark"], bevel=0)
        b.box("Frame", (0.76, 0.05, 0.09), (x, -0.57, 1.8), m["wood_dark"], bevel=0)


def water_tower(b, m):
    for x in (-0.62, 0.62):
        for y in (-0.62, 0.62):
            leg = b.box("Leg", (0.13, 0.13, 2.1), (x * 1.1, y * 1.1, 1.02), m["wood_dark"], bevel=0.02)
            leg.rotation_euler = (math.copysign(0.09, y), -math.copysign(0.09, x), 0)
    for z in (0.7, 1.45):
        for y in (-0.68, 0.68):
            b.box("Tie", (1.4, 0.07, 0.09), (0, y, z), m["wood"], bevel=0.01)
        for x in (-0.68, 0.68):
            b.box("Tie", (0.07, 1.4, 0.09), (x, 0, z), m["wood"], bevel=0.01)
    b.box("Deck", (1.9, 1.9, 0.12), (0, 0, 2.1), m["wood"], bevel=0.02)
    b.striped_cylinder("Tank", 0.86, 1.25, (0, 0, 2.78), [m["wood"], m["wood_light"]], segments=28, every=1)
    for z in (2.36, 2.78, 3.2):
        b.torus("Hoop", 0.87, 0.03, (0, 0, z), m["iron"], segments=30, sides=6)
    b.cylinder("Roof", 1.0, 0.62, (0, 0, 3.7), m["roof"], top=0.05, segments=14)
    b.cylinder("Pipe", 0.07, 0.7, (0.5, -0.95, 2.2), m["iron"], axis="Y", segments=8)
    b.text("Word", "ЭХО", 0.44, (0, -0.9, 2.78), m["canvas"], extrude=0.03, bold=0.01)


def wagon(b, m):
    planks(b, "SideA", (2.3, 0.08, 0.5), (0, -0.55, 0.85), [m["wood"], m["wood_light"]], seed=2)
    planks(b, "SideB", (2.3, 0.08, 0.5), (0, 0.55, 0.85), [m["wood"], m["wood_light"]], seed=3)
    b.box("Bed", (2.3, 1.1, 0.12), (0, 0, 0.6), m["wood_dark"], bevel=0.02)
    for x in (-1.12, 1.12):
        b.box("End", (0.08, 1.1, 0.5), (x, 0, 0.85), m["wood"], bevel=0.02)
    bm = bmesh.new()
    rows = []
    for i in range(9):  # тент: провисает между дугами
        x = -1.2 + i * 0.3
        r = 0.66 - (0.05 if i % 2 else 0.0)
        rows.append([bm.verts.new((x, math.cos(a) * r, 1.05 + math.sin(a) * r * 1.25)) for a in [math.pi * k / 12 for k in range(13)]])
    for a, c in zip(rows, rows[1:]):
        for k in range(12):
            bm.faces.new((a[k], a[k + 1], c[k + 1], c[k]))
    for row in (rows[0], rows[-1]):
        bm.faces.new(row)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._object("Canvas", bm, m["canvas"])
    b.cylinder("Dark", 0.44, 0.03, (-1.21, 0, 1.36), m["ink"], axis="X", segments=18)
    for x, r in ((-0.75, 0.46), (0.78, 0.38)):
        for y in (-0.68, 0.68):
            b.torus("Wheel", r, 0.05, (x, y, r + 0.03), m["wood_dark"], axis="Y", segments=26, sides=8)
            b.cylinder("Hub", 0.09, 0.14, (x, y, r + 0.03), m["wood_light"], axis="Y", segments=10)
            for k in range(4):
                b.box("Spoke", (0.05, 0.05, r * 1.9), (x, y, r + 0.03), m["wood"], bevel=0).rotation_euler = (0, math.pi * k / 4, 0)
    b.box("Shaft", (0.9, 0.07, 0.07), (1.55, 0.2, 0.42), m["wood_dark"], bevel=0.01).rotation_euler = (0, 0.25, 0)


def barrel(b, m):
    for x, y, lying in ((0, 0, False), (0.62, -0.28, True)):
        mats = [m["wood"], m["wood_light"]]
        if not lying:
            b.striped_cylinder("Low", 0.27, 0.42, (x, y, 0.21), mats, top=0.33, segments=20, every=1)
            b.striped_cylinder("Up", 0.33, 0.42, (x, y, 0.63), mats, top=0.27, segments=20, every=1)
            for z, r in ((0.1, 0.295), (0.42, 0.335), (0.74, 0.295)):
                b.torus("Hoop", r, 0.022, (x, y, z), m["iron"], segments=24, sides=6)
            b.cylinder("Lid", 0.25, 0.02, (x, y, 0.84), m["wood_dark"], segments=20)
        else:
            b.cylinder("Keg", 0.28, 0.72, (x, y, 0.28), m["wood"], axis="X", segments=20, bevel=0.03)
            for dx in (-0.24, 0.0, 0.24):
                b.torus("Hoop", 0.285, 0.022, (x + dx, y, 0.28), m["iron"], axis="X", segments=24, sides=6)
            b.cylinder("Lid", 0.24, 0.74, (x, y, 0.28), m["wood_dark"], axis="X", segments=20)


def hay(b, m):
    for i, (x, y, z, a) in enumerate(((0, 0, 0.27, 0), (0.95, -0.1, 0.27, 0.12), (0.42, 0.02, 0.8, -0.08))):
        b.box("Bale%d" % i, (0.86, 0.6, 0.52), (x, y, z), m["hay"], bevel=0.06).rotation_euler = (0, 0, a)
        for dx in (-0.2, 0.2):
            b.box("Twine", (0.035, 0.62, 0.54), (x + dx, y, z), m["wood_dark"], bevel=0).rotation_euler = (0, 0, a)
    fork = b.cylinder("Fork", 0.026, 1.5, (1.5, -0.2, 0.75), m["wood_light"], segments=8)
    fork.rotation_euler = (0.1, -0.35, 0)
    for k in (-0.09, 0.0, 0.09):
        b.cylinder("Tine", 0.014, 0.32, (1.26 + k * 0.3, -0.29 + k, 1.6), m["iron"], segments=5).rotation_euler = (0.1, -0.35, 0)


def rail_fence(b, m):
    for i in range(4):
        x = -1.5 + i * 1.0
        b.box("Post", (0.16, 0.16, 1.02 + (i % 2) * 0.1), (x, 0, 0.52), m["wood_dark"], bevel=0.03)
    for z, lean in ((0.42, 0.02), (0.8, -0.02)):
        b.box("Rail", (3.1, 0.08, 0.14), (0, -0.1, z), m["wood"], bevel=0.02).rotation_euler = (0, lean, 0)
    b.torus("Lasso", 0.17, 0.03, (0.5, -0.2, 0.86), m["rope"], axis="Y", segments=22, sides=6)
    grass(b, m, [(-1.4, -0.16), (0.6, -0.16), (1.4, -0.18)], 5, 0.26)


def trough(b, m):
    for x in (-0.9, 0.9):
        b.box("Post", (0.13, 0.13, 1.1), (x, 0.42, 0.55), m["wood_dark"], bevel=0.02)
    b.cylinder("Bar", 0.06, 2.1, (0, 0.42, 1.04), m["wood_light"], axis="X", segments=10)
    b.box("Tub", (1.6, 0.56, 0.42), (0, -0.12, 0.27), m["wood"], bevel=0.03)
    b.box("Water", (1.46, 0.42, 0.03), (0, -0.12, 0.47), m["water"], bevel=0)
    for x in (-0.6, 0.6):
        b.box("Band", (0.07, 0.6, 0.44), (x, -0.12, 0.27), m["iron"], bevel=0.01)


def wanted(b, m):
    for x in (-0.62, 0.62):
        b.box("Post", (0.13, 0.13, 1.8), (x, 0, 0.9), m["wood_dark"], bevel=0.02)
    planks(b, "Board", (1.5, 0.09, 1.0), (0, -0.05, 1.25), [m["wood"], m["wood_light"]], seed=7)
    b.box("Hat", (1.7, 0.3, 0.08), (0, -0.04, 1.84), m["roof"], bevel=0.02)
    for x, z, a in ((-0.36, 1.27, 0.04), (0.36, 1.22, -0.07)):
        b.box("Sheet", (0.52, 0.02, 0.72), (x, -0.12, z), m["paper"], bevel=0).rotation_euler = (0, a, 0)
        b.sphere("Face", 0.12, (x, -0.13, z + 0.02), m["ink"], scale=(1, 0.2, 1.1))
        b.box("Brim", (0.36, 0.02, 0.045), (x, -0.145, z + 0.12), m["ink"], bevel=0)
        b.box("Crown", (0.19, 0.02, 0.1), (x, -0.145, z + 0.18), m["ink"], bevel=0)
        letters(b, "Word", "РОЗЫСК", 0.105, (x, -0.135, z + 0.29), m["roof"], extrude=0.004, bold=0.002)
        b.box("Sum", (0.34, 0.02, 0.05), (x, -0.135, z - 0.24), m["roof"], bevel=0)


def rock(b, m):
    lump(b, "Big", (0, 0, 0.4), (0.78, 0.6, 0.62), m["rock"], 51, 0.22)
    lump(b, "Small", (0.82, -0.3, 0.2), (0.4, 0.34, 0.32), m["rock"], 52, 0.22)
    lump(b, "Chip", (-0.62, -0.42, 0.1), (0.22, 0.2, 0.16), m["rock_dark"], 53, 0.2)
    grass(b, m, [(0.36, -0.56), (-0.3, -0.62), (1.2, -0.3)], 6, 0.28)


def lantern_post(b, m):
    b.box("Post", (0.15, 0.15, 2.1), (0, 0, 1.05), m["wood_dark"], bevel=0.02)
    b.box("Arm", (0.72, 0.1, 0.1), (0.3, 0, 2.0), m["wood_dark"], bevel=0.02)
    b.box("Brace", (0.5, 0.07, 0.07), (0.2, 0, 1.78), m["wood"], bevel=0.01).rotation_euler = (0, -0.8, 0)
    b.cylinder("Hat", 0.15, 0.1, (0.56, 0, 1.8), m["iron"], top=0.05, segments=12)
    b.cylinder("Glass", 0.11, 0.24, (0.56, 0, 1.63), m["lamp"], segments=12, bevel=0.03)
    b.cylinder("Tray", 0.14, 0.07, (0.56, 0, 1.48), m["iron"], segments=12)
    lump(b, "Heap", (0, 0, 0.03), (0.34, 0.28, 0.1), m["sand"], 54)


def campfire(b, m):
    for k in range(9):
        a = 2 * math.pi * k / 9
        lump(b, "Stone%d" % k, (math.cos(a) * 0.48, math.sin(a) * 0.48, 0.08), (0.14, 0.12, 0.12), m["rock"], 60 + k, 0.2)
    for k in range(4):
        log = b.cylinder("Log", 0.07, 0.8, (0, 0, 0.17), m["wood_dark"], axis="X", segments=8)
        log.rotation_euler = (0, math.pi / 2 + 0.3, math.pi * k / 4 + 0.3)
    for x, y, h, r in ((0, 0, 0.72, 0.17), (0.15, -0.07, 0.5, 0.12), (-0.15, 0.03, 0.54, 0.12), (0.03, -0.17, 0.38, 0.1)):
        b.cylinder("Flame", r, h, (x, y, 0.2 + h / 2), m["fire"], top=0.0, segments=7)
    for x in (-0.62, 0.62):
        b.box("Fork", (0.05, 0.05, 1.0), (x, 0.1, 0.5), m["wood"], bevel=0)
    b.cylinder("Spit", 0.03, 1.36, (0, 0.1, 0.98), m["wood"], axis="X", segments=8)
    b.cylinder("Pot", 0.17, 0.22, (0, 0.1, 0.78), m["iron"], top=0.2, segments=14, bevel=0.02)


def well(b, m):
    rnd = random.Random(8)
    parts = []
    for row in range(3):
        for k in range(12):
            a = 2 * math.pi * (k + 0.5 * (row % 2)) / 12
            parts.append(((0.34, 0.22, 0.21), (math.cos(a) * 0.62, math.sin(a) * 0.62, 0.12 + row * 0.23), rnd.randrange(2), a + math.pi / 2))
    b.merged("Ring", parts, [m["rock"], m["rock_dark"]], bevel=0.03)
    b.cylinder("Dark", 0.54, 0.02, (0, 0, 0.62), m["ink"], segments=24)
    for x in (-0.66, 0.66):
        b.box("Post", (0.12, 0.12, 1.7), (x, 0, 0.9), m["wood_dark"], bevel=0.02)
    b.cylinder("Drum", 0.09, 1.3, (0, 0, 1.4), m["wood_light"], axis="X", segments=12)
    b.cylinder("Rope", 0.02, 0.5, (0, 0, 1.12), m["rope"], segments=6)
    b.cylinder("Bucket", 0.12, 0.22, (0, 0, 0.82), m["wood"], top=0.16, segments=12)
    for y, a in ((-0.34, 0.6), (0.34, -0.6)):
        b.box("Roof", (1.7, 0.86, 0.07), (0, y, 1.92), m["roof"], bevel=0.02).rotation_euler = (a, 0, 0)


def boot_hill(b, m):
    lump(b, "Mound", (0, -0.28, 0.04), (0.42, 0.72, 0.2), m["sand"], 55, 0.1)
    b.box("V", (0.15, 0.08, 1.12), (0, 0.42, 0.56), m["wood_dark"], bevel=0.02).rotation_euler = (0, 0.07, 0)
    b.box("H", (0.68, 0.08, 0.15), (0.02, 0.38, 0.78), m["wood"], bevel=0.02).rotation_euler = (0, 0.12, 0)
    b.cylinder("Brim", 0.24, 0.03, (0.05, 0.4, 1.12), m["ink"], segments=18).rotation_euler = (0.1, 0.2, 0)
    b.cylinder("Hat", 0.13, 0.18, (0.06, 0.4, 1.2), m["ink"], top=0.1, segments=14).rotation_euler = (0.1, 0.2, 0)
    grass(b, m, [(-0.42, -0.5), (0.42, -0.2)], 7, 0.24)


def sign(b, m):
    b.box("Post", (0.14, 0.14, 1.9), (0, 0, 0.95), m["wood_dark"], bevel=0.02)
    for z, word, a, dx in ((1.62, "ЭХО-СИТИ", 0.05, 0.12), (1.24, "КАНЬОН", -0.06, -0.1)):
        b.box("Arrow", (1.2, 0.07, 0.29), (dx, -0.09, z), m["wood_light"], bevel=0.02).rotation_euler = (0, a, 0)
        letters(b, "Word", word, 0.17, (dx, -0.135, z), m["ink"], extrude=0.006, bold=0.003).rotation_euler = (math.pi / 2, a, 0)
    lump(b, "Heap", (0, 0, 0.03), (0.32, 0.26, 0.1), m["sand"], 56)
    grass(b, m, [(-0.24, -0.16), (0.26, -0.14)], 8, 0.28)


ITEMS = [
    saloon, water_tower, wagon, barrel, hay, rail_fence, trough, wanted, rock, lantern_post, campfire, well, boot_hill, sign,
    film_camera,
]
LOOK = {
    "colors": COLORS,
    "turned": {"lantern_post": 0.0, "film_camera": -0.2, "campfire": 0.2, "rock": 0.1, "barrel": 0.2, "sign": -0.25},
    "sky": ("#7a4a8a", 0.72),
    "suns": [
        ("Sun", "#ffc48a", 7.3, (0.85, 0.5, -0.7), 0.1),  # низкое солнце слева
        ("Rim", "#9a5cff", 3.0, (-1.0, -0.9, -0.5), 0.3),  # лиловые сумерки сзади справа
    ],
}

if __name__ == "__main__":
    run(ITEMS, LOOK)
