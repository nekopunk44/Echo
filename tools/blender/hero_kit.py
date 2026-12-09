"""Мастерская героев: из чего собирается рисованная фигура (tools/blender/heroes.py).

Фигура стоит на трёх системах координат — таз, грудь, голова; каждую можно наклонить и повернуть отдельно, поэтому
поза живая. +X — вперёд, +Y — левая рука, +Z — вверх. Любая деталь ставится точкой в своей системе: C @ V((x, y, z)).
"""

import math

import bmesh
import bpy
import kit
import mathutils

V = mathutils.Vector
LIGHT = V((-0.45, -0.62, 0.64)).normalized()


# Из чего сделана поверхность: рисунок ткани кладёт tools/art/hero_print.py, номера там те же.
PLAIN, SKIN, HAIR, SATIN, COTTON, RIB, DENIM, CANVAS, RUBBER, TAILOR, STEEL = range(11)
FLOW = 0.32  # метров в одном обороте карты течения
SHADOWS = {"far": 0.0}  # на сколько метров детали затеняют друг друга; 0 — свет зависит только от наклона (герои)


def flat(name, color, kind=PLAIN):
    """Ровный цвет; другие узлы того же материала отдают карту света и карту течения (см. show())."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    paint = nodes.new("ShaderNodeEmission")
    paint.name = "Paint"
    paint.inputs[0].default_value = kit.srgb(color)
    geometry = nodes.new("ShaderNodeNewGeometry")

    def dot(a, axis):
        node = nodes.new("ShaderNodeVectorMath")
        node.operation = "DOT_PRODUCT"
        links.new(geometry.outputs[a], node.inputs[0])
        if isinstance(axis, str):
            links.new(geometry.outputs[axis], node.inputs[1])
        else:
            node.inputs[1].default_value = axis
        half = nodes.new("ShaderNodeMath")
        half.operation = "MULTIPLY_ADD"
        links.new(node.outputs["Value"], half.inputs[0])
        half.inputs[1].default_value = 0.5
        half.inputs[2].default_value = 0.5
        return half.outputs[0]

    mix = nodes.new("ShaderNodeCombineColor")
    if SHADOWS["far"] > 0:  # луч к свету упирается в соседнюю деталь — там тень; щели и стыки темнее сами
        shade = nodes.new("ShaderNodeAmbientOcclusion")
        shade.samples = 24
        shade.inputs["Distance"].default_value = SHADOWS["far"]
        aim = nodes.new("ShaderNodeVectorMath")
        aim.operation = "ADD"
        aim.inputs[1].default_value = LIGHT * 1.4
        links.new(geometry.outputs["Normal"], aim.inputs[0])
        turn = nodes.new("ShaderNodeVectorMath")
        turn.operation = "NORMALIZE"
        links.new(aim.outputs[0], turn.inputs[0])
        links.new(turn.outputs[0], shade.inputs["Normal"])
        floor = nodes.new("ShaderNodeMath")
        floor.operation = "MULTIPLY_ADD"
        floor.inputs[1].default_value = 0.72
        floor.inputs[2].default_value = 0.28
        links.new(shade.outputs["AO"], floor.inputs[0])
        lit = nodes.new("ShaderNodeMath")
        lit.operation = "MULTIPLY"
        links.new(floor.outputs[0], lit.inputs[0])
        links.new(dot("Normal", LIGHT), lit.inputs[1])
        links.new(lit.outputs[0], mix.inputs[0])
    else:
        links.new(dot("Normal", LIGHT), mix.inputs[0])
    links.new(dot("Normal", "Incoming"), mix.inputs[1])
    links.new(dot("Normal", V((1, 0, 0))), mix.inputs[2])
    light = nodes.new("ShaderNodeEmission")
    light.name = "Light"
    links.new(mix.outputs[0], light.inputs[0])
    # Течение: вдоль детали, поперёк неё и номер поверхности — по нему рисуются волокна, рубчик и штриховка.
    where = nodes.new("ShaderNodeUVMap")
    where.uv_map = "Flow"
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(where.outputs[0], split.inputs[0])
    pack = nodes.new("ShaderNodeCombineColor")
    for i, axis in enumerate("XY"):
        turn = nodes.new("ShaderNodeMath")
        turn.operation = "FRACT"
        step = nodes.new("ShaderNodeMath")
        step.operation = "DIVIDE"
        step.inputs[1].default_value = FLOW
        links.new(split.outputs[axis], step.inputs[0])
        links.new(step.outputs[0], turn.inputs[0])
        links.new(turn.outputs[0], pack.inputs[i])
    pack.inputs[2].default_value = (kind + 0.5) / 16.0
    flow = nodes.new("ShaderNodeEmission")
    flow.name = "Flow"
    links.new(pack.outputs[0], flow.inputs[0])
    out = nodes.new("ShaderNodeOutputMaterial")
    out.name = "Out"
    links.new(paint.outputs[0], out.inputs[0])
    return m


def show(which):
    """Все материалы разом: "Paint" — цвета, "Light" — карта света, "Flow" — карта течения."""
    for m in bpy.data.materials:
        if m.node_tree and "Paint" in m.node_tree.nodes:
            m.node_tree.links.new(m.node_tree.nodes[which].outputs[0], m.node_tree.nodes["Out"].inputs[0])


def place(at, pitch=0.0, roll=0.0, yaw=0.0):
    """Система координат: pitch — кивок вперёд, roll — на бок (плюс — левым боком вверх), yaw — поворот влево."""
    return (
        mathutils.Matrix.Translation(V(at))
        @ mathutils.Matrix.Rotation(yaw, 4, "Z")
        @ mathutils.Matrix.Rotation(pitch, 4, "Y")
        @ mathutils.Matrix.Rotation(roll, 4, "X")
    )


def curve(points, per=6):
    """Гладкая линия через точки (Катмулл — Ром) и доля пути каждой."""
    p = [V(q) for q in points]
    if len(p) == 2:
        return [p[0].lerp(p[1], i / per) for i in range(per + 1)], [i / per for i in range(per + 1)]
    out, share = [], []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            share.append((i + t) / (len(p) - 1))
    return out + [p[-1]], share + [1.0]


def along(values, share):
    at = share * (len(values) - 1)
    i = min(int(at), len(values) - 2)
    t = at - i
    t = t * t * (3 - 2 * t)
    return values[i] * (1 - t) + values[i + 1] * t


def bent(shoulder, hand, first, second, pole):
    """Локоть или колено конечности, которая тянется к точке hand; pole — куда выставлен сустав."""
    shoulder, hand = V(shoulder), V(hand)
    way = hand - shoulder
    gap = min(way.length, first + second - 0.003)
    near = (first * first - second * second + gap * gap) / (2 * gap)
    out = math.sqrt(max(0.0, first * first - near * near))
    axis = way.normalized()
    pole = V(pole)
    pole = (pole - axis * pole.dot(axis)).normalized()
    return shoulder + axis * near + pole * out, shoulder + axis * gap


def running_foot(p, reach, lift, stance=0.44):
    """Стопа в беге: p — доля шага. Возвращает (вперёд, вверх, наклон носка вниз)."""
    p %= 1.0
    if p < stance:
        t = p / stance
        return reach * (1 - 2 * t), 0.0, -0.22 * max(0.0, 1 - t * 5) + 0.75 * max(0.0, (t - 0.62) / 0.38)
    t = (p - stance) / (1 - stance)
    ease = t * t * (3 - 2 * t)
    return -reach + 2 * reach * ease, lift * math.sin(math.pi * min(1.0, t * 1.12)) ** 0.85, 0.75 * (1 - t) ** 1.5 + 0.55 * math.sin(math.pi * t) - 0.22 * t


class Figure:
    def __init__(self, scene, ink):
        self.scene = scene
        self.ink = ink
        self.root = bpy.data.objects.new("Root", None)
        scene.collection.objects.link(self.root)

    def mesh(self, bm, material, line=0.016, smooth=True):
        data = bpy.data.meshes.new("Part")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(data)
        bm.free()
        for poly in data.polygons:
            poly.use_smooth = smooth
        obj = bpy.data.objects.new("Part", data)
        self.scene.collection.objects.link(obj)
        obj.parent = self.root
        data.materials.append(material)
        if line > 0:
            data.materials.append(self.ink)
            shell = obj.modifiers.new("Ink", "SOLIDIFY")
            shell.thickness = line
            shell.offset = 1.0
            shell.use_flip_normals = True
            shell.use_rim = False
            shell.material_offset = 1
        return obj

    @staticmethod
    def skin(bm, rings, caps=True, loop=False, flow=None):
        """Обтянуть кольца. flow — (путь до кольца, длина окружности) каждого: по ним ложится рисунок ткани."""
        n = len(rings[0])
        uv = bm.loops.layers.uv.new("Flow")
        pairs = list(range(len(rings) - (0 if loop else 1)))
        for i in pairs:
            a, b = rings[i], rings[(i + 1) % len(rings)]
            for k in range(n):
                face = bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
                if flow:
                    round_a = round_b = max(flow[i][1], flow[(i + 1) % len(rings)][1])
                    corners = ((flow[i][0], round_a * k / n), (flow[i][0], round_a * (k + 1) / n), (flow[(i + 1) % len(rings)][0], round_b * (k + 1) / n), (flow[(i + 1) % len(rings)][0], round_b * k / n))
                    for corner, value in zip(face.loops, corners):
                        corner[uv].uv = value
        if caps and not loop:
            bm.faces.new(list(reversed(rings[0])))
            bm.faces.new(rings[-1])

    def tube(self, points, radii, material, line=0.016, squash=1.0, up=(0, 0, 1), sides=20, caps=True, per=6, twist=0.0):
        """Рука, штанина, прядь, лямка: труба по гладкой линии с меняющейся толщиной; squash сплющивает по up,
        twist закручивает плоскую ленту вдоль длины."""
        path, share = curve(points, per)
        up = V(up)
        rows = []
        for i, at in enumerate(path):
            tangent = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            side = tangent.cross(up)
            side = side.normalized() if side.length > 0.02 else tangent.cross(V((0, 1, 0.1))).normalized()
            high = side.cross(tangent).normalized()
            if twist:
                a = twist * math.sin(share[i] * math.pi * 5)
                side, high = side * math.cos(a) + high * math.sin(a), high * math.cos(a) - side * math.sin(a)
            rows.append((at, tangent, side, high, max(0.0015, along(radii, share[i]))))
        bm = bmesh.new()
        rings, flow = [], []
        girth = 2 * math.pi * max(radii) * (0.5 + 0.5 * squash)

        def ring(at, side, high, r):
            flow.append(((flow[-1][0] + (at - self._last).length) if flow else 0.0, girth))
            self._last = at.copy()
            rings.append([
                bm.verts.new(at + side * (r * math.cos(2 * math.pi * k / sides)) + high * (r * squash * math.sin(2 * math.pi * k / sides)))
                for k in range(sides)
            ])

        if caps:
            at, tangent, side, high, r = rows[0]
            for a in (80, 50, 22):
                ring(at - tangent * r * math.sin(math.radians(a)), side, high, r * math.cos(math.radians(a)))
        for at, _, side, high, r in rows:
            ring(at, side, high, r)
        if caps:
            at, tangent, side, high, r = rows[-1]
            for a in (22, 50, 80):
                ring(at + tangent * r * math.sin(math.radians(a)), side, high, r * math.cos(math.radians(a)))
        self.skin(bm, rings, flow=flow)
        return self.mesh(bm, material, line)

    def loft(self, rings, material, line=0.016, caps=True, sides=48, ripple=None, smooth=True):
        """Тело по сечениям: (система, x, y, z, вперёд, вбок[, угловатость]). ripple — складки: (число, размах, фаза)."""
        bm = bmesh.new()
        made = []
        for row in rings:
            frame, x, y, z, rx, ry = row[:6]
            power = row[6] if len(row) > 6 else 2.0
            ring = []
            for k in range(sides):
                a = 2 * math.pi * k / sides
                c, s = math.cos(a), math.sin(a)
                wave = 1.0 + ripple[1] * math.sin(ripple[0] * a + ripple[2]) * (row[7] if len(row) > 7 else 0.0) if ripple else 1.0
                ring.append(bm.verts.new(frame @ V((
                    x + math.copysign(abs(c) ** (2 / power), c) * rx * wave, y + math.copysign(abs(s) ** (2 / power), s) * ry * wave, z,
                ))))
            made.append(ring)
        flow, path, last = [], 0.0, None
        girth = 2 * math.pi * max((row[4] + row[5]) / 2 for row in rings)
        for row in rings:
            here = row[0] @ V((row[1], row[2], row[3]))
            path += (here - last).length if last else 0.0
            last = here
            flow.append((path, girth))
        self.skin(bm, made, caps, flow=flow)
        return self.mesh(bm, material, line, smooth)

    def outsole(self, frame, layers, material, line=0.012, length=0.166, width=0.064, sides=56):
        """Слой подошвы по форме стопы: узкая пятка, выемка под сводом, широкая плюсна, носок чуть загнут вверх.

        frame — середина стопы, layers — (высота, запас наружу) снизу вверх.
        """
        bm = bmesh.new()
        rings = []
        for z, grow in layers:
            ring = []
            for k in range(sides):
                a = 2 * math.pi * k / sides
                along = math.copysign(abs(math.cos(a)) ** 0.86, math.cos(a))
                shape = 0.90 + 0.12 * along - 0.055 * math.exp(-(((along + 0.12) / 0.30) ** 2))
                spring = 0.011 * max(0.0, (along - 0.30) / 0.70) ** 2 + 0.003 * max(0.0, (-along - 0.70) / 0.30) ** 2
                y = math.copysign(abs(math.sin(a)) ** 0.86, math.sin(a)) * (width + grow) * shape
                ring.append(bm.verts.new(frame @ V((along * (length + grow), y, z + spring))))
            rings.append(ring)
        self.skin(bm, rings, flow=[(z, 0.9) for z, _ in layers])
        return self.mesh(bm, material, line)

    def ball(self, frame, at, size, material, line=0.016, turn=(0, 0, 0), detail=28):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=detail, v_segments=detail // 2 + 2, radius=1.0)
        size = size if isinstance(size, tuple) else (size, size, size)
        uv = bm.loops.layers.uv.new("Flow")
        for v in bm.verts:
            v.co = V((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        for face in bm.faces:
            for corner in face.loops:
                corner[uv].uv = (corner.vert.co.z + 0.5, corner.vert.co.y + corner.vert.co.x + 0.5)
        bm.transform(frame @ mathutils.Matrix.Translation(V(at)) @ mathutils.Euler(turn).to_matrix().to_4x4())
        return self.mesh(bm, material, line)

    def box(self, frame, at, size, material, line=0.012, turn=(0, 0, 0), bevel=0.02):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = V((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.45), segments=3, profile=0.5, affect="EDGES")
        bm.transform(frame @ mathutils.Matrix.Translation(V(at)) @ mathutils.Euler(turn).to_matrix().to_4x4())
        return self.mesh(bm, material, line, smooth=False)

    def disc(self, frame, at, radius, depth, material, line=0.012, turn=(0, 0, 0), sides=32):
        """Диск осью вдоль X."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=radius, radius2=radius, depth=depth)
        bm.transform(mathutils.Matrix.Rotation(math.pi / 2, 4, "Y"))
        bm.transform(frame @ mathutils.Matrix.Translation(V(at)) @ mathutils.Euler(turn).to_matrix().to_4x4())
        return self.mesh(bm, material, line, smooth=False)

    def crease(self, points, width=0.006):
        """Складка или шов: тонкая линия туши по поверхности."""
        self.tube(points, (0.001, width, 0.001), self.stroke(), line=0, sides=6)

    @staticmethod
    def stroke():
        return flat("Stroke", "#120a26")

    # ---------------------------------------------------------------- части тела

    def hand(self, wrist, forward, back, material, curl=(0.4, 0.5), spread=0.16, thumb=0.6, size=1.0, left=True, fingers=None, fans=None, reach=1.0):
        """Кисть: reach — длина пальцев; forward — куда смотрят пальцы, back — куда тыльная сторона. curl — сгиб двух суставов,
        fingers — свой сгиб для каждого из четырёх пальцев, если жест особый; fans — куда каждый отклонён вбок (рад, плюс —
        к большому пальцу). Большой палец при left=True ложится по z × x: для жеста крупным планом сторону надо проверить."""
        x = V(forward).normalized()
        z = V(back)
        z = (z - x * z.dot(x)).normalized()
        y = z.cross(x)  # к мизинцу или к большому пальцу, смотря какая рука
        frame = mathutils.Matrix((
            (x.x, y.x, z.x, wrist.x), (x.y, y.y, z.y, wrist.y), (x.z, y.z, z.z, wrist.z), (0, 0, 0, 1),
        ))
        k = size
        toward = 1.0 if left else -1.0  # с какой стороны большой палец
        self.tube([frame @ V((-0.012 * k, 0, 0)), frame @ V((0.035 * k, 0, 0)), frame @ V((0.068 * k, 0, 0))], (0.032 * k, 0.045 * k, 0.041 * k), material, squash=0.62, up=z)
        for i in range(4):
            side = (i - 1.5) * 0.0235 * k * -toward
            c = fingers[i] if fingers else curl
            fan = fans[i] * toward if fans else (i - 1.5) * spread * -toward
            root = V((0.070 * k, side, 0.002))
            a = V((math.cos(c[0]) * math.cos(fan), math.sin(fan), -math.sin(c[0])))
            b = V((math.cos(c[0] + c[1]) * math.cos(fan), math.sin(fan), -math.sin(c[0] + c[1])))
            long = (0.036, 0.040, 0.037, 0.030)[i] * k * reach
            mid = root + a * long
            tip = mid + b * long * 0.95
            self.tube([frame @ root, frame @ mid, frame @ tip], (0.0155 * k, 0.0150 * k, 0.0125 * k), material, line=0.010, sides=12, per=4)
        base = V((0.018 * k, 0.034 * k * toward, -0.006 * k))
        out = V((math.cos(thumb), math.sin(thumb) * toward, -0.35)).normalized()
        self.tube([frame @ base, frame @ (base + out * 0.036 * k), frame @ (base + out * 0.066 * k + V((0.008 * k, 0, 0)))], (0.019 * k, 0.017 * k, 0.013 * k), material, line=0.010, sides=12, per=4)
        return frame

    def eye(self, head, at, yaw, wide, tall, look=(0.0, 0.0), lid=0.25, blink=False, pupil=None, lid_color=None, slant=0.0):
        """Глаз: белок, зрачок с бликом, тяжёлое верхнее веко с ресничной линией. lid — на сколько прикрыт."""
        frame = head @ place(at, yaw=yaw, roll=slant)
        white, dark = flat("EyeWhite", "#ffffff"), pupil or flat("Pupil", "#1c1236")
        if blink:
            self.tube([frame @ V((0.012, -wide, 0.0)), frame @ V((0.02, 0, -tall * 0.35)), frame @ V((0.012, wide, 0.0))], (0.004, 0.011, 0.004), self.stroke(), line=0, sides=8)
            return
        self.ball(frame, (0, 0, 0), (0.016, wide, tall), white, line=0.008)
        gaze = V((0.0125, look[0] * wide * 0.5, look[1] * tall * 0.4 - tall * 0.08))
        self.ball(frame, gaze, (0.009, wide * 0.56, tall * 0.62), dark, line=0, detail=20)
        self.ball(frame, gaze + V((0.0085, -wide * 0.2, tall * 0.24)), (0.003, wide * 0.17, tall * 0.18), white, line=0, detail=10)
        edge = tall * (1.0 - 2.0 * lid)
        if lid > 0 and lid_color:
            self.loft([
                (frame, 0.0, 0, z, 0.0215 * math.sqrt(max(0.02, 1 - (z / tall / 1.08) ** 2)), wide * 1.07 * math.sqrt(max(0.02, 1 - (z / tall / 1.08) ** 2)))
                for z in [edge + (tall * 1.06 - edge) * i / 6 for i in range(7)]
            ], lid_color, line=0.006, sides=28)
        half = wide * math.sqrt(max(0.05, 1 - (edge / tall) ** 2)) * 1.12
        self.tube([frame @ V((0.006, -half, edge - 0.004)), frame @ V((0.024, 0, edge + tall * 0.10)), frame @ V((0.006, half, edge - 0.004))], (0.005, 0.0115, 0.005), self.stroke(), line=0, sides=8)
