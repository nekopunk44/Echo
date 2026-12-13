"""Съёмка декораций арены: общее для tools/blender/<биом>_set.py. Ракурс как в Hades: камера сверху под 37°, предметы
развёрнуты к ней углом, и пол в игре лежит ромбами (fx/night_ground.gdshader сжимает его в те же 0.6 раза).
Обводка — вывернутая наизнанку оболочка предмета. Метр здесь — 60 единиц игры, герой ростом 1.35 м.

Скрипт набора описывает предметы функциями fn(b, m) и зовёт run(). Запуск без окна:
    blender -b -P tools/blender/<биом>_set.py -- <папка> [имя ...]
Дальше картинки собирает в один лист tools/art/set_atlas.py.
"""

import math
import os
import random
import sys

import bmesh
import bpy
import kit
import mathutils
import surfaces

PX_PER_M = 120  # две точки картинки на единицу игры
VIEW = (0.0, -1.0, 0.75)  # синус наклона 0.6
OUTLINE = 0.028
CORNER = -math.pi / 4  # лицом влево вниз, к свету
V = mathutils.Vector
# Цвета, общие для всех наборов: [цвет, шероховатость, металл, свечение, сила].
COMMON = {
    "iron": ("#3f3d68", 0.45, 0.5),
    "black": ("#231d3d", 0.5),
    "lens": ("#00f0ff", 0.2, 0.0, "#00f0ff", 1.6),
    "yellow": ("#e8d23a", 0.6),
    "red": ("#ff2e88", 0.5, 0.0, "#ff2e88", 5.0),
}


# Начало имени цвета -> поверхность; первое совпадение.
SURFACES = (
    ("wood", "wood"),
    ("bark", "wood"),
    ("roof", "wood"),
    ("stone", "stone"),
    ("masonry", "blocks"),
    ("rock", "rock"),
    ("rust", "rust"),
    ("burnt", "rust"),
    ("steel", "metal"),
    ("iron", "metal"),
    ("copper", "metal"),
    ("canvas", "cloth"),
    ("bag", "cloth"),
    ("paper", "cloth"),
    ("hay", "hay"),
    ("rope", "hay"),
    ("earth", "earth"),
    ("sand", "earth"),
    ("moss", "earth"),
    ("taxi", "paint"),
    ("police", "paint"),
    ("white", "paint"),
    ("teal", "paint"),
    ("magenta", "paint"),
    ("green", "paint"),
    ("orange", "paint"),
    ("plum", "paint"),
    ("navy", "paint"),
    ("hazard", "paint"),
)
UNTOUCHED = ("glass", "carve", "ink", "earth_dark", "water", "lens")


def palette(colors):
    """Материалы набора: общие и свои. Вид поверхности (surfaces.py) угадывается по имени цвета."""
    made = {}
    for name, spec in {**COMMON, **colors}.items():
        known = bpy.data.materials.get(name.title())
        made[name] = known or kit.material(name.title(), *spec)
        if known is None and len(spec) < 5 and name not in UNTOUCHED:
            style = next((style for word, style in SURFACES if name.startswith(word)), "plain")
            surfaces.paint(made[name], style)
            made[name]["grain"] = style in ("wood", "paint", "metal")
    return made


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


def letters(b, *args, **kwargs):
    """Мелкая надпись: без обводки, иначе она залила бы буквы."""
    obj = b.text(*args, **kwargs)
    obj["plain"] = True
    return obj


def cross(b, m, loc, size, mat):
    b.box("CrossV", (size * 0.16, 0.05, size), loc, mat, bevel=0.01)
    b.box("CrossH", (size * 0.62, 0.05, size * 0.16), (loc[0], loc[1], loc[2] + size * 0.18), mat, bevel=0.01)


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


def light_up(scene, sky, suns):
    world = bpy.data.worlds.get("Night") or bpy.data.worlds.new("Night")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = kit.srgb(sky[0])
    back.inputs[1].default_value = sky[1]
    scene.world = world
    for name, color, power, heading, angle in suns:
        data = bpy.data.lights.new(name, "SUN")
        data.color = kit.srgb(color)[:3]
        data.energy = power
        data.angle = angle
        obj = bpy.data.objects.new(name, data)
        obj.rotation_euler = V(heading).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)


def shoot(builder_fn, out_dir, look):
    name = builder_fn.__name__
    scene = kit.new_scene("Set_" + name)
    b = kit.Builder(scene)
    builder_fn(b, palette(look["colors"]))
    b.finish()
    turn = b.empty("Turn", (0, 0, 0))
    ink = outline_material()
    for obj in scene.objects:  # пустышки, которые держат наклонённые части, поворачиваются вместе с предметом
        if obj.type == "EMPTY" and obj.parent is None and obj is not turn:
            obj.parent = turn
    bpy.context.view_layer.update()
    points = []
    for obj in [o for o in scene.objects if o.type == "MESH"]:
        if obj.parent is None:
            obj.parent = turn
        surfaces.grain_along(obj)
        if obj.get("plain"):
            continue
        shell = obj.modifiers.new("Ink", "SOLIDIFY")
        obj.data.materials.append(ink)
        shell.thickness = OUTLINE
        shell.offset = 1.0
        shell.use_flip_normals = True
        shell.use_rim = False
        shell.material_offset = len(obj.data.materials) - 1
    turn.rotation_euler = (0, 0, look["turned"].get(name, CORNER))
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
    light_up(scene, look["sky"], look["suns"])
    render = scene.render
    render.engine = "CYCLES"
    scene.cycles.samples = 28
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


def run(items, look):
    """look: colors — материалы, turned — свой разворот предмета, sky — цвет и сила неба, suns — источники."""
    args = sys.argv[sys.argv.index("--") + 1 :]
    os.makedirs(args[0], exist_ok=True)
    chosen = [fn for fn in items if len(args) == 1 or fn.__name__ in args[1:]]
    feet = [shoot(fn, os.path.abspath(args[0]), look) for fn in chosen]
    if len(args) == 1:
        with open(os.path.join(args[0], "feet.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(feet) + "\n")
