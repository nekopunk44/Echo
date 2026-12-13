"""Декорации арены «Ужасы», место второе: зал старого замка, в котором снимают кино. Запуск и ракурс — в set_kit.py."""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
from set_kit import V, bricks, film_camera, lump, run, slab  # noqa: E402

COLORS = {
    "stone": ("#847c9c", 0.9),
    "stone_dark": ("#4f4869", 0.95),
    "masonry": ("#7a7295", 0.9),
    "carve": ("#241d3c", 1.0),
    "wood": ("#6e4450", 0.75),
    "wood_dark": ("#43283c", 0.8),
    "steel": ("#8f97bd", 0.35, 0.6),
    "steel_dark": ("#565c86", 0.4, 0.6),
    "copper": ("#b08a48", 0.4, 0.5),
    "canvas_wine": ("#7a2350", 0.9),
    "canvas_dark": ("#4c1638", 0.95),
    "paper": ("#cdbfae", 0.9),
    "wax": ("#e6d9c4", 0.6),
    "bone": ("#d9d2ea", 0.7),
    "ash": ("#1b1428", 1.0),
    "book_a": ("#5a2f58", 0.8),
    "book_b": ("#2f5464", 0.8),
    "book_c": ("#7c5a3c", 0.8),
    "fire": ("#ffb347", 0.5, 0.0, "#ffae3d", 7.0),
    "pane": ("#1d6f96", 0.3, 0.0, "#2a7fa8", 0.45),
    "pane_wine": ("#9c2c6c", 0.3, 0.0, "#a83274", 0.8),
    "mirror": ("#1c6a86", 0.2, 0.0, "#2a7894", 0.42),
    "ember": ("#ff7a2a", 0.5, 0.0, "#ff6a1c", 3.0),
}


def rod(b, name, a, c, r0, r1, mat, segments=10):
    """Прут или рука от точки a до точки c."""
    a, c = V(a), V(c)
    obj = b.cylinder(name, r0, (c - a).length, (a + c) / 2, mat, top=r1, segments=segments)
    obj.rotation_euler = (c - a).to_track_quat("Z", "Y").to_euler()
    return obj


def flame(b, m, at, size=0.07):
    b.sphere("Flame", size, (at[0], at[1], at[2] + size * 1.3), m["fire"], scale=(0.62, 0.62, 1.7))


def candle(b, m, x, y, tall, base=0.0, r=0.055):
    b.cylinder("Wax", r, tall, (x, y, base + tall / 2), m["wax"], segments=12)
    b.sphere("Melt", r * 1.25, (x, y - r * 0.2, base + tall - 0.01), m["wax"], scale=(1, 1, 0.45))
    flame(b, m, (x, y, base + tall), 0.05 if r < 0.05 else 0.062)


def rubble(b, m, spots, seed):
    rnd = random.Random(seed)
    for i, (x, y, k) in enumerate(spots):
        rock = b.box("Rock%d" % i, (0.24 * k, 0.2 * k, 0.16 * k), (x, y, 0.07 * k), m["stone" if i % 3 else "stone_dark"], bevel=0.03)
        rock.rotation_euler = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 3))


def shafts(b, m, low, high, r=0.23):
    """Пучок готических стволов вокруг столба."""
    mid, tall = (low + high) / 2, high - low
    b.cylinder("Core", r, tall, (0, 0, mid), m["stone"], segments=16)
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        b.cylinder("Shaft", r * 0.46, tall, (math.cos(a) * r * 0.95, math.sin(a) * r * 0.95, mid), m["stone"], segments=12)


def pillar(b, m):
    """Целая колонна зала: уходит вверх, свода уже нет."""
    b.box("Foot", (0.98, 0.98, 0.22), (0, 0, 0.11), m["stone_dark"], bevel=0.03)
    b.cylinder("Ring", 0.42, 0.14, (0, 0, 0.29), m["stone_dark"], segments=8, bevel=0.03)
    shafts(b, m, 0.34, 2.75)
    b.cylinder("Belt", 0.40, 0.11, (0, 0, 1.55), m["stone_dark"], segments=16, bevel=0.02)
    b.cylinder("Neck", 0.36, 0.30, (0, 0, 2.86), m["stone_dark"], top=0.52, segments=8)
    b.box("Cap", (0.98, 0.98, 0.16), (0, 0, 3.08), m["stone"], bevel=0.03)
    for k, (x, y) in enumerate(((-0.22, 0.16), (0.2, -0.1), (0.1, 0.24))):
        stub = b.box("Rib", (0.26, 0.24, 0.30 + 0.1 * k), (x, y, 3.26 + 0.05 * k), m["stone"], bevel=0.04)
        stub.rotation_euler = (0.1 * k, -0.12, 0.4 * k)
    sconce = b.cylinder("Sconce", 0.09, 0.12, (0, -0.47, 1.30), m["iron"], top=0.13, segments=8)
    sconce.rotation_euler = (0.0, 0, 0)
    b.box("Hold", (0.05, 0.24, 0.05), (0, -0.36, 1.25), m["iron"], bevel=0.01)
    candle(b, m, 0, -0.47, 0.2, 1.36)
    rubble(b, m, [(-0.62, -0.5, 1.0), (0.66, -0.42, 0.7)], 2)


def pillar_broken(b, m):
    b.box("Foot", (0.98, 0.98, 0.22), (0, 0, 0.11), m["stone_dark"], bevel=0.03)
    b.cylinder("Ring", 0.42, 0.14, (0, 0, 0.29), m["stone_dark"], segments=8, bevel=0.03)
    shafts(b, m, 0.34, 1.05)
    top = b.cylinder("Break", 0.24, 0.34, (0.04, 0.02, 1.16), m["stone"], top=0.12, segments=7)
    top.rotation_euler = (0.2, 0.25, 0)
    for k, (x, y, turn) in enumerate(((1.02, -0.36, 0.45), (1.62, 0.28, -0.35))):
        for off in ((0, 0), (0, 0.13), (0, -0.13)):
            drum = b.cylinder("Drum", 0.26 if off == (0, 0) else 0.12, 0.62, (x - math.sin(turn) * off[1] * 1.6, y + math.cos(turn) * off[1] * 1.6, 0.26), m["stone"], axis="X", segments=14)
            drum.rotation_euler = (0, math.pi / 2, turn)
    rubble(b, m, [(0.6, -0.72, 1.0), (1.3, -0.75, 0.8), (-0.6, -0.55, 0.8)], 3)


def armor(b, m):
    """Доспехи на постаменте: пустые, но под забралом что-то светится."""
    b.box("Foot", (0.92, 0.92, 0.20), (0, 0, 0.10), m["stone_dark"], bevel=0.03)
    b.box("Step", (0.72, 0.72, 0.16), (0, 0, 0.28), m["stone"], bevel=0.03)
    for x in (-0.13, 0.13):
        b.box("Shoe", (0.15, 0.30, 0.10), (x, -0.06, 0.41), m["steel_dark"], bevel=0.03)
        b.cylinder("Shin", 0.075, 0.42, (x, 0, 0.64), m["steel"], top=0.095, segments=12)
        b.sphere("Knee", 0.098, (x, -0.03, 0.87), m["steel_dark"])
        b.cylinder("Thigh", 0.095, 0.34, (x, 0, 1.03), m["steel"], top=0.12, segments=12)
    b.cylinder("Skirt", 0.29, 0.24, (0, 0, 1.22), m["steel_dark"], top=0.21, segments=14)
    b.sphere("Chest", 0.27, (0, -0.01, 1.50), m["steel"], scale=(1.05, 0.82, 1.05))
    b.box("Keel", (0.03, 0.05, 0.36), (0, -0.225, 1.50), m["steel_dark"], bevel=0.01)
    for side in (-1, 1):
        b.sphere("Pauldron", 0.165, (side * 0.30, 0, 1.66), m["steel"], scale=(1.0, 1.0, 0.86))
        b.torus("Trim", 0.15, 0.018, (side * 0.31, 0, 1.60), m["copper"], segments=20, sides=6)
        rod(b, "Arm", (side * 0.33, -0.02, 1.60), (side * 0.38, -0.12, 1.32), 0.085, 0.07, m["steel_dark"])
        b.sphere("Elbow", 0.085, (side * 0.38, -0.12, 1.31), m["steel"])
        rod(b, "Fore", (side * 0.38, -0.13, 1.30), (side * 0.07, -0.36, 1.24), 0.07, 0.085, m["steel"])
        b.sphere("Fist", 0.085, (side * 0.05, -0.37, 1.21 + side * 0.05), m["steel_dark"])
    b.cylinder("Gorget", 0.14, 0.10, (0, 0, 1.79), m["steel_dark"], segments=12)
    b.sphere("Helm", 0.185, (0, -0.01, 1.96), m["steel"], scale=(0.95, 1.05, 1.12))
    b.box("Slit", (0.26, 0.05, 0.035), (0, -0.19, 1.98), m["ash"], bevel=0)
    for x in (-0.06, 0.06):
        b.sphere("Eye", 0.024, (x, -0.215, 1.98), m["lens"])
    b.sphere("Visor", 0.13, (0, -0.10, 1.88), m["steel_dark"], scale=(1.0, 1.05, 0.72))
    b.sphere("Crest", 0.16, (0, 0.06, 2.20), m["canvas_wine"], scale=(0.28, 1.15, 0.72))
    # Меч стоит остриём вниз, кисти на рукояти.
    b.box("Blade", (0.085, 0.025, 0.74), (0, -0.36, 0.73), m["steel"], bevel=0.008)
    b.box("Guard", (0.34, 0.05, 0.05), (0, -0.36, 1.12), m["copper"], bevel=0.012)
    b.cylinder("Grip", 0.026, 0.20, (0, -0.36, 1.22), m["wood_dark"], segments=8)
    b.sphere("Pommel", 0.045, (0, -0.36, 1.34), m["copper"])


def pedestal(b, m):
    """Постамент, с которого рыцарь сошёл: на камне остались следы."""
    b.box("Foot", (0.92, 0.92, 0.20), (0, 0, 0.10), m["stone_dark"], bevel=0.03)
    b.box("Step", (0.72, 0.72, 0.16), (0, 0, 0.28), m["stone"], bevel=0.03)
    for x in (-0.13, 0.13):
        b.box("Trace", (0.14, 0.28, 0.008), (x, -0.06, 0.363), m["carve"], bevel=0)
    b.box("Slot", (0.10, 0.04, 0.008), (0, -0.30, 0.363), m["carve"], bevel=0)


def armor_pile(b, m):
    """Второй рыцарь уже рассыпался."""
    b.sphere("Chest", 0.27, (0, 0.05, 0.20), m["steel"], scale=(1.1, 0.9, 0.78))
    helm = b.sphere("Helm", 0.18, (0.44, -0.22, 0.17), m["steel"], scale=(1.0, 1.1, 1.0))
    helm.rotation_euler = (0, 0.7, 0.4)
    b.box("Slit", (0.22, 0.04, 0.035), (0.43, -0.40, 0.17), m["ash"], bevel=0).rotation_euler = (0, 0.5, 0.2)
    for x, y, a in ((-0.42, -0.10, 0.6), (-0.30, 0.34, -0.5), (0.30, 0.36, 0.2)):
        limb = b.cylinder("Limb", 0.08, 0.36, (x, y, 0.09), m["steel_dark"], top=0.10, segments=10)
        limb.rotation_euler = (0, math.pi / 2, a)
    pauldron = b.sphere("Pauldron", 0.17, (-0.10, -0.34, 0.09), m["steel"], scale=(1, 1, 0.6))
    pauldron.rotation_euler = (0.3, 0.2, 0)
    blade = b.box("Blade", (0.72, 0.08, 0.025), (0.06, -0.58, 0.04), m["steel"], bevel=0.008)
    blade.rotation_euler = (0, 0, 0.22)
    guard = b.box("Guard", (0.05, 0.30, 0.05), (-0.32, -0.665, 0.05), m["copper"], bevel=0.01)
    guard.rotation_euler = (0, 0, 0.22)


def candelabra(b, m):
    """Напольный канделябр на пять свечей."""
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        rod(b, "Leg", (0, 0, 0.26), (math.cos(a) * 0.27, math.sin(a) * 0.27, 0.03), 0.036, 0.030, m["copper"])
        b.sphere("Paw", 0.048, (math.cos(a) * 0.27, math.sin(a) * 0.27, 0.04), m["copper"])
    b.cylinder("Stem", 0.036, 1.35, (0, 0, 0.82), m["copper"], segments=10)
    for z in (0.28, 0.80, 1.30):
        b.sphere("Knot", 0.066, (0, 0, z), m["copper"], scale=(1, 1, 0.7))
    for x, z in ((-0.40, 1.50), (-0.21, 1.60), (0, 1.70), (0.21, 1.60), (0.40, 1.50)):
        if x:  # рожок: вбок и вверх
            rod(b, "Arm", (0, 0, 1.24), (x, 0, 1.30), 0.026, 0.024, m["copper"])
            rod(b, "Rise", (x, 0, 1.29), (x, 0, z), 0.024, 0.024, m["copper"])
            b.sphere("Bend", 0.036, (x, 0, 1.30), m["copper"])
        b.cylinder("Cup", 0.05, 0.05, (x, 0, z), m["copper"], top=0.075, segments=10)
        candle(b, m, x, 0, 0.20, z + 0.02, 0.036)


def candles(b, m):
    """Свечи, прилепленные прямо к полу: натёкший воск, череп."""
    lump(b, "Puddle", (0, 0, 0.0), (0.44, 0.34, 0.05), m["wax"], 31, 0.24)
    for x, y, tall, r in ((-0.20, 0.10, 0.52, 0.065), (0.02, 0.16, 0.36, 0.06), (0.22, 0.04, 0.24, 0.07), (-0.06, -0.12, 0.17, 0.07), (-0.30, -0.10, 0.28, 0.055)):
        candle(b, m, x, y, tall, 0.0, r)
    b.sphere("Skull", 0.125, (0.24, -0.20, 0.14), m["bone"], scale=(1, 1.05, 0.95))
    for x in (0.19, 0.29):
        b.sphere("Eye", 0.036, (x, -0.315, 0.14), m["carve"])


def throne(b, m):
    """Трон на двух ступенях, спинка — две острые башенки."""
    b.box("StepA", (1.90, 1.70, 0.16), (0, 0, 0.08), m["stone_dark"], bevel=0.03)
    b.box("StepB", (1.50, 1.30, 0.16), (0, 0.10, 0.24), m["stone"], bevel=0.03)
    b.box("Rug", (0.66, 0.50, 0.03), (0, -0.72, 0.175), m["canvas_wine"], bevel=0.01)
    b.box("Seat", (0.94, 0.74, 0.40), (0, 0.16, 0.52), m["wood_dark"], bevel=0.03)
    b.box("Cushion", (0.72, 0.60, 0.12), (0, 0.10, 0.77), m["canvas_wine"], bevel=0.05)
    slab(b, "Back", 0.92, 1.72, 0.14, m["wood"], loc=(0, 0.50, 0.70))
    slab(b, "Velvet", 0.62, 1.30, 0.06, m["canvas_wine"], loc=(0, 0.41, 0.80))
    for x in (-0.50, 0.50):
        b.box("Post", (0.14, 0.16, 1.90), (x, 0.48, 1.25), m["wood_dark"], bevel=0.02)
        b.cylinder("Spire", 0.11, 0.40, (x, 0.48, 2.40), m["copper"], top=0.0, segments=6)
        b.box("Arm", (0.13, 0.66, 0.10), (x, 0.12, 1.06), m["wood"], bevel=0.03)
        b.box("Leg", (0.12, 0.12, 0.32), (x, -0.16, 0.90), m["wood_dark"], bevel=0.02)
        b.sphere("Paw", 0.10, (x, -0.24, 1.08), m["copper"])
    b.sphere("Skull", 0.13, (0, 0.40, 2.26), m["bone"], scale=(1, 0.9, 1))
    for x in (-0.05, 0.05):
        b.sphere("Eye", 0.035, (x, 0.28, 2.27), m["red"])


def table(b, m):
    """Пиршественный стол: скатерть в дырах, кубки, череп на блюде."""
    b.box("Top", (3.0, 1.0, 0.10), (0, 0, 0.86), m["wood"], bevel=0.02)
    for x in (-1.25, 1.25):
        b.box("Leg", (0.16, 0.74, 0.12), (x, 0, 0.06), m["wood_dark"], bevel=0.02)
        for y in (-0.26, 0.26):
            leg = b.box("Cross", (0.12, 0.12, 0.92), (x, y * 0.6, 0.44), m["wood_dark"], bevel=0.02)
            leg.rotation_euler = (0.42 if y < 0 else -0.42, 0, 0)
    b.box("Bar", (2.5, 0.10, 0.10), (0, 0, 0.42), m["wood_dark"], bevel=0.02)
    b.box("Cloth", (2.0, 1.04, 0.02), (-0.18, 0, 0.92), m["canvas_wine"], bevel=0.005)
    rnd = random.Random(7)
    for i in range(10):  # край скатерти свисает лохмотьями
        long = rnd.uniform(0.14, 0.40)
        b.box("Rag", (0.19, 0.02, long), (-1.08 + i * 0.2, -0.525, 0.92 - long / 2), m["canvas_wine" if i % 3 else "canvas_dark"], bevel=0.004)
    b.cylinder("Dish", 0.26, 0.03, (0.05, -0.05, 0.945), m["steel"], segments=20)
    b.sphere("Skull", 0.15, (0.05, -0.05, 1.08), m["bone"], scale=(1, 1.05, 0.95))
    for x in (-0.01, 0.11):
        b.sphere("Eye", 0.043, (x, -0.185, 1.08), m["carve"])
    for x, y in ((-0.62, -0.24), (0.62, 0.22), (1.18, -0.20)):
        b.cylinder("Foot", 0.07, 0.03, (x, y, 0.94), m["copper"], segments=12)
        b.cylinder("Rod", 0.02, 0.10, (x, y, 1.0), m["copper"], segments=8)
        b.cylinder("Cup", 0.05, 0.14, (x, y, 1.11), m["copper"], top=0.085, segments=12)
    candle(b, m, -0.95, 0.10, 0.30, 0.93)
    candle(b, m, -0.80, 0.18, 0.18, 0.93)
    candle(b, m, 0.95, 0.16, 0.24, 0.93)


def chair(b, m):
    """Высокий стул от пиршественного стола, сиденье порвано."""
    b.box("Seat", (0.54, 0.52, 0.10), (0, 0, 0.52), m["wood"], bevel=0.02)
    b.box("Pad", (0.44, 0.42, 0.07), (0, -0.01, 0.59), m["canvas_wine"], bevel=0.03)
    for x in (-0.22, 0.22):
        b.box("Leg", (0.07, 0.07, 0.50), (x, -0.21, 0.25), m["wood_dark"], bevel=0.01)
        b.box("Post", (0.075, 0.075, 1.52), (x, 0.23, 0.76), m["wood_dark"], bevel=0.01)
        b.cylinder("Tip", 0.055, 0.18, (x, 0.23, 1.60), m["copper"], top=0.0, segments=6)
    b.box("Back", (0.38, 0.05, 0.62), (0, 0.23, 1.06), m["canvas_wine"], bevel=0.02)
    b.box("Rail", (0.44, 0.07, 0.10), (0, 0.23, 1.42), m["wood"], bevel=0.02)
    b.box("Tear", (0.10, 0.02, 0.20), (0.06, 0.20, 1.04), m["ash"], bevel=0).rotation_euler = (0, 0.4, 0)


def window(b, m, x, base):
    """Стрельчатое окно с витражом."""
    for name, w, tall, d, mat in (("Frame", 0.92, 1.62, 0.52, "stone_dark"), ("Glow", 0.68, 1.42, 0.56, "pane")):
        ring = [(-w / 2, 0), (w / 2, 0)]
        rise = tall - w * 0.86
        for i in range(9):  # две дуги сходятся остриём
            a = math.pi / 3 * i / 8
            ring.append((-w / 2 + w * math.cos(a), rise + w * math.sin(a)))
        for i in range(8, -1, -1):
            a = math.pi / 3 * i / 8
            if i < 8:
                ring.append((w / 2 - w * math.cos(a), rise + w * math.sin(a)))
        bm = bmesh.new()
        front = [bm.verts.new((x + px, -d / 2, base + (0.10 if name == "Glow" else 0) + pz)) for px, pz in ring]
        back = [bm.verts.new((v.co.x, d / 2, v.co.z)) for v in front]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        for i in range(len(ring)):
            j = (i + 1) % len(ring)
            bm.faces.new((front[j], front[i], back[i], back[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b._object(name, bm, m[mat])
    b.box("Bar", (0.05, 0.60, 1.36), (x, 0, base + 0.76), m["iron"], bevel=0)
    for z in (0.42, 0.80):
        b.box("Cross", (0.68, 0.60, 0.045), (x, 0, base + z), m["iron"], bevel=0)
    rose = b.cylinder("Rose", 0.15, 0.61, (x, 0, base + 1.12), m["pane_wine"], axis="Y", segments=12)
    rose.rotation_euler = (math.pi / 2, 0, 0)
    b.torus("Lead", 0.16, 0.022, (x, -0.31, base + 1.12), m["iron"], axis="Y", segments=20, sides=6)


def wall(b, m):
    """Стена зала с окном: за витражом луна."""
    parts = bricks(random.Random(51), 3.2, 11, 0.42, lambda x: 2.75 - 0.16 * abs(math.sin(x * 4.1)))
    b.merged("Bricks", parts, [m["stone"], m["stone_dark"]], bevel=0.02)
    window(b, m, 0.0, 0.62)
    for x in (-1.44, 1.44):
        b.box("Pier", (0.32, 0.62, 2.62), (x, 0, 1.31), m["masonry"], bevel=0.03)
        b.box("Cap", (0.42, 0.72, 0.12), (x, 0, 2.66), m["stone_dark"], bevel=0.02)
    b.box("Sill", (1.10, 0.66, 0.10), (0, 0, 0.60), m["stone_dark"], bevel=0.02)
    b.box("Plinth", (3.2, 0.58, 0.16), (0, 0, 0.08), m["stone_dark"], bevel=0.02)


def wall_low(b, m):
    """Обвалившийся кусок стены."""
    parts = bricks(random.Random(52), 3.2, 9, 0.42, lambda x: 0.75 + max(0.0, -x) * 0.95 + math.sin(x * 6) * 0.12)
    b.merged("Bricks", parts, [m["stone"], m["stone_dark"]], bevel=0.02)
    b.box("Plinth", (3.2, 0.58, 0.16), (0, 0, 0.08), m["stone_dark"], bevel=0.02)
    rubble(b, m, [(0.4, -0.5, 1.3), (0.8, -0.62, 1.0), (1.15, -0.46, 1.4), (1.45, -0.66, 0.9), (0.62, -0.84, 0.7)], 5)
    shield = b.cylinder("Shield", 0.30, 0.06, (-1.0, -0.27, 1.20), m["steel_dark"], axis="Y", segments=5)
    shield.rotation_euler = (math.pi / 2, 0, 0)
    for a in (0.8, -0.8):
        sword = b.box("Sword", (0.05, 0.03, 1.05), (-1.0, -0.25, 1.20), m["steel"], bevel=0.006)
        sword.rotation_euler = (0, a, 0)


def arch(b, m):
    """Стрельчатый проём зала."""
    for x in (-1.05, 1.05):
        b.box("Foot", (0.72, 0.72, 0.24), (x, 0, 0.12), m["stone_dark"], bevel=0.03)
        b.box("Pier", (0.46, 0.50, 1.80), (x, 0, 1.10), m["masonry"], bevel=0.03)
        for off in (-0.26, 0.26):
            b.cylinder("Shaft", 0.09, 1.80, (x + (0.20 if x < 0 else -0.20), off, 1.10), m["stone"], segments=12)
        b.box("Cap", (0.70, 0.72, 0.14), (x, 0, 2.06), m["stone_dark"], bevel=0.03)
    for side in (-1, 1):  # дуга радиусом во весь пролёт: две сходятся остриём
        for i in range(6):
            a = math.pi / 3 * (i + 0.5) / 6
            block = b.box("Vault", (0.38, 0.50, 0.42), (side * (-1.05 + 2.10 * math.cos(a)), 0, 2.13 + 2.10 * math.sin(a)), m["stone" if i % 2 else "masonry"], bevel=0.035)
            block.rotation_euler = (0, -side * a, 0)
    b.box("Key", (0.36, 0.60, 0.46), (0, 0, 3.98), m["stone_dark"], bevel=0.05)
    b.sphere("Face", 0.17, (0, -0.32, 3.94), m["bone"])
    for x in (-0.06, 0.06):
        b.sphere("Eye", 0.045, (x, -0.47, 3.95), m["red"])
    for x in (-1.05, 1.05):  # цепи опускной решётки
        for k in range(5):
            b.torus("Link", 0.045, 0.014, (x * 0.62, -0.05, 3.10 - k * 0.10), m["iron"], axis="Y" if k % 2 else "X", segments=12, sides=5)


def fireplace(b, m):
    """Камин в рост человека: горит, хотя в зале никого."""
    b.box("Hearth", (2.5, 1.30, 0.14), (0, 0, 0.07), m["stone_dark"], bevel=0.03)
    b.box("Back", (2.2, 0.50, 2.05), (0, 0.32, 1.16), m["masonry"], bevel=0.03)
    b.box("Mouth", (1.20, 0.06, 1.05), (0, 0.06, 0.66), m["ash"], bevel=0)
    for x in (-0.82, 0.82):
        b.box("Side", (0.42, 0.66, 1.30), (x, -0.06, 0.79), m["stone"], bevel=0.03)
        b.sphere("Lion", 0.17, (x, -0.42, 1.24), m["stone_dark"])
        for dx in (-0.055, 0.055):
            b.sphere("Eye", 0.03, (x + dx, -0.57, 1.28), m["fire"])
    b.box("Mantel", (2.40, 0.88, 0.18), (0, -0.06, 1.53), m["stone_dark"], bevel=0.03)
    b.box("Breast", (1.80, 0.56, 1.05), (0, 0.24, 2.14), m["masonry"], bevel=0.03)
    b.box("Crown", (2.02, 0.74, 0.14), (0, 0.22, 2.72), m["stone_dark"], bevel=0.03)
    shield = slab(b, "Shield", 0.52, 0.62, 0.05, m["steel_dark"], loc=(0, -0.06, 1.86))
    shield.rotation_euler = (0, 0, 0)
    for a in (0.7, -0.7):
        b.box("Sword", (0.05, 0.03, 1.05), (0, -0.055, 2.16), m["steel"], bevel=0.006).rotation_euler = (0, a, 0)
    for x, a in ((-0.22, 0.35), (0.20, -0.3), (0.0, 0.05)):
        log = b.cylinder("Log", 0.085, 0.80, (x, -0.10, 0.24 + abs(a) * 0.1), m["wood_dark"], axis="X", segments=10)
        log.rotation_euler = (0, math.pi / 2, a)
    for x, tall, mat in ((-0.40, 0.34, "ember"), (-0.24, 0.58, "ember"), (-0.04, 0.80, "ember"), (0.18, 0.66, "ember"), (0.38, 0.40, "ember"), (-0.16, 0.36, "fire"), (0.05, 0.50, "fire"), (0.26, 0.30, "fire")):
        tongue = b.cylinder("Fire", 0.13 if mat == "ember" else 0.085, tall, (x, -0.02 if mat == "ember" else -0.12, 0.28 + tall / 2), m[mat], top=0.0, segments=9)
        tongue.rotation_euler = (0, 0.12 * math.sin(x * 9), 0)
    candle(b, m, -0.90, -0.12, 0.26, 1.62)
    candle(b, m, 0.94, -0.12, 0.18, 1.62)
    b.sphere("Skull", 0.12, (0.52, -0.16, 1.73), m["bone"])
    for x in (0.47, 0.57):
        b.sphere("Socket", 0.034, (x, -0.27, 1.73), m["carve"])


def ring_lamp(b, m, z, tilt=0.0, lit=True):
    """Обод люстры со свечами; висит или лежит."""
    hub = b.empty("Hub", (0, 0, z))
    hub.rotation_euler = (tilt, tilt * 0.4, 0.2)
    b.torus("Rim", 0.78, 0.055, (0, 0, 0), m["iron"], parent=hub, segments=36, sides=8)
    b.torus("Inner", 0.34, 0.04, (0, 0, 0.16), m["iron"], parent=hub, segments=28, sides=8)
    b.sphere("Boss", 0.12, (0, 0, 0.0), m["copper"], parent=hub)
    for k in range(4):
        spoke = b.cylinder("Spoke", 0.03, 1.56, (0, 0, 0.0), m["iron"], parent=hub, segments=8)
        spoke.rotation_euler = (math.pi / 2, 0, math.pi / 4 * k)
    for k in range(8):
        a = 2 * math.pi * k / 8 + 0.2
        x, y = math.cos(a) * 0.78, math.sin(a) * 0.78
        b.cylinder("Cup", 0.06, 0.06, (x, y, 0.08), m["copper"], parent=hub, top=0.09, segments=10)
        b.cylinder("Wax", 0.045, 0.20, (x, y, 0.20), m["wax"], parent=hub, segments=10)
        if lit or k in (1, 4, 6):
            b.sphere("Flame", 0.055, (x, y, 0.38), m["fire"], parent=hub, scale=(0.65, 0.65, 1.7))
    return hub


def chandelier(b, m):
    """Люстра, которая сейчас упадёт: в лист декораций не входит, её роняет fx/chandelier.gd."""
    hub = ring_lamp(b, m, 0.12)
    for k in range(4):
        a = math.pi / 2 * k + 0.6
        rod = b.cylinder("Chain", 0.022, 1.05, (math.cos(a) * 0.36, math.sin(a) * 0.36, 0.48), m["iron"], parent=hub, segments=6)
        rod.rotation_euler = (math.sin(a) * 0.80, -math.cos(a) * 0.80, 0)
    for k in range(7):
        b.torus("Link", 0.06, 0.020, (0, 0, 0.88 + k * 0.10), m["iron"], parent=hub, axis="Y" if k % 2 else "X", segments=12, sides=5)


def chandelier_down(b, m):
    """Люстра, которая уже упала."""
    ring_lamp(b, m, 0.20, 0.16, lit=False)
    for k in range(7):
        a = 0.35 * k
        b.torus("Link", 0.065, 0.022, (0.10 + 0.13 * k, -0.95 - 0.10 * math.sin(a * 2), 0.05), m["iron"], axis="Z" if k % 2 else "X", segments=12, sides=5)
    rubble(b, m, [(-0.95, -0.30, 0.8), (0.90, 0.40, 0.7), (-0.60, -0.80, 0.6)], 9)


def gargoyle(b, m):
    """Горгулья на столбе: крылья, рога, язык."""
    b.box("Foot", (0.86, 0.86, 0.20), (0, 0, 0.10), m["stone_dark"], bevel=0.03)
    b.box("Post", (0.60, 0.60, 0.80), (0, 0, 0.60), m["masonry"], bevel=0.03)
    b.box("Cap", (0.80, 0.80, 0.14), (0, 0, 1.06), m["stone_dark"], bevel=0.03)
    b.sphere("Body", 0.27, (0, 0.05, 1.42), m["stone"], scale=(0.95, 1.0, 1.15))
    b.sphere("Head", 0.21, (0, -0.20, 1.80), m["stone"], scale=(1.0, 1.05, 0.92))
    b.sphere("Snout", 0.12, (0, -0.38, 1.74), m["stone"], scale=(1.1, 1.0, 0.75))
    b.box("Tongue", (0.08, 0.10, 0.03), (0, -0.50, 1.67), m["canvas_wine"], bevel=0.01)
    for side in (-1, 1):
        horn = b.cylinder("Horn", 0.055, 0.30, (side * 0.15, -0.12, 2.02), m["stone_dark"], top=0.0, segments=8)
        horn.rotation_euler = (-0.3, side * 0.5, 0)
        b.sphere("Eye", 0.04, (side * 0.09, -0.375, 1.86), m["lens"])
        b.sphere("Knee", 0.16, (side * 0.25, -0.14, 1.26), m["stone"], scale=(0.9, 1.2, 1.0))
        b.sphere("Claw", 0.10, (side * 0.20, -0.34, 1.17), m["stone_dark"], scale=(1.0, 1.3, 0.6))
        bm = bmesh.new()  # крыло: перепонка между тремя пальцами
        ring = [(0.12, 1.45), (0.36, 2.20), (0.56, 1.86), (0.74, 1.98), (0.76, 1.60), (0.90, 1.48), (0.66, 1.26), (0.40, 1.34)]
        face = bm.faces.new([bm.verts.new((side * x, 0.24 + x * 0.12, z)) for x, z in ring])
        bmesh.ops.solidify(bm, geom=[face], thickness=0.07)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        b._object("Wing", bm, m["stone_dark"])


def banner(b, m):
    """Рваное знамя на древке."""
    b.cylinder("Foot", 0.22, 0.12, (0, 0, 0.06), m["iron"], segments=12, bevel=0.02)
    b.cylinder("Pole", 0.032, 2.45, (0, 0, 1.25), m["wood_dark"], segments=10)
    b.cylinder("Tip", 0.07, 0.22, (0, 0, 2.56), m["copper"], top=0.0, segments=6)
    b.cylinder("Bar", 0.028, 0.96, (0, -0.05, 2.25), m["wood"], axis="X", segments=8)
    rnd = random.Random(3)
    for i in range(7):
        long = 1.30 - abs(i - 3) * 0.07 + rnd.uniform(-0.18, 0.12)
        b.box("Strip", (0.128, 0.025, long), (-0.375 + i * 0.125, -0.09 - 0.025 * math.sin(i * 1.4), 2.24 - long / 2), m["canvas_wine" if i not in (0, 6) else "canvas_dark"], bevel=0.004)
    for x, z, w, h in ((0, 1.76, 0.07, 0.44), (0, 1.86, 0.30, 0.07)):  # знак: перевёрнутый крест
        b.box("Sign", (w, 0.02, h), (x, -0.135, z - (0.22 if w > 0.1 else 0.0)), m["copper"], bevel=0)


def bookshelf(b, m):
    b.box("Body", (1.70, 0.46, 2.10), (0, 0.04, 1.05), m["wood_dark"], bevel=0.02)
    b.box("Inside", (1.50, 0.30, 1.86), (0, -0.05, 1.08), m["ash"], bevel=0)
    b.box("Top", (1.86, 0.58, 0.12), (0, 0.02, 2.14), m["wood"], bevel=0.02)
    rnd = random.Random(17)
    for row in range(4):
        z = 0.14 + row * 0.48
        b.box("Shelf", (1.54, 0.40, 0.05), (0, -0.05, z), m["wood"], bevel=0.005)
        x = -0.72
        while x < 0.68:
            w, tall = rnd.uniform(0.06, 0.12), rnd.uniform(0.26, 0.38)
            if rnd.random() < 0.82:
                book = b.box("Book", (w, 0.24, tall), (x + w / 2, -0.12, z + 0.03 + tall / 2), m[rnd.choice(("book_a", "book_b", "book_c"))], bevel=0.008)
                if rnd.random() < 0.18:
                    book.rotation_euler = (0, 0.22, 0)
            x += w + 0.012
    b.sphere("Skull", 0.12, (0.42, -0.14, 2.32), m["bone"])
    for x in (0.37, 0.47):
        b.sphere("Eye", 0.034, (x, -0.25, 2.32), m["carve"])
    for i, (x, y) in enumerate(((-0.5, -0.55), (-0.22, -0.66), (0.5, -0.5))):  # упавшие
        book = b.box("Fallen", (0.30, 0.22, 0.07), (x, y, 0.04), m[("book_a", "book_b", "book_c")[i]], bevel=0.01)
        book.rotation_euler = (0, 0, 0.7 * i)
    candle(b, m, -0.55, -0.10, 0.22, 2.20)


def chest(b, m):
    """Сундук, а в нём вместо золота бобины и плёнка."""
    b.box("Body", (0.96, 0.60, 0.42), (0, 0, 0.23), m["wood"], bevel=0.03)
    b.box("Inside", (0.82, 0.46, 0.05), (0, 0, 0.43), m["ash"], bevel=0)
    for x in (-0.40, 0.0, 0.40):
        b.box("Band", (0.08, 0.64, 0.46), (x, 0, 0.23), m["copper"], bevel=0.01)
    lid = b.cylinder("Lid", 0.25, 0.98, (0, 0.40, 0.56), m["wood"], axis="X", segments=16)
    lid.scale = (1.5, 0.62, 1)
    b.box("Lock", (0.16, 0.05, 0.16), (0, -0.33, 0.34), m["copper"], bevel=0.02)
    for x, y, a in ((-0.22, -0.04, 0.4), (0.18, 0.02, -0.5)):
        reel = b.cylinder("Reel", 0.20, 0.06, (x, y, 0.55), m["steel"], segments=20)
        reel.rotation_euler = (0.9, 0, a)
        hub = b.cylinder("Hub", 0.06, 0.08, (x, y, 0.55), m["yellow"], segments=12)
        hub.rotation_euler = (0.9, 0, a)
    for i in range(6):
        b.box("Film", (0.10, 0.09, 0.012), (0.44 + i * 0.09, -0.34 - 0.05 * math.sin(i), 0.42 - i * 0.075), m["black"], bevel=0).rotation_euler = (0, 0.7, 0)


def mirror(b, m):
    """Зеркало выше человека, треснуло; в нём свет, которого в зале нет."""
    b.box("Foot", (1.10, 0.50, 0.12), (0, 0, 0.06), m["wood_dark"], bevel=0.03)
    slab(b, "Frame", 1.02, 2.12, 0.16, m["copper"], loc=(0, 0, 0.12))
    slab(b, "Glass", 0.78, 1.84, 0.05, m["mirror"], loc=(0, -0.075, 0.22))
    for x0, z0, x1, z1 in ((-0.38, 1.0, 0.05, 1.32), (0.05, 1.32, 0.36, 1.66), (0.05, 1.32, 0.18, 0.62), (-0.10, 1.20, -0.26, 1.78), (0.12, 0.92, 0.38, 0.84)):
        long = math.hypot(x1 - x0, z1 - z0)
        crack = b.box("Crack", (long, 0.02, 0.022), ((x0 + x1) / 2, -0.105, (z0 + z1) / 2), m["ash"], bevel=0)
        crack.rotation_euler = (0, -math.atan2(z1 - z0, x1 - x0), 0)
    b.sphere("Crown", 0.12, (0, -0.02, 2.28), m["copper"], scale=(1.4, 0.7, 1))
    for i, (x, y) in enumerate(((-0.35, -0.42), (0.10, -0.50), (0.42, -0.36))):
        shard = b.box("Shard", (0.16, 0.10, 0.015), (x, y, 0.02), m["mirror"], bevel=0)
        shard.rotation_euler = (0, 0, 0.8 * i)


def spotlight(b, m):
    """Киношный прожектор на треноге: светит в зал холодным."""
    for a in (-2.3, -0.8, 1.55):
        rod(b, "Leg", (0, 0, 1.22), (math.cos(a) * 0.48, math.sin(a) * 0.48, 0.0), 0.032, 0.026, m["iron"])
    b.cylinder("Post", 0.04, 0.50, (0, 0, 1.35), m["iron"], segments=10)
    b.cylinder("Can", 0.24, 0.42, (0, -0.02, 1.68), m["black"], axis="Y", segments=22, bevel=0.02)
    b.cylinder("Glass", 0.20, 0.03, (0, -0.25, 1.68), m["lens"], axis="Y", segments=22)
    for k in range(4):
        a = math.pi / 2 * k
        flap = b.box("Door", (0.40, 0.02, 0.24), (math.sin(a) * 0.32, -0.33, 1.68 + math.cos(a) * 0.32), m["iron"], bevel=0.005)
        flap.rotation_euler = (0.5 * math.cos(a) if k % 2 == 0 else 0.0, a, 0.5 * math.sin(a) if k % 2 else 0.0)
    b.box("Fin", (0.10, 0.30, 0.10), (0, 0.02, 1.96), m["iron"], bevel=0.02)


def carpet(b, m):
    """Кусок ковровой дорожки; ложится на плиты сам, с бахромой."""
    b.box("Rug", (3.4, 1.30, 0.015), (0, 0, 0.008), m["canvas_wine"], bevel=0)
    for y in (-0.55, 0.55):
        b.box("Trim", (3.4, 0.07, 0.018), (0, y, 0.010), m["copper"], bevel=0)
    for k in range(5):
        b.box("Mark", (0.34, 0.52, 0.018), (-1.36 + k * 0.68, 0, 0.010), m["canvas_dark"], bevel=0)
    for x in (-1.74, 1.74):
        for k in range(12):
            b.box("Fringe", (0.12, 0.05, 0.012), (x, -0.60 + k * 0.109, 0.008), m["copper"], bevel=0)


def rubble_flat(b, m):
    rubble(b, m, [(-0.4, 0.1, 1.2), (-0.1, -0.2, 0.9), (0.2, 0.12, 1.5), (0.5, -0.12, 0.8), (0.05, 0.36, 0.7), (-0.55, -0.24, 0.6), (0.62, 0.28, 0.9)], 12)


ITEMS = [
    pillar, pillar_broken, armor, pedestal, armor_pile, candelabra, candles, throne, table, chair, wall, wall_low, arch, fireplace, chandelier_down, gargoyle, banner,
    bookshelf, chest, mirror, spotlight, film_camera, carpet, rubble_flat,
]
LOOK = {
    "colors": COLORS,
    "turned": {"film_camera": -0.2, "candelabra": -0.3, "candles": -0.3, "armor_pile": -0.4, "rubble_flat": 0.2, "chandelier": -0.4, "chandelier_down": -0.4, "chair": -0.5},
    "sky": ("#5a4a8a", 0.62),
    "suns": [
        ("Moon", "#b9c6ff", 7.0, (0.8, 0.55, -0.9), 0.15),  # из высоких окон слева
        ("Rim", "#ff7a9a", 2.8, (-1.0, -0.9, -0.5), 0.3),  # тёплый край сзади справа: отсвет свечей
    ],
}

if __name__ == "__main__":
    if "chandelier" in sys.argv:  # отдельной картинкой
        ITEMS.append(chandelier)
    run(ITEMS, LOOK)
