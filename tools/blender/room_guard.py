"""Пост охраны — ночная вахта Потапа на экране выбора. Стена мониторов (на одном прошёл Цензор, и Потап его проспал), пульт,
самовар с пончиками, кресло с пледом. На левой стене доска расследования: снимки, красная нитка, «кто он?». У края — полка
потеряшек: всё, что зрители забыли в зале. На полу ковёр из дома, под фонарём старый сейф.

Стены почти закрыты бейджем и героем: видна полоса под бейджем, левый край и пол. build() зовёт menu_rooms.py, r — его инструменты.
"""

import math

import mathutils
import room_kit as rk
from projector import lathe, rbox, tube

V = mathutils.Vector


def build(b, rid, rng, r):
    room = r.palette(rid, dict(r.COMMON, **{
        "wall": ("Wall", "#24406e", 0.9), "wainscot": ("Wainscot", "#1c3358", 0.7), "trim": ("Trim", "#b8783c", 0.5), "grout": ("Grout", "#0c1220", 0.9), "tile_a": ("TileA", "#2f4a78", 0.4), "tile_b": ("TileB", "#1d2c50", 0.4),
        "screen_a": ("ScreenCyan", "#8ff0ff", 0.3, 0.0, "#8ff0ff", 1.5), "screen_b": ("ScreenGreen", "#7dffa8", 0.3, 0.0, "#7dffa8", 1.3), "screen_c": ("ScreenBlue", "#7aa8ff", 0.3, 0.0, "#7aa8ff", 1.5), "screen_d": ("ScreenPink", "#ff7ab8", 0.3, 0.0, "#ff7ab8", 1.4),
        "beacon": ("BeaconGlass", "#ff2a3a", 0.3, 0.0, "#ff2a3a", 3.0), "blink_red": ("BlinkRed", "#ff3b3b", 0.4, 0.0, "#ff3b3b", 5.0), "blink_green": ("BlinkGreen", "#3bff8a", 0.4, 0.0, "#3bff8a", 4.0),
        "bulb": ("BulbLight", "#ffe0a0", 0.2, 0.0, "#ffd890", 6.0), "lens": ("Lens", "#fff4d0", 0.1, 0.0, "#fff4d0", 6.0), "ghost": ("InkGhost", "#140a24", 1.0),
    }))
    p = rk.paints(
        navy="#2b5cc8", navy_low="#1c3c8c", sea="#2a9ec0", sea_low="#1c6c90", bezel="#2a2450", brass=("#ffc42a", 0.8), brass_low=("#c97a1c", 0.4), cork="#b0743e", samovar=("#ffb52a", 1.0), leaf="#2fae6a", leaf_low="#1c7a4c", leaf_light="#5fd487",
        bear="#b8743c", bear_low="#e8b070", donut="#e0a050", violet="#7a4ae0", photo="#dcd2f0", gun=("#5a6aa8", 0.7), gun_low=("#38427a", 0.5),
    )
    r.floor_checker(b, room["tile_a"], room["tile_b"], 0.6)
    r.walls(b, room, wainscot=0.62)

    before = set(b.coll.objects)
    monitors(b, room, p)
    desk(b, room, p)
    board(b, p)
    lost(b, p)
    armchair(b, p)
    safe(b, p, r)
    rk.rug(b, "Rug", (r.HERO[0] + 0.05, r.HERO[1] + 0.02), (1.80, 1.24), p, ("red", "mustard", "navy_low"))
    rk.plant(b, (-2.52, 2.62, 0.055), p, pot="pink", leaves=11, size=0.46, seed=0.6)
    rk.inked(b, before, p)
    b.light("#8fdcff", 0.85, 3.2, (-1.05, 1.85, 1.35))
    b.light("#ffb85a", 1.35, 3.0, (-1.75, 2.0, 1.15), shadow=True)
    b.light("#ff9a4a", 0.45, 2.2, (-2.2, 0.0, 1.5))
    r.place_hero(b)
    before = set(b.coll.objects)
    weapon(b, r.weapon_spot(b), room, p)
    rk.inked(b, before, p, 0.010)


def weapon(b, parent, room, p):
    """Фонарь Потапа, тот же, что у него в руке: тёмная рукоять с насечкой, золотые кольца, стальной раструб в чёрной резине.
    Луч Godot ставит на WeaponBeam."""
    tilt = rk.turned(b, "FlashTilt", (0, 0, 0), parent=parent, roll=0.32)
    lathe(b, "FlashBody", [(0.058, -0.34), (0.058, 0.17)], (0, 0, 0), p["bezel"], tilt, "X", 36)
    for i in range(7):
        b.torus("FlashGripNoInk", 0.0585, 0.0070, (-0.265 + i * 0.045, 0, 0), p["rubber"], tilt, axis="X", segments=32, sides=6)
    lathe(b, "FlashTail", [(0.050, -0.395), (0.066, -0.385), (0.066, -0.335)], (0, 0, 0), p["chrome"], tilt, "X", 32)
    for x in (-0.315, 0.140):
        b.torus("FlashRing", 0.062, 0.014, (x, 0, 0), p["brass"], tilt, axis="X", segments=32, sides=8)
    lathe(b, "FlashHead", [(0.066, 0.165), (0.066, 0.215), (0.086, 0.255), (0.118, 0.345)], (0, 0, 0), p["chrome"], tilt, "X", 40)
    b.torus("FlashRim", 0.112, 0.020, (0.350, 0, 0), p["rubber"], tilt, axis="X", segments=40, sides=10)
    b.cylinder("FlashLensNoInk", 0.104, 0.012, (0.352, 0, 0), room["lens"], tilt, axis="X", segments=36)
    rbox(b, "FlashButton", (0.070, 0.040, 0.030), (0.080, 0, 0.066), p["brass"], tilt, r=0.008)
    beam = b.empty("WeaponBeam", (0.37, 0, 0), tilt)
    beam.rotation_euler = (0, 0, -math.pi / 2)  # +Y пустышки смотрит вдоль фонаря


def monitors(b, room, p):
    """Три монитора в ряд на пульте и три поменьше на полке: корпуса скруглённые, у каждого ручки и свой цвет."""
    tones = ("sea", "ivory", "navy", "ivory", "navy", "sea")
    glow = ("screen_a", "screen_c", "screen_b", "screen_b", "screen_d", "screen_c")
    x0, y = -1.40, 2.76
    for n in range(6):
        row, col = divmod(n, 3)
        x, z = x0 + col * 0.64 + (0.03 if row else 0.0), 1.10 + row * 0.55
        body = rbox(b, "Crt", (0.60, 0.46, 0.50), (x, y, z), p[tones[n]], r=0.07)
        body.rotation_euler = (0, 0, 0.05 * ((n * 3) % 5 - 2) / 2)
        rbox(b, "CrtBezel", (0.545, 0.05, 0.445), (x, y - 0.225, z), p["bezel"], r=0.05)
        rbox(b, "CrtScreenNoInk", (0.400, 0.03, 0.330), (x - 0.040, y - 0.245, z + 0.010), room[glow[n]], r=0.05)
        for k in range(2):
            b.cylinder("CrtKnob", 0.024, 0.030, (x + 0.215, y - 0.255, z + 0.110 - k * 0.080), p["mustard" if k else "chrome"], axis="Y", segments=14, bevel=0.004)
        for k in range(4):
            b.box("CrtGrille", (0.048, 0.012, 0.010), (x + 0.215, y - 0.250, z - 0.040 - k * 0.028), p["steel"], bevel=0.0)
        if n == 3:  # антенна
            for side in (-1, 1):
                tube(b, "Antenna", [(x, y, z + 0.24), (x + side * 0.20, y, z + 0.56)], 0.008, p["chrome"], smooth_path=False)
                b.sphere("AntennaTip", 0.022, (x + side * 0.20, y, z + 0.57), p["red"])
            lathe(b, "AntennaBase", [(0.07, 0.0), (0.06, 0.03), (0.02, 0.05)], (x, y, z + 0.24), p["bezel"], sides=20)
    rbox(b, "MonitorShelf", (2.06, 0.52, 0.045), (x0 + 0.64, y + 0.02, 1.375), p["wood"], r=0.012)
    for dx in (-0.98, 0.98):
        rbox(b, "ShelfPost", (0.06, 0.45, 0.56), (x0 + 0.64 + dx, y + 0.03, 1.10), p["wood_low"], r=0.012)
    censor_on_screen(b, room, (x0 - 0.040, y - 0.268, 1.110))
    seats_on_screen(b, room, (x0 + 0.60, y - 0.268, 1.110))
    # Мигалка на верхнем ряду: крутится, красный прожектор бегает по стенам.
    x, z = x0 + 1.31, 1.90
    lathe(b, "BeaconBase", [(0.10, 0.0), (0.10, 0.035), (0.075, 0.05)], (x, y, z), p["bezel"], sides=28)
    b.cylinder("BeaconDomeNoInk", 0.075, 0.13, (x, y, z + 0.115), room["beacon"], segments=20, top=0.05)
    spin = b.empty("SpinY_350_Beacon", (x, y, z + 0.115))
    b.box("BeaconMirror", (0.05, 0.01, 0.08), (0, 0, 0), room["chrome"], spin, bevel=0.0)
    b.light("#ff2a3a", 2.6, 6.0, (0, 0.06, 0), spin, kind="Spot")


def censor_on_screen(b, room, at):
    """На левом нижнем экране — силуэт Цензора: голова-куб, ножницы, осколки пикселей."""
    x, y, z = at
    parts = [((0.105, 0.004, 0.100), (x - 0.02, y, z + 0.060), 0), ((0.050, 0.004, 0.060), (x - 0.02, y, z - 0.010), 0), ((0.170, 0.004, 0.120), (x - 0.02, y, z - 0.090), 0)]
    parts += [((s, 0.004, s), (x + dx, y, z + dz), 0) for dx, dz, s in ((0.050, 0.120, 0.022), (0.075, 0.095, 0.015), (0.070, 0.135, 0.012))]
    b.merged("GhostNoInk", parts, [room["ghost"]])
    for turn in (-0.22, 0.22):
        blade = b.box("GhostBladeNoInk", (0.014, 0.004, 0.150), (x + 0.115 + turn * 0.10, y, z + 0.010), room["ghost"], bevel=0.0)
        blade.rotation_euler = (0, turn, 0)
    b.box("GhostEyesNoInk", (0.090, 0.004, 0.014), (x - 0.02, y - 0.004, z + 0.066), room["blink_red"], bevel=0.0)


def seats_on_screen(b, room, at):
    """На среднем — пустой зал: ряды кресел перед экраном."""
    x, y, z = at
    parts = []
    for row in range(3):
        wide = 0.040 + row * 0.012
        for k in range(-3 + row // 2, 4 - row // 2):
            parts.append(((wide * 0.85, 0.004, wide * 0.9), (x + k * wide * 1.12, y - row * 0.001, z - 0.030 - row * 0.045), 0))
    b.merged("SeatsNoInk", parts, [room["ghost"]])


def desk(b, room, p):
    """Стол с пультом: тумба с ящиками, самовар, пончики, журнал, лампа."""
    x, y, top = -1.02, 2.62, 0.62
    rbox(b, "DeskTop", (2.36, 0.80, 0.06), (x, y - 0.02, top), p["wood"], r=0.018)
    rbox(b, "DeskBody", (2.20, 0.62, 0.52), (x, y + 0.02, 0.32), p["navy"], r=0.02)
    for k in range(3):
        for low in range(2):
            rbox(b, "DeskDrawer", (0.62, 0.03, 0.20), (x - 0.72 + k * 0.72, y - 0.295, 0.445 - low * 0.235), p["sea" if (k + low) % 2 else "navy_low"], r=0.012)
            tube(b, "DrawerPull", [(x - 0.80 + k * 0.72, y - 0.315, 0.455 - low * 0.235), (x - 0.78 + k * 0.72, y - 0.345, 0.455 - low * 0.235), (x - 0.66 + k * 0.72, y - 0.345, 0.455 - low * 0.235), (x - 0.64 + k * 0.72, y - 0.315, 0.455 - low * 0.235)], 0.009, p["brass"], smooth_path=False)
    console = rk.turned(b, "ConsoleSpot", (x + 0.34, y - 0.23, top + 0.075), pitch=0.38)
    rbox(b, "Console", (1.16, 0.28, 0.09), (0, 0, 0), p["bezel"], console, r=0.02)
    lamps = [((0.044, 0.030, 0.020), (-0.52 + i * 0.075, 0.075, 0.052), i % 3) for i in range(12)]
    b.merged("ConsoleKeysNoInk", lamps, [room["blink_red"], room["blink_green"], p["mustard"]], console)
    for i in range(8):
        b.cylinder("ConsoleKnob", 0.022, 0.026, (-0.50 + i * 0.095, 0.0, 0.056), p[("chrome", "pink", "teal", "mustard")[i % 4]], console, segments=14, bevel=0.004)
    for i in range(5):
        rbox(b, "ConsoleSlot", (0.012, 0.10, 0.006), (0.32 + i * 0.045, -0.03, 0.046), p["rubber"], console, r=0.002)
        rbox(b, "ConsoleSlider", (0.030, 0.018, 0.020), (0.32 + i * 0.045, -0.06 + ((i * 3) % 5) * 0.016, 0.056), p["cream"], console, r=0.004)
    # Самовар — на левом краю стола, у лампы.
    s = (x - 0.95, y - 0.12, top + 0.03)
    lathe(b, "SamovarBase", [(0.115, 0.0), (0.115, 0.022), (0.075, 0.040), (0.055, 0.075)], s, p["samovar"], sides=32)
    lathe(b, "SamovarBody", [(0.055, 0.070), (0.110, 0.105), (0.158, 0.190), (0.160, 0.280), (0.120, 0.350), (0.128, 0.362), (0.128, 0.378), (0.090, 0.392), (0.050, 0.430), (0.062, 0.470), (0.050, 0.474)], s, p["samovar"], sides=40)
    lathe(b, "Teapot", [(0.045, 0.474), (0.075, 0.500), (0.078, 0.540), (0.040, 0.575), (0.012, 0.600)], s, p["red"], sides=28)
    tube(b, "TeapotSpout", [(s[0] + 0.060, s[1] - 0.030, s[2] + 0.515), (s[0] + 0.105, s[1] - 0.055, s[2] + 0.560)], 0.014, p["red"])
    for side in (-1, 1):
        tube(b, "SamovarHandle", [(s[0] + side * 0.140, s[1], s[2] + 0.300), (s[0] + side * 0.215, s[1], s[2] + 0.315), (s[0] + side * 0.205, s[1], s[2] + 0.235), (s[0] + side * 0.150, s[1], s[2] + 0.225)], 0.014, p["wood_low"])
    tube(b, "SamovarTap", [(s[0] + 0.05, s[1] - 0.130, s[2] + 0.165), (s[0] + 0.075, s[1] - 0.215, s[2] + 0.160), (s[0] + 0.077, s[1] - 0.222, s[2] + 0.115)], 0.015, p["brass_low"])
    b.box("TapKey", (0.055, 0.016, 0.014), (s[0] + 0.066, s[1] - 0.185, s[2] + 0.200), p["brass_low"], bevel=0.004)
    rk.mug(b, (x - 0.70, y - 0.31, top + 0.03), p, "red", turn=0.4)
    # Тарелка пончиков.
    plate = (x + 1.06, y - 0.24, top + 0.03)
    lathe(b, "Plate", [(0.06, 0.0), (0.135, 0.018), (0.140, 0.026), (0.06, 0.012)], plate, p["cream"], sides=36)
    for n, (dx, dy, dz, tone) in enumerate(((-0.055, -0.03, 0.040, "pink"), (0.060, -0.02, 0.040, "teal"), (0.0, 0.055, 0.040, "mustard"), (0.0, 0.0, 0.086, "pink"))):
        at = (plate[0] + dx, plate[1] + dy, plate[2] + dz)
        b.torus("Donut%d" % n, 0.040, 0.024, at, p["donut"], segments=24, sides=10)
        b.torus("Icing%d" % n, 0.040, 0.0215, (at[0], at[1], at[2] + 0.008), p[tone], segments=24, sides=10)
    log = rk.turned(b, "Logbook", (x - 0.40, y - 0.30, top + 0.03), 0.18)
    rk.pages(b, "Log", ((0.28, 0.21, 0.030, "red", 0.0), (0.26, 0.19, 0.012, "cream", 0.02)), p, log)


def board(b, p):
    """Доска расследования на пробке: Потап ловит Цензора. Снимки, записки, красная нитка от кнопки к кнопке."""
    x, y, z = -2.87, 1.42, 1.22
    rbox(b, "BoardFrame", (0.050, 1.56, 0.92), (x, y, z), p["wood_low"], r=0.012)
    rbox(b, "BoardCork", (0.030, 1.46, 0.82), (x + 0.018, y, z), p["cork"], r=0.006)
    face = x + 0.040
    spots = {}
    for name, dy, dz, wide, tall, tone, turn, pin in (
        ("Suspect", 0.02, -0.02, 0.32, 0.38, "photo", 0.03, "red"), ("Clue1", -0.52, 0.18, 0.24, 0.20, "photo", -0.10, "mustard"), ("Clue2", 0.50, 0.20, 0.24, 0.20, "photo", 0.09, "teal"), ("Clue3", -0.46, -0.20, 0.26, 0.24, "note", 0.08, "pink"),
        ("Clue4", 0.47, -0.17, 0.28, 0.21, "cream", -0.06, "red"), ("Clue5", 0.02, 0.31, 0.30, 0.13, "pink", -0.03, "mustard"),
    ):
        spots[name] = (rk.pinned(b, name, (face, y + dy, z + dz), (wide, tall), p, tone, turn, pin=pin), V((face + 0.020, y + dy, z + dz + tall / 2 - 0.022)))
    # Портрет подозреваемого: розовый куб с прорезью и вопрос.
    who = spots["Suspect"][0]
    b.box("SuspectBackNoInk", (0.006, 0.26, 0.26), (0.006, 0, 0.030), p["plum_low"], who, bevel=0.0)
    for row in range(5):
        for col in range(5):
            if row == 1:
                continue
            tone = ("pink", "cream", "red")[(row * 2 + col * 3) % 3]
            b.box("SuspectPixelNoInk", (0.006, 0.030, 0.030), (0.011, (col - 2) * 0.032, 0.115 - row * 0.032), p[tone], who, bevel=0.0)
    b.box("SuspectVisorNoInk", (0.008, 0.175, 0.030), (0.012, 0, 0.083), p["rubber"], who, bevel=0.0)
    for side in (-1, 1):
        b.box("SuspectEyeNoInk", (0.008, 0.045, 0.010), (0.016, side * 0.038, 0.083), p["pink"], who, bevel=0.0)
    b.box("SuspectSuitNoInk", (0.006, 0.20, 0.055), (0.011, 0, -0.070), p["cream"], who, bevel=0.0)
    b.text("SuspectTextNoInk", "КТО?", 0.075, (0.008, 0, -0.145), p["red"], who, extrude=0.002, facing="+X", bold=0.004)
    # Улики: ножницы, отрезанный кадр, след, билет.
    clue = spots["Clue1"][0]
    b.box("ClueSkyNoInk", (0.006, 0.20, 0.135), (0.006, 0, 0.012), p["teal"], clue, bevel=0.0)
    for turn in (-0.45, 0.45):
        blade = b.box("ClueBladeNoInk", (0.008, 0.014, 0.115), (0.012, turn * 0.03, 0.022), p["cream"], clue, bevel=0.0)
        blade.rotation_euler = (turn, 0, 0)
        b.torus("ClueRingNoInk", 0.016, 0.005, (0.014, -turn * 0.075, -0.040), p["pink"], clue, axis="X", segments=16, sides=6)
    clue = spots["Clue2"][0]
    b.box("ClueSkyNoInk", (0.006, 0.20, 0.135), (0.006, 0, 0.012), p["plum"], clue, bevel=0.0)
    for k in range(-1, 2):
        b.box("ClueFrameNoInk", (0.008, 0.046, 0.060), (0.011, k * 0.058, 0.012), p[("mustard", "rubber", "pink")[k + 1]], clue, bevel=0.0)
    clue = spots["Clue3"][0]
    for k in range(4):
        b.box("NoteLineNoInk", (0.006, 0.19 - 0.03 * (k % 3), 0.011), (0.007, -0.01, 0.055 - k * 0.038), p["navy"], clue, bevel=0.0)
    clue = spots["Clue4"][0]
    for dy, dz, s in ((-0.06, 0.02, 0.030), (0.03, -0.02, 0.030), (0.09, 0.035, 0.020)):
        b.cylinder("PrintNoInk", s, 0.006, (0.008, dy, dz), p["plum"], clue, axis="X", segments=18)
        b.cylinder("PrintHoleNoInk", s * 0.5, 0.008, (0.009, dy, dz), p["cream"], clue, axis="X", segments=14)
    b.text("ClueTextNoInk", "УЛИКИ", 0.080, (0.008, 0, -0.010), p["cream"], spots["Clue5"][0], extrude=0.002, facing="+X", bold=0.004)
    middle = spots["Suspect"][1]
    for name in ("Clue1", "Clue2", "Clue3", "Clue4", "Clue5"):
        end = spots[name][1]
        sag = middle.lerp(end, 0.5) + V((0.012, 0, -0.022))
        tube(b, "Thread", [tuple(middle), tuple(sag), tuple(end)], 0.0055, p["red"])


def lost(b, p):
    """Полка потеряшек у левого края: медведь, шляпа, мяч, зонт, кроссовок — всё, что забыли в зале."""
    x, y = -2.62, 0.34
    for dy in (-0.44, 0.44):
        rbox(b, "RackSide", (0.42, 0.045, 1.08), (x, y + dy, 0.60), p["wood_low"], r=0.012)
    for z in (0.14, 0.62, 1.10):
        rbox(b, "RackShelf", (0.46, 0.92, 0.045), (x, y, z), p["wood"], r=0.010)
    rbox(b, "RackSign", (0.030, 0.80, 0.135), (x + 0.235, y, 1.055), p["mustard"], r=0.012)
    b.text("RackTextNoInk", "ПОТЕРЯШКИ", 0.105, (x + 0.252, y, 1.055), p["plum_low"], extrude=0.003, facing="+X", bold=0.004)
    # Наверху медведь, один глаз — пуговица.
    bear = rk.turned(b, "Bear", (x + 0.02, y + 0.10, 1.125), -0.75)
    b.sphere("BearBody", 0.120, (0, 0, 0.110), p["bear"], bear, scale=(0.92, 1.0, 1.05))
    b.sphere("BearBelly", 0.080, (0.055, 0, 0.105), p["bear_low"], bear, scale=(0.75, 0.9, 1.0))
    b.sphere("BearHead", 0.105, (0.015, 0, 0.300), p["bear"], bear, scale=(0.95, 1.08, 0.95))
    b.sphere("BearSnout", 0.050, (0.100, 0, 0.275), p["bear_low"], bear, scale=(0.9, 1.1, 0.85))
    b.sphere("BearNose", 0.018, (0.146, 0, 0.290), p["rubber"], bear)
    for side in (-1, 1):
        b.sphere("BearEar", 0.042, (0.0, side * 0.085, 0.385), p["bear"], bear, scale=(0.7, 1, 1))
        b.sphere("BearLeg", 0.055, (0.105, side * 0.075, 0.045), p["bear"], bear, scale=(1.25, 0.9, 0.85))
        b.sphere("BearArm", 0.042, (0.055, side * 0.120, 0.150), p["bear"], bear, scale=(1.0, 0.9, 1.5))
    b.sphere("BearEye", 0.013, (0.105, 0.040, 0.325), p["rubber"], bear)
    b.cylinder("BearButton", 0.020, 0.010, (0.106, -0.040, 0.325), p["red"], bear, axis="X", segments=14)
    rbox(b, "BearPatch", (0.012, 0.045, 0.040), (0.110, 0.030, 0.140), p["teal"], bear, r=0.003)
    # Шляпа, мяч, термос — на средней полке; зонт и кроссовок внизу.
    lathe(b, "Hat", [(0.155, 0.0), (0.160, 0.012), (0.090, 0.020), (0.086, 0.100), (0.070, 0.118), (0.020, 0.106)], (x + 0.03, y - 0.22, 0.645), p["violet"], sides=36)
    b.torus("HatBand", 0.089, 0.013, (x + 0.03, y - 0.22, 0.685), p["pink"], segments=32, sides=6)
    b.sphere("Ball", 0.120, (x + 0.05, y + 0.15, 0.765), p["red"])
    for axis in ("X", "Y"):
        b.torus("BallStripe", 0.119, 0.010, (x + 0.05, y + 0.15, 0.765), p["cream"], axis=axis, segments=36, sides=6)
    rbox(b, "Parcel", (0.24, 0.24, 0.20), (x + 0.02, y - 0.25, 0.265), p["card"], r=0.012)
    rbox(b, "ParcelTape", (0.245, 0.05, 0.205), (x + 0.02, y - 0.25, 0.265), p["cream"], r=0.006)
    shoe = rk.turned(b, "Shoe", (x + 0.04, y + 0.16, 0.165), 0.35)
    rbox(b, "ShoeSole", (0.26, 0.095, 0.035), (0, 0, 0.018), p["cream"], shoe, r=0.016)
    b.sphere("ShoeToe", 0.055, (0.070, 0, 0.052), p["teal"], shoe, scale=(1.15, 0.82, 0.70))
    rbox(b, "ShoeHeel", (0.120, 0.082, 0.105), (-0.055, 0, 0.080), p["teal"], shoe, r=0.028)
    # Зонт прислонён к полке.
    top, low = V((x + 0.34, y - 0.44, 1.02)), V((x + 0.46, y - 0.50, 0.07))
    way = (top - low).normalized()
    tube(b, "UmbrellaRod", [tuple(low), tuple(top)], 0.011, p["chrome"], smooth_path=False)
    cone = lathe(b, "Umbrella", [(0.012, 0.0), (0.050, 0.10), (0.062, 0.34), (0.045, 0.56), (0.020, 0.62)], tuple(low + way * 0.06), p["pink"], sides=10)
    cone.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    hook = top + way * 0.02
    tube(b, "UmbrellaHook", [tuple(top - way * 0.05), tuple(hook), tuple(hook + V((0.030, -0.030, 0.050))), tuple(hook + V((0.075, -0.040, 0.040))), tuple(hook + V((0.085, -0.040, -0.010)))], 0.016, p["wood_low"])


def armchair(b, p):
    """Продавленное кресло с клетчатым пледом: здесь Потап «бдит»."""
    c = rk.turned(b, "Armchair", (-1.28, 1.52, 0.0), -0.55)
    rbox(b, "ChairBase", (0.66, 0.62, 0.20), (0, 0, 0.225), p["green"], c, r=0.06)
    rbox(b, "ChairSeat", (0.50, 0.54, 0.15), (0, -0.05, 0.375), p["leaf_light"], c, r=0.065)
    back = rbox(b, "ChairBack", (0.66, 0.19, 0.62), (0, 0.255, 0.60), p["green"], c, r=0.085)
    back.rotation_euler = (-0.16, 0, 0)
    for side in (-1, 1):
        rbox(b, "ChairArm", (0.155, 0.60, 0.33), (side * 0.325, -0.02, 0.385), p["green"], c, r=0.07)
        for dy in (-0.22, 0.22):
            lathe(b, "ChairFoot", [(0.022, 0.0), (0.034, 0.08)], (side * 0.27, dy, 0.055), p["wood_low"], c, sides=12)
    for dx in (-0.16, 0.0, 0.16):
        b.sphere("ChairButton", 0.018, (dx, 0.150, 0.70), p["mustard"], c)
    # Плед свисает через подлокотник: клетка полосами.
    path = [V((0.225, 0, 0.480)), V((0.250, 0, 0.560)), V((0.330, 0, 0.572)), V((0.405, 0, 0.545)), V((0.425, 0, 0.440)), V((0.432, 0, 0.300)), V((0.440, 0, 0.175))]
    for name, y0, y1, lift, tone in (("Plaid", -0.27, 0.20, 0.0, "red"), ("PlaidA", -0.205, -0.150, 0.006, "cream"), ("PlaidB", -0.060, -0.005, 0.006, "navy"), ("PlaidC", 0.085, 0.140, 0.006, "cream")):
        b.strip(name + ("" if name == "Plaid" else "NoInk"), [(q + V((lift, y0, lift)), q + V((lift, y1, lift))) for q in path], p[tone], c)
    for q0, q1, tone in ((path[3], path[4], "navy"), (path[4].lerp(path[5], 0.6), path[5].lerp(path[6], 0.1), "cream")):
        b.strip("PlaidCrossNoInk", [(q + V((0.009, -0.268, 0.004)), q + V((0.009, 0.198, 0.004))) for q in (q0.lerp(q1, 0.3), q0.lerp(q1, 0.75))], p[tone], c)
    fringe = [((0.012, 0.016, 0.055), (0.441, -0.262 + k * 0.0305, 0.150), 0) for k in range(16)]
    b.merged("PlaidFringeNoInk", fringe, [p["cream"]], c)
    pillow = rbox(b, "Pillow", (0.34, 0.12, 0.26), (-0.05, 0.12, 0.560), p["mustard"], c, r=0.058)
    pillow.rotation_euler = (-0.30, 0.18, 0)


def safe(b, p, r):
    """Старый сейф под фонарём: колесо-штурвал, замок с делениями, наклейка «ОХРАНА»."""
    wx, wy = r.WEAPON[0], r.WEAPON[1]
    rbox(b, "SafeBody", (0.74, 0.60, 0.86), (wx, wy, 0.525), p["gun"], r=0.035)
    rbox(b, "SafeTop", (0.80, 0.66, 0.055), (wx, wy, r.TOP - 0.028), p["gun_low"], r=0.018)
    for dx in (-0.29, 0.29):
        for dy in (-0.22, 0.22):
            lathe(b, "SafeFoot", [(0.055, 0.0), (0.045, 0.05)], (wx + dx, wy + dy, 0.05), p["gun_low"], sides=16)
    front = wy - 0.300
    rbox(b, "SafeDoor", (0.62, 0.045, 0.70), (wx, front - 0.012, 0.515), p["gun_low"], r=0.02)
    rbox(b, "SafePanel", (0.53, 0.020, 0.61), (wx, front - 0.040, 0.515), p["gun"], r=0.014)
    for dz in (-0.21, 0.21):
        b.cylinder("SafeHinge", 0.026, 0.13, (wx - 0.325, front - 0.020, 0.515 + dz), p["brass_low"], segments=16)
    # Штурвал.
    at = (wx + 0.02, front - 0.105, 0.445)
    b.torus("Wheel", 0.115, 0.016, at, p["brass"], axis="Y", segments=40, sides=10)
    for k in range(3):
        a = k * math.pi / 3 + 0.3
        rod = b.cylinder("WheelRod", 0.011, 0.225, at, p["brass_low"], segments=10)
        rod.rotation_euler = (0, a, 0)
    lathe(b, "WheelHub", [(0.040, 0.0), (0.040, 0.05), (0.022, 0.066)], (at[0], front - 0.050, at[2]), p["brass"], axis="-Y", sides=24)
    # Лимб.
    lathe(b, "Dial", [(0.056, 0.0), (0.056, 0.020), (0.032, 0.026), (0.028, 0.045)], (wx - 0.165, front - 0.048, 0.700), p["rubber"], axis="-Y", sides=32)
    for k in range(10):
        a = k * math.pi / 5
        tick = b.box("DialTickNoInk", (0.004, 0.004, 0.012), (wx - 0.165 + math.sin(a) * 0.045, front - 0.071, 0.700 + math.cos(a) * 0.045), p["cream"], bevel=0.0)
        tick.rotation_euler = (0, a, 0)
    rbox(b, "SafeLabel", (0.30, 0.012, 0.085), (wx + 0.090, front - 0.054, 0.705), p["mustard"], r=0.008)
    b.text("SafeTextNoInk", "ОХРАНА", 0.068, (wx + 0.090, front - 0.062, 0.705), p["plum_low"], extrude=0.002, bold=0.003)
    star = rk.plate(b, "SafeStar", rk.star(5, 0.050, 0.022), 0.010, (wx - 0.17, front - 0.050, 0.295), p["pink"])
    star.rotation_euler = (math.pi / 2, 0.2, 0)
