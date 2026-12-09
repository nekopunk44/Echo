"""Кинопроектор и вещи проекционной крупным планом: точёные детали, скругления, тушь вокруг.

Материалы на «Print…» игра печатает растром, как героев (menu3d/surface_print.gdshader); «InkHull» — оболочка туши.
Имена FeedReel, TakeReel, Lens, LampHouse, Indicator читает menu3d/booth_3d.gd. Оси и инструменты — kit.py.
"""

import math

import bmesh
import bpy
import kit
import mathutils

V = mathutils.Vector


def paints():
    """Краски: металл в материале — это блеск хрома."""
    def paint(name, color, shine=0.0):
        return kit.material("Print" + name, color, 0.6, shine)

    ink = kit.material("InkHull", "#0d0519", 1.0)
    ink.use_backface_culling = True  # видна только изнанка оболочки — контур вокруг предмета
    return {
        "ink": ink,
        "ivory": paint("Ivory", "#f0dfbd"), "ivory_low": paint("IvoryLow", "#cdb389"), "plum": paint("Plum", "#4a2c74"), "plum_low": paint("PlumLow", "#2a1746"),
        "chrome": paint("Chrome", "#ccd0ee", 1.0), "steel": paint("Steel", "#8f88b8", 0.6), "pink": paint("Pink", "#ff2e88"), "mustard": paint("Mustard", "#ffc02a"),
        "teal": paint("Teal", "#16b9b4"), "red": paint("Red", "#e0244c"), "cream": paint("Cream", "#fff0d2"), "rubber": paint("Rubber", "#1d1428"), "film": paint("Film", "#2c1c3c"),
        "film_line": paint("FilmLine", "#6a4a8c"), "wood": paint("Wood", "#b9703c"), "wood_low": paint("WoodLow", "#7c4428"), "card": paint("Card", "#cf9a62"),
        "card_low": paint("CardLow", "#a87243"), "green": paint("Green", "#36b066"), "cheese": paint("Cheese", "#ffcf4a"), "crust": paint("Crust", "#d98236"), "note": paint("Note", "#fff2a0"),
        "corn": paint("Corn", "#ffe184"), "corn_pale": paint("CornPale", "#fff6d8"), "tin": paint("Tin", "#a7a2c8", 0.7),
    }


# ---------------------------------------------------------------- формы


def smooth(obj, angle=38):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.set_sharp_from_angle(angle=math.radians(angle))
    return obj


def rbox(b, name, size, loc, mat, parent=None, r=0.06, taper=None):
    """Коробка с мягким скруглением; taper — во сколько раз верх уже низа (x, y)."""
    obj = b.box(name, size, loc, mat, parent, bevel=0.0)
    if taper:
        for v in obj.data.vertices:
            if v.co.z > 0:
                v.co.x *= taper[0]
                v.co.y *= taper[1]
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.harden_normals = min(r, min(size) * 0.49), 4, "ANGLE", True
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def lathe(b, name, profile, loc, mat, parent=None, axis="Z", sides=40):
    """Точёная деталь: профиль (радиус, высота вдоль оси) снизу вверх."""
    bm = bmesh.new()
    rings = []
    for radius, height in profile:
        rings.append([bm.verts.new((radius * math.cos(a), radius * math.sin(a), height)) for a in (2 * math.pi * k / sides for k in range(sides))])
    for low, high in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((low[k], low[(k + 1) % sides], high[(k + 1) % sides], high[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    obj = b._object(name, bm, mat, parent)
    obj.location = loc
    if axis == "X":
        obj.rotation_euler = (0, math.pi / 2, 0)
    elif axis == "-X":
        obj.rotation_euler = (0, -math.pi / 2, 0)
    elif axis == "-Y":
        obj.rotation_euler = (math.pi / 2, 0, 0)
    return smooth(obj)


def tube(b, name, points, radius, mat, parent=None, smooth_path=True):
    """Труба или провод через точки."""
    curve = bpy.data.curves.new(name + "Curve", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth, curve.bevel_resolution, curve.resolution_u, curve.use_fill_caps = radius, 3, 6, True
    spline = curve.splines.new("BEZIER" if smooth_path else "POLY")
    knots = spline.bezier_points if smooth_path else spline.points
    knots.add(len(points) - 1)
    for knot, p in zip(knots, points):
        if smooth_path:
            knot.co = p
            knot.handle_left_type = knot.handle_right_type = "AUTO"
        else:
            knot.co = (*p, 1.0)
    temp = bpy.data.objects.new(name + "Temp", curve)
    b.coll.objects.link(temp)
    mesh = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp, do_unlink=True)
    obj = bpy.data.objects.new(name, mesh)
    b.coll.objects.link(obj)
    mesh.materials.clear()
    mesh.materials.append(mat)
    obj.parent = parent
    return smooth(obj)


def ink(objects, mat, width):
    """Тушь вокруг предметов: вывернутая оболочка."""
    for obj in objects:
        if obj.type != "MESH" or not obj.data.materials or not obj.data.polygons:
            continue
        name = obj.data.materials[0].name
        if name.startswith(("InkHull", "InkWire", "Glass", "Bulb", "LensGlass", "Vent", "GateLight")) or "NoInk" in obj.name:
            continue
        count = len(obj.data.materials)
        obj.data.materials.append(mat)
        shell = obj.modifiers.new("Ink", "SOLIDIFY")
        shell.thickness, shell.offset, shell.use_flip_normals, shell.use_rim, shell.material_offset = width, 1.0, True, False, count
        shell.use_even_offset = True


def gear(b, name, radius, depth, loc, mats, parent, teeth=12):
    """Зубчатый барабан: зубцы, обод, ступица."""
    parts = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        parts.append((a, radius))
    bm = bmesh.new()
    for a, r in parts:
        turn = mathutils.Matrix.Rotation(a, 4, "Y") @ mathutils.Matrix.Translation((r, 0, 0)) @ mathutils.Matrix.Diagonal((0.030, depth * 0.55, 0.026, 1))
        bmesh.ops.create_cube(bm, size=1.0, matrix=turn)
    obj = b._object(name + "Teeth", bm, mats["chrome"], parent)
    obj.location = loc
    lathe(b, name, [(radius, -depth / 2), (radius, depth / 2 - 0.012), (radius - 0.012, depth / 2)], loc, mats["chrome"], parent, "-Y", 32)
    x, y, z = loc
    lathe(b, name + "Hub", [(radius * 0.52, 0), (radius * 0.52, 0.018), (radius * 0.40, 0.030)], (x, y - depth / 2, z), mats["mustard"], parent, "-Y", 24)
    lathe(b, name + "Bolt", [(radius * 0.17, 0), (radius * 0.17, 0.02)], (x, y - depth / 2 - 0.03, z), mats["plum_low"], parent, "-Y", 12)


def film_reel(b, name, center, radius, parent, mats, full=0.80, holes=5):
    """Бобина: обечайка с круглыми окнами, выпуклый обод, намотанная плёнка с витками, ступица на болтах."""
    reel = b.empty(name, center, parent)
    b.cylinder(name + "Film", radius * full, 0.15, (0, 0, 0), mats["film"], reel, axis="Y", segments=56)
    for k in range(3):  # витки поблёскивают
        b.torus(name + "WindNoInk%d" % k, radius * (full - 0.10 - 0.16 * k), 0.007, (0, -0.076, 0), mats["film_line"], reel, axis="Y", segments=40, sides=5)
    for side, y in (("Front", -0.095), ("Back", 0.095)):
        flange = lathe(b, name + side, [(radius * 0.975, -0.012), (radius * 0.975, 0.012)], (0, y, 0), mats["chrome"], reel, "-Y", 64)
        for hole in range(holes):
            a = math.pi / 2 + hole * 2 * math.pi / holes
            for r, far, turn in ((0.235, 0.60, 0.0), (0.062, 0.79, math.pi / holes)):
                cutter = b.cylinder("%s%sCut" % (name, side), radius * r, 0.3, (math.cos(a + turn) * radius * far, y, math.sin(a + turn) * radius * far), None, reel, axis="Y", segments=28)
                b.coll.objects.unlink(cutter)
                b.cutters.objects.link(cutter)
                b.cut(flange, cutter)
        b.torus(name + side + "Rim", radius * 0.975, 0.026, (0, y, 0), mats["chrome"], reel, axis="Y", segments=64, sides=10)
    lathe(b, name + "Hub", [(radius * 0.26, 0.0), (radius * 0.26, 0.05), (radius * 0.22, 0.066)], (0, -0.10, 0), mats["pink"], reel, "-Y", 32)
    lathe(b, name + "Cap", [(radius * 0.12, 0.0), (radius * 0.12, 0.05), (radius * 0.08, 0.07)], (0, -0.16, 0), mats["chrome"], reel, "-Y", 20)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.4
        b.cylinder(name + "Bolt%d" % k, radius * 0.030, 0.02, (math.cos(a) * radius * 0.19, -0.168, math.sin(a) * radius * 0.19), mats["plum_low"], reel, axis="Y", segments=10)
    return reel


def film_can(b, name, radius, loc, mats, band, parent=None, label=None, turn=0.0):
    """Коробка с плёнкой: крышка со ступенькой, цветная лента по борту, наклейка с названием."""
    can = b.empty(name, loc, parent)
    can.rotation_euler = (0, 0, turn)
    lathe(b, name + "Body", [(radius, 0.0), (radius, 0.050), (radius + 0.012, 0.052), (radius + 0.012, 0.092), (radius * 0.90, 0.100), (radius * 0.88, 0.094), (radius * 0.42, 0.094), (radius * 0.40, 0.100), (radius * 0.05, 0.100)], (0, 0, 0), mats["tin"], can, sides=48)
    lathe(b, name + "Band", [(radius + 0.004, 0.012), (radius + 0.004, 0.044)], (0, 0, 0), mats[band], can, sides=48)
    if label:
        sheet = rbox(b, name + "Label", (radius * 1.15, radius * 0.46, 0.008), (0.0, -radius * 0.40, 0.104), mats["cream"], can, r=0.003)
        sheet.rotation_euler = (0, 0, 0.06)
        b.text(name + "TextNoInk", label, radius * 0.30, (0.0, -radius * 0.40, 0.112), mats["red"], can, extrude=0.001, facing="Z")
    return can


# ---------------------------------------------------------------- проектор


def build(b, mats, glow):
    """Аппарат целиком. glow — светящиеся материалы: линза, щели фонаря, лампочка, окошко фильмового канала."""
    before = set(b.coll.objects)
    proj = b.empty("Projector", (-0.10, 1.20, 0.0))
    # Станина: плита на резиновых ножках, колонна с полосами, поворотная голова.
    rbox(b, "Foot", (1.86, 1.24, 0.13), (0.03, 0, 0.145), mats["plum"], proj, r=0.05)
    for x in (-0.76, 0.82):
        for y in (-0.48, 0.48):
            lathe(b, "Puck", [(0.10, 0.0), (0.085, 0.07)], (x, y, 0.045), mats["rubber"], proj, sides=20)
            lathe(b, "FootBolt", [(0.045, 0.0), (0.045, 0.02), (0.03, 0.032)], (x, y, 0.21), mats["chrome"], proj, sides=12)
    wide, deep, low, high = 0.98, 0.86, 0.20, 1.40
    rbox(b, "Column", (wide, deep, high - low), (0.05, 0.02, (high + low) / 2), mats["ivory"], proj, r=0.09, taper=(0.70, 0.76))

    def girdle(name, z, height, mat):
        k = (z - low) / (high - low)
        rbox(b, name, (wide * (1 - 0.30 * k) + 0.022, deep * (1 - 0.24 * k) + 0.022, height), (0.05, 0.02, z), mat, proj, r=0.09, taper=(0.985, 0.985))

    girdle("GirdlePink", 0.36, 0.075, mats["pink"])
    girdle("GirdleGold", 0.46, 0.045, mats["mustard"])
    lathe(b, "Neck", [(0.30, 0.0), (0.33, 0.02), (0.33, 0.06), (0.27, 0.08), (0.27, 0.13)], (0.05, 0.02, 1.38), mats["chrome"], proj, sides=36)
    b.cylinder("TiltAxle", 0.055, 0.98, (0.05, 0.02, 1.435), mats["steel"], proj, axis="X")
    lathe(b, "TiltKnob", [(0.10, 0.0), (0.115, 0.02), (0.115, 0.07), (0.08, 0.09)], (0.50, 0.02, 1.435), mats["mustard"], proj, "X", 10)
    # Корпус: слоновая кость с двумя полосами, ручка сверху.
    rbox(b, "Body", (1.56, 0.92, 0.98), (0.0, 0.0, 1.99), mats["ivory"], proj, r=0.15)
    rbox(b, "BodyPink", (1.572, 0.932, 0.05), (0.0, 0.0, 1.655), mats["pink"], proj, r=0.15)
    tube(b, "Handle", [(0.18, -0.12, 2.46), (0.20, -0.12, 2.60), (0.34, -0.12, 2.64), (0.52, -0.12, 2.64), (0.64, -0.12, 2.58), (0.66, -0.12, 2.46)], 0.032, mats["chrome"], proj)
    tube(b, "HandleGrip", [(0.31, -0.12, 2.64), (0.55, -0.12, 2.64)], 0.046, mats["rubber"], proj)
    # Лентопротяжный механизм за хромированной рамкой.
    rbox(b, "GateFrame", (1.20, 0.07, 0.84), (-0.09, -0.455, 1.99), mats["chrome"], proj, r=0.034)
    rbox(b, "GatePlate", (1.12, 0.07, 0.76), (-0.09, -0.468, 1.99), mats["plum_low"], proj, r=0.034)
    for i, (x, z) in enumerate(((-0.42, 2.14), (0.30, 2.14), (-0.06, 1.74))):
        gear(b, "Sprocket%d" % i, 0.115, 0.09, (x, -0.545, z), mats, proj)
    for i, (x, z) in enumerate(((-0.27, 1.95), (0.15, 1.95), (-0.24, 1.86), (0.12, 1.86))):  # прижимные ролики
        lathe(b, "Roller%d" % i, [(0.036, 0.0), (0.036, 0.06), (0.022, 0.072)], (x, -0.50, z), mats["steel"], proj, "-Y", 16)
    rbox(b, "Gate", (0.17, 0.07, 0.24), (-0.06, -0.52, 2.08), mats["steel"], proj, r=0.02)
    b.box("GateWindow", (0.085, 0.012, 0.065), (-0.06, -0.558, 2.09), glow["gate"], proj, bevel=0.0)
    for x in (-0.60, 0.42):
        for z in (1.66, 2.32):
            b.cylinder("PlateBolt", 0.022, 0.02, (x, -0.508, z), mats["chrome"], proj, axis="Y", segments=10)
    rbox(b, "Plate", (0.36, 0.02, 0.12), (-0.40, -0.512, 1.735), mats["mustard"], proj, r=0.008)
    b.text("PlateTextNoInk", "ЭХО 35", 0.092, (-0.40, -0.524, 1.735), mats["ink"], proj, extrude=0.002, bold=0.001)
    lathe(b, "Gauge", [(0.105, 0.0), (0.105, 0.03), (0.092, 0.045)], (0.32, -0.50, 1.775), mats["chrome"], proj, "-Y", 32)
    lathe(b, "GaugeFace", [(0.080, 0.0), (0.080, 0.004)], (0.32, -0.545, 1.775), mats["cream"], proj, "-Y", 28)
    needle = b.box("GaugeNeedleNoInk", (0.012, 0.006, 0.075), (0.342, -0.552, 1.797), mats["red"], proj, bevel=0.0)
    needle.rotation_euler = (0, 0.8, 0)
    # Пульт на полоске справа: лампочка, кнопки, тумблеры.
    b.sphere("Indicator", 0.045, (0.625, -0.475, 2.33), glow["indicator"], proj)
    for z, mat in ((2.19, "teal"), (2.07, "mustard")):
        lathe(b, "Button", [(0.045, 0.0), (0.045, 0.02), (0.034, 0.03)], (0.625, -0.455, z), mats[mat], proj, "-Y", 18)
    for z in (1.93, 1.80):
        lathe(b, "SwitchRing", [(0.034, 0.0), (0.034, 0.012)], (0.625, -0.455, z), mats["chrome"], proj, "-Y", 14)
        switch = b.cylinder("Switch", 0.014, 0.085, (0.625, -0.495, z + 0.018), mats["chrome"], proj, axis="Y", top=0.020, segments=10)
        switch.rotation_euler = (math.pi / 2 + 0.5, 0, 0)
    # Объектив: ступени, рифлёное кольцо резкости, бленда.
    lathe(b, "LensBase", [(0.27, 0.0), (0.27, 0.05), (0.23, 0.08), (0.23, 0.10)], (-0.77, 0, 2.02), mats["chrome"], proj, "-X")
    lathe(b, "LensBarrel", [(0.185, 0.0), (0.185, 0.50)], (-0.85, 0, 2.02), mats["plum"], proj, "-X")
    lathe(b, "LensFocus", [(0.215, 0.0), (0.225, 0.012), (0.225, 0.118), (0.215, 0.13)], (-0.98, 0, 2.02), mats["mustard"], proj, "-X")
    bm = bmesh.new()
    for k in range(20):
        a = 2 * math.pi * k / 20
        bmesh.ops.create_cube(bm, size=1.0, matrix=mathutils.Matrix.Rotation(a, 4, "X") @ mathutils.Matrix.Translation((0, 0, 0.226)) @ mathutils.Matrix.Diagonal((0.10, 0.030, 0.022, 1)))
    knurl = b._object("LensKnurlNoInk", bm, mats["wood_low"], proj)
    knurl.location = (-1.045, 0, 2.02)
    lathe(b, "LensRing", [(0.205, 0.0), (0.205, 0.045)], (-1.16, 0, 2.02), mats["chrome"], proj, "-X")
    lathe(b, "LensHood", [(0.175, 0.0), (0.245, 0.19), (0.262, 0.20), (0.262, 0.235), (0.20, 0.236)], (-1.215, 0, 2.02), mats["plum"], proj, "-X")
    lathe(b, "LensLip", [(0.268, 0.0), (0.268, 0.03)], (-1.418, 0, 2.02), mats["chrome"], proj, "-X")
    b.cylinder("LensGlass", 0.17, 0.02, (-1.452, 0.0, 2.02), glow["lens"], proj, axis="X")
    b.empty("Lens", (-1.46, 0.0, 2.02), proj)
    lamp_house(b, mats, glow, proj)
    # Кронштейны бобин: литые щёки с ребром.
    for name, points, wide in (("ArmUp", [(0.10, 0.16, 2.44), (0.02, 0.16, 2.86), (-0.12, 0.16, 3.42)], 0.085), ("ArmLow", [(-0.18, -0.05, 1.10), (-0.42, -0.36, 0.96), (-0.62, -0.47, 0.78)], 0.070)):
        tube(b, name, points, wide, mats["plum"], proj)
        tube(b, name + "Rib", [(p[0], p[1] - wide * 0.80, p[2]) for p in points], wide * 0.35, mats["mustard"], proj)
    film_reel(b, "FeedReel", (-0.12, -0.05, 3.42), 0.82, proj, mats, full=0.86)
    film_reel(b, "TakeReel", (-0.62, -0.62, 0.78), 0.58, proj, mats, full=0.66)
    threaded(b, mats, proj)
    stickers(b, mats, proj)
    ink([obj for obj in b.coll.objects if obj not in before], mats["ink"], 0.015)
    return proj


def lamp_house(b, mats, glow, proj):
    """Фонарь: тёмный кожух со светящимися щелями под козырьками, крышка, труба, табличка «ГОРЯЧО»."""
    rbox(b, "LampHouseBody", (0.76, 0.86, 1.14), (1.12, 0.0, 1.98), mats["plum"], proj, r=0.13)
    b.empty("LampHouse", (1.08, -0.6, 1.98), proj)
    rbox(b, "VentFrame", (0.60, 0.05, 0.80), (1.12, -0.425, 1.96), mats["chrome"], proj, r=0.022)
    rbox(b, "VentWell", (0.52, 0.05, 0.72), (1.12, -0.434, 1.96), mats["plum_low"], proj, r=0.02)
    for i in range(5):
        z = 1.67 + i * 0.145
        b.box("Vent%d" % i, (0.45, 0.03, 0.085), (1.12, -0.455, z), glow["vent"], proj, bevel=0.0)
        hood = rbox(b, "Hood%d" % i, (0.48, 0.045, 0.020), (1.12, -0.475, z + 0.064), mats["plum"], proj, r=0.009)
        hood.rotation_euler = (0.55, 0, 0)
    rbox(b, "LampCap", (0.60, 0.68, 0.10), (1.12, 0.0, 2.58), mats["ivory_low"], proj, r=0.04)
    lathe(b, "Chimney", [(0.22, 0.0), (0.22, 0.05), (0.15, 0.10), (0.14, 0.12), (0.14, 0.56)], (1.12, 0.0, 2.62), mats["steel"], proj, sides=28)
    for z in (2.80, 3.06):
        lathe(b, "ChimneyBand", [(0.158, 0.0), (0.158, 0.045)], (1.12, 0.0, z), mats["mustard"], proj, sides=28)
    tube(b, "ChimneyPipe", [(1.12, 0.0, 3.14), (1.12, 0.02, 3.28), (1.12, 0.16, 3.40), (1.12, 0.40, 3.42), (1.12, 1.90, 3.42)], 0.135, mats["steel"], proj)
    lathe(b, "SideKnob", [(0.05, 0.0), (0.05, 0.05), (0.10, 0.055), (0.10, 0.10), (0.07, 0.12)], (1.49, -0.22, 2.24), mats["mustard"], proj, "X", 12)
    tube(b, "DoorHandle", [(1.50, 0.12, 2.18), (1.58, 0.12, 2.16), (1.58, 0.12, 1.84), (1.50, 0.12, 1.82)], 0.022, mats["chrome"], proj)
    tube(b, "Cord", [(1.20, 0.40, 1.52), (1.30, 0.62, 1.10), (1.36, 0.70, 0.30), (1.50, 0.80, 0.07), (2.10, 0.90, 0.07), (2.45, 1.40, 0.30), (2.45, 1.66, 1.20)], 0.030, mats["rubber"], proj)


def threaded(b, mats, proj):
    """Лента: с верхней бобины под первый барабан, петлёй через окошко на второй, под третьим и на приёмную."""
    path = [(-0.62, -0.05, 3.10), (-0.70, -0.10, 2.90), (-0.70, -0.36, 2.60), (-0.62, -0.57, 2.34), (-0.565, -0.575, 2.14), (-0.42, -0.575, 1.995), (-0.28, -0.575, 2.08),
            (-0.07, -0.585, 2.29), (0.12, -0.575, 2.24), (0.165, -0.575, 2.10), (0.30, -0.575, 1.995), (0.40, -0.575, 1.88), (0.18, -0.575, 1.66), (-0.06, -0.575, 1.595),
            (-0.30, -0.58, 1.60), (-0.58, -0.59, 1.53), (-0.76, -0.60, 1.40), (-0.84, -0.62, 1.22), (-0.86, -0.62, 1.05)]
    points = [V(p) for p in path]
    rows, marks = [], []
    for i in range(1, len(points) - 2):
        p0, p1, p2, p3 = points[i - 1 : i + 3]
        for step in range(8):
            t = step / 8
            at = 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t**3)
            rows.append((at + V((0, -0.045, 0)), at + V((0, 0.045, 0))))
            marks.append((at + V((0, -0.052, 0.004)), at + V((0, -0.036, 0.004))))
    b.strip("ThreadedNoInk", rows, mats["film"], proj)
    b.strip("ThreadedHolesNoInk", marks, mats["cream"], proj, dashed=True)


def stickers(b, mats, proj):
    """Наклейки проката и записка Лео самому себе: проектор уже чинили пинком."""
    spot = b.empty("StickerEcho", (0.13, -0.336, 1.29), proj)
    spot.rotation_euler = (-0.08, -0.10, 0)
    rbox(b, "Sticker", (0.25, 0.010, 0.15), (0, 0, 0), mats["cream"], spot, r=0.004)
    b.box("StickerInNoInk", (0.21, 0.010, 0.11), (0, -0.004, 0), mats["teal"], spot, bevel=0.0)
    for dx in (-0.05, 0.05):
        b.cylinder("StickerHoleNoInk", 0.026, 0.014, (dx, -0.006, 0.0), mats["cream"], spot, axis="Y", segments=16)
    note = b.empty("Note", (0.07, -0.382, 0.93), proj)
    note.rotation_euler = (-0.08, 0.07, 0)
    rbox(b, "NoteSheet", (0.56, 0.010, 0.38), (0, 0, 0), mats["note"], note, r=0.004)
    b.text("NoteANoInk", "НЕ", 0.170, (0, -0.009, 0.085), mats["red"], note, extrude=0.002, bold=0.002)
    b.text("NoteBNoInk", "ПИНАТЬ", 0.140, (0, -0.009, -0.075), mats["red"], note, extrude=0.002)
    tape = b.box("NoteTapeNoInk", (0.17, 0.014, 0.05), (0.02, -0.003, 0.18), mats["ivory_low"], note, bevel=0.0)
    tape.rotation_euler = (0, -0.12, 0)


# ---------------------------------------------------------------- тележка, стол, пол


def cart(b, mats):
    """Тележка механика: гнутая рама, полки с бортиком, колёса на вилках, бобины и коробки следующей части."""
    before = set(b.coll.objects)
    root = b.empty("Cart", (1.75, 0.10, 0.0))
    for y in (-0.31, 0.31):
        tube(b, "CartFrame", [(-0.50, y, 0.16), (-0.50, y, 0.60), (-0.50, y, 0.98)], 0.026, mats["chrome"], root)
        tube(b, "CartBow", [(0.50, y, 0.16), (0.50, y, 0.90), (0.54, y, 1.16), (0.66, y, 1.24)], 0.026, mats["chrome"], root)
    tube(b, "CartGrip", [(0.66, -0.31, 1.24), (0.66, 0.31, 1.24)], 0.036, mats["pink"], root)
    for z in (0.36, 0.94):
        rbox(b, "CartShelf", (1.10, 0.70, 0.05), (0, 0, z), mats["ivory"], root, r=0.022)
        rbox(b, "CartLip", (1.12, 0.03, 0.09), (0, -0.345, z + 0.02), mats["teal"], root, r=0.013)
    for x in (-0.50, 0.50):
        for y in (-0.31, 0.31):
            rbox(b, "CartFork", (0.05, 0.075, 0.12), (x, y, 0.15), mats["steel"], root, r=0.012)
            lathe(b, "CartWheel", [(0.075, -0.022), (0.088, -0.012), (0.088, 0.012), (0.075, 0.022)], (x, y, 0.09), mats["rubber"], root, "-Y", 22)
            lathe(b, "CartHub", [(0.036, 0.0), (0.030, 0.012)], (x, y - 0.024, 0.09), mats["chrome"], root, "-Y", 14)
    for i, (x, y, turn, r) in enumerate(((-0.22, 0.04, 0.10, 0.39), (0.26, -0.04, -0.12, 0.36))):
        holder = b.empty("CartReelHolder%d" % i, (x, y, 0.97 + r), root)
        holder.rotation_euler = (0.10, 0, turn)
        film_reel(b, "CartReel%d" % i, (0, 0, 0), r, holder, mats, full=0.84 if i else 0.70)
    for i, band in enumerate(("pink", "teal", "mustard")):
        film_can(b, "CartCan%d" % i, 0.29, (0.02 * i, 0.0, 0.39 + i * 0.104), mats, band, root)
    ink([obj for obj in b.coll.objects if obj not in before], mats["ink"], 0.013)


def desk(b, mats, glow):
    """Стол у стены: лампа на гнутой ножке, коробки с плёнкой, кружка."""
    before = set(b.coll.objects)
    rbox(b, "TableTop", (1.14, 0.98, 0.07), (-2.42, -1.35, 0.985), mats["wood"], r=0.025)
    rbox(b, "TableApron", (1.00, 0.84, 0.12), (-2.42, -1.35, 0.90), mats["wood_low"], r=0.02)
    for dx, dy in ((-0.44, -0.37), (0.44, -0.37), (-0.44, 0.37), (0.44, 0.37)):
        lathe(b, "TableLeg", [(0.030, 0.0), (0.050, 0.55), (0.050, 0.84)], (-2.42 + dx, -1.35 + dy, 0.05), mats["wood_low"], sides=14)
    for i, band in enumerate(("pink", "teal", "mustard")):
        film_can(b, "TableCan%d" % i, 0.32, (-2.60 + i * 0.025, -1.47, 1.022 + i * 0.104), mats, band, turn=0.3 * i)
    lathe(b, "LampBase", [(0.15, 0.0), (0.15, 0.03), (0.06, 0.055), (0.035, 0.07)], (-2.10, -1.16, 1.02), mats["mustard"], sides=28)
    tube(b, "LampArm", [(-2.10, -1.16, 1.07), (-2.06, -1.16, 1.30), (-2.12, -1.17, 1.54), (-2.26, -1.18, 1.62)], 0.022, mats["chrome"])
    shade = lathe(b, "LampShade", [(0.25, -0.14), (0.235, -0.10), (0.13, 0.10), (0.07, 0.13), (0.05, 0.16)], (-2.30, -1.18, 1.54), mats["pink"], sides=32)
    shade.rotation_euler = (0, 0.42, 0)
    b.sphere("Bulb", 0.07, (-2.34, -1.18, 1.45), glow["bulb"])
    b.empty("LampBulb", (-2.36, -1.18, 1.40))
    ink([obj for obj in b.coll.objects if obj not in before], mats["ink"], 0.013)


def pizza(b, mats, loc, turn):
    """Коробка с последними кусками: крышка с печатью пиццерии, жирное пятно, растаявший сыр."""
    before = set(b.coll.objects)
    box = b.empty("PizzaBox", loc)
    box.rotation_euler = (0, 0, turn)
    rbox(b, "PizzaBase", (0.68, 0.68, 0.030), (0, 0, 0.015), mats["card"], box, r=0.008)
    for x, y, w, d in ((0, -0.33, 0.68, 0.02), (-0.33, 0, 0.02, 0.68), (0.33, 0, 0.02, 0.68)):
        rbox(b, "PizzaWall", (w, d, 0.085), (x, y, 0.05), mats["card_low"], box, r=0.008)
    b.cylinder("PizzaGreaseNoInk", 0.25, 0.004, (0.02, 0.02, 0.032), mats["card_low"], box, segments=28)
    lid = b.empty("PizzaLid", (0, 0.345, 0.05), box)
    lid.rotation_euler = (-0.30, 0, 0)
    rbox(b, "PizzaLidSheet", (0.68, 0.024, 0.66), (0, 0, 0.33), mats["card"], lid, r=0.008)
    b.cylinder("PizzaSealNoInk", 0.215, 0.008, (0, -0.013, 0.35), mats["red"], lid, axis="Y", segments=36)
    b.cylinder("PizzaSealInNoInk", 0.185, 0.010, (0, -0.014, 0.35), mats["cream"], lid, axis="Y", segments=36)
    b.text("PizzaTextNoInk", "ПИЦЦА", 0.115, (0, -0.021, 0.35), mats["red"], lid, extrude=0.002, bold=0.002)
    for i, spin in enumerate((0.35, 1.25, 2.95)):
        piece = b.empty("Slice%d" % i, (0.02, -0.02, 0.034), box)
        piece.rotation_euler = (0, 0, spin)
        points = [(0.03, 0.0)] + [(0.27 * math.cos(a), 0.27 * math.sin(a)) for a in (-0.40 + 0.16 * k for k in range(6))]
        b.prism("PizzaDough", points, 0.026, (0, 0, 0), mats["crust"], piece)
        inner = [(0.055, 0.0)] + [(0.235 * math.cos(a), 0.235 * math.sin(a)) for a in (-0.35 + 0.14 * k for k in range(6))]
        b.prism("PizzaCheeseNoInk", inner, 0.012, (0, 0, 0.026), mats["cheese"], piece)
        tube(b, "PizzaCrust", [(0.262 * math.cos(a), 0.262 * math.sin(a), 0.026) for a in (-0.40, -0.13, 0.13, 0.40)], 0.026, mats["crust"], piece)
        for px, py in ((0.12, 0.01), (0.185, -0.040), (0.19, 0.045)):
            b.cylinder("SalamiNoInk", 0.024, 0.010, (px, py, 0.041), mats["red"], piece, segments=14)
    ink([obj for obj in b.coll.objects if obj not in before], mats["ink"], 0.010)
