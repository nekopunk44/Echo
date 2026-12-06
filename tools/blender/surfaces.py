"""Рисованные поверхности для декораций: волокна дерева, трещины камня, потёртая краска, ржавчина, ткань, солома.

Всё процедурное, в координатах предмета, без картинок. Детали крупные (от 3 см): предмет в игре — сотня точек.
Общее для всех: каждая доска и каждый камень чуть своего тона, в углах грязь, рёбра вытерты до светлого.
paint(материал, вид) перестраивает материал, сделанный kit.material; светящиеся не трогает.
"""

import bpy

AXES = {"X": (0.09, 1.0, 1.0), "Y": (1.0, 0.09, 1.0), "Z": (1.0, 1.0, 0.09)}

# вид: [пятна, рисунок, грязь в углах, светлые рёбра, рельеф]
STYLES = {
    "wood": (0.35, 0.92, 0.75, 0.75, 0.5),
    "stone": (0.55, 0.85, 0.75, 0.80, 0.6),
    "blocks": (0.50, 0.90, 0.75, 0.75, 0.7),
    "rock": (0.70, 0.75, 0.65, 0.60, 0.9),
    "paint": (0.30, 0.90, 0.65, 0.80, 0.2),
    "metal": (0.40, 0.80, 0.70, 0.85, 0.25),
    "rust": (0.70, 0.90, 0.60, 0.50, 0.5),
    "cloth": (0.40, 0.70, 0.60, 0.40, 0.5),
    "hay": (0.40, 0.95, 0.65, 0.45, 0.7),
    "earth": (0.60, 0.70, 0.50, 0.20, 0.9),
    "plain": (0.25, 0.0, 0.50, 0.50, 0.0),
}


class Graph:
    def __init__(self, material):
        self.nodes = material.node_tree.nodes
        self.links = material.node_tree.links
        self.surface = next(n for n in self.nodes if n.type == "BSDF_PRINCIPLED")

    def add(self, kind, **values):
        node = self.nodes.new(kind)
        for key, value in values.items():
            if hasattr(node, key):
                setattr(node, key, value)
            else:
                node.inputs[key.replace("_", " ")].default_value = value
        return node

    def link(self, out, into):
        self.links.new(out, into)

    def ramp(self, value, stops):
        node = self.nodes.new("ShaderNodeValToRGB")
        ramp = node.color_ramp
        while len(ramp.elements) < len(stops):
            ramp.elements.new(0.5)
        for element, (at, shade) in zip(ramp.elements, stops):
            element.position = at
            element.color = (shade, shade, shade, 1.0)
        self.link(value, node.inputs[0])
        return node.outputs[0]

    def math(self, operation, a, b):
        node = self.add("ShaderNodeMath", operation=operation)
        for i, value in enumerate((a, b)):
            if isinstance(value, (int, float)):
                node.inputs[i].default_value = value
            else:
                self.link(value, node.inputs[i])
        return node.outputs[0]

    def blend(self, mode, factor, a, b):
        node = self.nodes.new("ShaderNodeMix")
        node.data_type = "RGBA"
        node.blend_type = mode
        factor_in = node.inputs[0]
        if isinstance(factor, (int, float)):
            factor_in.default_value = factor
        else:
            self.link(factor, factor_in)
        for socket, value in ((node.inputs[6], a), (node.inputs[7], b)):
            if isinstance(value, tuple):
                socket.default_value = value
            else:
                self.link(value, socket)
        return node.outputs[2]

    def noise(self, vector, scale, detail=2.0, rough=0.5, warp=0.0):
        node = self.add("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        node.inputs["Distortion"].default_value = warp
        self.link(vector, node.inputs["Vector"])
        return node.outputs[0]


def seams(g, where, axes, step, width):
    """Швы через каждые step метров поперёк названных осей: доски, листы. 1 — чисто, 0 — шов."""
    split = g.add("ShaderNodeSeparateXYZ")
    g.link(where, split.inputs[0])
    result = 1.0
    for axis in axes:
        shifted = g.math("ADD", split.outputs[axis], step * 0.5 + 40.0 * step)
        place = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.math("DIVIDE", shifted, step), 0.0), 0.5), 0.0)
        line = g.ramp(place, [(0.5 - width / step, 1.0), (0.5 - width / step * 0.4, 0.0)])
        result = line if result == 1.0 else g.math("MULTIPLY", result, line)
    return result


def pattern(g, style, where, axis):
    """Рисунок поверхности: 1 — чистый цвет, меньше — темнее."""
    if style in ("wood", "hay", "metal"):
        stretch = g.add("ShaderNodeMapping")
        stretch.inputs["Scale"].default_value = AXES[axis] if style != "hay" else (0.16, 1.0, 1.0)
        g.link(where, stretch.inputs["Vector"])
        along = stretch.outputs[0]
    if style == "wood":
        grain = g.ramp(g.noise(along, 10.0, 2.0, 0.55, 0.8), [(0.38, 0.05), (0.45, 0.75), (0.58, 1.0), (0.66, 0.45)])
        knots = g.ramp(g.noise(where, 4.2, 0.0), [(0.25, 0.1), (0.31, 1.0)])
        return g.math("MULTIPLY", g.math("MULTIPLY", grain, knots), seams(g, along, "YZ" if axis == "X" else "XY", 0.26, 0.014))
    if style == "hay":
        return g.ramp(g.noise(along, 20.0, 2.0, 0.6), [(0.36, 0.0), (0.47, 0.8), (0.60, 1.0)])
    if style in ("stone", "rock", "blocks"):
        cells = g.add("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
        cells.inputs["Scale"].default_value = 1.9 if style != "rock" else 1.5
        bent = g.add("ShaderNodeVectorMath", operation="ADD")
        g.link(where, bent.inputs[0])
        wobble = g.add("ShaderNodeTexNoise")
        wobble.inputs["Scale"].default_value = 3.0
        wobble.inputs["Detail"].default_value = 1.0
        g.link(where, wobble.inputs["Vector"])
        g.link(wobble.outputs[1], bent.inputs[1])
        g.link(bent.outputs[0], cells.inputs["Vector"])
        crack = g.ramp(cells.outputs[0], [(0.0, 0.0), (0.03, 0.25), (0.055, 1.0)])
        # Трещины не везде: где пятно тёмное, камень цел.
        crack = g.math("MAXIMUM", crack, g.ramp(g.noise(where, 1.4, 1.0), [(0.46, 0.0), (0.54, 1.0)]))
        pits = g.ramp(g.noise(where, 13.0, 2.0, 0.6), [(0.33, 0.15), (0.40, 1.0)])
        worn = g.math("MULTIPLY", crack, pits)
        if style != "blocks":
            return worn
        # Кладка: ряды по высоте и стыки, сдвинутые через ряд.
        split = g.add("ShaderNodeSeparateXYZ")
        g.link(where, split.inputs[0])
        row = g.math("FLOOR", g.math("DIVIDE", g.math("ADD", split.outputs["Z"], 20.0), 0.34), 0.0)
        odd = g.math("MULTIPLY", g.math("MODULO", row, 2.0), 0.36)
        joined = g.add("ShaderNodeCombineXYZ")
        g.link(g.math("ADD", split.outputs["X"], odd), joined.inputs["X"])
        g.link(g.math("ADD", split.outputs["Y"], odd), joined.inputs["Y"])
        lines = g.math("MULTIPLY", seams(g, joined.outputs[0], "XY", 0.72, 0.02), seams(g, where, "Z", 0.34, 0.02))
        return g.math("MULTIPLY", worn, lines)
    if style == "paint":
        chip = g.ramp(g.noise(where, 5.5, 4.0, 0.62), [(0.335, 0.0), (0.365, 1.0)])
        drip = g.add("ShaderNodeMapping")
        drip.inputs["Scale"].default_value = AXES["Z"]
        g.link(where, drip.inputs["Vector"])
        streak = g.ramp(g.noise(drip.outputs[0], 11.0, 2.0, 0.6), [(0.33, 0.35), (0.42, 1.0)])
        return g.math("MULTIPLY", chip, streak)
    if style == "metal":
        scratch = g.ramp(g.noise(along, 22.0, 2.0, 0.7), [(0.33, 0.3), (0.40, 1.0)])
        chip = g.ramp(g.noise(where, 6.0, 3.0, 0.6), [(0.32, 0.1), (0.35, 1.0)])
        return g.math("MULTIPLY", g.math("MULTIPLY", scratch, chip), seams(g, where, "XYZ", 0.52, 0.016))
    if style == "rust":
        return g.ramp(g.noise(where, 7.0, 4.0, 0.7), [(0.36, 0.0), (0.46, 0.7), (0.58, 1.0)])
    if style == "cloth":
        folds = g.ramp(g.noise(where, 2.6, 1.0, 0.4, 1.6), [(0.36, 0.2), (0.5, 1.0)])
        patch = g.ramp(g.noise(where, 9.0, 2.0), [(0.33, 0.4), (0.40, 1.0)])
        return g.math("MULTIPLY", folds, patch)
    if style == "earth":
        return g.ramp(g.noise(where, 9.0, 3.0, 0.65), [(0.36, 0.1), (0.46, 0.7), (0.58, 1.0)])
    return None


def paint(material, style, axis="X"):
    spots, drawing, dirt, edges, relief = STYLES[style]
    g = Graph(material)
    socket = g.surface.inputs["Base Color"]
    base = tuple(socket.default_value)
    where = g.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    geometry = g.nodes.new("ShaderNodeNewGeometry")
    dark = tuple(c * k for c, k in zip(base[:3], (0.20, 0.17, 0.32))) + (1.0,)  # тени уходят в лиловый, как у героев
    pale = tuple(min(1.0, c * 1.9 + 0.08) for c in base[:3]) + (1.0,)
    # Каждая доска и каждый кирпич — отдельный кусок сетки: у каждого свой тон.
    tone = g.ramp(geometry.outputs["Random Per Island"], [(0.0, 0.0), (1.0, 1.0)])
    color = g.blend("MIX", g.math("MULTIPLY", tone, 0.42), base, dark)
    mottle = g.ramp(g.noise(where, 3.4, 2.0, 0.55), [(0.36, 1.0), (0.44, 0.45), (0.56, 0.0)])
    color = g.blend("MIX", g.math("MULTIPLY", mottle, spots), color, dark)
    glow = g.ramp(g.noise(where, 2.3, 1.0, 0.5), [(0.56, 0.0), (0.66, 1.0)])
    color = g.blend("MIX", g.math("MULTIPLY", glow, spots * 0.7), color, pale)
    lines = pattern(g, style, where, axis)
    if lines is not None:
        under = dark
        if style in ("paint", "metal"):  # под сколотой краской — ржавчина
            under = (0.12, 0.035, 0.02, 1.0)
            if sum(base[:3]) < 0.32:  # на тёмной краске ржавчины не видно: сколото до светлого металла
                under = tuple(min(1.0, c * 2.6 + 0.10) for c in base[:3]) + (1.0,)
        color = g.blend("MIX", g.math("MULTIPLY", g.math("SUBTRACT", 1.0, lines), drawing), color, under)
    corner = g.add("ShaderNodeAmbientOcclusion")
    corner.samples = 2
    corner.inputs["Distance"].default_value = 0.28
    closed = g.ramp(corner.outputs["AO"], [(0.35, 1.0), (0.8, 0.0)])
    color = g.blend("MIX", g.math("MULTIPLY", closed, dirt), color, dark)
    # Вытертое ребро: там сглаженная нормаль расходится с настоящей.
    round_off = g.add("ShaderNodeBevel")
    round_off.samples = 2
    round_off.inputs["Radius"].default_value = 0.05
    apart = g.add("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    g.link(round_off.outputs[0], apart.inputs[0])
    g.link(geometry.outputs["Normal"], apart.inputs[1])
    rubbed = g.ramp(apart.outputs["Value"], [(0.86, 1.0), (0.985, 0.0)])
    patchy = g.ramp(g.noise(where, 7.0, 2.0), [(0.38, 0.15), (0.52, 1.0)])
    color = g.blend("MIX", g.math("MULTIPLY", g.math("MULTIPLY", rubbed, patchy), edges), color, pale)
    g.link(color, socket)
    if relief > 0 and lines is not None:
        bump = g.add("ShaderNodeBump")
        bump.inputs["Strength"].default_value = relief
        bump.inputs["Distance"].default_value = 0.045
        g.link(lines, bump.inputs["Height"])
        g.link(bump.outputs[0], g.surface.inputs["Normal"])


def grain_along(obj):
    """У бруска волокна идут вдоль самой длинной стороны: материал дерева подменяется вариантом под эту ось."""
    box = [max(c[i] for c in obj.bound_box) - min(c[i] for c in obj.bound_box) for i in range(3)]
    axis = "XYZ"[box.index(max(box))]
    for slot in obj.material_slots:
        material = slot.material
        if material is None or not material.get("grain") or axis == "X":
            continue
        name = material.name + "_" + axis
        variant = bpy.data.materials.get(name)
        if variant is None:
            variant = material.copy()
            variant.name = name
            for node in variant.node_tree.nodes:
                if node.type == "MAPPING":
                    node.inputs["Scale"].default_value = AXES[axis]
        slot.material = variant
