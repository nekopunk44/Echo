"""Общее для нарисованных комнат экрана выбора (room_guard.py, room_projectionist.py): краски, тушь и вещи,
которые нужны обеим. Точёные детали и тушь — из projector.py, оси и инструменты — из kit.py.
"""

import math

import bmesh
import kit
import mathutils
import projector
from projector import lathe, rbox, tube

V = mathutils.Vector


def paints(**extra):
    """Краски проектора и свои: имя без «Print» -> цвет или (цвет, блеск)."""
    out = projector.paints()
    for key, spec in extra.items():
        color, shine = spec if isinstance(spec, tuple) else (spec, 0.0)
        name = "Print" + "".join(word.capitalize() for word in key.split("_"))
        out[key] = kit.material(name, color, 0.6, shine)
    return out


def inked(b, before, mats, width=0.012):
    """Обвести тушью всё, что появилось в сцене после снимка before."""
    projector.ink([obj for obj in b.coll.objects if obj not in before], mats["ink"], width)


def turned(b, name, loc, yaw=0.0, parent=None, pitch=0.0, roll=0.0):
    spot = b.empty(name, loc, parent)
    spot.rotation_euler = (pitch, roll, yaw)
    return spot


def plate(b, name, outline, depth, loc, mat, parent=None, facing="-Y"):
    """Плоская фигура на стене: outline — (вправо, вверх), depth — толщина."""
    obj = b.prism(name, outline, depth, loc, mat, parent)
    obj.rotation_euler = (math.pi / 2, 0, 0) if facing == "-Y" else (math.pi / 2, 0, math.pi / 2) if facing == "+X" else (0, 0, 0)
    return obj


def star(points, far, near):
    return [(math.cos(math.pi / 2 + k * math.pi / points) * (near if k % 2 else far), math.sin(math.pi / 2 + k * math.pi / points) * (near if k % 2 else far)) for k in range(points * 2)]


def pages(b, name, rows, mats, parent=None):
    """Стопка книг или бумаг: rows — (ширина, глубина, толщина, краска, поворот) снизу вверх."""
    z = 0.0
    for n, (wide, deep, thick, tone, turn) in enumerate(rows):
        book = rbox(b, "%s%d" % (name, n), (wide, deep, thick), (0, 0, z + thick / 2), mats[tone], parent, r=0.008)
        book.rotation_euler = (0, 0, turn)
        z += thick
    return z


def rug(b, name, center, size, mats, tones, fringe="cream"):
    """Ковёр с каймами: вложенные прямоугольники, ромбы посередине, бахрома."""
    x, y = center
    wide, deep = size
    z = 0.064
    b.box(name + "Base", (wide, deep, 0.018), (x, y, z), mats[tones[0]], bevel=0.0)
    for n, (k, tone) in enumerate(((0.90, tones[1]), (0.82, tones[2]), (0.76, tones[0]))):
        inset = min(wide, deep) * (1 - k)
        b.box("%sNoInk%d" % (name, n), (wide - inset, deep - inset, 0.018), (x, y, z + 0.0030 * (n + 1)), mats[tone], bevel=0.0)
    for n, k in enumerate((-0.62, 0.0, 0.62)):
        for size_k, tone, lift in ((0.25, tones[1], 0.0), (0.17, tones[2], 0.002), (0.09, tones[1], 0.004)):
            r = deep * size_k
            along = (wide / 2 - deep * 0.30) * k
            b.prism("%sNoInkRhomb%d" % (name, n), [(r * 1.15, 0), (0, r), (-r * 1.15, 0), (0, -r)], 0.003, (x + along, y, z + 0.018 + lift), mats[tone])
    threads = []
    for side in (-1, 1):
        count = int(deep / 0.055)
        for i in range(count):
            threads.append(((0.075, 0.016, 0.010), (x + side * (wide / 2 + 0.034), y - deep / 2 + (i + 0.5) * deep / count, z), 0))
    b.merged(name + "NoInkFringe", threads, [mats[fringe]])


def round_rug(b, name, center, radius, mats, tones, ticks="cream"):
    """Круглый ковёр-циферблат."""
    x, y = center
    for n, (k, tone) in enumerate(((1.0, tones[0]), (0.92, tones[1]), (0.88, tones[0]), (0.58, tones[2]), (0.54, tones[0]))):
        b.cylinder(name + ("" if n == 0 else "NoInk%d" % n), radius * k, 0.018, (x, y, 0.066 + n * 0.0022), mats[tone], segments=72)
    marks = []
    for k in range(12):
        a = k * math.pi / 6
        big = k % 3 == 0
        marks.append(((radius * (0.20 if big else 0.13), 0.050 if big else 0.026, 0.006), (x + math.cos(a) * radius * 0.73, y + math.sin(a) * radius * 0.73, 0.084), 0, a))
    b.merged(name + "NoInkMarks", marks, [mats[ticks]])


def cat(b, center, yaw, mats, fur="rubber", eye="mustard"):
    """Кот спит калачиком: спина горой, хвост вокруг, одно ухо сторожит."""
    c = turned(b, "Cat", center, yaw)
    b.sphere("CatBody", 0.20, (0, 0, 0.105), mats[fur], c, scale=(1.30, 0.98, 0.62))
    b.sphere("CatHip", 0.15, (-0.12, -0.03, 0.115), mats[fur], c, scale=(1.0, 1.05, 0.78))
    b.sphere("CatHead", 0.105, (0.185, -0.105, 0.120), mats[fur], c, scale=(1.0, 0.95, 0.85))
    for dx, dy in ((0.150, -0.165), (0.250, -0.090)):
        ear = b.cylinder("CatEar", 0.040, 0.085, (dx, dy, 0.215), mats[fur], c, top=0.002, segments=8)
        ear.rotation_euler = (0.12, 0.10, 0)
    tail = [(-0.26, 0.02, 0.07), (-0.27, -0.13, 0.06), (-0.12, -0.235, 0.05), (0.06, -0.245, 0.05), (0.13, -0.215, 0.055)]
    tube(b, "CatTail", tail, 0.036, mats[fur], c)
    b.sphere("CatTip", 0.040, (0.135, -0.213, 0.056), mats["cream"], c)
    for dx, dy in ((0.232, -0.190), (0.274, -0.150)):  # глаз — щёлочка
        b.box("CatEyeNoInk", (0.030, 0.008, 0.008), (dx, dy, 0.128), mats[eye], c, bevel=0.0).rotation_euler = (0, 0.1, 0.78)
    b.sphere("CatNoseNoInk", 0.013, (0.268, -0.178, 0.108), mats["pink"], c)
    return c


def mug(b, loc, mats, tone="red", parent=None, turn=0.0):
    m = turned(b, "Mug", loc, turn, parent)
    lathe(b, "MugBody", [(0.046, 0.0), (0.052, 0.008), (0.054, 0.105), (0.046, 0.105), (0.044, 0.085)], (0, 0, 0), mats[tone], m, sides=28)
    b.cylinder("TeaNoInk", 0.044, 0.004, (0, 0, 0.092), mats["wood_low"], m, segments=24)
    b.torus("MugHandle", 0.030, 0.009, (0.066, 0, 0.055), mats[tone], m, axis="Y", segments=18, sides=8)
    return m


def pinned(b, name, loc, size, mats, tone, turn=0.0, facing="+X", parent=None, pin="red"):
    """Листок на кнопке: лежит на стене, чуть повёрнут."""
    wide, tall = size
    spot = b.empty(name, loc, parent)
    spot.rotation_euler = (turn, 0, 0) if facing == "+X" else (0, turn, 0)
    if facing == "+X":
        rbox(b, name + "Sheet", (0.008, wide, tall), (0, 0, 0), mats[tone], spot, r=0.003)
        b.sphere(name + "Pin", 0.016, (0.014, 0, tall / 2 - 0.022), mats[pin], spot)
    else:
        rbox(b, name + "Sheet", (wide, 0.008, tall), (0, 0, 0), mats[tone], spot, r=0.003)
        b.sphere(name + "Pin", 0.016, (0, -0.014, tall / 2 - 0.022), mats[pin], spot)
    return spot


def plant(b, loc, mats, pot="pink", leaves=9, size=0.42, seed=0.0):
    """Фикус в горшке: широкие листья на дугах."""
    x, y, z = loc
    lathe(b, "Pot", [(0.105, 0.0), (0.145, 0.19), (0.160, 0.19), (0.160, 0.235), (0.140, 0.235), (0.136, 0.215)], loc, mats[pot])
    b.cylinder("SoilNoInk", 0.134, 0.01, (x, y, z + 0.214), mats["wood_low"], segments=28)
    for k in range(leaves):
        a = k * 2.399 + seed
        high = size * (0.70 + 0.95 * ((k * 5) % leaves) / leaves)
        far = size * (0.42 + 0.30 * ((k * 3) % 4) / 3)
        top = V((x + math.cos(a) * far * 0.55, y + math.sin(a) * far * 0.55, z + 0.21 + high))
        tube(b, "Stem", [(x, y, z + 0.20), (x + math.cos(a) * far * 0.18, y + math.sin(a) * far * 0.18, z + 0.21 + high * 0.6), tuple(top)], 0.009, mats["leaf_low"])
        way = V((math.cos(a), math.sin(a), -0.45)).normalized()
        side = way.cross(V((0, 0, 1))).normalized()
        up = side.cross(way).normalized()
        bm = bmesh.new()
        long, wide = size * 0.62, size * 0.23
        rows = []
        for i in range(8):
            t = i / 7
            half = wide * math.sin(math.pi * min(1.0, t * 0.92 + 0.06)) ** 0.8
            mid = top + way * long * t - up * long * 0.32 * t * t
            rows.append([bm.verts.new(mid + side * half * s + up * half * 0.35 * abs(s)) for s in (-1, 0, 1)])
        for low, high_row in zip(rows, rows[1:]):
            for i in range(2):
                bm.faces.new((low[i], low[i + 1], high_row[i + 1], high_row[i]))
        leaf = b._object("Leaf", bm, mats["leaf" if k % 3 else "leaf_light"])
        thick = leaf.modifiers.new("Thick", "SOLIDIFY")
        thick.thickness = 0.010
