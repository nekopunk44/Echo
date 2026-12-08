"""Служебный вход — рабочее место Искры на экране выбора. Ворота подняты, за ними мокрая ночная улица; у ворот стоит её скутер
с крылышками на фаре и жёлтым коробом. На кирпичной стене граффити, у левого края светится автомат с газировкой, на нём
сидит почтовый голубь в фуражке. От ворот тянутся следы роликов — прямо туда, где она затормозила.

Стены почти закрыты бейджем и героем: видна полоса под бейджем, левый край и пол. build() зовёт menu_rooms.py, r — его инструменты.
"""

import math

import mathutils
import room_kit as rk
from projector import lathe, rbox, tube

V = mathutils.Vector
GATE = (-2.10, -0.45, 0.0, 2.35)  # проём ворот: x0, x1, z0, z1
BOLT = [(0.10, 0.50), (-0.28, -0.06), (-0.02, -0.06), (-0.12, -0.50), (0.28, 0.12), (0.03, 0.12)]


def build(b, rid, rng, r):
    room = r.palette(rid, dict(r.COMMON, **{
        "wall": ("Mortar", "#2a1430", 0.95), "trim": ("Trim", "#5a3a6a", 0.7), "grout": ("Grout", "#121018", 0.9), "slab_a": ("SlabA", "#4a4070", 0.8), "slab_b": ("SlabB", "#403862", 0.85), "slab_c": ("SlabC", "#544a7c", 0.75),
        "brick_a": ("BrickA", "#8a3a4c", 0.9), "brick_b": ("BrickB", "#74304a", 0.9), "brick_c": ("BrickC", "#9c4a56", 0.85),
        "sky": ("NightSky", "#2a3ab0", 0.9, 0.0, "#2a3cc0", 0.55), "house": ("NightHouse", "#141a5a", 0.9, 0.0, "#161c66", 0.5), "asphalt": ("Asphalt", "#262a52", 0.2), "window": ("NeonWindow", "#ffcf6a", 0.5, 0.0, "#ffcf6a", 2.6), "window_pink": ("NeonWindowPink", "#ff4aa0", 0.5, 0.0, "#ff4aa0", 2.6),
        "glint": ("StreetGlint", "#5a7aff", 0.2, 0.0, "#6a9aff", 1.3), "puddle": ("Puddle", "#2a3a8a", 0.04, 0.3), "bulb": ("NeonBulb", "#ffd28a", 0.2, 0.0, "#ffc46a", 10.0), "head": ("HeadLight", "#fff2c0", 0.3, 0.0, "#ffe9a0", 2.6),
        "cold": ("ColdLight", "#b8fbff", 0.4, 0.0, "#7af0ff", 0.85), "neon_pink": ("NeonPink", "#ff2e88", 0.4, 0.0, "#ff2e88", 2.6), "blink": ("BlinkRed", "#ff3b3b", 0.4, 0.0, "#ff3b3b", 4.0),
    }))
    p = rk.paints(
        brass=("#ffc42a", 0.8), scoot="#ff2e88", scoot_low="#b0186a", box="#ffd021", box_low="#ff9420", violet="#7a3ae0", violet_low="#43208c", cyan="#18d4e8", cyan_low="#0f8fb0", shutter=("#8a86b8", 0.5), shutter_low=("#5e5a90", 0.4),
        kraft="#d89a58", kraft_low="#b0743e", strip="#f0d8a8", dove="#b8b4dc", dove_low="#7f7ab0", cone="#ff6a1e", bat="#fff0dc", bat_wrap="#ff2e88", lemon="#ffe24a",
    )
    r.floor_slabs(b, [room["slab_a"], room["slab_b"], room["slab_c"]], rng)
    r.walls(b, room, back_cut=GATE)
    parts = []
    bricks(parts, rng, "x", 3.0, -2.95, 1.6, 0.0, 4.2, holes=(GATE,))
    bricks(parts, rng, "y", -2.9, -1.0, 3.0, 0.0, 4.2)
    b.merged("Bricks", parts, [room["brick_a"], room["brick_b"], room["brick_c"]])
    street(b, room, rng)

    before = set(b.coll.objects)
    gate(b, p)
    graffiti(b, p)
    vending(b, room, p, (-2.50, 0.34))
    scooter(b, room, p, (-1.30, 2.02))
    boxes(b, p)
    pigeon(b, p, (-2.42, 0.20, 1.525))
    cone(b, p, (-0.52, 1.30))
    pipes(b, p)
    tracks(b, p, r)
    pallet(b, p, r)
    rk.inked(b, before, p, 0.011)
    for i, (dx, dy, radius) in enumerate(((0, 0, 0.30), (0.26, -0.13, 0.20), (-0.22, 0.09, 0.19))):
        b.cylinder("Puddle%d" % i, radius, 0.006, (-0.55 + dx, 2.10 + dy, 0.053), room["puddle"], segments=28)
    r.hanging_lamp(b, room, (-1.98, 1.42, 1.62), None, room["bulb"], ("#ffc46a", 1.35, 4.2, True), cage=True)
    b.light("#ff2e88", 0.55, 2.8, (-1.0, 1.2, 1.4))
    r.place_hero(b)
    before = set(b.coll.objects)
    weapon(b, r.weapon_spot(b), p)
    rk.inked(b, before, p, 0.010)


def bricks(parts, rng, along, fixed, a0, a1, z0, z1, holes=()):
    """Кладка: along="x" — задняя стена (fixed = y лица), along="y" — левая (fixed = x лица)."""
    bw, bh = 0.42, 0.14
    row, z = 0, z0
    while z < z1:
        a = a0 - (bw / 2 if row % 2 else 0.0)
        while a < a1:
            ca, cz = a + bw / 2, z + bh / 2
            blocked = any(h[0] - bw / 2 < ca < h[1] + bw / 2 and cz - bh / 2 < h[3] and cz + bh / 2 > h[2] for h in holes)
            if not blocked:
                depth = 0.05 + rng.uniform(0.0, 0.018)
                if along == "x":
                    parts.append(((bw - 0.025, depth, bh - 0.022), (ca, fixed - depth / 2, cz), rng.randrange(3)))
                else:
                    parts.append(((depth, bw - 0.025, bh - 0.022), (fixed + depth / 2, ca, cz), rng.randrange(3)))
            a += bw
        z += bh
        row += 1


def street(b, room, rng):
    """За воротами: мокрый асфальт, дома с горящими окнами, луна, блики на лужах."""
    cx = (GATE[0] + GATE[1]) / 2
    b.box("Street", (4.2, 3.2, 0.04), (cx, 4.7, -0.02), room["asphalt"], bevel=0.0)
    b.box("StreetSky", (5.4, 0.1, 4.0), (cx, 6.3, 1.6), room["sky"], bevel=0.0)
    houses, lights = [], []
    x = cx - 2.4
    while x < cx + 2.4:
        wide, tall = rng.uniform(0.45, 0.8), rng.uniform(0.7, 1.7)
        houses.append(((wide - 0.04, 0.1, tall), (x + wide / 2, 6.1, tall / 2), 0))
        for i in range(int(wide / 0.17)):
            for j in range(int(tall / 0.22)):
                if rng.random() < 0.55:
                    lights.append(((0.085, 0.02, 0.105), (x + 0.10 + i * 0.17, 6.04, 0.15 + j * 0.22), int(rng.random() < 0.25)))
        x += wide
    b.merged("StreetHouses", houses, [room["house"]])
    b.merged("StreetWindows", lights, [room["window"], room["window_pink"]])
    b.box("Curb", (4.0, 0.2, 0.12), (cx, 3.35, 0.03), room["slab_c"], bevel=0.01)
    glints = [((rng.uniform(0.25, 0.6), 0.045, 0.004), (cx - 1.1 + i * 0.27, 3.65 + rng.uniform(0, 0.9), 0.004), 0) for i in range(9)]
    b.merged("StreetGlints", glints, [room["glint"]])
    b.merged("RoadMarks", [((0.5, 0.08, 0.01), (cx - 1.4 + i * 0.8, 4.5, 0.005), 0) for i in range(4)], [room["white"]])
    b.light("#5a9bff", 2.0, 4.2, (cx, 3.75, 1.1))


def gate(b, p):
    """Рольставни подняты выше скутера: ламели, направляющие, жёлто-чёрная кромка, короб."""
    x0, x1 = GATE[0], GATE[1]
    cx, wide = (x0 + x1) / 2, x1 - x0
    for i in range(9):
        rbox(b, "Slat", (wide + 0.10, 0.060, 0.098), (cx, 3.0, 1.52 + i * 0.105), p["shutter" if i % 2 else "shutter_low"], r=0.020)
    rbox(b, "ShutterBar", (wide + 0.10, 0.09, 0.085), (cx, 2.985, 1.425), p["mustard"], r=0.012)
    for k in range(8):
        lean = b.box("BarStripeNoInk", (0.070, 0.006, 0.120), (x0 + 0.10 + k * wide / 8, 2.937, 1.425), p["rubber"], bevel=0.0)
        lean.rotation_euler = (0, 0.6, 0)
        lean.scale = (1, 1, 0.80)
    for x in (x0 - 0.06, x1 + 0.06):
        rbox(b, "Guide", (0.11, 0.16, 2.45), (x, 2.94, 1.22), p["violet_low"], r=0.016)
        for z in (0.5, 1.1, 1.7):
            b.cylinder("GuideBolt", 0.018, 0.014, (x, 2.856, z), p["brass"], axis="Y", segments=12)
    rbox(b, "Housing", (wide + 0.34, 0.42, 0.36), (cx, 2.82, 2.60), p["violet"], r=0.045)
    b.text("GateTextNoInk", "СЛУЖЕБНЫЙ ВХОД", 0.125, (cx, 2.605, 2.60), p["cream"], extrude=0.004, bold=0.005)
    stripes = [((0.15, 0.24, 0.010), (x0 + 0.06 + i * 0.175, 2.74, 0.056), i % 2, 0.5) for i in range(10)]
    b.merged("HazardStripesNoInk", stripes, [p["mustard"], p["rubber"]])


def graffiti(b, p):
    """Метка Искры на кирпичах: крылатая молния, потёки краски, рядом росчерк ECHO."""
    x = -2.826
    at = V((x, 1.52, 1.30))
    for grow, tone, lift in ((1.36, "rubber", 0.0), (1.18, "cream", 0.004), (1.0, "lemon", 0.008)):
        rk.plate(b, "TagBoltNoInk", [(u * 0.92 * grow, v * 0.92 * grow) for u, v in BOLT], 0.004, (x + lift, at.y, at.z), p[tone], facing="+X")
    for side in (-1, 1):
        for n, (long, drop) in enumerate(((0.50, 0.17), (0.42, 0.06), (0.32, -0.05))):
            feather = [(side * 0.20, drop - 0.040), (side * (0.20 + long * 0.55), drop + 0.055), (side * (0.20 + long), drop + 0.170), (side * (0.20 + long * 0.70), drop - 0.015), (side * 0.22, drop - 0.075)]
            grown = [(u + side * 0.004, v) for u, v in feather]
            rk.plate(b, "TagWingEdgeNoInk", [(u * 1.05, v * 1.10 - 0.006) for u, v in grown], 0.004, (x + 0.001, at.y, at.z), p["rubber"], facing="+X")
            rk.plate(b, "TagWingNoInk", grown, 0.004, (x + 0.006, at.y, at.z), p[("cyan", "pink", "cyan")[n]], facing="+X")
    for dy, long in ((-0.14, 0.22), (0.02, 0.34), (0.11, 0.16), (-0.42, 0.18), (0.38, 0.24)):
        b.box("TagDripNoInk", (0.005, 0.016, long), (x + 0.007, at.y + dy, at.z - 0.30 - long / 2 + abs(dy) * 0.5), p["lemon" if abs(dy) < 0.2 else "cyan"], bevel=0.0)
    b.text("TagTextNoInk", "ECHO", 0.34, (x + 0.004, 1.50, 2.06), p["pink"], extrude=0.003, facing="+X", bold=0.012)


def vending(b, room, p, at):
    """Автомат с газировкой: светящаяся витрина с банками, кнопки, щель, молния на боку."""
    x, y = at
    w, d, h = 0.58, 0.74, 1.46
    rbox(b, "VendBody", (w, d, h), (x, y, 0.06 + h / 2), p["cyan"], r=0.045)
    rbox(b, "VendCap", (w + 0.02, d + 0.02, 0.17), (x, y, 0.06 + h - 0.09), p["scoot"], r=0.035)
    front = x + w / 2
    b.text("VendTextNoInk", "ГАЗИРОВКА", 0.105, (front + 0.016, y, 0.06 + h - 0.09), p["cream"], extrude=0.003, facing="+X", bold=0.005)
    rbox(b, "VendFrame", (0.030, 0.47, 0.80), (front, y - 0.085, 0.93), p["rubber"], r=0.016)
    b.box("VendGlowNoInk", (0.020, 0.42, 0.75), (front + 0.010, y - 0.085, 0.93), room["cold"], bevel=0.0)
    for row in range(4):
        z = 0.605 + row * 0.185
        rbox(b, "VendShelf", (0.045, 0.42, 0.016), (front + 0.022, y - 0.085, z), p["cream"], r=0.003)
        for k in range(4):
            tone = ("red", "box", "scoot", "violet", "green")[(row * 3 + k) % 5]
            lathe(b, "Soda", [(0.028, 0.0), (0.034, 0.012), (0.034, 0.100), (0.026, 0.116)], (front + 0.030, y - 0.235 + k * 0.100, z + 0.008), p[tone], sides=16)
    rbox(b, "VendPanel", (0.022, 0.17, 0.44), (front + 0.004, y + 0.255, 0.98), p["cream"], r=0.010)
    for k in range(5):
        b.cylinder("VendButton", 0.022, 0.018, (front + 0.022, y + 0.255, 1.135 - k * 0.068), p[("red", "box", "scoot", "violet", "green")[k]], axis="X", segments=16, bevel=0.003)
    b.box("VendCoinNoInk", (0.008, 0.050, 0.010), (front + 0.018, y + 0.255, 0.795), room["blink"], bevel=0.0)
    rbox(b, "VendTray", (0.035, 0.42, 0.17), (front + 0.004, y - 0.085, 0.30), p["rubber"], r=0.018)
    rbox(b, "VendFlap", (0.020, 0.36, 0.10), (front + 0.018, y - 0.085, 0.315), p["violet_low"], r=0.012)
    rk.plate(b, "VendBolt", [(u * 0.62, v * 0.62) for u, v in BOLT], 0.012, (x, y - d / 2 - 0.004, 0.72), p["box"])
    b.light("#5af0ff", 0.95, 2.2, (front + 0.45, y - 0.45, 0.95))
    can = rk.turned(b, "FallenSoda", (front + 0.36, y - 0.36, 0.092), 0.5, pitch=math.pi / 2)
    lathe(b, "FallenCan", [(0.028, -0.058), (0.034, -0.046), (0.034, 0.046), (0.026, 0.058)], (0, 0, 0), p["red"], can, sides=16)


def scooter(b, room, p, at):
    """Скутер Искры боком к зрителю: розовый, с крылышками на фаре и коробом-термосом сзади. +x — вперёд."""
    s = rk.turned(b, "Scooter", (at[0], at[1], 0.055), math.pi / 4 - 0.10)
    s.scale = (1.08, 1.08, 1.08)
    for x in (-0.46, 0.50):  # колёса
        b.torus("ScootTyre", 0.128, 0.046, (x, 0, 0.172), p["rubber"], s, axis="Y", segments=40, sides=12)
        lathe(b, "ScootRim", [(0.095, -0.036), (0.095, 0.036)], (x, 0, 0.172), p["cream"], s, "-Y", 28)
        lathe(b, "ScootHub", [(0.040, -0.052), (0.040, 0.052)], (x, 0, 0.172), p["box"], s, "-Y", 20)
    # Корпус: задок-капля, пол, щиток с крылом над колесом.
    tail = [(-0.66, 0.30), (-0.56, 0.44), (-0.38, 0.52), (-0.10, 0.50), (-0.02, 0.36), (-0.06, 0.20), (-0.24, 0.15), (-0.30, 0.25), (-0.42, 0.335), (-0.54, 0.315)]
    core = rk.plate(b, "ScootTail", tail, 0.30, (0, 0.15, 0), p["scoot"], s)
    core.modifiers.new("Round", "BEVEL").width = 0.045
    core.modifiers["Round"].segments = 3
    rbox(b, "ScootFloor", (0.52, 0.28, 0.060), (0.10, 0, 0.180), p["scoot_low"], s, r=0.022)
    rbox(b, "ScootMat", (0.38, 0.20, 0.016), (0.10, 0, 0.214), p["rubber"], s, r=0.006)
    shield = rbox(b, "ScootShield", (0.060, 0.40, 0.58), (0.385, 0, 0.475), p["scoot"], s, r=0.028)
    shield.rotation_euler = (0, -0.26, 0)
    fender = [(0.32, 0.27), (0.36, 0.345), (0.46, 0.385), (0.58, 0.360), (0.68, 0.270), (0.62, 0.265), (0.55, 0.315), (0.46, 0.330), (0.39, 0.300)]
    rk.plate(b, "ScootFender", fender, 0.15, (0, 0.075, 0), p["scoot"], s)
    tube(b, "ScootFork", [(0.50, 0.066, 0.172), (0.42, 0.060, 0.42), (0.30, 0.0, 0.84)], 0.017, p["chrome"], s, smooth_path=False)
    tube(b, "ScootFork", [(0.50, -0.066, 0.172), (0.42, -0.060, 0.42), (0.30, 0.0, 0.84)], 0.017, p["chrome"], s, smooth_path=False)
    # Руль с фарой, крылышками и зеркалом.
    tube(b, "ScootBar", [(0.20, -0.27, 0.90), (0.29, -0.13, 0.875), (0.30, 0.0, 0.860), (0.29, 0.13, 0.875), (0.20, 0.27, 0.90)], 0.015, p["chrome"], s)
    for y in (-0.255, 0.255):
        tube(b, "ScootGrip", [(0.235, y * 0.80, 0.893), (0.185, y * 1.12, 0.905)], 0.024, p["cyan"], s, smooth_path=False)
    lathe(b, "ScootLamp", [(0.030, -0.07), (0.075, -0.03), (0.088, 0.045), (0.088, 0.060)], (0.345, 0, 0.815), p["scoot"], s, "X", 28)
    b.cylinder("ScootBeamNoInk", 0.075, 0.012, (0.408, 0, 0.815), room["head"], s, axis="X", segments=28)
    for side in (-1, 1):
        for n, (long, lift) in enumerate(((0.34, 0.15), (0.25, 0.045))):
            wing = rk.plate(b, "ScootWing", [(-0.01, 0.0), (-long * 0.5, 0.055), (-long, 0.120), (-long * 0.62, 0.012), (-0.02, -0.040)], 0.014, (0.36, side * 0.098 - 0.007 * side, 0.790 + lift * 0.62), p["cream"], s)
            wing.rotation_euler = (math.pi / 2, 0, side * -0.22)
    # Сиденье и короб.
    rbox(b, "ScootSeat", (0.36, 0.25, 0.085), (-0.18, 0, 0.560), p["rubber"], s, r=0.035)
    rbox(b, "ScootRack", (0.30, 0.24, 0.026), (-0.54, 0, 0.545), p["chrome"], s, r=0.008)
    rbox(b, "ScootBox", (0.40, 0.42, 0.36), (-0.56, 0, 0.745), p["box"], s, r=0.035)
    rbox(b, "ScootBoxLid", (0.425, 0.445, 0.065), (-0.56, 0, 0.945), p["box_low"], s, r=0.026)
    rbox(b, "ScootBoxTape", (0.406, 0.426, 0.040), (-0.56, 0, 0.655), p["cream"], s, r=0.006)
    for x in (-0.735, -0.385):
        rbox(b, "ScootBoxCorner", (0.075, 0.445, 0.075), (x, 0, 0.590), p["rubber"], s, r=0.022)
    b.cylinder("ScootDisc", 0.112, 0.012, (-0.56, -0.214, 0.780), p["cream"], s, axis="Y", segments=36)
    rk.plate(b, "ScootBolt", [(u * 0.185, v * 0.185) for u, v in BOLT], 0.012, (-0.56, -0.218, 0.780), p["scoot"], s)
    rk.plate(b, "ScootStripe", [(-0.50, 0.385), (-0.12, 0.445), (-0.10, 0.395), (-0.46, 0.345)], 0.010, (0, -0.150, 0), p["cream"], s)
    b.sphere("ScootTailLampNoInk", 0.030, (-0.665, 0, 0.350), room["blink"], s)
    tube(b, "ScootPipe", [(-0.10, -0.145, 0.150), (-0.34, -0.170, 0.150), (-0.66, -0.175, 0.200)], 0.027, p["chrome"], s)
    tube(b, "ScootStand", [(-0.02, 0.05, 0.150), (-0.10, 0.11, 0.008)], 0.012, p["chrome"], s, smooth_path=False)


def crate(b, p, name, size, loc, turn=0.0, stamp=None, mark=None):
    """Картонная коробка: скотч по крышке, клапаны, печать и значки."""
    c = rk.turned(b, name, loc, turn)
    w, d, h = size
    rbox(b, name + "Body", size, (0, 0, 0), p["kraft"], c, r=0.016)
    b.box(name + "SeamNoInk", (w * 0.98, 0.008, 0.004), (0, 0, h / 2 + 0.001), p["kraft_low"], c, bevel=0.0)
    rbox(b, name + "Tape", (0.085, d + 0.010, h * 0.40), (0, 0, h / 2 - h * 0.196), p["strip"], c, r=0.004)
    if stamp:
        b.text(name + "StampNoInk", stamp, h * 0.20, (0.0, -d / 2 - 0.007, -h * 0.20), p["red"], c, extrude=0.002, bold=0.003)
    if mark == "up":
        for dx in (-0.045, 0.045):
            rk.plate(b, name + "ArrowNoInk", [(-0.012, -0.05), (0.012, -0.05), (0.012, 0.01), (0.032, 0.01), (0.0, 0.055), (-0.032, 0.01), (-0.012, 0.01)], 0.004, (w / 2 + 0.004, dx, -h * 0.10), p["rubber"], c, facing="+X")
    elif mark == "glass":
        rk.plate(b, name + "GlassNoInk", [(-0.035, 0.05), (0.035, 0.05), (0.022, -0.005), (0.006, -0.018), (0.006, -0.045), (0.026, -0.055), (-0.026, -0.055), (-0.006, -0.045), (-0.006, -0.018), (-0.022, -0.005)], 0.004, (w / 2 + 0.004, 0, -h * 0.08), p["red"], c, facing="+X")
    return c


def boxes(b, p):
    """Гора посылок в углу."""
    crate(b, p, "BoxA", (0.60, 0.56, 0.48), (-2.52, 2.58, 0.295), 0.06, "ECHO", "up")
    crate(b, p, "BoxB", (0.52, 0.50, 0.40), (-2.50, 1.96, 0.255), -0.14, None, "glass")
    crate(b, p, "BoxC", (0.50, 0.46, 0.38), (-2.52, 2.46, 0.730), -0.18, None, "glass")
    crate(b, p, "BoxD", (0.42, 0.40, 0.30), (-2.46, 2.36, 1.070), 0.24, "СРОЧНО", "up")


def pigeon(b, p, at):
    """Почтовый голубь: пузатый, в фуражке, с сумкой через плечо."""
    g = rk.turned(b, "Pigeon", at, -0.70)
    g.scale = (1.15, 1.15, 1.15)
    b.sphere("DoveBody", 0.105, (0, 0, 0.125), p["dove"], g, scale=(1.15, 0.95, 1.0))
    b.sphere("DoveChest", 0.080, (0.060, 0, 0.150), p["dove"], g)
    b.sphere("DoveNeck", 0.056, (0.080, 0, 0.215), p["green"], g, scale=(0.95, 0.95, 0.9))
    b.sphere("DoveHead", 0.057, (0.092, 0, 0.275), p["dove"], g)
    b.cylinder("DoveBeak", 0.018, 0.055, (0.158, 0, 0.268), p["box_low"], g, axis="X", top=0.003, segments=12)
    for side in (-1, 1):
        b.sphere("DoveEyeWhiteNoInk", 0.017, (0.128, side * 0.034, 0.290), p["cream"], g)
        b.sphere("DoveEyeNoInk", 0.009, (0.141, side * 0.039, 0.290), p["rubber"], g)
        b.sphere("DoveWing", 0.085, (-0.030, side * 0.082, 0.130), p["dove_low"], g, scale=(1.35, 0.35, 0.85))
        tube(b, "DoveLeg", [(0.010, side * 0.040, 0.050), (0.015, side * 0.042, 0.008), (0.050, side * 0.045, 0.006)], 0.008, p["cone"], g, smooth_path=False)
    rk.plate(b, "DoveTail", [(-0.24, 0.045), (-0.25, 0.110), (-0.09, 0.160), (-0.09, 0.085)], 0.090, (0, 0.045, 0), p["dove_low"], g)
    lathe(b, "DoveCap", [(0.052, 0.0), (0.054, 0.022), (0.072, 0.045), (0.064, 0.060), (0.020, 0.064)], (0.086, 0, 0.312), p["scoot"], g, sides=28)
    b.sphere("DoveVisor", 0.044, (0.128, 0, 0.314), p["rubber"], g, scale=(1.0, 0.95, 0.16))
    rbox(b, "DoveBag", (0.085, 0.034, 0.070), (0.010, -0.118, 0.085), p["box"], g, r=0.010)
    tube(b, "DoveStrap", [(0.010, -0.120, 0.120), (0.060, -0.070, 0.205), (0.045, 0.060, 0.215), (0.0, 0.098, 0.130)], 0.007, p["rubber"], g)


def cone(b, p, at):
    """Дорожный конус."""
    x, y = at
    rbox(b, "ConeFoot", (0.27, 0.27, 0.030), (x, y, 0.070), p["cone"], r=0.010).rotation_euler = (0, 0, 0.3)
    lathe(b, "ConeBody", [(0.098, 0.0), (0.024, 0.350), (0.016, 0.358)], (x, y, 0.082), p["cone"], sides=28)
    for z, radius in ((0.125, 0.0745), (0.225, 0.0530)):
        lathe(b, "ConeBandNoInk", [(radius + 0.003, 0.0), (radius - 0.0085, 0.050)], (x, y, 0.082 + z), p["cream"], sides=28)


def pipes(b, p):
    """Водосток и труба по кирпичам."""
    b.cylinder("PipeV", 0.060, 5.0, (-2.78, 0.80, 2.55), p["violet"], segments=20)
    tube(b, "PipeKnee", [(-2.78, 0.80, 0.12), (-2.78, 0.80, 0.02)], 0.060, p["violet"])
    for z in (0.95, 1.85):
        b.torus("PipeRing", 0.064, 0.016, (-2.78, 0.80, z), p["brass"], segments=24, sides=8)


def tracks(b, p, r):
    """Следы роликов: влетела в ворота, дуга, затормозила."""
    hx, hy = r.HERO[0], r.HERO[1]
    marks = [V((-0.62, 2.62, 0)), V((-0.60, 2.0, 0)), V((-0.30, 1.35, 0)), V((-0.05, 0.75, 0)), V((-0.10, 0.10, 0)), V((hx + 0.25, hy - 0.22, 0)), V((hx - 0.20, hy - 0.10, 0)), V((hx - 0.42, hy + 0.20, 0))]
    path = []
    for i in range(1, len(marks) - 2):
        a, q, c, d = marks[i - 1 : i + 3]
        for k in range(14):
            t = k / 14
            path.append(0.5 * ((2 * q) + (c - a) * t + (2 * a - 5 * q + 4 * c - d) * t * t + (3 * q - a - 3 * c + d) * t**3))
    for shift, tone in ((-0.055, "scoot"), (0.055, "cyan")):
        rows = []
        for i, spot in enumerate(path):
            way = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            side = V((-way.y, way.x, 0))
            wide = 0.020 * min(1.0, (i + 2) / 12, (len(path) - i) / 10)
            rows.append((spot + side * (shift - wide) + V((0, 0, 0.055)), spot + side * (shift + wide) + V((0, 0, 0.055))))
        b.strip("TrackNoInk", rows, p[tone])


def pallet(b, p, r):
    """Подставка под биту: поддон, большая посылка и коробка поменьше с наклейками."""
    x, y = r.WEAPON[0], r.WEAPON[1]
    for i in range(5):
        rbox(b, "PalletBoard", (1.02, 0.13, 0.030), (x, y - 0.36 + i * 0.18, 0.150), p["wood"], r=0.006)
    for i in range(3):
        rbox(b, "PalletBeam", (1.00, 0.11, 0.080), (x, y - 0.36 + i * 0.36, 0.095), p["wood_low"], r=0.006)
    crate(b, p, "BoxE", (0.80, 0.64, 0.48), (x, y, 0.405), 0.0, "ХРУПКО", "glass")
    crate(b, p, "BoxF", (0.60, 0.52, 0.35), (x - 0.02, y + 0.02, 0.822), 0.12, "ECHO", "up")


def weapon(b, parent, p):
    """Бита Искры, та же, что у неё в руках: белая, в бирюзовых кольцах, рукоять в розовой ленте. Стоит наискосок."""
    tilt = rk.turned(b, "BatTilt", (0, 0, 0), parent=parent, roll=0.95)
    lathe(b, "BatWoodBody", [(0.030, -0.45), (0.030, -0.12), (0.048, 0.08), (0.072, 0.24), (0.074, 0.42), (0.060, 0.475), (0.024, 0.490)], (0, 0, 0), p["bat"], tilt, sides=36)
    lathe(b, "BatGrip", [(0.036, -0.445), (0.037, -0.10)], (0, 0, 0), p["bat_wrap"], tilt, sides=28)
    for k in range(6):
        ring = b.torus("BatWrapNoInk", 0.0365, 0.0045, (0, 0, -0.40 + k * 0.055), p["scoot_low"], tilt, segments=28, sides=6)
        ring.rotation_euler = (0.16, 0, 0)
    lathe(b, "BatKnob", [(0.030, -0.505), (0.050, -0.495), (0.050, -0.465), (0.034, -0.450)], (0, 0, 0), p["box"], tilt, sides=28)
    for z, radius in ((0.130, 0.0590), (0.215, 0.0710), (0.395, 0.0770)):
        lathe(b, "BatBand", [(radius, -0.018), (radius + 0.002, 0.018)], (0, 0, z), p["cyan"], tilt, sides=32)
