"""Декорации арены «Боевик», место третье: ночной порт, в котором снимают разборку контрабандистов. Запуск и ракурс — в
set_kit.py. Контейнер — общий с улицей (action_set.py), прутья — с замком (castle_set.py)."""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
from castle_set import rod, rubble  # noqa: E402
from set_kit import V, film_camera, letters, lump, run  # noqa: E402

COLORS = {
    "stone": ("#76839a", 0.9),
    "stone_dark": ("#465068", 0.95),
    "masonry": ("#64708a", 0.9),
    "ash": ("#0e1322", 1.0),
    "white": ("#c4cad4", 0.5),
    "white_low": ("#848d9e", 0.6),
    "hazard": ("#cc9c30", 0.6),
    "orange": ("#c2582e", 0.55),
    "rust": ("#8c4a34", 0.85),
    "rust_low": ("#5e3430", 0.9),
    "teal": ("#2f7480", 0.5),
    "navy": ("#30466e", 0.5),
    "plum": ("#7c3044", 0.5),
    "green": ("#3f6a56", 0.6),
    "steel": ("#8694ac", 0.35, 0.6),
    "steel_dark": ("#48556e", 0.4, 0.6),
    "copper": ("#b07c40", 0.4, 0.5),
    "wood": ("#8a6a54", 0.8),
    "wood_low": ("#5c463e", 0.85),
    "rope": ("#a88c5c", 0.95),
    "canvas_net": ("#3c6a66", 0.95),
    "glass": ("#1b2f4c", 0.12, 0.3),
    "tyre": ("#181a2a", 0.8),
    "fish": ("#8fa6b8", 0.35, 0.3),
    "ice": ("#bcd4e0", 0.3),
    "shark": ("#5f7488", 0.5),
    "shark_low": ("#b6bcc2", 0.6),
    "gum": ("#9c4450", 0.5),
    "water": ("#16485c", 0.15, 0.2, "#12506a", 0.30),
    "foam": ("#a8ccd4", 0.5),
    "lamp": ("#ffdf9c", 0.4, 0.0, "#ffd486", 6.0),
    "cold": ("#dff0ff", 0.4, 0.0, "#cfe8ff", 4.0),
    "red_lamp": ("#ff3040", 0.4, 0.0, "#ff2035", 6.0),
    "green_lamp": ("#46e08a", 0.4, 0.0, "#34d87c", 4.0),
}


def box_ribs(b, m, paint, z, long=3.0, wide=1.3, tall=1.2):
    """Один контейнер длиной вдоль X: рёбра, рама, замки."""
    b.box("Body", (long, wide, tall), (0, 0, z + tall / 2), paint, bevel=0.02)
    count = round(long / 0.2)
    b.merged("Ribs", [((0.09, wide + 0.07, tall - 0.14), (-long / 2 + 0.1 + i * 0.2, 0, z + tall / 2), 0) for i in range(count)], [paint])
    for dz in (0.05, tall - 0.05):
        b.box("Rail", (long + 0.07, wide + 0.09, 0.11), (0, 0, z + dz), m["steel_dark"], bevel=0.02)
    for x in (-long / 2, long / 2):
        for y in (-wide / 2, wide / 2):
            b.box("Post", (0.12, 0.12, tall), (x, y, z + tall / 2), m["steel_dark"], bevel=0.01)
    for y in (-0.30, 0.30):
        b.box("Lock", (0.05, 0.05, tall - 0.2), (long / 2 + 0.05, y, z + tall / 2), m["steel"], bevel=0)


def container(b, m):
    """Контейнер с грузом: «хрупкое» написано вверх ногами."""
    box_ribs(b, m, m["rust"], 0.0)
    b.box("Plate", (1.10, 0.02, 0.36), (-0.30, -0.70, 0.66), m["white"], bevel=0.01)
    word = letters(b, "Word", "ХРУПКОЕ", 0.24, (-0.30, -0.715, 0.66), m["plum"], extrude=0.008, bold=0.008)
    word.rotation_euler = (math.pi / 2, math.pi, 0)


def container_stack(b, m):
    """Два контейнера друг на друге, верхний сдвинут."""
    box_ribs(b, m, m["navy"], 0.0)
    bm_before = {o.name for o in b.scene.objects}
    box_ribs(b, m, m["plum"], 1.22, long=2.8)
    for obj in b.scene.objects:
        if obj.name not in bm_before:
            obj.location.x -= 0.14
    b.box("Mark", (0.66, 0.02, 0.66), (0.60, -0.69, 1.84), m["hazard"], bevel=0.01)
    letters(b, "No", "88", 0.44, (0.60, -0.705, 1.84), m["black"], extrude=0.008, bold=0.012)
    b.sphere("Lamp", 0.07, (1.20, -0.50, 2.50), m["red_lamp"])


def container_open(b, m):
    """Открытый контейнер: внутри съёмочная лампа и ящики с «сокровищами» из фольги."""
    long, wide, tall = 2.4, 1.3, 1.3
    b.box("Floor", (long, wide, 0.10), (0, 0, 0.05), m["steel_dark"], bevel=0.01)
    b.box("Back", (long, 0.08, tall), (0, wide / 2, tall / 2), m["teal"], bevel=0.01)
    b.merged("Ribs", [((0.09, 0.05, tall - 0.14), (-long / 2 + 0.1 + i * 0.2, wide / 2 - 0.06, tall / 2), 0) for i in range(12)], [m["teal"]])
    for x in (-long / 2, long / 2):
        b.box("End", (0.08, wide, tall), (x, 0, tall / 2), m["teal"], bevel=0.01)
    b.box("Roof", (long + 0.06, wide + 0.06, 0.10), (0, 0, tall + 0.03), m["teal"], bevel=0.02)
    for side in (-1, 1):  # распахнутые створки
        door = b.box("Door", (1.10, 0.07, tall - 0.06), (side * 1.56, -wide / 2 - 0.36, tall / 2), m["teal"], bevel=0.01)
        door.rotation_euler = (0, 0, side * -0.80)
    b.box("Dark", (long - 0.14, 0.02, tall - 0.14), (0, wide / 2 - 0.12, tall / 2), m["ash"], bevel=0)
    b.box("Chest", (0.66, 0.46, 0.34), (-0.50, -0.06, 0.28), m["wood"], bevel=0.02)
    lump(b, "Gold", (-0.50, -0.06, 0.46), (0.28, 0.19, 0.13), m["hazard"], 8, 0.22)
    b.box("Crate", (0.50, 0.50, 0.50), (0.56, 0.10, 0.36), m["wood_low"], bevel=0.02)
    b.box("Crate", (0.36, 0.36, 0.32), (0.54, 0.08, 0.77), m["wood"], bevel=0.02)
    b.box("Lamp", (0.34, 0.10, 0.14), (0.0, -0.20, 1.20), m["lamp"], bevel=0.02)


def crane(b, m):
    """Нога портового крана: решётчатая башня, кабина, крюк на тросе."""
    b.box("Foot", (1.30, 1.30, 0.22), (0, 0, 0.11), m["stone_dark"], bevel=0.03)
    for x in (-0.40, 0.40):
        for y in (-0.40, 0.40):
            b.box("Post", (0.12, 0.12, 3.00), (x, y, 1.70), m["hazard"], bevel=0.01)
    for k in range(5):
        z = 0.50 + k * 0.56
        for side in (-1, 1):
            rod(b, "Brace", (-0.40, side * 0.40, z), (0.40, side * 0.40, z + 0.54), 0.030, 0.030, m["hazard"], 6)
            rod(b, "Brace", (side * 0.40, 0.40, z), (side * 0.40, -0.40, z + 0.54), 0.030, 0.030, m["hazard"], 6)
            b.box("Ring", (0.84, 0.06, 0.06), (0, side * 0.40, z), m["hazard"], bevel=0)
            b.box("Ring", (0.06, 0.84, 0.06), (side * 0.40, 0, z), m["hazard"], bevel=0)
    b.box("Deck", (1.24, 1.24, 0.12), (0, 0, 3.22), m["steel_dark"], bevel=0.02)
    b.box("Cab", (0.90, 0.80, 0.70), (0, 0, 3.62), m["hazard"], bevel=0.05)
    b.box("Window", (0.72, 0.03, 0.40), (0, -0.41, 3.68), m["lamp"], bevel=0.02)
    b.box("Man", (0.20, 0.02, 0.28), (0.10, -0.43, 3.62), m["ash"], bevel=0.05)
    b.box("Roof", (1.02, 0.92, 0.08), (0, 0, 4.00), m["steel_dark"], bevel=0.02)
    b.sphere("Beacon", 0.09, (0.30, 0.0, 4.12), m["red_lamp"])
    for k in range(7):  # лесенка
        b.box("Step", (0.30, 0.03, 0.03), (0, -0.47, 0.40 + k * 0.40), m["steel"], bevel=0)


def bollard(b, m):
    """Швартовая тумба с канатом."""
    b.cylinder("Foot", 0.32, 0.10, (0, 0, 0.05), m["steel_dark"], segments=20, bevel=0.02)
    b.cylinder("Post", 0.19, 0.46, (0, 0, 0.30), m["rust"], top=0.16, segments=20)
    b.cylinder("Cap", 0.27, 0.13, (0, 0, 0.56), m["rust"], segments=20, bevel=0.05)
    for k in range(3):
        b.torus("Rope", 0.205, 0.040, (0, 0, 0.18 + k * 0.075), m["rope"], segments=26, sides=8)
    at = V((-0.18, -0.12, 0.16))
    for x, y, z in ((-0.42, -0.26, 0.05), (-0.70, -0.20, 0.04), (-0.86, 0.02, 0.04)):
        rod(b, "Rope", at, (x, y, z), 0.036, 0.036, m["rope"], 8)
        at = V((x, y, z))


def crates(b, m):
    """Ящики под сетью: на верхнем пишут «осторожно, утка»."""
    for x, y, z, s, tone, turn in ((-0.42, 0.06, 0.34, 0.66, "wood", 0.0), (0.34, 0.12, 0.34, 0.66, "wood_low", 0.12), (-0.04, 0.02, 0.94, 0.54, "wood", -0.2), (0.14, -0.60, 0.22, 0.42, "wood_low", 0.4)):
        box = b.box("Crate", (s, s, s), (x, y, z), m[tone], bevel=0.02)
        box.rotation_euler = (0, 0, turn)
        for dz in (-0.40, 0.40):
            b.box("Batten", (s + 0.05, s + 0.05, 0.07), (x, y, z + dz * s), m["wood_low" if tone == "wood" else "wood"], bevel=0.01).rotation_euler = (0, 0, turn)
    b.sphere("Duck", 0.13, (-0.06, 0.0, 1.30), m["hazard"], scale=(1.2, 0.9, 0.8))
    b.sphere("DuckHead", 0.085, (-0.06, -0.12, 1.42), m["hazard"])
    b.box("Beak", (0.07, 0.08, 0.03), (-0.06, -0.22, 1.41), m["orange"], bevel=0.01)


def fish_boxes(b, m):
    """Ящики с рыбой во льду, у одной рыбы очки."""
    for x, y, z, tone in ((-0.36, 0.10, 0.0, "teal"), (0.36, 0.14, 0.0, "navy"), (-0.30, 0.12, 0.30, "navy")):
        b.box("Box", (0.66, 0.50, 0.26), (x, y, z + 0.14), m[tone], bevel=0.03)
        b.box("Ice", (0.58, 0.42, 0.06), (x, y, z + 0.27), m["ice"], bevel=0.02)
    rnd = random.Random(4)
    for x, y, z in ((-0.44, 0.08, 0.64), (-0.26, 0.16, 0.65), (-0.14, 0.04, 0.63), (0.24, 0.12, 0.34), (0.42, 0.20, 0.35), (0.52, 0.06, 0.34)):
        turn = rnd.uniform(1.1, 1.9)
        b.sphere("Fish", 0.16, (x, y, z), m["fish"], scale=(1.25, 0.42, 0.34)).rotation_euler = (0, 0, turn)
        tail = b.cylinder("Tail", 0.085, 0.10, (x - math.cos(turn) * 0.22, y - math.sin(turn) * 0.22, z), m["fish"], top=0.01, segments=4)
        tail.rotation_euler = (math.pi / 2, 0, turn + math.pi / 2)
        b.sphere("Eye", 0.026, (x + math.cos(turn) * 0.13, y + math.sin(turn) * 0.13 - 0.03, z + 0.05), m["white"])
    b.sphere("Fallen", 0.17, (0.10, -0.46, 0.06), m["fish"], scale=(1.3, 0.45, 0.34)).rotation_euler = (0, 0, 0.4)


def barrels(b, m):
    """Бочки с топливом: одна лежит."""
    for x, y, tone in ((-0.34, 0.16, "navy"), (0.32, 0.24, "orange")):
        b.cylinder("Drum", 0.30, 0.86, (x, y, 0.43), m[tone], segments=26, bevel=0.02)
        for z in (0.28, 0.58):
            b.torus("Hoop", 0.305, 0.024, (x, y, z), m["steel_dark"], segments=30, sides=7)
        b.cylinder("Lid", 0.27, 0.03, (x, y, 0.86), m["steel_dark"], segments=26)
        b.cylinder("Plug", 0.05, 0.05, (x + 0.12, y, 0.88), m["hazard"], segments=10)
    way = V((math.cos(-0.55), math.sin(-0.55), 0))  # лежит дном к зрителю: видно, что это бочка
    mid = V((0.04, -0.56, 0.30))
    rod(b, "Fallen", mid - way * 0.43, mid + way * 0.43, 0.30, 0.30, m["rust"], 26)
    for k in (-0.16, 0.16):
        rod(b, "Hoop", mid + way * (k - 0.02), mid + way * (k + 0.02), 0.322, 0.322, m["steel_dark"], 26)
    rod(b, "Lid", mid + way * 0.42, mid + way * 0.45, 0.27, 0.27, m["steel_dark"], 26)


def forklift(b, m):
    """Погрузчик: на вилах диван."""
    b.box("Body", (1.30, 0.80, 0.52), (-0.20, 0, 0.52), m["hazard"], bevel=0.06)
    b.box("Weight", (0.36, 0.82, 0.66), (-0.78, 0, 0.60), m["steel_dark"], bevel=0.08)
    b.box("Seat", (0.34, 0.40, 0.12), (-0.28, 0, 0.84), m["black"], bevel=0.03)
    b.box("SeatBack", (0.10, 0.40, 0.36), (-0.46, 0, 1.04), m["black"], bevel=0.03)
    rod(b, "Wheel", (0.18, 0, 0.80), (0.06, 0, 1.06), 0.022, 0.022, m["black"], 8)
    b.torus("Helm", 0.13, 0.022, (0.04, 0, 1.08), m["black"], segments=20, sides=7)
    for x in (-0.56, 0.34):
        for y in (-0.36, 0.36):
            b.box("Post", (0.05, 0.05, 1.00), (x, y, 1.28), m["steel_dark"], bevel=0.01)
    b.box("Roof", (1.02, 0.84, 0.06), (-0.11, 0, 1.80), m["hazard"], bevel=0.02)
    b.sphere("Beacon", 0.07, (-0.30, 0, 1.90), m["lamp"])
    for x, r in ((-0.62, 0.22), (0.26, 0.25)):
        for y in (-0.42, 0.42):
            b.cylinder("Tyre", r, 0.18, (x, y, r), m["tyre"], axis="Y", segments=20, bevel=0.03)
            b.cylinder("Hub", r * 0.5, 0.20, (x, y, r), m["hazard"], axis="Y", segments=10)
    for y in (-0.24, 0.24):
        b.box("Mast", (0.09, 0.09, 1.66), (0.54, y, 0.92), m["steel_dark"], bevel=0.01)
        b.box("Fork", (0.74, 0.11, 0.05), (0.96, y, 0.40), m["steel"], bevel=0.01)
    b.box("Sofa", (0.62, 1.20, 0.26), (1.00, 0, 0.56), m["plum"], bevel=0.06)
    b.box("SofaBack", (0.20, 1.20, 0.40), (0.76, 0, 0.84), m["plum"], bevel=0.06)
    for y in (-0.56, 0.56):
        b.box("Arm", (0.60, 0.16, 0.26), (1.00, y, 0.76), m["plum"], bevel=0.05)


def hull(b, m, long, wide, tall, tone, z=0.0):
    """Корпус лодки: нос острый, корма срезана."""
    bm = bmesh.new()
    rings = []
    for k, (h, grow) in enumerate(((0.0, 0.52), (0.45, 0.86), (1.0, 1.0))):
        ring = []
        for i in range(21):
            t = i / 20
            x = -long / 2 + long * t
            y = wide / 2 * grow * (1.0 - max(0.0, (t - 0.45) / 0.55) ** 2.2)
            ring.append((x * (0.90 + 0.10 * grow), y, z + tall * h + 0.16 * h * max(0.0, t - 0.5) ** 2))
        ring += [(x, -y, zz) for x, y, zz in reversed(ring[:-1])]
        rings.append([bm.verts.new(q) for q in ring])
    count = len(rings[0])
    for low, high in zip(rings, rings[1:]):
        for i in range(count):
            n = (i + 1) % count
            bm.faces.new((low[i], low[n], high[n], high[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._object("Hull", bm, m[tone])
    return rings


def boat(b, m):
    """Лодка на подпорках: днище залатано, на борту имя."""
    hull(b, m, 2.70, 1.10, 0.56, "teal", 0.34)
    b.box("Inside", (1.50, 0.78, 0.04), (-0.30, 0, 0.92), m["ash"], bevel=0.02)
    for x in (-0.80, -0.24, 0.32):
        b.box("Bench", (0.20, 0.98 - 0.12 * (x > 0), 0.06), (x, 0, 0.95), m["wood"], bevel=0.01)
    b.box("Stripe", (1.76, 1.13, 0.22), (-0.46, 0, 0.77), m["white"], bevel=0.01)
    letters(b, "Name", "МУХА", 0.22, (-0.46, -0.575, 0.77), m["navy"], extrude=0.006, bold=0.006)
    for x in (-0.80, 0.50):
        b.box("Prop", (0.16, 1.00, 0.34), (x, 0, 0.17), m["wood_low"], bevel=0.02)
    b.box("Motor", (0.26, 0.30, 0.34), (-1.40, 0, 1.02), m["steel_dark"], bevel=0.05)
    rod(b, "Shaft", (-1.44, 0, 0.90), (-1.50, 0, 0.30), 0.045, 0.040, m["steel"])
    rod(b, "Oar", (-1.10, 0.20, 1.00), (1.20, -0.10, 1.10), 0.028, 0.028, m["wood"], 8)
    b.box("Blade", (0.36, 0.14, 0.03), (1.30, -0.11, 1.10), m["wood"], bevel=0.01)


def shark(b, m):
    """Механическая акула на тележке: зубы картонные, в боку лючок с шестернями."""
    b.box("Cart", (2.30, 0.84, 0.10), (0, 0, 0.30), m["wood_low"], bevel=0.02)
    for x in (-0.84, 0.84):
        for y in (-0.38, 0.38):
            b.cylinder("Wheel", 0.15, 0.08, (x, y, 0.15), m["tyre"], axis="Y", segments=16)
    for x in (-0.60, 0.40):
        b.box("Cradle", (0.12, 0.70, 0.26), (x, 0, 0.44), m["wood"], bevel=0.02)
    b.sphere("Body", 0.48, (-0.05, 0, 0.96), m["shark"], scale=(2.30, 0.94, 0.92))
    b.sphere("Belly", 0.44, (0.05, 0, 0.84), m["shark_low"], scale=(2.10, 0.92, 0.80))
    b.sphere("Snout", 0.34, (0.92, 0, 1.08), m["shark"], scale=(1.35, 0.95, 0.72))
    b.sphere("Maw", 0.30, (0.86, -0.02, 0.82), m["gum"], scale=(1.10, 0.96, 0.62))
    b.sphere("Jaw", 0.28, (0.80, 0, 0.64), m["shark_low"], scale=(1.25, 1.0, 0.42))
    for row, (z, tip) in enumerate(((0.92, -0.10), (0.70, 0.10))):
        for k in range(7):
            a = -1.25 + k * 0.42
            x, y = 0.86 + 0.36 * math.cos(a), 0.29 * math.sin(a)
            tooth = b.cylinder("Tooth", 0.045, 0.12, (x, y, z), m["white"], top=0.0, segments=4)
            tooth.rotation_euler = (math.pi if tip < 0 else 0, 0, a)
    for side in (-1, 1):
        b.sphere("Eye", 0.075, (0.90, side * 0.28, 1.18), m["white"])
        b.sphere("Pupil", 0.040, (0.94, side * 0.335, 1.18), m["black"])
        fin = b.cylinder("Fin", 0.26, 0.56, (0.10, side * 0.56, 0.74), m["shark"], top=0.02, segments=4)
        fin.rotation_euler = (side * 2.0, 0.4, 0)
        fin.scale = (1, 0.24, 1)
    top = b.cylinder("Dorsal", 0.34, 0.60, (-0.10, 0, 1.62), m["shark"], top=0.03, segments=4)
    top.scale = (1, 0.20, 1)
    top.rotation_euler = (0, -0.32, 0)
    for lean in (0.75, -0.65):
        tail = b.cylinder("Tail", 0.20, 0.62, (-1.34, 0, 1.00 + math.copysign(0.26, lean)), m["shark"], top=0.02, segments=4)
        tail.scale = (1, 0.24, 1)
        tail.rotation_euler = (0, -lean if lean > 0 else math.pi - lean, 0)
    b.box("Hatch", (0.46, 0.04, 0.34), (-0.36, -0.445, 0.98), m["ash"], bevel=0.02)
    for x, z, r in ((-0.44, 1.02, 0.11), (-0.26, 0.92, 0.08)):
        b.cylinder("Gear", r, 0.05, (x, -0.47, z), m["copper"], axis="Y", segments=10)
    b.box("Tag", (0.20, 0.02, 0.26), (-0.80, -0.44, 0.72), m["hazard"], bevel=0.01)


def anchor(b, m):
    """Якорь прислонён к ящику, на нём ракушки."""
    rod(b, "Shank", (0, 0.10, 0.16), (0, 0.34, 1.50), 0.065, 0.055, m["steel_dark"])
    rod(b, "Stock", (-0.44, 0.30, 1.28), (0.44, 0.30, 1.28), 0.045, 0.045, m["wood"])
    b.torus("Ring", 0.12, 0.028, (0, 0.37, 1.62), m["steel_dark"], axis="Y", segments=20, sides=8)
    spots = [V((math.sin(a) * 0.56, 0.08, 0.62 - math.cos(a) * 0.52)) for a in [-1.15 + 2.30 * k / 8 for k in range(9)]]
    for one, two in zip(spots, spots[1:]):
        rod(b, "Arm", one, two, 0.070, 0.070, m["steel_dark"])
    for side in (-1, 1):
        fluke = b.cylinder("Fluke", 0.19, 0.24, (side * 0.56, 0.06, 0.46), m["steel_dark"], top=0.0, segments=3)
        fluke.rotation_euler = (0, side * 0.5, math.pi / 2)
        fluke.scale = (1, 0.5, 1)
    for x, z in ((0.10, 0.12), (-0.24, 0.20), (0.34, 0.30)):
        b.sphere("Shell", 0.050, (x, -0.01, z), m["white_low"], scale=(1, 0.5, 1))
    at = V((0.0, 0.34, 1.60))
    for x, y, z in ((0.30, 0.20, 0.90), (0.46, 0.0, 0.06), (0.74, -0.16, 0.05), (0.60, -0.40, 0.05), (0.28, -0.36, 0.05)):
        rod(b, "Chain", at, (x, y, z), 0.040, 0.040, m["rust"], 6)
        at = V((x, y, z))


def nets(b, m):
    """Сети сохнут на козлах, в них запутались поплавки и ботинок."""
    for x in (-0.94, 0.94):
        for y in (-0.34, 0.34):
            rod(b, "Leg", (x, y, 0.0), (x * 0.98, 0, 1.34), 0.045, 0.038, m["wood_low"], 8)
    rod(b, "Beam", (-1.12, 0, 1.34), (1.12, 0, 1.34), 0.050, 0.050, m["wood"])
    for side in (-1, 1):
        for k in range(15):
            x = -0.90 + k * 0.128
            sag = 0.10 * math.sin(k * 0.9)
            rod(b, "Net", (x, side * 0.03, 1.38), (x + 0.05, side * (0.32 + sag * 0.3), 0.34 + sag), 0.014, 0.014, m["canvas_net"], 5)
        for row in range(6):
            t = (row + 1) / 7
            rod(b, "Net", (-0.90, side * (0.03 + 0.28 * t), 1.38 - 0.96 * t), (0.92, side * (0.03 + 0.28 * t), 1.38 - 0.98 * t), 0.014, 0.014, m["canvas_net"], 5)
    for x, z, tone in ((-0.66, 0.70, "orange"), (-0.16, 0.42, "white"), (0.34, 0.86, "orange"), (0.72, 0.46, "orange")):
        b.sphere("Float", 0.085, (x, -0.27, z), m[tone])
    b.box("Shoe", (0.13, 0.28, 0.12), (0.08, -0.32, 0.70), m["plum"], bevel=0.04).rotation_euler = (0.9, 0, 0)


def port_lamp(b, m):
    """Мачта с прожекторами."""
    b.cylinder("Foot", 0.24, 0.24, (0, 0, 0.12), m["stone_dark"], segments=12, bevel=0.03)
    rod(b, "Mast", (0, 0, 0.2), (0, 0, 2.86), 0.070, 0.050, m["steel_dark"])
    b.box("Arm", (0.94, 0.08, 0.08), (0, 0, 2.84), m["steel_dark"], bevel=0.01)
    for x in (-0.34, 0.34):
        head = b.box("Head", (0.40, 0.18, 0.32), (x, -0.06, 3.02), m["black"], bevel=0.04)
        head.rotation_euler = (0.55, 0, 0)
        glow = b.box("Glow", (0.32, 0.02, 0.24), (x, -0.15, 2.97), m["cold"], bevel=0.01)
        glow.rotation_euler = (0.55, 0, 0)
    b.torus("Ring", 0.20, 0.060, (0, -0.13, 1.10), m["orange"], axis="Y", segments=26, sides=9)  # спасательный круг
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        b.box("Band", (0.13, 0.14, 0.09), (math.cos(a) * 0.20, -0.13, 1.10 + math.sin(a) * 0.20), m["white"], bevel=0.02).rotation_euler = (0, -a, 0)


def pallets(b, m):
    """Поддоны горкой, сверху чайка."""
    for k in range(4):
        z = k * 0.17
        turn = (0.0, 0.10, -0.06, 0.16)[k]
        for i in range(5):
            x = -0.50 + i * 0.25
            slat = b.box("Slat", (0.18, 1.06, 0.035), (x * math.cos(turn), x * math.sin(turn), z + 0.145), m["wood" if (i + k) % 3 else "wood_low"], bevel=0.005)
            slat.rotation_euler = (0, 0, turn)
        for y in (-0.44, 0.0, 0.44):
            bar = b.box("Bar", (1.16, 0.10, 0.10), (-y * math.sin(turn), y * math.cos(turn), z + 0.07), m["wood_low"], bevel=0.005)
            bar.rotation_euler = (0, 0, turn)
    top = 0.70
    for y in (-0.05, 0.05):
        rod(b, "Leg", (0.04, y, top), (0.04, y, top + 0.14), 0.016, 0.016, m["orange"], 6)
    b.sphere("Gull", 0.17, (0.06, 0, top + 0.26), m["white"], scale=(1.45, 0.80, 0.80))
    for side in (-1, 1):
        b.sphere("Wing", 0.15, (0.12, side * 0.11, top + 0.29), m["white_low"], scale=(1.6, 0.35, 0.60))
    rod(b, "Neck", (-0.12, 0, top + 0.28), (-0.20, 0, top + 0.46), 0.075, 0.065, m["white"])
    b.sphere("GullHead", 0.095, (-0.22, 0, top + 0.50), m["white"])
    beak = b.cylinder("Beak", 0.036, 0.17, (-0.37, 0, top + 0.48), m["hazard"], top=0.006, segments=8)
    beak.rotation_euler = (0, -math.pi / 2 - 0.1, 0)
    for side in (-1, 1):
        b.sphere("Eye", 0.022, (-0.26, side * 0.080, top + 0.53), m["black"])


def basin(b, m):
    """Колодец с водой у причала: бортик, скобы, чёрная вода."""
    for side in (-1, 1):
        b.box("Kerb", (1.84, 0.26, 0.30), (0, side * 0.79, 0.15), m["stone"], bevel=0.04)
        b.box("Kerb", (0.26, 1.34, 0.29), (side * 0.79, 0, 0.145), m["stone"], bevel=0.04)
    for k in range(6):
        b.box("Slash", (0.14, 0.02, 0.24), (-0.76 + k * 0.30, -0.925, 0.15), m["hazard"], bevel=0).rotation_euler = (0, 0.4, 0)
    b.box("Water", (1.36, 1.36, 0.04), (0, 0, 0.13), m["water"], bevel=0)
    for y in (-0.20, 0.20):
        rod(b, "Rail", (0.72, y, 0.20), (0.72, y, 0.72), 0.030, 0.030, m["steel"], 8)
        rod(b, "Rail", (0.72, y, 0.72), (0.98, y, 0.66), 0.030, 0.030, m["steel"], 8)
        rod(b, "Rail", (0.98, y, 0.66), (0.98, y, 0.0), 0.030, 0.030, m["steel"], 8)


def hatch(b, m):
    """В воде кто-то есть: торчит макушка медного шлема, идут пузыри."""
    basin(b, m)
    b.sphere("Helmet", 0.28, (-0.06, -0.06, 0.12), m["copper"], scale=(1, 1, 0.9))
    b.cylinder("Pane", 0.11, 0.05, (-0.06, -0.32, 0.20), m["lamp"], axis="Y", segments=18)
    b.torus("Rim", 0.12, 0.026, (-0.06, -0.33, 0.20), m["copper"], axis="Y", segments=20, sides=7)
    b.cylinder("Valve", 0.05, 0.10, (-0.06, -0.06, 0.40), m["steel"], segments=10)
    b.torus("Wave", 0.36, 0.020, (-0.06, -0.06, 0.155), m["foam"], segments=30, sides=6)
    for x, y, r in ((0.30, -0.34, 0.050), (0.42, -0.20, 0.032), (-0.46, 0.26, 0.040), (0.24, 0.36, 0.036), (-0.44, -0.40, 0.030)):
        b.sphere("Bubble", r, (x, y, 0.16), m["foam"])


def hatch_open(b, m):
    """Вылез: на воде круги, на бортике мокрые следы и водоросль."""
    basin(b, m)
    for r in (0.22, 0.44):
        b.torus("Wave", r, 0.018, (-0.06, -0.06, 0.155), m["foam"], segments=32, sides=6)
    for x, y in ((-0.30, -0.80), (-0.10, -0.88)):
        b.sphere("Print", 0.09, (x, y, 0.302), m["water"], scale=(0.7, 1.2, 0.08))
    for k in range(4):
        rod(b, "Weed", (0.30 + k * 0.07, -0.70, 0.31), (0.34 + k * 0.09, -0.95, 0.10 + 0.03 * k), 0.022, 0.012, m["green"], 6)


def quay(b, m):
    """Стенка причала: плиты, покрышки вместо отбойников, цепь."""
    rnd = random.Random(12)
    for k in range(4):
        x = -0.99 + k * 0.66
        for row in range(3):
            b.box("Block", (0.64, 0.36 + rnd.uniform(-0.01, 0.01), 0.34), (x, 0, 0.18 + row * 0.36), m["stone" if rnd.random() < 0.6 else "masonry"], bevel=0.02)
    b.box("Cap", (2.72, 0.50, 0.14), (0, 0, 1.15), m["stone_dark"], bevel=0.02)
    for k in range(5):
        b.box("Slash", (0.20, 0.53, 0.15), (-1.08 + k * 0.54, 0, 1.155), m["hazard"], bevel=0.005)
    for x in (-0.70, 0.62):
        b.torus("Tyre", 0.25, 0.095, (x, -0.28, 0.58), m["tyre"], axis="Y", segments=28, sides=10)
        rod(b, "Rope", (x, -0.26, 0.82), (x, -0.22, 1.20), 0.022, 0.022, m["rope"], 6)
    for k in range(9):
        x = -0.40 + k * 0.10
        b.torus("Link", 0.050, 0.016, (x, -0.24, 0.94 - 0.10 * math.sin(k / 8 * math.pi)), m["steel"], axis="Y" if k % 2 else "Z", segments=14, sides=6)


def quay_low(b, m):
    """Разбитый край причала."""
    rnd = random.Random(13)
    for k in range(4):
        x = -0.99 + k * 0.66
        for row in range(3 - k if k < 3 else 0):
            b.box("Block", (0.64, 0.36 + rnd.uniform(-0.01, 0.01), 0.34), (x, 0, 0.18 + row * 0.36), m["stone" if rnd.random() < 0.6 else "masonry"], bevel=0.02)
    for x, z in ((-0.90, 1.04), (-0.26, 0.68), (0.38, 0.32)):
        rod(b, "Bar", (x, 0, z), (x + 0.14, -0.08, z + 0.32), 0.018, 0.014, m["rust"], 6)
    rubble(b, m, ((0.84, -0.10, 1.4), (1.20, 0.12, 1.0), (0.62, -0.46, 0.9), (1.06, -0.42, 0.8)), 7)


def customs(b, m):
    """Будка таможни: окошко, штамп, спящий таможенник."""
    b.box("Floor", (1.60, 1.24, 0.14), (0, 0, 0.07), m["stone_dark"], bevel=0.02)
    b.merged("Planks", [((0.20, 1.10, 1.76), (-0.60 + i * 0.20, 0, 1.02), 0) for i in range(7)], [m["green"]])
    b.box("Window", (0.80, 0.03, 0.56), (-0.14, -0.565, 1.24), m["lamp"], bevel=0.01)
    b.sphere("Head", 0.15, (-0.20, -0.585, 1.08), m["ash"], scale=(1.1, 0.1, 0.85))
    b.box("Cap", (0.34, 0.02, 0.08), (-0.20, -0.59, 1.20), m["ash"], bevel=0.02)
    b.box("Arms", (0.56, 0.02, 0.10), (-0.16, -0.59, 1.00), m["ash"], bevel=0.02)
    b.box("Sill", (0.96, 0.22, 0.07), (-0.14, -0.64, 0.92), m["wood"], bevel=0.01)
    for x in (-0.56, 0.28):
        b.box("Frame", (0.07, 0.07, 0.66), (x, -0.58, 1.24), m["white_low"], bevel=0.01)
    b.box("Roof", (1.80, 1.46, 0.14), (0, 0, 2.00), m["steel_dark"], bevel=0.03)
    b.box("Board", (1.30, 0.08, 0.32), (0, -0.66, 2.20), m["plum"], bevel=0.02)
    letters(b, "Word", "ТАМОЖНЯ", 0.21, (0, -0.71, 2.20), m["white"], extrude=0.008, bold=0.008)
    b.box("Door", (0.04, 0.60, 1.44), (0.715, 0.10, 0.86), m["wood_low"], bevel=0.01)
    b.sphere("Knob", 0.035, (0.75, -0.12, 0.86), m["copper"])
    b.cylinder("Stamp", 0.06, 0.12, (0.20, -0.66, 1.00), m["wood_low"], segments=12)


def rain_rig(b, m):
    """Дождевая установка: труба с лейками на стойках, шланг, бак «Дождь»."""
    for x in (-0.94, 0.94):
        rod(b, "Post", (x, 0, 0.0), (x, 0, 2.30), 0.045, 0.045, m["steel"])
        for y in (-0.30, 0.30):
            rod(b, "Leg", (x, y, 0.0), (x, 0, 0.60), 0.030, 0.030, m["steel_dark"], 8)
    rod(b, "Pipe", (-1.06, 0, 2.30), (1.06, 0, 2.30), 0.060, 0.060, m["copper"])
    for k in range(5):
        x = -0.80 + k * 0.40
        rod(b, "Neck", (x, 0, 2.28), (x, -0.06, 2.12), 0.025, 0.025, m["steel"], 8)
        b.cylinder("Rose", 0.05, 0.10, (x, -0.07, 2.08), m["steel"], top=0.10, segments=14).rotation_euler = (math.pi, 0, 0)
        for j in range(3):  # капли
            b.sphere("Drop", 0.022, (x - 0.03 * j, -0.10, 1.90 - j * 0.26 - 0.05 * (k % 2)), m["ice"], scale=(0.7, 0.7, 2.6))
    b.cylinder("Tank", 0.30, 0.84, (0.40, 0.36, 0.44), m["navy"], segments=24, bevel=0.03)
    b.box("Label", (0.44, 0.02, 0.24), (0.40, 0.052, 0.50), m["white"], bevel=0.01)
    letters(b, "Word", "ДОЖДЬ", 0.13, (0.40, 0.036, 0.50), m["navy"], extrude=0.005, bold=0.005)
    at = V((0.40, 0.36, 0.86))
    for x, y, z in ((0.60, 0.30, 1.20), (0.94, 0.08, 1.60), (1.02, 0.0, 2.28)):
        rod(b, "Hose", at, (x, y, z), 0.034, 0.034, m["black"], 8)
        at = V((x, y, z))


def rope_coil(b, m):
    """Бухта каната и чайник на ней."""
    for k in range(5):
        b.torus("Coil", 0.34 - 0.02 * (k % 2), 0.055, (0, 0, 0.06 + k * 0.085), m["rope"], segments=30, sides=8)
    b.sphere("Kettle", 0.15, (0.0, 0.0, 0.56), m["plum"], scale=(1, 1, 0.8))
    rod(b, "Spout", (-0.12, -0.04, 0.56), (-0.27, -0.08, 0.68), 0.032, 0.022, m["plum"], 8)
    b.sphere("Knob", 0.030, (0, 0, 0.69), m["black"])


def rails(b, m):
    """Рельсы крана в полу."""
    for y in (-0.42, 0.42):
        for dy in (-0.045, 0.045):
            b.box("Rail", (3.60, 0.035, 0.012), (0, y + dy, 0.006), m["steel"], bevel=0)["plain"] = True
        b.box("Groove", (3.60, 0.05, 0.010), (0, y, 0.004), m["ash"], bevel=0)["plain"] = True


def cargo(b, m):
    """Груз на стропах: его роняет кран (fx/falling_cargo.gd), в сценках не стоит."""
    box_ribs(b, m, m["orange"], 0.0, long=2.2, wide=1.3, tall=1.2)
    b.box("Plate", (0.90, 0.02, 0.50), (0, -0.70, 0.62), m["white"], bevel=0.01)
    letters(b, "Word", "УПС", 0.38, (0, -0.715, 0.62), m["black"], extrude=0.008, bold=0.012)
    for x in (-1.0, 1.0):
        for y in (-0.55, 0.55):
            rod(b, "Sling", (x, y, 1.20), (0, 0, 2.00), 0.026, 0.026, m["rope"], 7)
    b.box("Hook", (0.20, 0.14, 0.24), (0, 0, 2.10), m["hazard"], bevel=0.04)


ITEMS = [
    container, container_stack, container_open, crane, bollard, crates, fish_boxes, barrels, forklift, boat, shark, anchor, nets,
    port_lamp, pallets, hatch, hatch_open, quay, quay_low, customs, rain_rig, rope_coil, film_camera, rails, cargo,
]
LOOK = {
    "colors": COLORS,
    "turned": {"film_camera": -0.2, "bollard": -0.3, "anchor": -0.4, "rope_coil": -0.3, "barrels": -0.3, "fish_boxes": -0.5, "crates": -0.6, "pallets": -0.5, "port_lamp": -0.35},
    "sky": ("#3f527e", 0.66),
    "suns": [
        ("Moon", "#b6d2ff", 5.6, (0.8, 0.55, -0.9), 0.15),
        ("Rim", "#ff9a52", 2.8, (-1.0, -0.9, -0.5), 0.3),  # огни города за водой, сзади справа
    ],
}

if __name__ == "__main__":
    run(ITEMS, LOOK)
