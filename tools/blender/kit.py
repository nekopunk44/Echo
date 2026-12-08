"""Общие инструменты сборки диорам меню ECHO в Blender: материалы, коробки, цилиндры, вырезы, 3D-текст,
склейка мелочей в одну сетку, бобина и экспорт в glb.

Подключается из скриптов сцен: они кладут папку tools/blender в sys.path и делают import kit.
Оси Blender: Z вверх; камера игры смотрит из угла (+x, -y), видимые стены — x = -3 и y = +3.
"""

import math
import os

import bmesh
import bpy
import mathutils

REPO = r"C:\Users\Admin\Desktop\echo"
for _candidate in (os.path.join(os.path.dirname(globals().get("__file__", "")), "..", ".."), REPO):
    if os.path.isdir(os.path.join(_candidate, "assets")):
        REPO = os.path.abspath(_candidate)
        break
FONT_PATH = os.path.join(REPO, "assets", "fonts", "Exo2.ttf")
WALL_H = 7.0


def srgb(hex_color):
    """Цвет из hex (sRGB) в линейный для Base Color."""
    value = hex_color.lstrip("#")
    rgb = [int(value[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb) + (1.0,)


def material(name, color, rough=0.8, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if hasattr(m, "use_nodes") and not m.use_nodes:
        m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = srgb(color)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit:
        bsdf.inputs["Emission Color"].default_value = srgb(emit)
        bsdf.inputs["Emission Strength"].default_value = strength
    else:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    m.diffuse_color = srgb(color)
    return m


def new_scene(name):
    """Чистая сцена с этим именем: старые объекты и пустые сетки прошлой сборки убираются."""
    scene = bpy.data.scenes.get(name)
    if scene is not None:
        for obj in list(scene.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for coll in list(scene.collection.children):
            bpy.data.collections.remove(coll)
    else:
        scene = bpy.data.scenes.new(name)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for curve in list(bpy.data.curves):
        if curve.users == 0:
            bpy.data.curves.remove(curve)
    bpy.context.window.scene = scene
    return scene


def preview_camera(scene, target, view_size, direction=(1.0, -1.0, 0.88)):
    """Ортокамера Blender с кадром как у меню в Godot: сцену можно проверить глазами, не выходя из Blender.

    В glb камера не попадает (export_cameras=False).
    """
    data = bpy.data.cameras.get(scene.name + "Cam") or bpy.data.cameras.new(scene.name + "Cam")
    data.type = "ORTHO"
    data.ortho_scale = view_size
    data.sensor_fit = "VERTICAL"
    data.clip_start = 0.1
    data.clip_end = 200.0
    cam = bpy.data.objects.new(scene.name + "Cam", data)
    scene.collection.objects.link(cam)
    d = mathutils.Vector(direction).normalized()
    cam.location = mathutils.Vector(target) + d * 40.0
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    return cam


def export(scene, relative_path):
    out = os.path.join(REPO, relative_path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.context.window.scene = scene
    for obj in scene.objects:
        obj.select_set(False)
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        use_visible=True,
        use_active_scene=True,
        export_apply=True,
        export_yup=True,
        export_lights=False,
        export_cameras=False,
    )
    print("exported", relative_path, os.path.getsize(out))


class Builder:
    def __init__(self, scene):
        self.scene = scene
        self.coll = scene.collection
        self.cutters = bpy.data.collections.new("Cutters")
        scene.collection.children.link(self.cutters)
        self._font = None

    def finish(self):
        self.cutters.hide_viewport = True
        self.cutters.hide_render = True

    def _object(self, name, bm, mat, parent=None, cutter=False):
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        (self.cutters if cutter else self.coll).objects.link(obj)
        if mat is not None:
            mesh.materials.append(mat)
        if parent is not None:
            obj.parent = parent
        for poly in mesh.polygons:
            poly.use_smooth = False
        return obj

    def _bevel(self, obj, width):
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = width
        mod.segments = 2
        mod.limit_method = "ANGLE"

    def box(self, name, size, loc, mat, parent=None, bevel=0.02, cutter=False):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= size[0]
            v.co.y *= size[1]
            v.co.z *= size[2]
        obj = self._object(name, bm, mat, parent, cutter)
        obj.location = loc
        if bevel > 0 and not cutter:
            self._bevel(obj, bevel)
        return obj

    def cylinder(self, name, radius, depth, loc, mat, parent=None, axis="Z", top=None, segments=40, bevel=0.0):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segments,
            radius1=radius, radius2=radius if top is None else top, depth=depth,
        )
        obj = self._object(name, bm, mat, parent)
        obj.location = loc
        if axis == "X":
            obj.rotation_euler = (0, math.pi / 2, 0)
        elif axis == "Y":
            obj.rotation_euler = (math.pi / 2, 0, 0)
        if bevel > 0:
            self._bevel(obj, bevel)
        for poly in obj.data.polygons:
            poly.use_smooth = len(poly.vertices) == 4
        return obj

    def sphere(self, name, radius, loc, mat, parent=None, scale=(1, 1, 1)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=radius)
        obj = self._object(name, bm, mat, parent)
        obj.location = loc
        obj.scale = scale
        for poly in obj.data.polygons:
            poly.use_smooth = True
        return obj

    def empty(self, name, loc, parent=None):
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_size = 0.2
        self.coll.objects.link(obj)
        obj.location = loc
        if parent is not None:
            obj.parent = parent
        return obj

    def light(self, color, energy, reach, loc, parent=None, shadow=False, kind="Light"):
        """Точка, где Godot поставит лампу: цвет, яркость и радиус (в сотых) зашиты в имя.

        Точки в именах Godot не пропускает, поэтому числа целые. kind="Spot" — прожектор, светит вдоль
        локальной оси +Y пустышки.
        """
        prefix = kind + ("Shadow" if shadow else "")
        name = "%s_%s_%d_%d" % (prefix, color.lstrip("#"), round(energy * 100), round(reach * 100))
        return self.empty(name, loc, parent)

    def merged(self, name, parts, mats, parent=None, bevel=0.0):
        """Много коробок одной сеткой: parts — (размер, центр, индекс материала[, поворот по Z]).

        Телефон рисует такую сетку за один вызов на материал, а не за вызов на каждую коробку.
        """
        bm = bmesh.new()
        for part in parts:
            size, loc, mat_index = part[0], part[1], part[2]
            turn = part[3] if len(part) > 3 else 0.0
            matrix = (
                mathutils.Matrix.Translation(loc)
                @ mathutils.Matrix.Rotation(turn, 4, "Z")
                @ mathutils.Matrix.Diagonal((size[0], size[1], size[2], 1.0))
            )
            result = bmesh.ops.create_cube(bm, size=1.0, matrix=matrix)
            faces = {f for v in result["verts"] for f in v.link_faces}
            for face in faces:
                face.material_index = mat_index
        obj = self._object(name, bm, None, parent)
        for m in mats:
            obj.data.materials.append(m)
        if bevel > 0:
            self._bevel(obj, bevel)
        return obj

    def blobs(self, name, items, mats, parent=None):
        """Россыпь шариков одной сеткой (попкорн, кукуруза): items — (центр, радиус, индекс материала)."""
        bm = bmesh.new()
        for loc, radius, mat_index in items:
            result = bmesh.ops.create_icosphere(
                bm, subdivisions=1, radius=radius, matrix=mathutils.Matrix.Translation(loc)
            )
            faces = {f for v in result["verts"] for f in v.link_faces}
            for face in faces:
                face.material_index = mat_index
        obj = self._object(name, bm, None, parent)
        for m in mats:
            obj.data.materials.append(m)
        return obj

    def ribbon(self, name, points, across, mat, parent=None):
        """Лента по точкам: across — половина ширины вектором (провод гирлянды)."""
        side = mathutils.Vector(across)
        return self.strip(name, [(mathutils.Vector(p) - side, mathutils.Vector(p) + side) for p in points], mat, parent)

    def strip(self, name, rows, mat, parent=None, dashed=False):
        """Лента по парам точек её краёв; dashed — через одну (перфорация плёнки)."""
        bm = bmesh.new()
        made = [(bm.verts.new(a), bm.verts.new(c)) for a, c in rows]
        for i, (a, c) in enumerate(zip(made, made[1:])):
            if not dashed or i % 2 == 0:
                bm.faces.new((a[0], c[0], c[1], a[1]))
        obj = self._object(name, bm, mat, parent)
        thick = obj.modifiers.new("Thick", "SOLIDIFY")  # без толщины одна сторона ленты пропадает
        thick.thickness = 0.006
        thick.offset = 0.0
        return obj

    def prism(self, name, outline, height, loc, mat, parent=None):
        """Плоская фигура по контуру (x, y) с толщиной."""
        bm = bmesh.new()
        face = bm.faces.new([bm.verts.new((x, y, 0.0)) for x, y in outline])
        up = bmesh.ops.extrude_face_region(bm, geom=[face])
        bmesh.ops.translate(bm, vec=(0, 0, height), verts=[v for v in up["geom"] if isinstance(v, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj = self._object(name, bm, mat, parent)
        obj.location = loc
        return obj

    def torus(self, name, major, minor, loc, mat, parent=None, axis="Z", segments=40, sides=10):
        """Кольцо: обод, проушина, бублик-основание."""
        bm = bmesh.new()
        rings = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            ring = []
            for j in range(sides):
                c = 2 * math.pi * j / sides
                r = major + minor * math.cos(c)
                ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), minor * math.sin(c))))
            rings.append(ring)
        for i in range(segments):
            a, c = rings[i], rings[(i + 1) % segments]
            for j in range(sides):
                bm.faces.new((a[j], c[j], c[(j + 1) % sides], a[(j + 1) % sides]))
        obj = self._object(name, bm, mat, parent)
        obj.location = loc
        if axis == "X":
            obj.rotation_euler = (0, math.pi / 2, 0)
        elif axis == "Y":
            obj.rotation_euler = (math.pi / 2, 0, 0)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        return obj

    def striped_cylinder(self, name, radius, depth, loc, mats, parent=None, top=None, segments=24, every=2):
        """Цилиндр (или конус) в продольную полоску из двух материалов: стакан, ведёрко, тент."""
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segments,
            radius1=radius, radius2=radius if top is None else top, depth=depth,
        )
        for face in bm.faces:
            if len(face.verts) != 4:
                face.material_index = 0
                continue
            center = face.calc_center_median()
            sector = int((math.atan2(center.y, center.x) + math.pi) / (2 * math.pi) * segments)
            face.material_index = (sector // every) % 2
        obj = self._object(name, bm, None, parent)
        for m in mats:
            obj.data.materials.append(m)
        obj.location = loc
        return obj

    def text(self, name, body, size, loc, mat, parent=None, extrude=0.02, facing="-Y", align="CENTER", bold=0.0):
        """Объёмная надпись шрифтом игры (Exo 2): вывески, меню, таблички. bold — утолщение контура в метрах."""
        if self._font is None:
            self._font = bpy.data.fonts.load(FONT_PATH, check_existing=True)
        curve = bpy.data.curves.new(name + "Curve", type="FONT")
        curve.body = body
        curve.font = self._font
        curve.size = size
        curve.extrude = extrude
        curve.offset = bold
        curve.resolution_u = 3  # мелкие буквы на телефоне не отличить от гладких, а вершин втрое меньше
        curve.align_x = align
        curve.align_y = "CENTER"
        temp = bpy.data.objects.new(name + "Temp", curve)
        self.coll.objects.link(temp)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(temp.evaluated_get(depsgraph))
        bpy.data.objects.remove(temp, do_unlink=True)
        obj = bpy.data.objects.new(name, mesh)
        self.coll.objects.link(obj)
        mesh.materials.clear()
        mesh.materials.append(mat)
        if parent is not None:
            obj.parent = parent
        obj.location = loc
        # Текст лежит в плоскости XY; разворачиваем лицом к нужной стороне.
        if facing == "-Y":
            obj.rotation_euler = (math.pi / 2, 0, 0)
        elif facing == "+X":
            obj.rotation_euler = (math.pi / 2, 0, math.pi / 2)
        return obj  # facing="Z" — надпись лежит лицом вверх

    def sector_cutter(self, name, r_in, r_out, start, span, depth):
        """Вырез в диске бобины: кольцевой сектор, вытянутый по Y."""
        bm = bmesh.new()
        steps = 10
        ring = []
        for i in range(steps + 1):
            a = start + span * i / steps
            ring.append((math.cos(a) * r_out, math.sin(a) * r_out))
        for i in range(steps, -1, -1):
            a = start + span * i / steps
            ring.append((math.cos(a) * r_in, math.sin(a) * r_in))
        front = [bm.verts.new((x, -depth / 2, z)) for x, z in ring]
        back = [bm.verts.new((x, depth / 2, z)) for x, z in ring]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        n = len(ring)
        for i in range(n):
            bm.faces.new((front[i], front[(i + 1) % n], back[(i + 1) % n], back[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self._object(name, bm, None, cutter=True)

    def cut(self, target, cutter):
        mod = target.modifiers.new("Cut_" + cutter.name, "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter
        # Фаска должна идти после выреза, чтобы края окон тоже получили блик.
        for m in list(target.modifiers):
            if m.type == "BEVEL":
                target.modifiers.move(list(target.modifiers).index(m), len(target.modifiers) - 1)


def build_reel(b, name, center, radius, parent, mats):
    """Бобина: плёнка между двумя металлическими дисками с тремя окнами, ступица."""
    reel = b.empty(name, center, parent)
    b.cylinder(name + "Film", radius * 0.82, 0.16, (0, 0, 0), mats["film"], reel, axis="Y", segments=48)
    for side, y in (("Front", -0.1), ("Back", 0.1)):
        flange = b.cylinder(name + side, radius, 0.03, (0, y, 0), mats["reel"], reel, axis="Y", segments=64, bevel=0.008)
        for hole in range(3):
            cutter = b.sector_cutter(
                "%s%sHole%d" % (name, side, hole), radius * 0.32, radius * 0.86, hole * 2 * math.pi / 3 + 0.25, 1.35, 0.2
            )
            cutter.parent = reel
            cutter.location = (0, y, 0)
            b.cut(flange, cutter)
    b.cylinder(name + "Hub", radius * 0.17, 0.3, (0, 0, 0), mats["metal_dark"], reel, axis="Y", segments=24)
    b.cylinder(name + "Cap", radius * 0.09, 0.32, (0, 0, 0), mats["metal_light"], reel, axis="Y", segments=16)
    return reel


def shell(b, mats, port=None, skip_left=()):
    """Пол и две стены, уходящие за края кадра. port — (центр y, z, ширина, высота) окна в левой стене."""
    for i in range(20):
        y = -6.75 + i * 0.5
        b.box("Plank%02d" % i, (10.4, 0.47, 0.06), (2.0, y, 0.03), mats["floor_b" if i % 2 else "floor_a"], bevel=0.012)
    left = b.box("WallLeft", (0.3, 10.6, WALL_H), (-3.05, -1.85, WALL_H / 2), mats["wall"], bevel=0.02)
    if port is not None:
        cutter = b.box("PortCut", (0.6, port[2], port[3]), (-3.05, port[0], port[1]), None, cutter=True)
        b.cut(left, cutter)
    b.box("WallBack", (10.6, 0.3, WALL_H), (1.85, 3.15, WALL_H / 2), mats["wall"], bevel=0.02)
    b.box("WainscotLeft", (0.06, 10.2, 1.3), (-2.87, -1.9, 0.65), mats["wainscot"], bevel=0.01)
    b.box("WainscotBack", (10.2, 0.06, 1.3), (2.05, 2.97, 0.65), mats["wainscot"], bevel=0.01)
    b.box("RailLeft", (0.1, 10.2, 0.07), (-2.86, -1.9, 1.33), mats["trim"], bevel=0.01)
    b.box("RailBack", (10.2, 0.1, 0.07), (2.05, 2.96, 1.33), mats["trim"], bevel=0.01)
    b.box("Cornice", (0.12, 10.2, 0.12), (-2.85, -1.9, 4.6), mats["trim"], bevel=0.01)
    b.box("CorniceBack", (10.2, 0.12, 0.12), (2.05, 2.95, 4.6), mats["trim"], bevel=0.01)
