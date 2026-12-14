"""Декорации арены «Боевик», место второе: подземная парковка, на которой снимают погоню. Запуск и ракурс — в set_kit.py.
Машина (car) и покрышки — общие с улицей (action_set.py), прутья — с замком (castle_set.py)."""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
from mathutils import Euler  # noqa: E402
from action_set import car, tyres  # noqa: E402
from castle_set import flame, rod, rubble  # noqa: E402
from set_kit import V, film_camera, letters, lump, run  # noqa: E402

COLORS = {
    "stone": ("#8b8f9c", 0.9),
    "stone_dark": ("#555a6c", 0.95),
    "masonry": ("#747989", 0.9),
    "carve": ("#171a28", 1.0),
    "white": ("#c9cbd2", 0.5),
    "white_low": ("#8d919e", 0.6),
    "hazard": ("#d0a02c", 0.6),
    "orange": ("#c8602c", 0.55),
    "teal": ("#3d7f82", 0.45),
    "teal_low": ("#28575e", 0.5),
    "plum": ("#7a3348", 0.45),
    "plum_low": ("#4e2236", 0.5),
    "navy": ("#3c4a6c", 0.45),
    "green": ("#46664e", 0.6),
    "steel": ("#8a90a2", 0.35, 0.6),
    "steel_dark": ("#4c5266", 0.4, 0.6),
    "rust": ("#8a4e36", 0.85),
    "wood": ("#a07a52", 0.8),
    "wood_low": ("#6e5038", 0.85),
    "canvas_tarp": ("#8c8a80", 0.95),
    "canvas_tarp_low": ("#66645e", 0.95),
    "canvas_mat": ("#3f5f8c", 0.85),
    "canvas_mat_red": ("#9c3a44", 0.85),
    "paper": ("#c8b48c", 0.9),
    "glass": ("#1c2c44", 0.12, 0.3),
    "tyre": ("#1a1a28", 0.8),
    "ash": ("#10121c", 1.0),
    "sodium": ("#ffce7a", 0.4, 0.0, "#ffc266", 5.0),
    "tube": ("#eaf6ff", 0.4, 0.0, "#dcf0ff", 4.0),
    "red_lamp": ("#ff3040", 0.4, 0.0, "#ff2035", 5.0),
    "exit_lamp": ("#46e08a", 0.4, 0.0, "#34d87c", 3.0),
    "headlight": ("#fff4d0", 0.4, 0.0, "#fff0c0", 5.0),
    "fire": ("#ffb347", 0.5, 0.0, "#ff9a30", 7.0),
}


def belt(b, m, size, z0, z1, n=3, tone="hazard"):
    """Чёрно-жёлтая полоса вокруг низа колонны или тумбы: косые ромбы по всем сторонам."""
    w, d = size
    b.box("Belt", (w + 0.03, d + 0.03, z1 - z0), (0, 0, (z0 + z1) / 2), m[tone], bevel=0.01)
    for side in range(4):
        long, off = (w, d) if side % 2 == 0 else (d, w)
        for k in range(n):
            x = -long / 2 + long * (k + 0.5) / n
            a = math.pi / 2 * side
            at = (x * math.cos(a) + (off / 2 + 0.02) * math.sin(a), x * math.sin(a) - (off / 2 + 0.02) * math.cos(a), (z0 + z1) / 2)
            bar = b.box("Slash", (long / n * 0.42, 0.012, (z1 - z0) * 0.98), at, m["black"], bevel=0)
            bar.rotation_euler = (0, 0, a)


def pillar(b, m):
    """Опора перекрытия: бетон, полоса снизу, номер ряда, труба и лампа."""
    b.box("Foot", (0.86, 0.86, 0.10), (0, 0, 0.05), m["stone_dark"], bevel=0.02)
    b.box("Body", (0.70, 0.70, 2.90), (0, 0, 1.50), m["stone"], bevel=0.04)
    belt(b, m, (0.70, 0.70), 0.14, 0.72)
    b.box("Plate", (0.58, 0.02, 0.50), (0, -0.36, 1.62), m["teal"], bevel=0.01)
    letters(b, "Row", "Б2", 0.40, (0, -0.375, 1.62), m["white"], extrude=0.008, bold=0.012)
    rod(b, "Pipe", (0.42, 0.24, 0.0), (0.42, 0.24, 2.92), 0.045, 0.045, m["rust"])
    for z in (0.9, 2.1):
        b.box("Clip", (0.10, 0.14, 0.05), (0.40, 0.24, z), m["steel_dark"], bevel=0.01)
    b.box("Head", (1.00, 1.00, 0.24), (0, 0, 2.98), m["stone_dark"], bevel=0.03)
    b.box("Shade", (0.64, 0.16, 0.10), (-0.05, -0.56, 2.74), m["steel_dark"], bevel=0.02)
    b.box("Tube", (0.56, 0.10, 0.06), (-0.05, -0.56, 2.67), m["tube"], bevel=0.01)


def panels(b, m, x0, x1, tall, seed, torn=False):
    """Бетонные блоки стены с окрашенным низом."""
    rnd = random.Random(seed)
    count = round((x1 - x0) / 0.66)
    wide = (x1 - x0) / count
    for k in range(count):
        x = x0 + wide * (k + 0.5)
        for row in range(4):
            z = (row + 0.5) * tall / 4
            if torn and row > 2 - k * 3.2 / count:
                continue
            tone = "teal_low" if row == 0 else ("stone" if rnd.random() < 0.7 else "masonry")
            b.box("Block", (wide - 0.02, 0.30 + rnd.uniform(-0.01, 0.01), tall / 4 - 0.02), (x, 0, z), m[tone], bevel=0.015)


def wall(b, m):
    """Стена гаража: пожарный щит, трубы поверху, стрелка «выход»."""
    panels(b, m, -1.32, 1.32, 1.92, 4)
    b.box("Cap", (2.70, 0.42, 0.14), (0, 0, 1.98), m["stone_dark"], bevel=0.02)
    for y, z, r, tone in ((-0.22, 1.74, 0.060, "rust"), (-0.22, 1.56, 0.042, "steel")):
        rod(b, "Pipe", (-1.32, y, z), (1.32, y, z), r, r, m[tone])
    for x in (-0.9, 0.3, 1.1):
        b.box("Clip", (0.06, 0.12, 0.36), (x, -0.20, 1.65), m["steel_dark"], bevel=0.01)
    b.box("Shield", (0.72, 0.10, 0.62), (0.58, -0.20, 1.02), m["plum"], bevel=0.02)
    b.box("Glass", (0.58, 0.02, 0.46), (0.58, -0.26, 1.02), m["carve"], bevel=0.005)
    b.torus("Hose", 0.16, 0.040, (0.50, -0.28, 1.00), m["white"], axis="Y", segments=24, sides=7)
    rod(b, "Axe", (0.78, -0.28, 0.84), (0.78, -0.28, 1.20), 0.016, 0.016, m["wood"])
    b.box("Blade", (0.12, 0.02, 0.09), (0.74, -0.285, 1.17), m["steel"], bevel=0.005)
    b.box("Arrow", (0.56, 0.02, 0.10), (-0.62, -0.165, 1.02), m["hazard"], bevel=0)
    for lean in (0.75, -0.75):
        tip = b.box("Tip", (0.26, 0.02, 0.09), (-0.84, -0.166, 1.02 + math.copysign(0.075, lean)), m["hazard"], bevel=0)
        tip.rotation_euler = (0, -lean, 0)


def wall_low(b, m):
    """Пробитая стена: кто-то в неё уже въехал."""
    panels(b, m, -1.32, 1.32, 1.92, 9, torn=True)
    for x, z in ((-1.10, 1.40), (-0.42, 0.92), (0.26, 0.44)):  # арматура
        for k in range(2):
            rod(b, "Bar", (x + k * 0.16, 0, z), (x + 0.10 + k * 0.22, -0.10 + 0.14 * k, z + 0.34), 0.018, 0.014, m["rust"], 6)
    rubble(b, m, ((0.70, -0.46, 1.3), (1.14, -0.40, 1.0), (0.30, -0.52, 0.8), (1.34, 0.30, 0.9), (0.94, -0.74, 0.7)), 6)


def gate(b, m):
    """Ворота на пандус: рольставни подняты до половины, над ними табло."""
    for x in (-0.98, 0.98):
        b.box("Post", (0.42, 0.50, 2.20), (x, 0, 1.10), m["stone"], bevel=0.03)
        b.box("Stripe", (0.45, 0.53, 0.46), (x, 0, 0.34), m["hazard"], bevel=0.01)
        for k in range(2):
            b.box("Slash", (0.10, 0.55, 0.45), (x - 0.10 + 0.20 * k, 0, 0.34), m["black"], bevel=0).rotation_euler = (0, 0.5, 0)
    b.box("Beam", (2.50, 0.60, 0.46), (0, 0, 2.38), m["stone_dark"], bevel=0.03)
    for k in range(5):
        b.box("Slat", (1.56, 0.07, 0.11), (0, 0.02, 2.10 - k * 0.12), m["steel"], bevel=0.02)
    b.box("Edge", (1.58, 0.10, 0.07), (0, 0.02, 1.52), m["hazard"], bevel=0.01)
    b.box("Board", (1.24, 0.06, 0.34), (0, -0.33, 2.38), m["ash"], bevel=0.02)
    letters(b, "Exit", "ВЫЕЗД", 0.27, (0, -0.37, 2.38), m["exit_lamp"], extrude=0.01, bold=0.008)
    for x in (-0.98, 0.98):
        b.sphere("Beacon", 0.10, (x, -0.06, 2.70), m["red_lamp"])


def lights(b, m, front="headlight", back="red_lamp"):
    for y in (-0.4, 0.4):
        b.box("Light", (0.05, 0.24, 0.14), (1.36, y, 0.56), m[front], bevel=0.02)
        b.box("Tail", (0.05, 0.24, 0.12), (-1.36, y, 0.56), m[back], bevel=0.02)


def sedan(b, m):
    """Обычная машина: пыльная, на крыше забыли кофе, за дворником штраф."""
    car(b, m, m["teal"], m["teal_low"])
    lights(b, m, "white", "plum")
    b.cylinder("Cup", 0.055, 0.16, (0.10, -0.24, 1.21), m["white"], top=0.068, segments=14)
    b.cylinder("Lid", 0.072, 0.03, (0.10, -0.24, 1.30), m["wood_low"], segments=14)
    fine = b.box("Fine", (0.16, 0.14, 0.01), (0.60, -0.16, 0.90), m["hazard"], bevel=0)
    fine.rotation_euler = (0, 0.75, 0.1)


def car_cover(b, m):
    """Машина под чехлом: ткань обтянула крышу и капот, снизу видны колёса, на верёвке бирка проката."""
    for x in (-0.84, 0.84):
        for y in (-0.57, 0.57):
            b.cylinder("Tyre", 0.27, 0.18, (x, y, 0.27), m["tyre"], axis="Y", segments=20, bevel=0.03)
            b.cylinder("Hub", 0.14, 0.2, (x, y, 0.27), m["steel"], axis="Y", segments=10)
    bm = bmesh.new()
    rings = []
    shape = ((0.24, 1.50, 0.76, 0.0), (0.44, 1.44, 0.70, 0.0), (0.72, 1.40, 0.66, 0.0), (0.79, 1.32, 0.61, 0.0), (0.82, 0.86, 0.57, -0.12), (1.12, 0.66, 0.53, -0.12), (1.18, 0.58, 0.46, -0.12))
    for z, wide, deep, back in shape:
        ring = []
        for k in range(96):
            a = math.tau * k / 96
            c, s = math.cos(a), math.sin(a)
            r = (abs(c) ** 7 + abs(s) ** 7) ** (-1 / 7)
            sag = max(0.0, 0.70 - z)
            fold = 1.0 + 0.055 * sag * math.sin(a * 22)
            ring.append(bm.verts.new((c * r * wide * fold + back, s * r * deep * fold, z + 0.07 * sag * math.sin(a * 6 + 1.0))))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for k in range(96):
            n = (k + 1) % 96
            bm.faces.new((low[k], low[n], high[n], high[k]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._object("Cover", bm, m["canvas_tarp"])
    b.box("Hem", (2.84, 1.37, 0.05), (0, 0, 0.60), m["canvas_tarp_low"], bevel=0.02)
    for x in (-0.80, -0.10, 0.60):
        b.box("Rope", (0.05, 1.42, 0.05), (x, 0, 0.62), m["paper"], bevel=0.01)
        b.box("Rope", (0.05, 0.05, 0.40), (x, -0.735, 0.43), m["paper"], bevel=0.01)
    b.box("Tag", (0.22, 0.03, 0.30), (-0.80, -0.79, 0.40), m["hazard"], bevel=0.01)
    b.box("Line", (0.14, 0.01, 0.03), (-0.80, -0.81, 0.42), m["black"], bevel=0)


def van(b, m):
    """Фургон съёмочной группы: сзади открыт, внутри свет и кофры."""
    b.box("Sill", (3.10, 1.30, 0.20), (0, 0, 0.32), m["black"], bevel=0.04)
    b.box("Body", (2.30, 1.36, 1.44), (-0.40, 0, 1.12), m["white"], bevel=0.08)
    b.box("Cab", (0.90, 1.30, 0.72), (1.10, 0, 0.74), m["white"], bevel=0.10)
    nose = b.box("Glass", (0.74, 1.18, 0.62), (0.90, 0, 1.34), m["glass"], bevel=0.10)
    nose.rotation_euler = (0, 0.14, 0)
    b.box("Roof", (2.36, 1.30, 0.08), (-0.36, 0, 1.86), m["white_low"], bevel=0.03)
    b.box("Stripe", (2.32, 1.39, 0.30), (-0.40, 0, 0.86), m["plum"], bevel=0)
    letters(b, "Word", "КИНО", 0.56, (-0.52, -0.70, 1.40), m["navy"], extrude=0.012, bold=0.014)
    for x in (-0.98, 1.02):
        for y in (-0.62, 0.62):
            b.cylinder("Tyre", 0.31, 0.20, (x, y, 0.31), m["tyre"], axis="Y", segments=22, bevel=0.03)
            b.cylinder("Hub", 0.16, 0.22, (x, y, 0.31), m["steel"], axis="Y", segments=12)
    for y in (-0.42, 0.42):
        b.box("Light", (0.05, 0.26, 0.18), (1.56, y, 0.70), m["headlight"], bevel=0.02)
    b.box("Bumper", (0.10, 1.34, 0.16), (1.56, 0, 0.40), m["steel_dark"], bevel=0.03)
    for y in (-0.34, 0.34):  # софиты на крыше
        b.box("Lamp", (0.30, 0.34, 0.26), (0.52, y, 2.06), m["black"], bevel=0.03)
        b.box("Glow", (0.03, 0.28, 0.20), (0.68, y, 2.06), m["sodium"], bevel=0.01)
    b.box("Case", (0.70, 0.50, 0.24), (-0.80, 0.10, 2.02), m["wood_low"], bevel=0.03)
    b.box("Case", (0.50, 0.40, 0.20), (-0.72, 0.06, 2.24), m["navy"], bevel=0.03)


def car_jack(b, m):
    """Машина на кирпичах: колёса уже сняли."""
    b.box("Body", (2.7, 1.2, 0.36), (0, 0, 0.63), m["rust"], bevel=0.1)
    b.box("Sill", (2.6, 1.16, 0.2), (0, 0, 0.42), m["black"], bevel=0.05)
    b.box("Cabin", (1.36, 1.04, 0.4), (-0.12, 0, 0.98), m["ash"], bevel=0.12)
    b.box("Roof", (1.12, 0.98, 0.07), (-0.12, 0, 1.2), m["rust"], bevel=0.03)
    for x in (-0.72, -0.1, 0.5):
        post = b.box("Pillar", (0.07, 1.07, 0.38), (x, 0, 1.0), m["rust"], bevel=0.01)
        post.rotation_euler = (0, 0.32 if x < -0.5 else (-0.36 if x > 0.3 else 0), 0)
    for x in (-0.84, 0.84):
        b.cylinder("Arch", 0.27, 1.24, (x, 0, 0.50), m["ash"], axis="Y", segments=20)
        for y in (-0.46, 0.46):
            for k in range(3):
                b.box("Brick", (0.36, 0.20, 0.11), (x, y, 0.06 + k * 0.12), m["plum" if k % 2 else "orange"], bevel=0.01).rotation_euler = (0, 0, 0.2 * (k - 1))
    b.box("Door", (0.62, 1.23, 0.30), (0.20, 0, 0.64), m["navy"], bevel=0.02)
    hood = b.box("Hood", (0.80, 1.06, 0.05), (0.72, 0, 1.10), m["rust"], bevel=0.02)
    hood.rotation_euler = (0, -0.95, 0)
    b.box("Engine", (0.50, 0.62, 0.20), (0.92, 0, 0.84), m["steel_dark"], bevel=0.04)
    b.cylinder("Wheel", 0.27, 0.18, (0.10, -0.96, 0.09), m["tyre"], segments=22, bevel=0.03)
    b.cylinder("Hub", 0.14, 0.20, (0.10, -0.96, 0.10), m["steel"], segments=12)


def car_flat(b, m):
    """Фанерная машина: спереди нарисована, сзади подпорки и мешок с песком."""
    bm = bmesh.new()
    shape = [(-1.34, 0.26), (1.34, 0.26), (1.38, 0.62), (0.86, 0.76), (0.52, 1.16), (-0.66, 1.16), (-0.96, 0.78), (-1.38, 0.70)]
    front = [bm.verts.new((x, -0.04, z)) for x, z in shape]
    back = [bm.verts.new((x, 0.04, z)) for x, z in shape]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(shape)):
        j = (i + 1) % len(shape)
        bm.faces.new((front[j], front[i], back[i], back[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._object("Side", bm, m["plum"])
    for x0, x1 in ((-0.74, -0.10), (0.0, 0.58)):
        b.box("Pane", (x1 - x0, 0.02, 0.28), ((x0 + x1) / 2, -0.05, 0.94), m["navy"], bevel=0.02)
    for x in (-0.84, 0.84):
        b.cylinder("Wheel", 0.27, 0.05, (x, -0.06, 0.27), m["tyre"], axis="Y", segments=22)
        b.cylinder("Hub", 0.13, 0.07, (x, -0.06, 0.27), m["white_low"], axis="Y", segments=14)
    b.box("Line", (2.4, 0.02, 0.04), (0, -0.05, 0.52), m["white_low"], bevel=0)
    b.box("Lamp", (0.16, 0.02, 0.14), (1.22, -0.05, 0.56), m["hazard"], bevel=0.01)
    for x in (-0.80, 0.70):  # подпорки
        rod(b, "Strut", (x, 0.04, 0.95), (x, 0.74, 0.04), 0.035, 0.035, m["wood"])
        b.box("Foot", (0.10, 0.80, 0.07), (x, 0.40, 0.035), m["wood_low"], bevel=0.01)
        lump(b, "Bag", (x, 0.62, 0.12), (0.22, 0.17, 0.12), m["paper"], 31, 0.10)


def trunk_body(b, m):
    """Машина задом к зрителю: багажник смотрит влево вниз."""
    b.box("Sill", (1.16, 2.5, 0.2), (0, 0, 0.3), m["black"], bevel=0.05)
    b.box("Body", (1.2, 2.6, 0.36), (0, 0, 0.53), m["navy"], bevel=0.1)
    b.box("Cabin", (1.04, 1.24, 0.4), (0, 0.22, 0.88), m["glass"], bevel=0.12)
    b.box("Roof", (0.98, 1.0, 0.07), (0, 0.24, 1.1), m["navy"], bevel=0.03)
    for y in (-0.36, 0.26, 0.82):
        b.box("Pillar", (1.07, 0.07, 0.38), (0, y, 0.9), m["navy"], bevel=0.01)
    for y in (-0.80, 0.80):
        for x in (-0.57, 0.57):
            b.cylinder("Tyre", 0.27, 0.18, (x, y, 0.27), m["tyre"], axis="X", segments=20, bevel=0.03)
            b.cylinder("Hub", 0.14, 0.2, (x, y, 0.27), m["steel"], axis="X", segments=10)
    b.box("Bumper", (1.2, 0.1, 0.14), (0, -1.32, 0.34), m["steel"], bevel=0.03)
    for x in (-0.44, 0.44):
        b.box("Tail", (0.22, 0.05, 0.14), (x, -1.31, 0.56), m["red_lamp"], bevel=0.02)
    b.box("Plate", (0.38, 0.03, 0.14), (0, -1.38, 0.35), m["white"], bevel=0.005)
    letters(b, "Number", "ЭХО 88", 0.10, (0, -1.40, 0.35), m["black"], extrude=0.004)


def trunk(b, m):
    """Багажник закрыт не до конца: из щели торчат пальцы и шнурок."""
    trunk_body(b, m)
    lid = b.box("Lid", (1.10, 0.84, 0.07), (0, -0.90, 0.78), m["navy"], bevel=0.02)
    lid.rotation_euler = (-0.10, 0, 0)
    b.box("Gap", (1.04, 0.05, 0.07), (0, -1.30, 0.70), m["ash"], bevel=0)
    for k in range(4):
        b.box("Finger", (0.055, 0.10, 0.075), (-0.26 + k * 0.072, -1.33, 0.715), m["hazard"], bevel=0.02)
    b.box("Sleeve", (0.18, 0.06, 0.16), (0.24, -1.32, 0.62), m["white"], bevel=0.03)


def trunk_open(b, m):
    """Багажник распахнут: внутри запаска, одеяло и пустой термос."""
    trunk_body(b, m)
    b.box("Hole", (1.00, 0.76, 0.06), (0, -0.90, 0.72), m["ash"], bevel=0.02)
    lid = b.box("Lid", (1.10, 0.07, 0.84), (0, -0.50, 1.12), m["navy"], bevel=0.02)
    lid.rotation_euler = (0.22, 0, 0)
    b.box("Inner", (0.90, 0.02, 0.64), (0, -0.565, 1.10), m["steel_dark"], bevel=0.01).rotation_euler = (0.22, 0, 0)
    b.cylinder("Spare", 0.24, 0.12, (-0.22, -0.92, 0.80), m["tyre"], segments=20, bevel=0.03)
    b.cylinder("Hub", 0.11, 0.14, (-0.22, -0.92, 0.80), m["steel"], segments=12)
    lump(b, "Blanket", (0.26, -0.96, 0.76), (0.22, 0.24, 0.10), m["canvas_mat_red"], 21, 0.2)
    for k in range(4):
        b.box("Rag", (0.09, 0.05, 0.26), (0.14 + k * 0.10, -1.34, 0.62 - 0.02 * (k % 2)), m["canvas_mat_red"], bevel=0.02)


def booth(b, m):
    """Будка сторожа: окно светится, внутри телевизор, на стекле объявление."""
    b.box("Floor", (1.50, 1.20, 0.14), (0, 0, 0.07), m["stone_dark"], bevel=0.02)
    belt(b, m, (1.36, 1.06), 0.14, 0.40, 6)
    b.box("Low", (1.34, 1.04, 0.62), (0, 0, 0.66), m["teal"], bevel=0.02)
    b.box("Room", (1.20, 0.90, 0.86), (0, 0, 1.38), m["ash"], bevel=0)
    b.box("Glow", (1.10, 0.02, 0.66), (0, -0.46, 1.38), m["sodium"], bevel=0)
    b.sphere("Head", 0.15, (-0.18, -0.48, 1.24), m["ash"], scale=(1, 0.2, 1.1))
    b.box("Cap", (0.34, 0.03, 0.09), (-0.20, -0.49, 1.40), m["ash"], bevel=0.02)
    b.box("Body", (0.44, 0.03, 0.18), (-0.18, -0.48, 1.06), m["ash"], bevel=0.04)
    b.box("Set", (0.26, 0.03, 0.20), (0.34, -0.48, 1.16), m["tube"], bevel=0.02)
    for x in (-0.62, 0.0, 0.62):
        b.box("Frame", (0.07, 0.07, 0.94), (x, -0.50, 1.40), m["white_low"], bevel=0.01)
    for y in (0.0, 0.48):
        b.box("Frame", (0.07, 0.07, 0.94), (0.63, y, 1.40), m["white_low"], bevel=0.01)
    b.box("Sill", (1.44, 0.20, 0.07), (0, -0.58, 0.98), m["steel"], bevel=0.01)
    b.box("Roof", (1.66, 1.36, 0.16), (0, 0, 1.94), m["teal_low"], bevel=0.03)
    b.box("Board", (1.16, 0.08, 0.28), (0, -0.60, 2.16), m["hazard"], bevel=0.02)
    letters(b, "Pay", "ОПЛАТА", 0.20, (0, -0.65, 2.16), m["black"], extrude=0.008, bold=0.008)
    b.box("Note", (0.18, 0.01, 0.24), (0.34, -0.50, 1.54), m["white"], bevel=0).rotation_euler = (0, 0.08, 0)


def barrier(b, m):
    """Шлагбаум: опущен поперёк проезда."""
    b.box("Foot", (0.56, 0.50, 0.10), (-1.16, 0, 0.05), m["stone_dark"], bevel=0.02)
    b.box("Case", (0.42, 0.36, 0.92), (-1.16, 0, 0.56), m["hazard"], bevel=0.04)
    b.sphere("Lamp", 0.085, (-1.16, 0, 1.10), m["red_lamp"])
    b.box("Arm", (2.50, 0.08, 0.13), (0.22, -0.14, 0.86), m["white"], bevel=0.02)
    for k in range(5):
        b.box("Stripe", (0.22, 0.10, 0.14), (-0.72 + k * 0.46, -0.14, 0.86), m["plum"], bevel=0.01)
    b.box("Weight", (0.24, 0.16, 0.22), (-1.46, -0.14, 0.86), m["steel_dark"], bevel=0.02)
    rod(b, "Rest", (1.34, -0.14, 0.0), (1.34, -0.14, 0.82), 0.035, 0.035, m["steel"])
    b.cylinder("Plate", 0.20, 0.03, (0.22, -0.20, 0.86), m["plum"], axis="Y", segments=24)
    b.box("Bar", (0.26, 0.02, 0.07), (0.22, -0.225, 0.86), m["white"], bevel=0)


def meter(b, m):
    """Автомат оплаты: «проглотил» бумажку."""
    b.box("Foot", (0.60, 0.50, 0.10), (0, 0, 0.05), m["stone_dark"], bevel=0.02)
    b.box("Body", (0.52, 0.42, 1.30), (0, 0, 0.74), m["navy"], bevel=0.05)
    b.box("Top", (0.58, 0.48, 0.14), (0, 0, 1.44), m["hazard"], bevel=0.04)
    b.box("Face", (0.40, 0.02, 0.84), (0, -0.215, 0.88), m["steel"], bevel=0.01)
    b.box("Screen", (0.30, 0.02, 0.18), (0, -0.23, 1.16), m["exit_lamp"], bevel=0.01)
    for row in range(3):
        for col in range(3):
            b.box("Key", (0.055, 0.02, 0.045), (-0.09 + col * 0.075, -0.23, 0.98 - row * 0.065), m["white"], bevel=0.005)
    b.box("Slot", (0.24, 0.02, 0.04), (0, -0.23, 0.66), m["ash"], bevel=0)
    bill = b.box("Bill", (0.16, 0.14, 0.01), (0, -0.29, 0.63), m["green"], bevel=0)
    bill.rotation_euler = (0.7, 0, 0)


def cart(b, m):
    """Магазинная тележка, в ней коробки с плёнкой и манекен-дублёр ногами вверх."""
    for y in (-0.30, 0.30):
        rod(b, "Rail", (-0.46, y, 0.22), (0.46, y, 0.30), 0.022, 0.022, m["steel"])
        for x in (-0.42, 0.42):
            b.cylinder("Wheel", 0.08, 0.05, (x, y, 0.08), m["tyre"], axis="Y", segments=14)
            rod(b, "Leg", (x, y, 0.12), (x * 0.9, y, 0.50), 0.018, 0.018, m["steel"], 8)
    for z, k in ((0.46, 0.0), (0.62, 0.04), (0.78, 0.08), (0.94, 0.12)):
        for y in (-1, 1):
            rod(b, "Wire", (-0.46 - k, y * (0.28 + k * 0.5), z), (0.46 + k, y * (0.28 + k * 0.5), z), 0.014, 0.014, m["steel"], 6)
        for x in (-1, 1):
            rod(b, "Wire", (x * (0.46 + k), -0.28 - k * 0.5, z), (x * (0.46 + k), 0.28 + k * 0.5, z), 0.014, 0.014, m["steel"], 6)
    for i in range(7):
        x = -0.45 + i * 0.15
        rod(b, "Wire", (x, -0.28, 0.44), (x * 1.2, -0.35, 0.96), 0.011, 0.011, m["steel"], 6)
    rod(b, "Grip", (-0.70, -0.32, 1.02), (-0.70, 0.32, 1.02), 0.032, 0.032, m["plum"])
    b.box("Base", (0.86, 0.54, 0.04), (0, 0, 0.46), m["steel_dark"], bevel=0)
    for k in range(3):
        b.cylinder("Can", 0.21, 0.07, (-0.20, 0.02, 0.53 + k * 0.08), m["white_low" if k % 2 else "hazard"], segments=22, bevel=0.01)
    for x, lean in ((0.14, 0.25), (0.30, -0.18)):  # ноги манекена
        rod(b, "Limb", (x, 0.02, 0.50), (x + lean * 0.5, -0.04, 1.16), 0.075, 0.060, m["paper"])
        rod(b, "Limb", (x + lean * 0.5, -0.04, 1.16), (x + lean * 1.0, -0.20, 1.52), 0.060, 0.045, m["paper"])
        b.box("Shoe", (0.11, 0.24, 0.10), (x + lean, -0.28, 1.56), m["plum"], bevel=0.04)


def work_lamp(b, m):
    """Строительный прожектор на треноге: освещает площадку."""
    for a in (-2.3, -0.8, 1.55):
        rod(b, "Leg", (math.cos(a) * 0.38, math.sin(a) * 0.38, 0.0), (0, 0, 0.90), 0.026, 0.022, m["hazard"], 8)
    rod(b, "Post", (0, 0, 0.60), (0, 0, 1.66), 0.030, 0.030, m["steel"])
    b.box("Arm", (0.92, 0.06, 0.06), (0, 0, 1.66), m["hazard"], bevel=0.01)
    for x in (-0.32, 0.32):
        head = b.box("Head", (0.46, 0.16, 0.36), (x, -0.04, 1.90), m["black"], bevel=0.03)
        head.rotation_euler = (0.25, 0, 0)
        glow = b.box("Glow", (0.38, 0.02, 0.28), (x, -0.13, 1.88), m["tube"], bevel=0.01)
        glow.rotation_euler = (0.25, 0, 0)
    for k in range(6):
        a = k * 0.9
        b.sphere("Cord", 0.035, (0.25 + 0.17 * math.cos(a), -0.30 + 0.12 * math.sin(a), 0.03), m["orange"])


def cones(b, m):
    """Конусы: два стоят, третий сбили."""
    for x, y in ((-0.34, 0.10), (0.30, 0.20)):
        b.box("Base", (0.38, 0.38, 0.05), (x, y, 0.025), m["black"], bevel=0.02)
        b.cylinder("Cone", 0.145, 0.58, (x, y, 0.33), m["orange"], top=0.030, segments=20)
        b.cylinder("Band", 0.108, 0.13, (x, y, 0.36), m["white"], top=0.082, segments=20)
    fallen = b.cylinder("Cone", 0.145, 0.58, (0.06, -0.44, 0.15), m["orange"], top=0.030, segments=20)
    fallen.rotation_euler = (math.pi / 2 + 0.2, 0, 1.0)
    base = b.box("Base", (0.38, 0.38, 0.05), (-0.20, -0.29, 0.19), m["black"], bevel=0.02)
    base.rotation_euler = (math.pi / 2 + 0.2, 0, 1.0)


def fire_barrel(b, m):
    """Бочка, в которой греется съёмочная группа."""
    b.cylinder("Barrel", 0.33, 0.86, (0, 0, 0.43), m["rust"], segments=26, bevel=0.02)
    for z in (0.28, 0.58):
        b.torus("Hoop", 0.335, 0.026, (0, 0, z), m["steel_dark"], segments=30, sides=7)
    for k in range(7):
        a = math.tau * k / 7
        b.box("Hole", (0.07, 0.07, 0.12), (math.cos(a) * 0.32, math.sin(a) * 0.32, 0.43), m["fire"], bevel=0.01).rotation_euler = (0, 0, a)
    b.cylinder("Coals", 0.29, 0.04, (0, 0, 0.86), m["fire"], segments=24)
    rnd = random.Random(7)
    for k in range(6):
        a = math.tau * k / 6
        flame(b, m, (math.cos(a) * 0.15, math.sin(a) * 0.15, 0.84), rnd.uniform(0.11, 0.17))
    flame(b, m, (0, 0, 0.92), 0.19)
    for a, t in ((0.5, 0.5), (2.4, -0.4)):
        rod(b, "Plank", (math.cos(a) * 0.1, math.sin(a) * 0.1, 0.70), (math.cos(a) * 0.38, math.sin(a) * 0.38, 1.22), 0.035, 0.030, m["wood_low"], 6)


def mats(b, m):
    """Маты каскадёров горой: сверху вмятина в форме человека."""
    for k, (w, tone, turn) in enumerate(((1.0, "canvas_mat", 0.0), (0.98, "canvas_mat_red", 0.05), (0.96, "canvas_mat", -0.04))):
        mat = b.box("Mat", (2.10 * w, 1.30 * w, 0.24), (0.02 * k, 0, 0.13 + k * 0.25), m[tone], bevel=0.07)
        mat.rotation_euler = (0, 0, turn)
        for x in (-0.60, 0.60):
            b.box("Strap", (0.09, 1.34 * w, 0.26), (x, 0, 0.13 + k * 0.25), m["white_low"], bevel=0.02).rotation_euler = (0, 0, turn)
    top = 0.765
    b.sphere("Head", 0.16, (-0.62, 0.02, top), m["navy"], scale=(1, 1, 0.14))
    b.sphere("Chest", 0.30, (-0.20, 0.0, top), m["navy"], scale=(1.1, 0.8, 0.08))
    for side in (-1, 1):
        b.sphere("Arm", 0.20, (-0.22, side * 0.38, top), m["navy"], scale=(0.5, 1.25, 0.10)).rotation_euler = (0, 0, side * -0.35)
        b.sphere("Leg", 0.26, (0.36, side * 0.17, top), m["navy"], scale=(1.5, 0.42, 0.10)).rotation_euler = (0, 0, side * 0.25)
    b.box("Cross", (0.34, 0.08, 0.02), (0.86, 0.46, top), m["white"], bevel=0).rotation_euler = (0, 0, 0.8)
    b.box("Cross", (0.34, 0.08, 0.02), (0.86, 0.46, top), m["white"], bevel=0).rotation_euler = (0, 0, -0.8)


def ramp(b, m):
    """Трамплин из фанеры на козлах: для прыжка машины."""
    bm = bmesh.new()
    shape = [(-1.20, 0.0), (1.10, 0.0), (1.10, 0.86)]
    left = [bm.verts.new((x, -0.62, z)) for x, z in shape]
    right = [bm.verts.new((x, 0.62, z)) for x, z in shape]
    bm.faces.new(left)
    bm.faces.new(list(reversed(right)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((left[j], left[i], right[i], right[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._object("Wedge", bm, m["wood_low"])
    lean = math.atan2(0.86, 2.30)
    deck = b.box("Deck", (2.50, 1.40, 0.07), (-0.04, 0, 0.47), m["wood"], bevel=0.01)
    deck.rotation_euler = (0, -lean, 0)
    for k in range(3):
        for side in (-1, 1):
            x = -0.62 + k * 0.56
            bar = b.box("Chevron", (0.11, 0.56, 0.012), (x, side * 0.19, 0.47 + (x + 0.04) * math.tan(lean) + 0.042), m["hazard"], bevel=0)
            bar.rotation_euler = (Euler((0, -lean, 0)).to_matrix() @ Euler((0, 0, side * 0.80)).to_matrix()).to_euler()
            bar["plain"] = True
    for x in (0.0, 0.56, 1.02):
        b.box("Post", (0.08, 0.05, (x + 1.2) * 0.37), (x, -0.645, (x + 1.2) * 0.185), m["wood"], bevel=0.01)
    b.box("Sign", (0.56, 0.03, 0.26), (0.60, -0.68, 0.34), m["white"], bevel=0.01)
    letters(b, "Word", "ПРЫГ", 0.19, (0.60, -0.70, 0.34), m["plum"], extrude=0.006, bold=0.008)


def bay(b, m):
    """Разметка стоянки: три места."""
    for k in range(4):
        b.box("Line", (0.10, 2.30, 0.012), (-2.10 + k * 1.40, 0, 0.006), m["white_low"], bevel=0)["plain"] = True
    b.box("Line", (4.30, 0.10, 0.012), (0, 1.15, 0.010), m["white_low"], bevel=0)["plain"] = True


def arrow(b, m):
    """Стрелка на полу."""
    b.box("Shaft", (1.30, 0.22, 0.012), (-0.20, 0, 0.006), m["white_low"], bevel=0)["plain"] = True
    for side in (-1, 1):
        tip = b.box("Tip", (0.80, 0.20, 0.012), (0.44, side * 0.22, 0.012 + 0.004 * side), m["white_low"], bevel=0)
        tip.rotation_euler = (0, 0, side * -0.70)
        tip["plain"] = True


def runaway(b, m):
    """Машина без водителя: за рулём никого, на капоте камера. В сценках не стоит: она едет (fx/runaway_car.gd)."""
    car(b, m, m["orange"], m["orange"])
    lights(b, m)
    for y in (-0.20, 0.20):
        b.box("Stripe", (2.72, 0.14, 0.02), (0, y, 0.715), m["white"], bevel=0)
        b.box("Stripe", (1.12, 0.14, 0.02), (-0.12, y, 1.14), m["white"], bevel=0)
    b.box("Number", (0.56, 1.22, 0.30), (-0.10, 0, 0.54), m["white"], bevel=0.02)
    letters(b, "No", "13", 0.28, (-0.10, -0.625, 0.54), m["black"], extrude=0.008, bold=0.01)
    b.box("Rig", (0.36, 0.60, 0.05), (0.86, 0, 0.76), m["steel_dark"], bevel=0.01)
    b.box("Camera", (0.34, 0.22, 0.22), (0.84, 0, 0.92), m["black"], bevel=0.03)
    b.cylinder("Lens", 0.08, 0.14, (0.62, 0, 0.92), m["steel_dark"], axis="X", segments=16)
    for x in (0.78, 0.98):
        b.cylinder("Reel", 0.10, 0.05, (x, 0, 1.12), m["steel"], axis="Y", segments=18)
    lump(b, "Dust", (-1.60, 0.1, 0.10), (0.20, 0.30, 0.10), m["white_low"], 3, 0.2)
    for y in (-0.42, 0.42):
        rod(b, "Flag", (-1.24, y, 0.70), (-1.34, y, 1.50), 0.012, 0.010, m["steel"], 6)
        b.box("Cloth", (0.30, 0.02, 0.18), (-1.50, y, 1.40), m["hazard"], bevel=0).rotation_euler = (0, 0.15, 0.1)


ITEMS = [
    pillar, wall, wall_low, gate, sedan, car_cover, van, car_jack, car_flat, trunk, trunk_open, booth, barrier, meter, cart,
    work_lamp, cones, fire_barrel, mats, ramp, tyres, film_camera, bay, arrow, runaway,
]
LOOK = {
    "colors": COLORS,
    "turned": {"film_camera": -0.2, "tyres": 0.2, "cones": -0.3, "fire_barrel": -0.3, "work_lamp": -0.35, "cart": -0.5},
    "sky": ("#565c74", 0.62),
    "suns": [
        ("Lamp", "#ffe2b0", 5.6, (0.8, 0.55, -0.9), 0.15),  # натриевые лампы под потолком
        ("Rim", "#58b0a0", 2.6, (-1.0, -0.9, -0.5), 0.3),  # зелёный отсвет табло «выезд» сзади справа
    ],
}

if __name__ == "__main__":
    run(ITEMS, LOOK)
