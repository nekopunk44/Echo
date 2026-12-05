"""Декорации арены «Ужасы»: ночное кладбище, на котором снимают кино. Каждый предмет — отдельная картинка.

Запуск без окна: blender -b -P tools/blender/horror_set.py -- <папка> [имя ...]
Дальше картинки собирает в один лист tools/art/set_atlas.py. Метр здесь — 60 единиц игры, герой ростом 1.35 м.
Ракурс как в Hades: камера сверху под 37°, предметы развёрнуты к ней углом, и пол в игре лежит ромбами
(fx/night_ground.gdshader сжимает его в те же 0.6 раза). Обводка — вывернутая наизнанку оболочка предмета.
"""

import math
import os
import random
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
import kit  # noqa: E402
import mathutils  # noqa: E402

PX_PER_M = 120  # две точки картинки на единицу игры
VIEW = (0.0, -1.0, 0.75)  # синус наклона 0.6
OUTLINE = 0.028
V = mathutils.Vector


def mats():
    return {
        "stone": kit.material("Stone", "#7d78a6", 0.9),
        "stone_dark": kit.material("StoneDark", "#4d4874", 0.95),
        "carve": kit.material("Carve", "#2c2650", 1.0),
        "moss": kit.material("Moss", "#2f8272", 1.0),
        "earth": kit.material("Earth", "#3d2a48", 1.0),
        "earth_dark": kit.material("EarthDark", "#150c22", 1.0),
        "wood": kit.material("Wood", "#7a4d5c", 0.8),
        "wood_dark": kit.material("WoodDark", "#4a2d45", 0.85),
        "bark": kit.material("Bark", "#54446e", 0.9),
        "iron": kit.material("Iron", "#3f3d68", 0.45, 0.5),
        "bone": kit.material("Bone", "#d9d2ea", 0.7),
        "pumpkin": kit.material("Pumpkin", "#d8622a", 0.6),
        "stem": kit.material("Stem", "#3f7a4a", 0.8),
        "fire": kit.material("Fire", "#ffb347", 0.5, 0.0, "#ffae3d", 7.0),
        "red": kit.material("Red", "#ff2e88", 0.5, 0.0, "#ff2e88", 5.0),
        "black": kit.material("Black", "#231d3d", 0.5),
        "lens": kit.material("Lens", "#00f0ff", 0.2, 0.0, "#00f0ff", 1.6),
        "yellow": kit.material("Yellow", "#e8d23a", 0.6),
    }


def outline_material():
    m = bpy.data.materials.get("Outline") or bpy.data.materials.new("Outline")
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    mix = nodes.new("ShaderNodeMixShader")
    side = nodes.new("ShaderNodeNewGeometry")
    ink = nodes.new("ShaderNodeEmission")
    ink.inputs["Color"].default_value = kit.srgb("#120a26")
    clear = nodes.new("ShaderNodeBsdfTransparent")
    # Видна только камере: иначе оболочка закрывала бы предмету весь свет.
    ray = nodes.new("ShaderNodeLightPath")
    seen = nodes.new("ShaderNodeMath")
    seen.operation = "SUBTRACT"
    seen.use_clamp = True
    links.new(ray.outputs["Is Camera Ray"], seen.inputs[0])
    links.new(side.outputs["Backfacing"], seen.inputs[1])
    hide = nodes.new("ShaderNodeMath")
    hide.operation = "SUBTRACT"
    hide.inputs[0].default_value = 1.0
    links.new(seen.outputs[0], hide.inputs[1])
    links.new(hide.outputs[0], mix.inputs[0])
    links.new(ink.outputs[0], mix.inputs[1])
    links.new(clear.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs[0])
    return m


def slab(b, name, w, h, d, mat, arch=True, loc=(0, 0, 0)):
    """Плита с полукруглым верхом, лицом к камере."""
    bm = bmesh.new()
    ring = [(-w / 2, 0), (w / 2, 0)]
    if arch:
        r = w / 2
        ring += [(r * math.cos(a), h - r + r * math.sin(a)) for a in [math.pi * i / 14 for i in range(15)]]
    else:
        ring += [(w / 2, h), (-w / 2, h)]
    front = [bm.verts.new((x, -d / 2, z)) for x, z in ring]
    back = [bm.verts.new((x, d / 2, z)) for x, z in ring]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        bm.faces.new((front[j], front[i], back[i], back[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = b._object(name, bm, mat)
    obj.location = loc
    b._bevel(obj, 0.03)
    return obj


def lump(b, name, loc, size, mat, seed, rough=0.16):
    """Неровный холмик: земля, мох, камень."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    waves = [(V([rnd.uniform(-3, 3) for _ in range(3)]), rnd.uniform(0, 6.3)) for _ in range(5)]
    for v in bm.verts:
        k = 1.0 + rough * sum(math.sin(v.co.dot(w) + p) for w, p in waves) / 2.0
        v.co = V((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) * k
    obj = b._object(name, bm, mat)
    obj.location = loc
    return obj


def grass(b, m, spots, seed, tall=0.22):
    rnd = random.Random(seed)
    bm = bmesh.new()
    for x, y in spots:
        for _ in range(7):
            a = rnd.uniform(-0.9, 0.9)
            h = tall * rnd.uniform(0.6, 1.2)
            px, py = x + rnd.uniform(-0.09, 0.09), y + rnd.uniform(-0.05, 0.05)
            tip = bm.verts.new((px + math.sin(a) * h * 0.6, py, h))
            l = bm.verts.new((px - 0.022, py, 0))
            r = bm.verts.new((px + 0.022, py, 0))
            bm.faces.new((l, r, tip))
    return b._object("Grass", bm, m["moss"])


def cross(b, m, loc, size, mat):
    b.box("CrossV", (size * 0.16, 0.05, size), loc, mat, bevel=0.01)
    b.box("CrossH", (size * 0.62, 0.05, size * 0.16), (loc[0], loc[1], loc[2] + size * 0.18), mat, bevel=0.01)


# ---------------------------------------------------------------- предметы


def grave_round(b, m):
    b.box("Base", (0.98, 0.42, 0.18), (0, 0, 0.09), m["stone_dark"], bevel=0.03)
    slab(b, "Slab", 0.8, 1.25, 0.22, m["stone"], loc=(0, 0, 0.16))
    cross(b, m, (0, -0.115, 1.0), 0.42, m["carve"])
    for i, w in enumerate((0.46, 0.34, 0.42)):
        b.box("Line%d" % i, (w, 0.04, 0.035), (0, -0.115, 0.62 - i * 0.1), m["carve"], bevel=0)
    lump(b, "MossTop", (-0.24, 0, 1.24), (0.2, 0.16, 0.08), m["moss"], 3)
    lump(b, "MossLow", (0.36, -0.14, 0.2), (0.16, 0.1, 0.1), m["moss"], 4)
    grass(b, m, [(-0.5, -0.26), (0.5, -0.24), (0.2, -0.3)], 1)


def grave_cross(b, m):
    b.box("Base", (0.86, 0.5, 0.2), (0, 0, 0.1), m["stone_dark"], bevel=0.03)
    b.box("Step", (0.6, 0.36, 0.18), (0, 0, 0.28), m["stone"], bevel=0.03)
    b.box("Post", (0.24, 0.2, 1.3), (0, 0, 0.95), m["stone"], bevel=0.03)
    b.box("Arm", (0.86, 0.2, 0.24), (0, 0, 1.2), m["stone"], bevel=0.03)
    b.torus("Ring", 0.29, 0.05, (0, 0, 1.2), m["stone_dark"], axis="Y", segments=28, sides=8)
    lump(b, "Moss", (0.3, 0, 1.33), (0.16, 0.12, 0.06), m["moss"], 7)
    lump(b, "MossLow", (-0.28, -0.16, 0.24), (0.2, 0.1, 0.08), m["moss"], 8)
    grass(b, m, [(-0.46, -0.3), (0.42, -0.3)], 2)


def grave_broken(b, m):
    body = slab(b, "Slab", 0.84, 0.78, 0.22, m["stone"], arch=False, loc=(0, 0, 0))
    body.rotation_euler = (0.1, 0.13, 0)
    top = b.box("Shard", (0.6, 0.2, 0.42), (0.62, -0.34, 0.12), m["stone"], bevel=0.05)
    top.rotation_euler = (1.25, 0.3, 0.5)
    for i in range(5):
        piece = b.box("Bit%d" % i, (0.13, 0.12, 0.1), (-0.35 + i * 0.2, -0.36 - (i % 2) * 0.12, 0.04), m["stone_dark"])
        piece.rotation_euler = (0.3 * i, 0.2, 0.7 * i)
    b.box("Line", (0.5, 0.05, 0.04), (0.02, -0.14, 0.44), m["carve"], bevel=0).rotation_euler = (0, 0.13, 0)
    b.box("Line2", (0.34, 0.05, 0.04), (0.0, -0.13, 0.33), m["carve"], bevel=0).rotation_euler = (0, 0.13, 0)
    lump(b, "Moss", (-0.26, 0, 0.78), (0.2, 0.15, 0.07), m["moss"], 9)
    grass(b, m, [(-0.5, -0.15), (0.3, -0.2)], 3)


def obelisk(b, m):
    b.box("Base", (0.9, 0.7, 0.2), (0, 0, 0.1), m["stone_dark"], bevel=0.03)
    b.box("Step", (0.66, 0.5, 0.3), (0, 0, 0.35), m["stone"], bevel=0.03)
    pillar = b.cylinder("Pillar", 0.3, 1.5, (0, 0, 1.25), m["stone"], top=0.2, segments=4)
    pillar.rotation_euler = (0, 0, math.pi / 4)
    tip = b.cylinder("Tip", 0.2, 0.24, (0, 0, 2.12), m["stone_dark"], top=0.0, segments=4)
    tip.rotation_euler = (0, 0, math.pi / 4)
    for obj in (pillar, tip):
        for poly in obj.data.polygons:
            poly.use_smooth = False
    cross(b, m, (0, -0.2, 1.3), 0.34, m["carve"])
    lump(b, "Moss", (0.2, -0.2, 0.52), (0.2, 0.14, 0.09), m["moss"], 11)
    grass(b, m, [(-0.46, -0.38), (0.44, -0.4)], 4)


def open_grave(b, m):
    lump(b, "Heap", (1.15, 0.25, 0.05), (0.62, 0.62, 0.42), m["earth"], 13, 0.2)
    lump(b, "Heap2", (0.95, -0.35, 0.02), (0.34, 0.3, 0.2), m["earth"], 14, 0.2)
    b.box("Pit", (0.98, 1.7, 0.02), (0, 0, 0.02), m["earth_dark"], bevel=0)
    rnd = random.Random(5)
    rim = []
    for i in range(34):
        a = 2 * math.pi * i / 34
        x = max(-0.56, min(0.56, 0.9 * math.cos(a)))
        y = max(-0.92, min(0.92, 1.35 * math.sin(a)))
        rim.append(((x, y, 0.03), rnd.uniform(0.07, 0.14), 0))
    b.blobs("Rim", rim, [m["earth"]])
    handle = b.cylinder("Handle", 0.03, 1.25, (1.2, 0.1, 0.98), m["wood"], segments=10)
    handle.rotation_euler = (0.18, -0.22, 0)
    blade = b.box("Blade", (0.25, 0.05, 0.34), (1.33, 0.2, 0.36), m["iron"], bevel=0.03)
    blade.rotation_euler = (0.18, -0.22, 0)
    b.box("Grip", (0.26, 0.05, 0.05), (1.06, -0.01, 1.58), m["wood"], bevel=0.02).rotation_euler = (0, -0.22, 0)


def tree(b, m):
    rnd = random.Random(23)
    bm = bmesh.new()

    def limb(a, c, r0, r1):
        r0, r1 = max(r0, 0.034), max(r1, 0.03)  # тоньше — и веточки рвутся при срастании
        axis = c - a
        turn = axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=8, radius1=r0, radius2=r1, depth=axis.length,
            matrix=mathutils.Matrix.Translation((a + c) / 2) @ turn,
        )
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r1, matrix=mathutils.Matrix.Translation(c))

    def grow(at, heading, length, r, depth):
        steps = 3
        for _ in range(steps):
            heading = (heading + V((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.12, 0.12), rnd.uniform(-0.05, 0.2)))).normalized()
            nxt = at + heading * length / steps
            limb(at, nxt, r, r * 0.84)
            at, r = nxt, r * 0.84
        if depth == 0:
            return
        for side in (-1, 1) if depth < 4 else (-1, 1, 0.3):
            tilt = V((side * rnd.uniform(0.6, 1.05), rnd.uniform(-0.25, 0.25), rnd.uniform(0.25, 0.7)))
            grow(at, (heading * 0.7 + tilt).normalized(), length * rnd.uniform(0.62, 0.8), r * 0.72, depth - 1)

    grow(V((0, 0, 0)), V((0.12, 0, 1)), 1.65, 0.27, 4)
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        limb(V((0, 0, 0.32)), V((math.cos(a) * 0.62, math.sin(a) * 0.45, 0.0)), 0.16, 0.05)
    obj = b._object("Tree", bm, m["bark"])
    melt = obj.modifiers.new("Melt", "REMESH")  # ветки срастаются в одно тело: иначе видны стыки, как у бамбука
    melt.mode = "VOXEL"
    melt.voxel_size = 0.014
    melt.use_smooth_shade = True
    soften = obj.modifiers.new("Soften", "SMOOTH")
    soften.factor = 0.5
    soften.iterations = 2
    b.sphere("Hollow", 0.13, (0.1, -0.2, 1.15), m["carve"], scale=(0.8, 0.4, 1.3))
    grass(b, m, [(-0.5, -0.3), (0.5, -0.28), (0.1, -0.42)], 6, 0.26)


def fence(b, m):
    for x in (-1.5, 1.5):
        b.box("Post", (0.34, 0.34, 1.15), (x, 0, 0.57), m["stone"], bevel=0.03)
        b.box("Cap", (0.44, 0.44, 0.12), (x, 0, 1.2), m["stone_dark"], bevel=0.03)
        b.sphere("Ball", 0.14, (x, 0, 1.38), m["stone"])
    for z in (0.28, 0.92):
        b.box("Rail", (2.7, 0.05, 0.06), (0, 0, z), m["iron"], bevel=0.01)
    for i in range(9):
        x = -1.2 + i * 0.3
        lean = 0.22 if i == 6 else 0.0
        bar = b.cylinder("Bar", 0.026, 1.2, (x, 0, 0.62), m["iron"], segments=8)
        bar.rotation_euler = (0, lean, 0)
        b.cylinder("Spike", 0.06, 0.18, (x + math.sin(lean) * 0.7, 0, 1.28), m["iron"], top=0.0, segments=6)
    grass(b, m, [(-1.2, -0.12), (-0.4, -0.1), (0.7, -0.12), (1.3, -0.25)], 8)


def lantern(b, m):
    b.cylinder("Foot", 0.2, 0.14, (0, 0, 0.07), m["iron"], segments=12, bevel=0.02)
    b.cylinder("Post", 0.05, 1.9, (0, 0, 1.0), m["iron"], segments=10)
    b.box("Arm", (0.6, 0.06, 0.06), (0.27, 0, 1.9), m["iron"], bevel=0.01)
    b.cylinder("Hook", 0.015, 0.16, (0.5, 0, 1.8), m["iron"], segments=6)
    b.cylinder("Hat", 0.21, 0.16, (0.5, 0, 1.66), m["iron"], top=0.05, segments=6)
    b.cylinder("Glass", 0.13, 0.3, (0.5, 0, 1.43), m["fire"], segments=6)
    for i in range(6):
        a = math.pi / 3 * i
        b.cylinder("Rib", 0.014, 0.32, (0.5 + 0.15 * math.cos(a), 0.15 * math.sin(a), 1.43), m["iron"], segments=5)
    b.cylinder("Tray", 0.18, 0.05, (0.5, 0, 1.25), m["iron"], segments=6)
    grass(b, m, [(-0.2, -0.14), (0.22, -0.16)], 9)


def pumpkin(b, m):
    for i in range(8):
        a = 2 * math.pi * i / 8
        b.sphere("Rib", 0.3, (math.cos(a) * 0.17, math.sin(a) * 0.17, 0.3), m["pumpkin"], scale=(0.8, 0.8, 1.0))
    stem = b.cylinder("Stem", 0.06, 0.2, (0.02, 0, 0.66), m["stem"], top=0.035, segments=7)
    stem.rotation_euler = (0, 0.3, 0)

    def face(points, y=-0.4):
        points = [(x * 0.92, z + 0.05) for x, z in points]
        bm = bmesh.new()
        front = [bm.verts.new((x, y - 0.02, z)) for x, z in points]
        bm.faces.new(front)
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.1)
        b._object("Glow", bm, m["fire"])

    face([(-0.25, 0.36), (-0.07, 0.38), (-0.17, 0.52)])
    face([(0.07, 0.38), (0.25, 0.36), (0.17, 0.52)])
    face([
        (-0.29, 0.29), (-0.2, 0.16), (-0.1, 0.2), (-0.04, 0.11), (0.05, 0.19), (0.13, 0.12), (0.22, 0.17), (0.3, 0.29),
        (0.15, 0.24), (0.06, 0.28), (-0.05, 0.23), (-0.15, 0.27),
    ])


def coffin(b, m):
    def box(name, k, z0, z1, mat, y=0.0, turn=0.0, shift=(0, 0, 0)):
        ring = [(-0.24, -1.0), (0.24, -1.0), (0.46, 0.42), (0.27, 1.0), (-0.27, 1.0), (-0.46, 0.42)]
        bm = bmesh.new()
        low = [bm.verts.new((x * k, yy * k, z0)) for x, yy in ring]
        top = [bm.verts.new((x * k, yy * k, z1)) for x, yy in ring]
        bm.faces.new(list(reversed(low)))
        bm.faces.new(top)
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new((low[i], low[j], top[j], top[i]))
        obj = b._object(name, bm, mat)
        obj.rotation_euler = (0, 0, turn)
        obj.location = shift
        b._bevel(obj, 0.02)
        return obj

    box("Body", 1.0, 0.0, 0.36, m["wood_dark"])
    box("Inside", 0.86, 0.3, 0.37, m["earth_dark"])
    lid = box("Lid", 1.04, 0.0, 0.1, m["wood"], shift=(0.42, 0.06, 0.4))
    lid.rotation_euler = (0, 0.32, -0.28)
    bar = b.box("LidV", (0.09, 1.0, 0.05), (0.42, 0.1, 0.52), m["yellow"], bevel=0.01)
    bar.rotation_euler = (0, 0.32, -0.28)
    arm = b.box("LidH", (0.42, 0.09, 0.05), (0.46, 0.3, 0.52), m["yellow"], bevel=0.01)
    arm.rotation_euler = (0, 0.32, -0.28)
    for i in range(4):  # костлявая рука из-под крышки
        finger = b.cylinder("Finger", 0.028, 0.26, (-0.34 - i * 0.012, 0.18 + i * 0.075, 0.42), m["bone"], segments=6)
        finger.rotation_euler = (0, -0.9 + i * 0.08, 0)
    grass(b, m, [(-0.42, -0.9), (0.4, -0.86)], 10)


def bones(b, m):
    b.sphere("Skull", 0.19, (0, 0, 0.2), m["bone"], scale=(1, 1.05, 0.95))
    b.box("Jaw", (0.2, 0.14, 0.12), (0, -0.1, 0.07), m["bone"], bevel=0.03)
    for x in (-0.075, 0.075):
        b.sphere("Eye", 0.055, (x, -0.165, 0.2), m["carve"])
    b.box("Nose", (0.035, 0.04, 0.05), (0, -0.19, 0.12), m["carve"], bevel=0)
    for x, y, a in ((0.34, 0.02, 0.5), (-0.3, -0.1, -0.7), (0.24, -0.24, 0.1)):
        bone = b.cylinder("Bone", 0.03, 0.4, (x, y, 0.05), m["bone"], axis="X", segments=8)
        bone.rotation_euler = (0, math.pi / 2, a)
        for s in (-1, 1):
            b.sphere("Knob", 0.055, (x + math.cos(a) * 0.2 * s, y + math.sin(a) * 0.2 * s, 0.06), m["bone"])


def stump(b, m):
    b.cylinder("Trunk", 0.36, 0.5, (0, 0, 0.25), m["bark"], top=0.3, segments=12, bevel=0.03)
    b.cylinder("Cut", 0.27, 0.02, (0, 0, 0.51), m["wood"], segments=12)
    b.torus("Year", 0.15, 0.012, (0, 0, 0.525), m["wood_dark"], segments=20, sides=6)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.2
        root = b.cylinder("Root", 0.11, 0.55, (math.cos(a) * 0.38, math.sin(a) * 0.38, 0.09), m["bark"], top=0.04, segments=7)
        root.rotation_euler = (0, math.pi / 2 + 0.25, a)
    axe = b.cylinder("Axe", 0.028, 0.8, (0.2, 0, 0.82), m["wood"], segments=8)
    axe.rotation_euler = (0, 0.75, 0)
    head = b.box("Head", (0.3, 0.07, 0.2), (-0.04, 0, 0.6), m["iron"], bevel=0.02)
    head.rotation_euler = (0, 0.75, 0)
    lump(b, "Moss", (-0.2, -0.18, 0.48), (0.16, 0.12, 0.07), m["moss"], 15)
    grass(b, m, [(-0.4, -0.3), (0.36, -0.3)], 11)


def film_camera(b, m):
    for a in (-2.3, -0.8, 1.55):
        leg = b.cylinder("Leg", 0.03, 1.35, (math.cos(a) * 0.24, math.sin(a) * 0.24, 0.62), m["iron"], segments=8)
        leg.rotation_euler = (-math.sin(a) * 0.36, math.cos(a) * -0.36 * -1.0 * -1.0, 0)
    b.box("Head", (0.22, 0.22, 0.12), (0, 0, 1.24), m["black"], bevel=0.02)
    b.box("Body", (0.62, 0.32, 0.4), (0, 0, 1.5), m["black"], bevel=0.04)
    b.cylinder("Barrel", 0.11, 0.3, (-0.44, 0, 1.5), m["iron"], axis="X", segments=18)
    b.cylinder("Hood", 0.17, 0.12, (-0.62, 0, 1.5), m["black"], axis="X", segments=18)
    b.cylinder("Glass", 0.12, 0.02, (-0.69, 0, 1.5), m["lens"], axis="X", segments=18)
    for x, r in ((-0.16, 0.23), (0.25, 0.2)):
        b.cylinder("Reel", r, 0.1, (x, 0, 1.86), m["iron"], axis="Y", segments=24, bevel=0.01)
        b.cylinder("Hub", r * 0.35, 0.13, (x, 0, 1.86), m["yellow"], axis="Y", segments=16)
    b.sphere("Rec", 0.045, (0.22, -0.17, 1.6), m["red"])
    b.box("Tag", (0.3, 0.02, 0.09), (0.04, -0.17, 1.42), m["yellow"], bevel=0)


def bricks(rnd, width, rows, thick, height_at, first=0.0):
    """Кладка: ряды камней вразбежку, верх обрывается по height_at(x)."""
    parts = []
    tall = 0.24
    for row in range(rows):
        z = first + row * tall + tall / 2
        x = -width / 2 - (0.22 if row % 2 else 0.0)
        while x < width / 2 - 0.05:
            w = rnd.uniform(0.36, 0.52)
            left, right = max(x, -width / 2), min(x + w, width / 2)
            if right - left > 0.1 and z < height_at((left + right) / 2):
                size = (right - left - 0.025, thick * rnd.uniform(0.92, 1.06), tall - 0.025)
                parts.append((size, ((left + right) / 2, 0, z), 0 if rnd.random() < 0.72 else 1))
            x += w
    return parts


def wall(b, m):
    rnd = random.Random(41)
    parts = bricks(rnd, 3.2, 8, 0.42, lambda x: 1.75 - max(0.0, x + 0.2) * 0.62 + math.sin(x * 5) * 0.1)
    b.merged("Bricks", parts, [m["stone"], m["stone_dark"]], bevel=0.02)
    for i in range(4):
        rock = b.box("Rock%d" % i, (0.32, 0.26, 0.2), (0.75 + i * 0.3, -0.45 - (i % 2) * 0.2, 0.09), m["stone"], bevel=0.04)
        rock.rotation_euler = (0.2 * i, 0.1, 0.8 * i)
    lump(b, "Moss", (-1.0, -0.12, 1.72), (0.42, 0.24, 0.1), m["moss"], 21)
    lump(b, "MossLow", (-0.3, -0.24, 0.3), (0.4, 0.1, 0.24), m["moss"], 22)
    grass(b, m, [(-1.4, -0.3), (-0.6, -0.3), (0.3, -0.32), (1.3, -0.3)], 12)


def arch(b, m):
    rnd = random.Random(43)
    for x in (-1.05, 1.05):
        b.box("Foot", (0.72, 0.72, 0.24), (x, 0, 0.12), m["stone_dark"], bevel=0.03)
        for i in range(5):
            size = 0.52 * rnd.uniform(0.95, 1.05)
            b.box("Drum", (size, size, 0.32), (x, 0, 0.41 + i * 0.335), m["stone"], bevel=0.035)
        b.box("Cap", (0.7, 0.7, 0.14), (x, 0, 2.1), m["stone_dark"], bevel=0.03)
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        if i == 6:  # выпавший камень свода
            continue
        block = b.box("Vault", (0.36, 0.5, 0.42), (math.cos(a) * 1.05, 0, 2.2 + math.sin(a) * 1.05), m["stone"], bevel=0.04)
        block.rotation_euler = (0, math.pi / 2 - a, 0)
    b.box("Key", (0.34, 0.58, 0.5), (0, 0, 3.32), m["stone_dark"], bevel=0.04)
    b.sphere("Skull", 0.17, (0, -0.32, 3.3), m["bone"])
    for x in (-0.06, 0.06):
        b.sphere("Eye", 0.045, (x, -0.47, 3.31), m["red"])
    fallen = b.box("Fallen", (0.36, 0.5, 0.42), (0.35, -0.6, 0.17), m["stone"], bevel=0.05)
    fallen.rotation_euler = (0.3, 0.2, 0.6)
    lump(b, "Moss", (-1.05, -0.1, 2.2), (0.36, 0.3, 0.09), m["moss"], 23)
    grass(b, m, [(-1.4, -0.45), (-0.7, -0.45), (1.0, -0.5)], 13)


def column(b, m):
    b.box("Foot", (0.9, 0.9, 0.2), (0, 0, 0.1), m["stone_dark"], bevel=0.03)
    b.cylinder("Ring", 0.38, 0.14, (0, 0, 0.27), m["stone"], segments=20, bevel=0.03)
    b.cylinder("Shaft", 0.29, 1.15, (0, 0, 0.9), m["stone"], top=0.27, segments=12)
    top = b.cylinder("Break", 0.27, 0.34, (0.03, 0, 1.55), m["stone"], top=0.14, segments=9)
    top.rotation_euler = (0.16, 0.2, 0)
    drum = b.cylinder("Drum", 0.28, 0.7, (0.95, -0.42, 0.27), m["stone"], axis="X", segments=12)
    drum.rotation_euler = (0, math.pi / 2, 0.5)
    lump(b, "Moss", (-0.2, -0.24, 0.32), (0.24, 0.14, 0.1), m["moss"], 24)
    grass(b, m, [(-0.5, -0.5), (0.4, -0.52), (1.2, -0.7)], 14)


def reaper(b, m):
    """Каменная смерть с косой: ночной сторож."""
    b.box("Foot", (1.1, 1.1, 0.24), (0, 0, 0.12), m["stone_dark"], bevel=0.03)
    b.box("Step", (0.84, 0.84, 0.3), (0, 0, 0.39), m["stone"], bevel=0.03)
    robe = b.cylinder("Robe", 0.42, 1.25, (0, 0, 1.16), m["stone"], top=0.2, segments=9)
    robe.rotation_euler = (0, 0, 0.2)
    b.sphere("Shoulders", 0.3, (0, 0, 1.68), m["stone"], scale=(1.15, 0.8, 0.7))
    b.sphere("Hood", 0.24, (0, -0.03, 1.98), m["stone"], scale=(1, 1.1, 1.15))
    b.sphere("Dark", 0.165, (0, -0.16, 1.96), m["carve"], scale=(1, 0.8, 1.1))
    for x in (-0.06, 0.06):
        b.sphere("Eye", 0.03, (x, -0.3, 1.99), m["lens"])
    for x in (-0.3, 0.32):
        arm = b.cylinder("Sleeve", 0.12, 0.6, (x, -0.2, 1.45), m["stone"], top=0.07, segments=8)
        arm.rotation_euler = (1.0, x * 0.9, 0)
    staff = b.cylinder("Staff", 0.03, 2.3, (0.4, -0.42, 1.55), m["iron"], segments=8)
    staff.rotation_euler = (0, 0.06, 0)
    for i in range(6):
        a = 0.25 * i
        blade = b.box("Blade", (0.22, 0.03, 0.17 - i * 0.02), (0.4 - math.sin(a) * 0.85, -0.42, 2.02 + math.cos(a) * 0.65), m["bone"], bevel=0)
        blade.rotation_euler = (0, -a, 0)
    grass(b, m, [(-0.6, -0.6), (0.6, -0.58)], 15)


def crypt(b, m):
    """Склеп: крыльцо, две колонны, фронтон и дверь, из-за которой светит."""
    b.box("Floor", (3.0, 2.7, 0.22), (0, 0, 0.11), m["stone_dark"], bevel=0.03)
    b.box("StepA", (1.7, 0.4, 0.14), (0, -1.5, 0.07), m["stone"], bevel=0.02)
    b.box("Body", (2.5, 1.9, 2.0), (0, 0.25, 1.2), m["stone"], bevel=0.03)
    b.box("Frame", (1.15, 0.14, 1.6), (0, -0.72, 1.0), m["stone_dark"], bevel=0.03)
    b.box("Door", (0.8, 0.1, 1.36), (0, -0.8, 0.9), m["lens"], bevel=0)
    for i in range(4):
        b.box("Bar", (0.05, 0.07, 1.36), (-0.3 + i * 0.2, -0.87, 0.9), m["iron"], bevel=0)
    for z in (0.6, 1.2):
        b.box("Bolt", (0.8, 0.07, 0.06), (0, -0.88, z), m["iron"], bevel=0)
    for x in (-1.1, 1.1):
        b.cylinder("Column", 0.17, 1.8, (x, -1.05, 1.12), m["stone"], top=0.15, segments=14)
        b.box("Base", (0.44, 0.44, 0.14), (x, -1.05, 0.29), m["stone_dark"], bevel=0.02)
        b.box("Cap", (0.44, 0.44, 0.14), (x, -1.05, 2.06), m["stone_dark"], bevel=0.02)
    b.box("Beam", (2.9, 2.6, 0.24), (0, 0.0, 2.26), m["stone_dark"], bevel=0.03)
    bm = bmesh.new()
    front = [bm.verts.new(p) for p in ((-1.5, -1.36, 2.38), (1.5, -1.36, 2.38), (0, -1.36, 3.15))]
    back = [bm.verts.new((v.co.x, 1.3, v.co.z)) for v in front]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((front[j], front[i], back[i], back[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    b._bevel(b._object("Roof", bm, m["stone"]), 0.04)
    cross(b, m, (0, -1.38, 2.66), 0.42, m["carve"])
    b.box("TopV", (0.12, 0.12, 0.6), (0, -1.1, 3.4), m["stone_dark"], bevel=0.02)
    b.box("TopH", (0.4, 0.12, 0.12), (0, -1.1, 3.48), m["stone_dark"], bevel=0.02)
    lump(b, "Moss", (1.32, -0.9, 2.5), (0.2, 0.42, 0.09), m["moss"], 25)
    lump(b, "MossTop", (0.16, 0.5, 3.08), (0.2, 0.36, 0.08), m["moss"], 27)
    lump(b, "MossLow", (-1.1, -0.72, 0.36), (0.3, 0.12, 0.3), m["moss"], 26)
    grass(b, m, [(-1.6, -1.3), (-1.1, -1.5), (1.2, -1.5), (1.6, -1.2)], 16)


ITEMS = [
    grave_round, grave_cross, grave_broken, obelisk, open_grave, tree, fence, lantern, pumpkin, coffin, bones, stump,
    film_camera, wall, arch, column, reaper, crypt,
]
CORNER = -math.pi / 4  # лицом влево вниз, к луне
TURNED = {"lantern": 0.0, "tree": 0.0, "coffin": 0.75, "film_camera": -0.2, "pumpkin": -0.25, "bones": -0.3}


def light_up(scene):
    world = bpy.data.worlds.get("Night") or bpy.data.worlds.new("Night")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = kit.srgb("#5a4a9a")
    back.inputs[1].default_value = 0.55
    scene.world = world
    for name, color, power, heading, angle in (
        ("Moon", "#b4ccff", 5.6, (0.8, 0.55, -0.9), 0.15),  # луна слева сверху: форма и холодный край
        ("Rim", "#ff5cc0", 2.2, (-1.0, -0.9, -0.5), 0.3),  # розовый край сзади справа, как у героев
    ):
        data = bpy.data.lights.new(name, "SUN")
        data.color = kit.srgb(color)[:3]
        data.energy = power
        data.angle = angle
        obj = bpy.data.objects.new(name, data)
        obj.rotation_euler = V(heading).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)


def shoot(builder_fn, out_dir):
    name = builder_fn.__name__
    scene = kit.new_scene("Set_" + name)
    b = kit.Builder(scene)
    builder_fn(b, mats())
    b.finish()
    turn = b.empty("Turn", (0, 0, 0))
    ink = outline_material()
    bpy.context.view_layer.update()
    points = []
    for obj in [o for o in scene.objects if o.type == "MESH"]:
        if obj.parent is None:
            obj.parent = turn
        shell = obj.modifiers.new("Ink", "SOLIDIFY")
        obj.data.materials.append(ink)
        shell.thickness = OUTLINE
        shell.offset = 1.0
        shell.use_flip_normals = True
        shell.use_rim = False
        shell.material_offset = len(obj.data.materials) - 1
    turn.rotation_euler = (0, 0, TURNED.get(name, CORNER))
    bpy.context.view_layer.update()
    heading = V(VIEW).normalized()
    turned = (-heading).to_track_quat("-Z", "Y")
    right, up = turned @ V((1, 0, 0)), turned @ V((0, 1, 0))
    for obj in [o for o in scene.objects if o.type == "MESH"]:
        for corner in obj.bound_box:
            p = obj.matrix_world @ V(corner)
            points.append((p.dot(right), p.dot(up)))
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    pad = 0.08
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    data = bpy.data.cameras.new("Cam")
    data.type = "ORTHO"
    data.sensor_fit = "HORIZONTAL"
    data.ortho_scale = x1 - x0
    cam = bpy.data.objects.new("Cam", data)
    scene.collection.objects.link(cam)
    cam.location = right * (x0 + x1) / 2 + up * (y0 + y1) / 2 + heading * 30
    cam.rotation_euler = turned.to_euler()
    scene.camera = cam
    light_up(scene)
    render = scene.render
    render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.transparent_max_bounces = 24
    scene.view_settings.view_transform = "Standard"
    render.film_transparent = True
    render.resolution_x = round((x1 - x0) * PX_PER_M)
    render.resolution_y = round((y1 - y0) * PX_PER_M)
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGBA"
    render.filepath = os.path.join(out_dir, name + ".png")
    bpy.ops.render.render(write_still=True, scene=scene.name)
    # Ступня предмета — начало координат: по ней его ставят на землю.
    return "%s %.1f %.1f" % (name, -x0 * PX_PER_M, y1 * PX_PER_M)


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    os.makedirs(args[0], exist_ok=True)
    chosen = [fn for fn in ITEMS if len(args) == 1 or fn.__name__ in args[1:]]
    feet = [shoot(fn, os.path.abspath(args[0])) for fn in chosen]
    if len(args) == 1:
        with open(os.path.join(args[0], "feet.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(feet) + "\n")


main()
