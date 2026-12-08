"""Видеопрокат — рабочее место Лео на экране выбора. Стеллажи с кассетами, часть повёрнута обложкой к залу; вертушка с
новинками крутится сама, в углу игровой автомат, у левого края тележка с горячим попкорном. На полу ковёр-кассета и скейт,
справа прилавок с кассовым аппаратом: над ним висит та самая жёлтая кассета.

Стены почти закрыты бейджем и героем: видна полоса под бейджем, левый край и пол. build() зовёт menu_rooms.py, r — его инструменты.
"""

import math

import mathutils
import room_kit as rk
from projector import lathe, rbox, tube

V = mathutils.Vector
SPINES = ("pink", "teal", "mustard", "violet", "orange", "green", "cream", "plum", "red", "blue")


def build(b, rid, rng, r):
    room = r.palette(rid, dict(r.COMMON, **{
        "wall": ("Wall", "#3a2c7c", 0.9), "trim": ("Trim", "#7a5ad0", 0.6), "grout": ("Grout", "#0e0a18", 0.9), "tile_a": ("TileA", "#4a2f8a", 0.35), "tile_b": ("TileB", "#1c1240", 0.35),
        "neon_pink": ("NeonPink", "#ff2e88", 0.4, 0.0, "#ff2e88", 3.0), "neon_cyan": ("NeonCyan", "#00f0ff", 0.4, 0.0, "#00f0ff", 2.2), "neon_yellow": ("NeonYellow", "#ffe24a", 0.4, 0.0, "#ffd84a", 2.0),
        "lcd": ("ScreenLcd", "#4dff9a", 0.4, 0.0, "#4dff9a", 2.2), "game": ("ScreenGame", "#7a8aff", 0.3, 0.0, "#7a8aff", 1.5), "warm": ("BoxLight", "#ffe0a0", 0.4, 0.0, "#ffb848", 0.62), "ghost": ("InkGhost", "#140a24", 1.0),
    }))
    p = rk.paints(violet="#7a3ae0", violet_low="#43208c", orange="#ff8a2a", blue="#2f7cf0", shelf="#6a3fc0", shelf_low="#3a2280", brass=("#ffc42a", 0.8), brass_low=("#c97a1c", 0.4), tape="#ffd23a", tape_low="#e09a1a", night="#1c1240", top="#a98af0", rug="#eeb422", grey=("#b8b4d8", 0.5))
    r.floor_checker(b, room["tile_a"], room["tile_b"], 0.5)
    r.walls(b, room)

    before = set(b.coll.objects)
    shelves(b, p, rng)
    arcade(b, room, p, (-0.98, 2.42))
    popcorn(b, room, p, rng, (-2.50, 0.36))
    counter(b, room, p, r)
    spinner(b, p, rng, (-1.42, 1.44))
    cassette_rug(b, p, (r.HERO[0] + 0.05, r.HERO[1] + 0.03))
    skateboard(b, p, (-0.66, 1.06))
    returns(b, p)
    rk.inked(b, before, p, 0.010)
    sign(b, room, p)
    b.light("#ff4aa0", 0.75, 3.2, (-1.7, 2.0, 1.9))
    b.light("#ffb45a", 1.15, 3.2, (-1.0, 0.9, 1.9), shadow=True)
    b.light("#3fd8ff", 0.45, 3.0, (0.5, 1.6, 1.2))
    r.place_hero(b)
    before = set(b.coll.objects)
    weapon(b, r.weapon_spot(b), p)
    rk.inked(b, before, p, 0.010)


def sign(b, room, p):
    """Неон над стеллажами: на высоком экране он виден целиком."""
    x, z = -1.80, 2.08
    before = set(b.coll.objects)
    rbox(b, "SignBoard", (1.55, 0.06, 0.50), (x, 2.96, z), p["night"], r=0.05)
    rk.inked(b, before, p)
    b.text("SignRental", "ПРОКАТ", 0.33, (x, 2.915, z), room["neon_pink"], extrude=0.018, bold=0.008)
    for name, size, dx, dz in (("SignTop", (1.42, 0.03, 0.026), 0, 0.205), ("SignLow", (1.42, 0.03, 0.026), 0, -0.205), ("SignA", (0.026, 0.03, 0.41), -0.71, 0), ("SignB", (0.026, 0.03, 0.41), 0.71, 0)):
        b.box(name, size, (x + dx, 2.92, z + dz), room["neon_cyan"], bevel=0.0)
    b.box("NeonStripLeft", (0.03, 2.05, 0.035), (-2.55, 1.92, 1.80), room["neon_cyan"], bevel=0.0)
    b.box("NeonStripBack", (1.02, 0.03, 0.035), (-2.02, 2.64, 1.80), room["neon_cyan"], bevel=0.0)


def cover(b, p, name, frame, rng):
    """Кассета обложкой к залу: на ней простая картинка — солнце, череп, молния, глаз. frame — пустышка, лицом к -Y."""
    back, art = rng.choice((("violet", "mustard"), ("red", "cream"), ("teal", "plum"), ("orange", "red"), ("blue", "pink"), ("plum", "pink"), ("pink", "mustard")))
    rbox(b, name, (0.215, 0.050, 0.325), (0, 0, 0), p["night"], frame, r=0.010)
    b.box(name + "ArtNoInk", (0.186, 0.006, 0.296), (0, -0.027, 0), p[back], frame, bevel=0.0)
    kind = rng.randrange(4)
    if kind == 0:
        b.cylinder(name + "SunNoInk", 0.058, 0.006, (0, -0.031, 0.035), p[art], frame, axis="Y", segments=24)
        for k in range(3):
            b.box(name + "WaveNoInk", (0.150 - k * 0.025, 0.006, 0.012), (0, -0.032, -0.055 - k * 0.026), p[art], frame, bevel=0.0)
    elif kind == 1:
        b.sphere(name + "SkullNoInk", 0.055, (0, -0.026, 0.035), p["cream"], frame, scale=(1, 0.18, 0.95))
        b.box(name + "JawNoInk", (0.060, 0.006, 0.036), (0, -0.032, -0.025), p["cream"], frame, bevel=0.0)
        for dx in (-0.021, 0.021):
            b.cylinder(name + "EyeNoInk", 0.015, 0.006, (dx, -0.038, 0.036), p["night"], frame, axis="Y", segments=14)
    elif kind == 2:
        rk.plate(b, name + "BoltNoInk", [(0.030, 0.100), (-0.052, 0.005), (-0.006, 0.005), (-0.030, -0.080), (0.052, 0.030), (0.008, 0.030)], 0.006, (0, -0.029, 0.010), p[art], frame)
    else:
        b.sphere(name + "LookNoInk", 0.062, (0, -0.026, 0.025), p["cream"], frame, scale=(1, 0.14, 0.62))
        b.cylinder(name + "IrisNoInk", 0.026, 0.006, (0, -0.036, 0.025), p[art], frame, axis="Y", segments=18)
        b.cylinder(name + "PupilNoInk", 0.012, 0.006, (0, -0.040, 0.025), p["night"], frame, axis="Y", segments=14)
    b.box(name + "TitleNoInk", (0.140, 0.006, 0.026), (0, -0.032, -0.120), p[art], frame, bevel=0.0)


def row_of_tapes(b, p, rng, name, long, frame):
    """Ряд на полке длиной long: корешки вперемешку, местами дыра, наклонённая кассета или обложка лицом. frame смотрит на -Y,
    ряд идёт по +x от нуля."""
    parts, x = [], 0.02
    label = len(SPINES)
    while x < long - 0.07:
        dice = rng.random()
        if dice < 0.07 and x < long - 0.26:
            spot = rk.turned(b, name + "Face", (x + 0.115, -0.02, 0.170), rng.uniform(-0.06, 0.06), frame, pitch=-0.08)
            cover(b, p, name + "Cover", spot, rng)
            x += 0.245
            continue
        if dice < 0.12:
            x += rng.uniform(0.04, 0.09)
            continue
        wide, tall = rng.uniform(0.052, 0.070), rng.uniform(0.300, 0.350)
        tone = rng.randrange(len(SPINES))
        parts.append(((wide - 0.004, 0.22, tall), (x + wide / 2, 0.09, tall / 2), tone))
        parts.append(((wide * 0.70, 0.006, 0.075), (x + wide / 2, -0.022, tall * 0.70), label))
        parts.append(((wide * 0.70, 0.006, 0.016), (x + wide / 2, -0.022, tall * 0.28), (tone + 3) % len(SPINES)))
        x += wide + 0.003
    b.merged(name, parts, [p[tone] for tone in SPINES] + [p["cream"]], frame)


def shelves(b, p, rng):
    """Два стеллажа углом. Полки с кантом, сверху стопки коробок и растение не помещаются — только кассеты."""
    levels = (0.12, 0.53, 0.94, 1.35)
    high = 1.76
    # Вдоль левой стены: лицом к +x.
    y0, y1 = 0.92, 2.96
    for y in (y0, (y0 + y1) / 2, y1 - 0.02):
        rbox(b, "ShelfSide", (0.36, 0.045, high), (-2.72, y, high / 2 + 0.03), p["shelf"], r=0.010)
    for z in (*levels, high):
        rbox(b, "ShelfBoard", (0.38, y1 - y0, 0.036), (-2.72, (y0 + y1) / 2, z), p["shelf"], r=0.008)
        rbox(b, "ShelfLip", (0.022, y1 - y0, 0.048), (-2.525, (y0 + y1) / 2, z), p["mustard" if z == high else "pink"], r=0.006)
    b.box("ShelfBackNoInk", (0.02, y1 - y0, high), (-2.885, (y0 + y1) / 2, high / 2), p["shelf_low"], bevel=0.0)
    for n, z in enumerate(levels):
        for half in range(2):
            frame = rk.turned(b, "RowL%d%d" % (n, half), (-2.575, y0 + 0.03 + half * (y1 - y0) / 2, z + 0.020), math.pi / 2)
            row_of_tapes(b, p, rng, "TapesL%d%d" % (n, half), (y1 - y0) / 2 - 0.06, frame)
    # Вдоль задней: лицом к -y.
    x0, x1 = -2.52, -1.44
    for x in (x0 + 0.02, x1):
        rbox(b, "ShelfSide", (0.045, 0.36, high), (x, 2.81, high / 2 + 0.03), p["shelf"], r=0.010)
    for z in (*levels, high):
        rbox(b, "ShelfBoard", (x1 - x0, 0.38, 0.036), ((x0 + x1) / 2, 2.81, z), p["shelf"], r=0.008)
        rbox(b, "ShelfLip", (x1 - x0, 0.022, 0.048), ((x0 + x1) / 2, 2.615, z), p["mustard" if z == high else "pink"], r=0.006)
    b.box("ShelfBackNoInk", (x1 - x0, 0.02, high), ((x0 + x1) / 2, 2.975, high / 2), p["shelf_low"], bevel=0.0)
    for n, z in enumerate(levels):
        row_of_tapes(b, p, rng, "TapesB%d" % n, x1 - x0 - 0.10, rk.turned(b, "RowB%d" % n, (x0 + 0.06, 2.665, z + 0.020)))


def arcade(b, room, p, at):
    """Игровой автомат: боковины с изломом, светящийся козырёк, экран, джойстик и кнопки."""
    x, y = at
    wide = 0.66
    side = [(-0.33, 0.06), (0.30, 0.06), (0.30, 1.74), (-0.24, 1.74), (-0.28, 1.50), (-0.10, 1.40), (0.02, 0.98), (-0.36, 0.86), (-0.36, 0.72), (-0.26, 0.62)]
    for dx, tone in ((-wide / 2, "pink"), (wide / 2 - 0.05, "pink")):
        rk.plate(b, "ArcadeSide", side, 0.05, (x + dx, y, 0), p[tone], facing="+X")
    inner = [(-0.29, 0.10), (0.28, 0.10), (0.28, 1.71), (-0.21, 1.71), (-0.25, 1.52), (-0.06, 1.42), (0.06, 0.985), (-0.32, 0.870), (-0.32, 0.735), (-0.23, 0.63)]
    rk.plate(b, "ArcadeCore", inner, wide - 0.10, (x - wide / 2 + 0.05, y, 0), p["night"], facing="+X")
    # Экран лежит на наклонной стенке между пультом и козырьком.
    low, high = V((x, y + 0.055, 0.995)), V((x, y - 0.055, 1.415))
    screen = rk.turned(b, "ArcadeScreen", tuple((low + high) / 2 + V((0, -0.022, 0))), pitch=-0.255 + 0.0)
    screen.rotation_euler = (math.atan2(-(high.y - low.y), high.z - low.z), 0, 0)
    rbox(b, "ArcadeBezel", (0.52, 0.03, 0.41), (0, 0, 0), p["violet_low"], screen, r=0.02)
    b.box("ArcadeGlassNoInk", (0.42, 0.016, 0.32), (0, -0.014, 0), room["game"], screen, bevel=0.0)
    ghosts = [((0.018, 0.004, 0.018), (dx * 0.018, -0.026, 0.090 + dz * 0.018), 0) for dx, dz in ((-9, 1), (-8, 2), (-7, 1), (-8, 0), (-2, 1), (-1, 2), (0, 1), (-1, 0), (5, 1), (6, 2), (7, 1), (6, 0))]
    ghosts += [((0.060, 0.004, 0.020), (0.03, -0.026, -0.120), 0), ((0.020, 0.004, 0.020), (0.03, -0.026, -0.102), 0), ((0.008, 0.004, 0.040), (0.03, -0.026, -0.040), 0)]
    b.merged("ArcadeGameNoInk", ghosts, [room["ghost"]], screen)
    # Козырёк с названием.
    rbox(b, "ArcadeSign", (0.56, 0.030, 0.170), (x, y - 0.262, 1.625), p["night"], r=0.012)
    b.text("ArcadeTextNoInk", "ECHO", 0.145, (x, y - 0.281, 1.625), room["neon_yellow"], extrude=0.004, bold=0.005)
    # Пульт: шарик и кнопки.
    panel = rk.turned(b, "ArcadePanel", (x, y - 0.155, 0.935), pitch=0.30)
    b.cylinder("StickBase", 0.036, 0.016, (-0.16, 0, 0.006), p["rubber"], panel, segments=20)
    b.cylinder("Stick", 0.009, 0.10, (-0.16, 0, 0.055), p["chrome"], panel, segments=10)
    b.sphere("StickBall", 0.032, (-0.16, 0, 0.115), p["red"], panel)
    for k, tone in enumerate(("mustard", "teal", "pink", "cream")):
        lathe(b, "ArcadeButton", [(0.024, 0.0), (0.024, 0.014), (0.016, 0.022)], (0.02 + (k % 3) * 0.075, 0.035 - (k // 3) * 0.075, 0.004), p[tone], panel, sides=18)
    rbox(b, "CoinDoor", (0.24, 0.020, 0.24), (x, y - 0.285, 0.36), p["grey"], r=0.010)
    for dx in (-0.055, 0.055):
        b.box("CoinSlotNoInk", (0.012, 0.008, 0.050), (x + dx, y - 0.298, 0.40), room["neon_pink"], bevel=0.0)
    bolt = [(0.10, 0.42), (-0.16, 0.0), (0.0, 0.0), (-0.08, -0.36), (0.18, 0.10), (0.02, 0.10)]
    rk.plate(b, "ArcadeBolt", [(u * 0.75 + 0.05, v * 0.75) for u, v in bolt], 0.008, (x + wide / 2, y, 0.62), p["mustard"], facing="+X")


def popcorn(b, room, p, rng, at):
    """Тележка с попкорном: полосатый навес, светящийся ящик с горой кукурузы, котелок, колёса."""
    x, y = at
    w, d = 0.52, 0.56  # по x и y
    rbox(b, "CartBody", (w, d, 0.46), (x, y, 0.44), p["red"], r=0.025)
    for k in range(3):
        rbox(b, "CartStripe", (0.012, 0.075, 0.40), (x + w / 2 + 0.004, y - 0.18 + k * 0.18, 0.44), p["cream"], r=0.004)
        rbox(b, "CartStripe", (0.070, 0.012, 0.40), (x - 0.165 + k * 0.165, y - d / 2 - 0.004, 0.44), p["cream"], r=0.004)
    rbox(b, "CartTop", (w + 0.06, d + 0.06, 0.045), (x, y, 0.690), p["brass"], r=0.014)
    rbox(b, "CartGlow", (w - 0.06, d - 0.06, 0.40), (x - 0.01, y + 0.01, 0.915), room["warm"], r=0.012)
    for dx in (-1, 1):
        for dy in (-1, 1):
            b.cylinder("CartPost", 0.015, 0.44, (x + dx * (w / 2 - 0.015), y + dy * (d / 2 - 0.015), 0.930), p["brass_low"], segments=12)
    corn = []
    for _ in range(170):  # гора за стеклом: видна спереди
        u, v = rng.random(), rng.random()
        if rng.random() < 0.5:
            spot = (x + w / 2 - 0.030, y + (u - 0.5) * (d - 0.10), 0.725 + v * 0.17 * (1.2 - abs(u - 0.5) * 1.6))
        else:
            spot = (x + (u - 0.5) * (w - 0.10), y - d / 2 + 0.030, 0.725 + v * 0.17 * (1.2 - abs(u - 0.5) * 1.6))
        corn.append((spot, rng.uniform(0.018, 0.028), rng.randrange(2)))
    b.blobs("CartCorn", corn, (p["corn"], p["corn_pale"]))
    lathe(b, "Kettle", [(0.040, 0.0), (0.085, 0.012), (0.092, 0.080), (0.080, 0.086)], (x + 0.03, y - 0.04, 1.000), p["chrome"], sides=28)
    # Навес в полоску с фестонами.
    rbox(b, "RoofPlate", (w + 0.10, d + 0.10, 0.035), (x, y, 1.165), p["brass"], r=0.012)
    count = 6
    for k in range(count):
        tone = "red" if k % 2 else "cream"
        yk = y - (d + 0.10) / 2 + (k + 0.5) * (d + 0.10) / count
        slope = rbox(b, "RoofStripe", (0.40, (d + 0.10) / count + 0.002, 0.026), (x + 0.170, yk, 1.265), p[tone], r=0.004)
        slope.rotation_euler = (0, 0.52, 0)
        b.cylinder("RoofScallop", (d + 0.10) / count / 2, 0.018, (x + 0.338, yk, 1.160), p[tone], axis="X", segments=20)
    rk.plate(b, "RoofSide", [(-0.31, 0.0), (0.31, 0.0), (0.0, 0.180)], 0.030, (x, y - (d + 0.10) / 2, 1.180), p["mustard"])
    rbox(b, "CartSign", (0.026, 0.50, 0.110), (x + w / 2 + 0.022, y, 1.075), p["mustard"], r=0.012)
    b.text("CartTextNoInk", "ПОПКОРН", 0.092, (x + w / 2 + 0.037, y, 1.075), p["red"], extrude=0.003, facing="+X", bold=0.004)
    for dy in (-1, 1):  # колёса на дальнем и ближнем боку
        hub = (x - 0.05, y + dy * (d / 2 + 0.030), 0.215)
        b.torus("CartWheel", 0.150, 0.020, hub, p["rubber"], axis="Y", segments=36, sides=8)
        for k in range(4):
            rod = b.cylinder("CartSpoke", 0.009, 0.29, hub, p["brass"], segments=8)
            rod.rotation_euler = (0, k * math.pi / 4, 0)
        b.sphere("CartHub", 0.030, hub, p["brass"])
    b.cylinder("CartLeg", 0.020, 0.17, (x + 0.20, y - 0.20, 0.140), p["brass_low"], segments=12)
    b.light("#ffb84a", 0.95, 2.0, (x + 0.60, y - 0.50, 1.0))
    for k in range(26):  # просыпалось
        spot = (x + 0.42 + rng.gauss(0, 0.13), y - 0.12 + rng.gauss(0, 0.20), 0.062)
        b.sphere("SpiltNoInk", rng.uniform(0.013, 0.020), spot, p["corn" if k % 2 else "corn_pale"])


def spinner(b, p, rng, at):
    """Вертушка с новинками: крутится сама."""
    x, y = at
    lathe(b, "SpinnerBase", [(0.250, 0.0), (0.250, 0.025), (0.200, 0.050), (0.040, 0.075)], (x, y, 0.055), p["violet"], sides=40)
    b.cylinder("SpinnerPole", 0.024, 0.20, (x, y, 0.20), p["chrome"], segments=16)
    spin = b.empty("SpinY_28_Rack", (x, y, 0.28))
    b.cylinder("RackPole", 0.022, 1.08, (0, 0, 0.54), p["chrome"], spin, segments=14)
    for level in range(3):
        z = 0.05 + level * 0.345
        b.cylinder("RackTray", 0.170, 0.018, (0, 0, z), p["pink"], spin, segments=32)
        for k in range(4):
            a = k * math.pi / 2 + level * 0.5
            spot = rk.turned(b, "RackSpot%d%d" % (level, k), (math.sin(a) * 0.115, -math.cos(a) * 0.115, z + 0.175), a, spin, pitch=-0.10)
            cover(b, p, "RackCover%d%d" % (level, k), spot, rng)
    topper = rk.plate(b, "RackStar", rk.star(5, 0.115, 0.050), 0.030, (0, 0.015, 1.175), p["mustard"], spin)
    topper.rotation_euler = (math.pi / 2, 0, 0.6)


def counter(b, room, p, r):
    """Прилавок справа: на нём касса и жвачка, спереди неон и наклейки."""
    y = r.WEAPON[1]
    rbox(b, "Counter", (3.2, 0.68, 0.90), (1.92, y + 0.02, 0.50), p["violet"], r=0.03)
    rbox(b, "CounterTop", (3.34, 0.82, 0.065), (1.92, y + 0.02, r.TOP - 0.033), p["top"], r=0.020)
    rbox(b, "CounterFoot", (3.24, 0.72, 0.10), (1.92, y + 0.02, 0.10), p["night"], r=0.012)
    for i, key in enumerate(("neon_pink", "neon_cyan")):
        b.box("CounterNeonNoInk%d" % i, (3.10, 0.022, 0.026), (1.92, y - 0.335, 0.855 - i * 0.065), room[key], bevel=0.0)
    for k in range(4):
        rbox(b, "CounterPanel", (0.52, 0.020, 0.46), (0.70 + k * 0.62, y - 0.322, 0.46), p["violet_low"], r=0.016)
    sticker = rk.turned(b, "StickerTape", (0.70, y - 0.340, 0.47), roll=0.12)
    rbox(b, "StickerBody", (0.34, 0.012, 0.215), (0, 0, 0), p["tape"], sticker, r=0.018)
    b.box("StickerLabelNoInk", (0.28, 0.006, 0.105), (0, -0.007, 0.030), p["cream"], sticker, bevel=0.0)
    b.box("StickerWindowNoInk", (0.17, 0.006, 0.050), (0, -0.011, 0.010), p["night"], sticker, bevel=0.0)
    reg = rk.turned(b, "Register", (0.52, y + 0.12, r.TOP), 0.20)
    rbox(b, "RegisterBase", (0.40, 0.38, 0.13), (0, 0, 0.065), p["teal"], reg, r=0.025)
    rbox(b, "RegisterDrawer", (0.35, 0.02, 0.070), (0, -0.192, 0.055), p["cream"], reg, r=0.008)
    b.sphere("RegisterKnob", 0.014, (0, -0.208, 0.055), p["brass"], reg)
    keys = rbox(b, "RegisterKeys", (0.35, 0.22, 0.09), (0, -0.05, 0.165), p["teal"], reg, r=0.020)
    keys.rotation_euler = (0.38, 0, 0)
    for row in range(3):
        for col in range(5):
            rbox(b, "RegisterKey", (0.044, 0.034, 0.022), (-0.120 + col * 0.060, -0.115 + row * 0.055, 0.176 + row * 0.022), p[("cream", "mustard", "pink")[(row * 5 + col) % 7 % 3]], reg, r=0.006)
    rbox(b, "RegisterHead", (0.32, 0.10, 0.15), (0, 0.120, 0.300), p["teal"], reg, r=0.025)
    b.box("RegisterDisplay", (0.24, 0.010, 0.075), (0, 0.066, 0.305), room["lcd"], reg, bevel=0.0)


def cassette_rug(b, p, center):
    """Ковёр в форме кассеты: той самой, с которой Лео не расстаётся."""
    x, y = center
    z = 0.062
    wide, deep = 1.86, 1.22
    corner = 0.12
    outline = [(-wide / 2 + corner, -deep / 2), (wide / 2 - corner, -deep / 2), (wide / 2, -deep / 2 + corner), (wide / 2, deep / 2 - corner), (wide / 2 - corner, deep / 2), (-wide / 2 + corner, deep / 2), (-wide / 2, deep / 2 - corner), (-wide / 2, -deep / 2 + corner)]
    b.prism("RugBase", outline, 0.018, (x, y, z), p["rug"])
    for name, size, dy, tone, lift in (("Label", (1.50, 0.62), 0.12, "cream", 1), ("Stripe", (1.50, 0.13), 0.305, "pink", 2), ("StripeLow", (1.50, 0.05), 0.200, "teal", 2), ("Window", (0.86, 0.26), 0.020, "night", 2), ("Lip", (0.94, 0.13), -0.500, "tape_low", 1)):
        b.box("Rug%sNoInk" % name, (size[0], size[1], 0.006), (x, y + dy, z + 0.018 + lift * 0.0024), p[tone], bevel=0.0)
    for dx in (-0.27, 0.27):
        b.cylinder("RugReelNoInk", 0.092, 0.006, (x + dx, y + 0.020, z + 0.0265), p["cream"], segments=32)
        teeth = [((0.030, 0.020, 0.005), (x + dx + math.cos(k * math.pi / 3) * 0.055, y + 0.020 + math.sin(k * math.pi / 3) * 0.055, z + 0.0310), 0, k * math.pi / 3) for k in range(6)]
        b.merged("RugTeethNoInk", teeth, [p["night"]])
    for dx in (-0.84, 0.84):
        for dy in (-0.52, 0.52):
            b.cylinder("RugScrewNoInk", 0.030, 0.006, (x + dx, y + dy, z + 0.0215), p["tape_low"], segments=16)


def skateboard(b, p, at):
    """Скейт Лео брошен у прилавка."""
    s = rk.turned(b, "Skate", (at[0], at[1], 0.060), 0.95)
    deck = [(math.copysign(0.29, math.cos(a)) + 0.115 * math.cos(a), 0.115 * math.sin(a)) for a in [2 * math.pi * k / 28 + 0.05 for k in range(28)]]
    b.prism("Deck", deck, 0.022, (0, 0, 0.082), p["teal"], s)
    grip = [(u * 0.95, v * 0.90) for u, v in deck]
    b.prism("DeckGripNoInk", grip, 0.004, (0, 0, 0.1035), p["night"], s)
    rk.plate(b, "DeckBoltNoInk", [(0.09, 0.02), (-0.02, 0.055), (-0.01, 0.012), (-0.10, -0.02), (0.02, -0.055), (0.012, -0.010)], 0.004, (0, 0, 0.1075), p["pink"], s, facing="Z")
    for dx in (-0.24, 0.24):
        b.box("Truck", (0.05, 0.17, 0.024), (dx, 0, 0.060), p["chrome"], s, bevel=0.004)
        for dy in (-0.095, 0.095):
            b.cylinder("SkateWheel", 0.036, 0.040, (dx, dy, 0.040), p["pink"], s, axis="Y", segments=18, bevel=0.006)


def returns(b, p):
    """Стопка возвратов у стеллажа: кассеты плашмя, сверху записка."""
    s = rk.turned(b, "Returns", (-1.02, 1.70, 0.055), 0.4)
    rk.pages(b, "Return", ((0.32, 0.20, 0.050, "pink", 0.05), (0.32, 0.20, 0.050, "teal", -0.08), (0.32, 0.20, 0.050, "mustard", 0.12), (0.32, 0.20, 0.050, "plum", -0.03), (0.32, 0.20, 0.050, "red", 0.16), (0.32, 0.20, 0.050, "blue", -0.10)), p, s)
    note = rbox(b, "ReturnNote", (0.15, 0.15, 0.005), (0.02, 0, 0.304), p["note"], s, r=0.001)
    note.rotation_euler = (0, 0, 0.3)


def weapon(b, parent, p):
    """Кассета-бумеранг, та же, что у Лео в руках: жёлтая, белая наклейка, розовая полоса, окошко с катушками."""
    rbox(b, "CassetteBody", (0.74, 0.115, 0.47), (0, 0, 0), p["tape"], parent, r=0.035)
    rbox(b, "CassetteLip", (0.50, 0.135, 0.085), (0, 0, -0.200), p["tape_low"], parent, r=0.012)
    for side in (-1, 1):
        y = side * 0.0585
        rbox(b, "CassetteLabel", (0.62, 0.012, 0.255), (0, y, 0.055), p["cream"], parent, r=0.012)
        b.box("CassetteStripeNoInk", (0.62, 0.006, 0.058), (0, side * 0.0665, 0.128), p["pink"], parent, bevel=0.0)
        rbox(b, "CassetteWindow", (0.38, 0.010, 0.112), (0, side * 0.0660, 0.010), p["night"], parent, r=0.012)
        for x in (-0.125, 0.125):
            b.cylinder("CassetteReelNoInk", 0.044, 0.008, (x, side * 0.0720, 0.010), p["cream"], parent, axis="Y", segments=24)
            for k in range(6):
                a = k * math.pi / 3
                tooth = b.box("CassetteToothNoInk", (0.014, 0.006, 0.012), (x + math.cos(a) * 0.026, side * 0.0765, 0.010 + math.sin(a) * 0.026), p["night"], parent, bevel=0.0)
                tooth.rotation_euler = (0, -a, 0)
        for x, z in ((-0.335, 0.195), (0.335, 0.195), (-0.335, -0.195), (0.335, -0.195)):
            b.cylinder("CassetteScrew", 0.015, 0.010, (x, side * 0.058, z), p["chrome"], parent, axis="Y", segments=12)
    b.text("CassetteTextNoInk", "ECHO", 0.062, (-0.18, -0.0672, 0.082), p["night"], parent, extrude=0.002, bold=0.003)
