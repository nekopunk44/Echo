"""Декорации арены «Боевик»: ночная улица под дождём, на которой снимают погоню. Запуск и ракурс — в set_kit.py."""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
from set_kit import film_camera, letters, lump, run  # noqa: E402

COLORS = {
    "stone": ("#6f7096", 0.9),
    "stone_dark": ("#454568", 0.95),
    "masonry": ("#454a78", 0.9),
    "taxi": ("#f0b429", 0.35),
    "police": ("#3a4a9c", 0.35),
    "white": ("#dcdcf2", 0.4),
    "burnt": ("#3a2f45", 0.9),
    "rust": ("#8a4a3c", 0.9),
    "glass": ("#1a2a55", 0.12, 0.3),
    "tyre": ("#1c1830", 0.8),
    "teal": ("#2a8f98", 0.5),
    "magenta": ("#a8357f", 0.5),
    "green": ("#3c7a5a", 0.7),
    "orange": ("#e8642a", 0.5),
    "bag": ("#2b2745", 0.45),
    "wood": ("#8a5a4a", 0.8),
    "lamp": ("#ffe2a8", 0.4, 0.0, "#ffd890", 7.0),
    "headlight": ("#fff4d0", 0.4, 0.0, "#fff0c0", 5.0),
    "blue_lamp": ("#3a7aff", 0.4, 0.0, "#2a6aff", 9.0),
    "red_lamp": ("#ff3040", 0.4, 0.0, "#ff2035", 7.0),
    "amber": ("#ffa030", 0.4, 0.0, "#ff9420", 7.0),
    "neon_pink": ("#ff2e88", 0.4, 0.0, "#ff2e88", 5.0),
    "neon_cyan": ("#00f0ff", 0.4, 0.0, "#00e8ff", 4.0),
    "fire": ("#ffb347", 0.5, 0.0, "#ff9a30", 7.0),
}


def car(b, m, paint, roof, tilt=0.0):
    """Легковушка вдоль X, носом вправо."""
    b.box("Sill", (2.6, 1.16, 0.2), (0, 0, 0.3), m["black"], bevel=0.05)
    b.box("Body", (2.7, 1.2, 0.36), (0, 0, 0.53), paint, bevel=0.1)
    b.box("Cabin", (1.36, 1.04, 0.4), (-0.12, 0, 0.88), m["glass"], bevel=0.12)
    b.box("Roof", (1.12, 0.98, 0.07), (-0.12, 0, 1.1), roof, bevel=0.03)
    for x in (-0.72, -0.1, 0.5):
        post = b.box("Pillar", (0.07, 1.07, 0.38), (x, 0, 0.9), roof, bevel=0.01)
        post.rotation_euler = (0, 0.32 if x < -0.5 else (-0.36 if x > 0.3 else 0), 0)
    for x in (-0.84, 0.84):
        for y in (-0.57, 0.57):
            b.cylinder("Tyre", 0.27, 0.18, (x, y, 0.27), m["tyre"], axis="Y", segments=20, bevel=0.03)
            b.cylinder("Hub", 0.14, 0.2, (x, y, 0.27), m["stone"], axis="Y", segments=10)
    b.box("BumperF", (0.1, 1.2, 0.14), (1.36, 0, 0.36), m["stone"], bevel=0.03)
    b.box("BumperB", (0.1, 1.2, 0.14), (-1.36, 0, 0.36), m["stone"], bevel=0.03)
    b.box("Line", (2.0, 1.22, 0.03), (0, 0, 0.6), m["black"], bevel=0)
    return tilt


def taxi(b, m):
    car(b, m, m["taxi"], m["taxi"])
    for y in (-0.4, 0.4):
        b.box("Light", (0.05, 0.24, 0.14), (1.36, y, 0.56), m["headlight"], bevel=0.02)
        b.box("Tail", (0.05, 0.24, 0.12), (-1.36, y, 0.56), m["red_lamp"], bevel=0.02)
    for i in range(12):
        b.box("Check", (0.1, 1.23, 0.07), (-1.1 + i * 0.2, 0, 0.5 + (i % 2) * 0.07), m["black"], bevel=0)
    b.box("Sign", (0.66, 0.26, 0.22), (-0.12, 0, 1.25), m["lamp"], bevel=0.04)
    letters(b, "Taxi", "TAXI", 0.2, (-0.12, -0.145, 1.25), m["black"], extrude=0.01)


def police(b, m):
    car(b, m, m["police"], m["white"])
    b.box("Door", (0.9, 1.23, 0.3), (-0.1, 0, 0.54), m["white"], bevel=0.02)
    letters(b, "Name", "ПОЛИЦИЯ", 0.17, (-0.1, -0.63, 0.55), m["police"], extrude=0.01, bold=0.004)
    b.box("Bar", (0.24, 0.9, 0.06), (-0.12, 0, 1.16), m["black"], bevel=0.01)
    b.box("Blue", (0.22, 0.38, 0.15), (-0.12, -0.22, 1.25), m["blue_lamp"], bevel=0.05)
    b.box("Red", (0.22, 0.38, 0.15), (-0.12, 0.22, 1.25), m["red_lamp"], bevel=0.05)
    for y in (-0.4, 0.4):
        b.box("Light", (0.05, 0.24, 0.14), (1.36, y, 0.56), m["headlight"], bevel=0.02)
        b.box("Tail", (0.05, 0.24, 0.12), (-1.36, y, 0.56), m["red_lamp"], bevel=0.02)


def wreck(b, m):
    """Сгоревшая машина: крыша смята, капот поднят, внутри огонь."""
    b.box("Body", (2.6, 1.16, 0.4), (0, 0, 0.42), m["burnt"], bevel=0.07)
    b.box("Frame", (1.3, 1.02, 0.3), (-0.2, 0, 0.74), m["rust"], bevel=0.05)
    b.box("Seat", (0.9, 0.86, 0.2), (-0.2, 0, 0.86), m["black"], bevel=0.05)
    for x in (-0.8, 0.4):
        for y in (-0.48, 0.48):
            b.box("Pillar", (0.06, 0.06, 0.4), (x, y, 1.0), m["burnt"], bevel=0).rotation_euler = (0, 0.2, 0)
    b.box("Roof", (1.2, 1.0, 0.06), (-0.24, 0, 1.16), m["rust"], bevel=0.02).rotation_euler = (0.09, 0.12, 0)
    b.box("Hood", (0.8, 1.06, 0.05), (0.86, 0, 0.95), m["rust"], bevel=0.02).rotation_euler = (0, -0.85, 0)
    for x in (-0.84, 0.84):
        b.cylinder("Rim", 0.2, 0.14, (x, -0.56, 0.2), m["stone_dark"], axis="Y", segments=12)
    rnd = random.Random(3)
    for i in range(7):
        x = 0.62 + rnd.uniform(-0.3, 0.34)
        flame = b.cylinder("Flame", 0.13, rnd.uniform(0.3, 0.62), (x, rnd.uniform(-0.3, 0.3), 0.84), m["fire"], top=0.0, segments=6)
        flame.rotation_euler = (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 0)


def container(b, m):
    paint = m["teal"]
    b.box("Body", (3.4, 1.4, 1.46), (0, 0, 0.8), paint, bevel=0.02)
    b.merged("Ribs", [((0.09, 1.48, 1.3), (-1.5 + i * 0.2, 0, 0.8), 0) for i in range(16)], [paint])
    for z in (0.09, 1.54):
        b.box("Rail", (3.48, 1.5, 0.13), (0, 0, z), m["stone_dark"], bevel=0.02)
    for x in (-1.68, 1.68):
        for y in (-0.7, 0.7):
            b.box("Post", (0.13, 0.13, 1.5), (x, y, 0.8), m["stone_dark"], bevel=0.01)
    for y in (-0.32, 0.32):
        b.box("Lock", (0.05, 0.05, 1.3), (-1.76, y, 0.8), m["stone"], bevel=0)
    b.text("Tag", "ЭХО", 0.82, (0.1, -0.76, 0.8), m["neon_pink"], extrude=0.02, bold=0.012)


def dumpster(b, m):
    b.box("Body", (1.6, 0.86, 0.72), (0, 0, 0.5), m["green"], bevel=0.04)
    b.box("Lip", (1.7, 0.96, 0.1), (0, 0, 0.88), m["green"], bevel=0.02)
    b.box("LidA", (0.8, 0.92, 0.05), (-0.42, 0, 0.96), m["black"], bevel=0.01)
    b.box("LidB", (0.8, 0.92, 0.05), (0.42, 0.32, 1.26), m["black"], bevel=0.01).rotation_euler = (1.05, 0, 0)
    for x in (-0.66, 0.66):
        for y in (-0.36, 0.36):
            b.cylinder("Wheel", 0.09, 0.07, (x, y, 0.09), m["tyre"], axis="Y", segments=10)
    b.sphere("Bag", 0.27, (0.42, -0.12, 0.98), m["bag"], scale=(1.1, 0.9, 0.8))
    b.box("Tape", (1.62, 0.02, 0.09), (0, -0.44, 0.66), m["yellow"], bevel=0)


def hydrant(b, m):
    b.cylinder("Foot", 0.2, 0.08, (0, 0, 0.04), m["orange"], segments=14, bevel=0.01)
    b.cylinder("Post", 0.13, 0.55, (0, 0, 0.32), m["orange"], segments=14)
    b.sphere("Dome", 0.16, (0, 0, 0.62), m["orange"], scale=(1, 1, 0.9))
    b.cylinder("Nut", 0.05, 0.1, (0, 0, 0.79), m["yellow"], segments=6)
    b.cylinder("Side", 0.08, 0.42, (0, 0, 0.42), m["yellow"], axis="X", segments=10)
    b.cylinder("Front", 0.09, 0.2, (0, -0.16, 0.42), m["yellow"], axis="Y", segments=10)


def street_lamp(b, m):
    b.cylinder("Foot", 0.17, 0.24, (0, 0, 0.12), m["iron"], segments=12, bevel=0.02)
    b.cylinder("Post", 0.055, 2.9, (0, 0, 1.5), m["iron"], segments=10)
    b.box("Arm", (0.8, 0.07, 0.07), (0.36, 0, 2.92), m["iron"], bevel=0.01).rotation_euler = (0, -0.12, 0)
    b.box("Head", (0.52, 0.24, 0.1), (0.8, 0, 2.94), m["iron"], bevel=0.03)
    b.box("Glow", (0.42, 0.19, 0.06), (0.8, 0, 2.87), m["lamp"], bevel=0.01)


def traffic_light(b, m):
    b.cylinder("Foot", 0.15, 0.2, (0, 0, 0.1), m["iron"], segments=12)
    b.cylinder("Post", 0.05, 1.7, (0, 0, 0.95), m["iron"], segments=10)
    b.box("Box", (0.36, 0.3, 0.92), (0, 0, 2.1), m["black"], bevel=0.05)
    for i, name in enumerate(("red_lamp", "rust", "green")):
        z = 2.39 - i * 0.29
        b.cylinder("Rim", 0.13, 0.05, (0, -0.16, z), m["iron"], axis="Y", segments=16)
        b.cylinder("Lens", 0.1, 0.05, (0, -0.2, z), m[name], axis="Y", segments=16)
        b.box("Hood", (0.24, 0.16, 0.025), (0, -0.22, z + 0.12), m["black"], bevel=0)


def jersey(b, m):
    bm = bmesh.new()
    shape = [(-0.32, 0), (0.32, 0), (0.32, 0.12), (0.13, 0.34), (0.1, 0.86), (-0.1, 0.86), (-0.13, 0.34), (-0.32, 0.12)]
    left = [bm.verts.new((-1.1, y, z)) for y, z in shape]
    right = [bm.verts.new((1.1, y, z)) for y, z in shape]
    bm.faces.new(left)
    bm.faces.new(list(reversed(right)))
    for i in range(len(shape)):
        j = (i + 1) % len(shape)
        bm.faces.new((left[j], left[i], right[i], right[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._bevel(b._object("Block", bm, m["stone"]), 0.02)
    for i in range(5):
        stripe = b.box("Stripe", (0.2, 0.02, 0.4), (-0.84 + i * 0.42, -0.128, 0.6), m["orange"], bevel=0)
        stripe.rotation_euler = (0.06, 0.45, 0)


def road_block(b, m):
    for x in (-0.8, 0.8):
        for lean in (-0.28, 0.28):
            b.box("Leg", (0.07, 0.06, 1.0), (x, math.sin(lean) * -0.5, 0.48), m["wood"], bevel=0.01).rotation_euler = (lean, 0, 0)
        b.cylinder("Lamp", 0.1, 0.14, (x, 0, 1.08), m["amber"], segments=12, bevel=0.02)
    for z in (0.46, 0.82):
        b.box("Plank", (2.0, 0.07, 0.24), (0, -0.16 if z < 0.6 else -0.07, z), m["white"], bevel=0.01)
        for i in range(5):
            stripe = b.box("Stripe", (0.17, 0.03, 0.25), (-0.8 + i * 0.4, -0.2 if z < 0.6 else -0.11, z), m["orange"], bevel=0)
            stripe.rotation_euler = (0, 0.5, 0)


def phone_booth(b, m):
    b.box("Floor", (1.0, 1.0, 0.12), (0, 0, 0.06), m["stone_dark"], bevel=0.02)
    b.box("Back", (0.92, 0.06, 2.0), (0, 0.44, 1.1), m["magenta"], bevel=0.01)
    b.box("Side", (0.06, 0.92, 2.0), (0.44, 0, 1.1), m["glass"], bevel=0.01)
    for x in (-0.44, 0.44):
        for y in (-0.44, 0.44):
            b.box("Post", (0.09, 0.09, 2.06), (x, y, 1.12), m["magenta"], bevel=0.01)
    b.box("Roof", (1.08, 1.08, 0.3), (0, 0, 2.26), m["magenta"], bevel=0.04)
    b.box("Board", (0.92, 0.04, 0.2), (0, -0.55, 2.26), m["lamp"], bevel=0.01)
    letters(b, "Word", "ТЕЛЕФОН", 0.17, (0, -0.575, 2.26), m["black"], extrude=0.01, bold=0.004)
    b.box("Phone", (0.34, 0.16, 0.5), (0, 0.32, 1.25), m["black"], bevel=0.03)
    b.box("Screen", (0.2, 0.03, 0.1), (0, 0.23, 1.38), m["neon_cyan"], bevel=0)
    b.box("Tube", (0.08, 0.1, 0.32), (-0.11, 0.2, 1.22), m["orange"], bevel=0.02)


def bench(b, m):
    for x in (-0.7, 0.7):
        b.box("Leg", (0.08, 0.5, 0.42), (x, 0, 0.21), m["iron"], bevel=0.02)
        b.box("Rise", (0.08, 0.08, 0.5), (x, 0.24, 0.62), m["iron"], bevel=0.02).rotation_euler = (-0.18, 0, 0)
    for i in range(3):
        b.box("Seat", (1.7, 0.14, 0.06), (0, -0.18 + i * 0.18, 0.45), m["wood"], bevel=0.015)
    for i in range(2):
        b.box("BackRest", (1.7, 0.05, 0.15), (0, 0.26 + i * 0.04, 0.65 + i * 0.2), m["wood"], bevel=0.015)


def tyres(b, m):
    for x, y, n in ((0, 0, 3), (0.62, -0.2, 2), (0.2, -0.6, 1)):
        for i in range(n):
            b.torus("Tyre", 0.22, 0.11, (x + (i % 2) * 0.04, y, 0.11 + i * 0.21), m["tyre"], segments=22, sides=10)
            b.torus("Mark", 0.27, 0.025, (x + (i % 2) * 0.04, y, 0.2 + i * 0.21), m["stone_dark"], segments=22, sides=6)


def trash(b, m):
    for i, (x, y, r) in enumerate(((0, 0, 0.36), (0.5, -0.12, 0.29), (0.2, -0.42, 0.25))):
        lump(b, "Bag%d" % i, (x, y, r * 0.8), (r, r, r * 0.92), m["bag"], 30 + i, 0.12)
        b.cylinder("Knot", 0.05, 0.12, (x, y, r * 1.75), m["bag"], top=0.09, segments=7)
    b.box("Box", (0.4, 0.34, 0.3), (-0.5, -0.2, 0.15), m["wood"], bevel=0.02).rotation_euler = (0, 0, 0.3)


def kiosk(b, m):
    """Видеопрокат: светящаяся вывеска, витрина с кассетами и козырёк."""
    b.box("Floor", (3.1, 2.5, 0.16), (0, 0, 0.08), m["stone_dark"], bevel=0.03)
    b.box("Body", (2.7, 2.0, 2.1), (0, 0.12, 1.2), m["masonry"], bevel=0.03)
    b.box("Base", (2.76, 2.06, 0.4), (0, 0.12, 0.36), m["stone"], bevel=0.02)
    b.box("Window", (1.5, 0.08, 1.0), (-0.45, -0.9, 1.3), m["lamp"], bevel=0.01)
    colors = ["magenta", "teal", "taxi", "orange", "police", "white"]
    rnd = random.Random(9)
    parts = [((0.075, 0.05, 0.24), (-1.1 + i * 0.1, -0.96, z), rnd.randrange(6)) for z in (1.02, 1.36, 1.68) for i in range(14)]
    b.merged("Tapes", parts, [m[c] for c in colors])
    for z in (0.88, 1.22, 1.54):
        b.box("Shelf", (1.5, 0.1, 0.035), (-0.45, -0.95, z), m["black"], bevel=0)
    b.box("Door", (0.66, 0.08, 1.5), (0.86, -0.9, 0.95), m["glass"], bevel=0.02)
    b.box("Handle", (0.04, 0.06, 0.4), (0.64, -0.97, 0.95), m["yellow"], bevel=0)
    for i in range(9):
        b.box("Awning", (0.31, 0.66, 0.05), (-1.24 + i * 0.31, -1.18, 1.98), m["white" if i % 2 else "magenta"], bevel=0).rotation_euler = (0.32, 0, 0)
    b.box("Roof", (2.86, 2.2, 0.16), (0, 0.12, 2.32), m["stone_dark"], bevel=0.03)
    b.box("Board", (2.1, 0.16, 0.72), (0, -0.72, 2.82), m["black"], bevel=0.04)
    for x in (-0.8, 0.8):
        b.box("Prop", (0.07, 0.07, 0.4), (x, -0.66, 2.5), m["iron"], bevel=0)
    b.text("Name", "ВИДЕО", 0.56, (0, -0.82, 2.82), m["neon_pink"], extrude=0.03, bold=0.008)
    for z in (2.49, 3.15):
        b.box("Tube", (2.06, 0.05, 0.045), (0, -0.82, z), m["neon_cyan"], bevel=0)
    b.box("Fan", (0.6, 0.6, 0.34), (0.7, 0.5, 2.56), m["stone"], bevel=0.03)


def zebra(b, m):
    parts = [((0.32, 2.2, 0.02), (-1.5 + i * 0.6, 0, 0.01), 0) for i in range(6)]
    b.merged("Stripes", parts, [m["stone"]])


def manhole(b, m):
    b.cylinder("Rim", 0.5, 0.03, (0, 0, 0.015), m["stone_dark"], segments=28)
    b.cylinder("Lid", 0.42, 0.05, (0, 0, 0.025), m["iron"], segments=28)
    for i in range(5):
        b.box("Slot", (0.5 - abs(i - 2) * 0.1, 0.045, 0.02), (0, -0.22 + i * 0.11, 0.055), m["black"], bevel=0)


ITEMS = [
    taxi, police, wreck, container, dumpster, hydrant, street_lamp, traffic_light, jersey, road_block, phone_booth, bench,
    tyres, trash, kiosk, zebra, manhole, film_camera,
]
LOOK = {
    "colors": COLORS,
    "turned": {"street_lamp": 0.0, "film_camera": -0.2, "hydrant": -0.4, "tyres": 0.2, "trash": 0.2, "traffic_light": -0.5},
    "sky": ("#4a4f92", 0.66),
    "suns": [
        ("Key", "#a9c0ff", 6.5, (0.8, 0.55, -0.9), 0.15),
        ("Rim", "#ff7a3c", 3.5, (-1.0, -0.9, -0.5), 0.3),  # рыжий отсвет города сзади справа
    ],
}

if __name__ == "__main__":
    run(ITEMS, LOOK)
