"""Мастерская времени — будка Кронида на экране выбора. В задней стене светятся большие башенные часы, видные изнутри, как
окно; перед ними крутится перемоточный стол и сыплются песочные часы в полроста. На левой стене часы всех мастей, каждые
врут по-своему, и печка-буржуйка: в будке вечный сквозняк. Плёнка сушится на верёвке, на ковре-циферблате спит кот.

Стены почти закрыты бейджем и героем: видна полоса под бейджем, левый край и пол. build() зовёт menu_rooms.py, r — его инструменты.
"""

import math

import bmesh
import kit
import mathutils
import projector
import room_kit as rk
from projector import lathe, rbox, tube

V = mathutils.Vector
CLOCK = (-1.02, 2.99, 1.34)  # середина больших часов
CLOCK_R = 0.86


def build(b, rid, rng, r):
    room = r.palette(rid, dict(r.COMMON, **{
        "wall": ("Wall", "#3f2a66", 0.92), "wainscot": ("Wainscot", "#2e1740", 0.8), "trim": ("Trim", "#a3663a", 0.6), "grout": ("Grout", "#140a18", 0.9), "plank_a": ("PlankA", "#5c3550", 0.7), "plank_b": ("PlankB", "#4c2b46", 0.75),
        "face": ("ClockLight", "#ffd98a", 0.4, 0.0, "#ffa83a", 0.95), "face_low": ("ClockLightLow", "#ff9a3a", 0.4, 0.0, "#ff7a24", 0.95), "bulb": ("BulbLight", "#ffe0a0", 0.2, 0.0, "#ffd080", 6.0),
        "fire": ("NeonFire", "#ff7a1e", 0.4, 0.0, "#ff6a14", 3.4), "fire_hot": ("NeonFireHot", "#ffd84a", 0.4, 0.0, "#ffd04a", 4.6), "sand": ("SandGlow", "#ffc83a", 0.4, 0.0, "#ffae2a", 1.2),
        "lcd": ("ScreenLcd", "#4dff9a", 0.4, 0.0, "#4dff9a", 2.0),
    }))
    p = rk.paints(iron="#3a2a58", iron_low="#241640", brass=("#ffc42a", 0.8), brass_low=("#c97a1c", 0.4), walnut="#8a4a2c", walnut_low="#54281e", face="#fff2d2", violet="#7a3ae0", violet_low="#43208c", blue="#2f7cf0", kettle=("#ff5a3c", 0.4), stone="#6a5a8a", fur="#4a3a78")
    r.floor_planks(b, room["plank_a"], room["plank_b"])
    r.walls(b, room, wainscot=0.62)

    before = set(b.coll.objects)
    big_clock(b, room, p)
    rewind_bench(b, room, p)
    wall_clocks(b, room, p)
    stove(b, room, p)
    drying(b, p)
    hourglass(b, room, p, (-1.18, 1.42, 0.06))
    rk.round_rug(b, "Rug", (r.HERO[0] + 0.05, r.HERO[1] + 0.05), 1.02, p, ("violet_low", "mustard", "violet"))
    rk.cat(b, (r.HERO[0] - 0.62, r.HERO[1] - 0.36, 0.09), 0.35, p, fur="fur")
    cans(b, p, rng, r)
    papers(b, p)
    rk.inked(b, before, p)
    b.light("#ffab48", 1.45, 4.6, (CLOCK[0] + 0.1, 1.75, 1.75), shadow=True)
    b.light("#ff8a3a", 0.7, 2.4, (-1.0, 2.55, 0.7))
    b.light("#8a4aff", 0.55, 3.6, (0.9, 0.3, 1.7))
    r.place_hero(b)
    before = set(b.coll.objects)
    weapon(b, r.weapon_spot(b), room, p)
    rk.inked(b, before, p, 0.010)


def weapon(b, parent, room, p):
    """Пульт Кронида, тот же, что у него в руке: красная кнопка, пауза на табло, антенна, синяя изолента."""
    tilt = rk.turned(b, "RemoteTilt", (0, 0, -0.02), parent=parent, roll=-0.42)
    rbox(b, "RemoteBody", (0.225, 0.090, 0.700), (0, 0, 0), p["plum"], tilt, r=0.030)
    rbox(b, "RemoteFace", (0.185, 0.020, 0.620), (0, -0.042, 0.005), p["rubber"], tilt, r=0.012)
    rbox(b, "RemoteEye", (0.140, 0.062, 0.055), (0, 0, 0.362), p["red"], tilt, r=0.016)
    b.box("RemoteScreen", (0.155, 0.012, 0.125), (0, -0.054, 0.185), room["lcd"], tilt, bevel=0.0)
    for x in (-0.028, 0.028):
        b.box("PauseNoInk", (0.028, 0.008, 0.080), (x, -0.063, 0.185), p["rubber"], tilt, bevel=0.0)
    lathe(b, "RemoteButton", [(0.046, 0.0), (0.046, 0.016), (0.034, 0.030)], (0, -0.050, 0.055), p["red"], tilt, "-Y", 28)
    for row in range(3):
        for col, tone in enumerate(("cream", "cream", "cream") if row else ("pink", "teal", "mustard")):
            rbox(b, "RemoteKey", (0.040, 0.022, 0.030), ((col - 1) * 0.056, -0.056, -0.028 - row * 0.050), p[tone], tilt, r=0.008)
    for z, turn in ((-0.200, 0.10), (-0.262, -0.06)):
        rbox(b, "RemoteTape", (0.245, 0.108, 0.054), (0, 0, z), p["blue"], tilt, r=0.024).rotation_euler = (0, turn, 0)
    tube(b, "RemoteAntenna", [(0.078, 0.020, 0.340), (0.108, 0.024, 0.600)], 0.010, p["chrome"], tilt, smooth_path=False)
    b.sphere("RemoteTip", 0.028, (0.109, 0.024, 0.610), p["mustard"], tilt)


def big_clock(b, room, p):
    """Часы во всю стену: матовое стекло светится, спицы и цифры — чёрным силуэтом; стрелки идут (их двигает игра)."""
    x, y, z = CLOCK
    b.cylinder("ClockGlass", CLOCK_R, 0.03, (x, y - 0.01, z), room["face"], axis="Y", segments=80)
    b.torus("ClockWarmNoInk", CLOCK_R * 0.90, 0.045, (x, y - 0.012, z), room["face_low"], axis="Y", segments=72, sides=6)
    lathe(b, "ClockFrame", [(CLOCK_R + 0.115, 0.0), (CLOCK_R + 0.115, 0.085), (CLOCK_R + 0.080, 0.120), (CLOCK_R + 0.010, 0.120), (CLOCK_R - 0.015, 0.085), (CLOCK_R - 0.015, 0.0)], (x, y, z), p["brass"], axis="-Y", sides=96)
    b.torus("ClockBead", CLOCK_R + 0.048, 0.020, (x, y - 0.122, z), p["brass_low"], axis="Y", segments=80, sides=8)
    for ring, thick in ((0.70, 0.013), (0.26, 0.018)):
        b.torus("ClockRing", CLOCK_R * ring, thick, (x, y - 0.045, z), p["iron"], axis="Y", segments=64, sides=8)
    for k in range(12):
        a = k * math.pi / 6
        way = V((math.sin(a), 0, math.cos(a)))
        # Заклёпки по раме, перемычки, цифры: у четвертей — двойная черта.
        at = V((x, y - 0.115, z)) + way * (CLOCK_R + 0.048)
        b.sphere("ClockRivet", 0.030, tuple(at), p["brass"])
        spoke = b.box("ClockSpoke", (0.016, 0.022, CLOCK_R * 0.42), tuple(V((x, y - 0.040, z)) + way * CLOCK_R * 0.47), p["iron"], bevel=0.0)
        spoke.rotation_euler = (0, a, 0)
        for shift in ((-0.030, 0.030) if k % 3 == 0 else (0.0,)):
            side = V((math.cos(a), 0, -math.sin(a))) * shift
            mark = b.box("ClockMark", (0.032, 0.022, CLOCK_R * (0.17 if k % 3 == 0 else 0.13)), tuple(V((x, y - 0.050, z)) + way * CLOCK_R * 0.835 + side), p["iron_low"], bevel=0.0)
            mark.rotation_euler = (0, a, 0)
    for name, speed, long, wide, tone, start in (("Hour", -2, 0.40, 0.060, "iron_low", 2.25), ("Minute", -14, 0.66, 0.042, "iron_low", 0.85)):
        spin = b.empty("SpinZ_%d_%s" % (speed, name), (x, y - (0.085 if name == "Hour" else 0.105), z))
        hold = b.empty("Hold" + name, (0, 0, 0), spin)
        hold.rotation_euler = (0, start * 1.0, 0)
        tip = CLOCK_R * long
        rk.plate(b, "Hand" + name, [(-wide * 0.5, -0.10), (wide * 0.5, -0.10), (wide * 0.35, tip * 0.45), (wide * 1.1, tip * 0.62), (0, tip), (-wide * 1.1, tip * 0.62), (-wide * 0.35, tip * 0.45)], 0.014, (0, 0, 0), p[tone], hold)
    lathe(b, "ClockHub", [(0.075, 0.0), (0.075, 0.03), (0.045, 0.055)], (x, y - 0.115, z), p["brass"], axis="-Y", sides=32)


def rewind_bench(b, room, p):
    """Перемоточный стол: две бобины гоняют плёнку, между ними склейка, рядом чай."""
    x, y, top = -1.72, 2.52, 0.60
    rbox(b, "BenchTop", (1.40, 0.62, 0.07), (x, y, top), p["wood"], r=0.018)
    rbox(b, "BenchApron", (1.28, 0.50, 0.10), (x, y, top - 0.08), p["wood_low"], r=0.01)
    for dx in (-0.60, 0.60):
        for dy in (-0.23, 0.23):
            lathe(b, "BenchLeg", [(0.030, 0.06), (0.040, 0.12), (0.026, 0.20), (0.044, 0.36), (0.044, 0.50)], (x + dx, y + dy, 0.0), p["wood_low"], sides=18)
    rbox(b, "Drawer", (0.42, 0.03, 0.075), (x + 0.32, y - 0.255, top - 0.078), p["wood"], r=0.008)
    b.sphere("DrawerKnob", 0.018, (x + 0.32, y - 0.280, top - 0.078), p["brass"])
    mats = {**p, "film": p["film"]}
    for i, (dx, radius, speed) in enumerate(((-0.40, 0.30, 230), (0.38, 0.24, 340))):
        rbox(b, "Spindle%d" % i, (0.055, 0.09, 0.40), (x + dx, y + 0.17, top + 0.22), p["plum"], r=0.012)
        rbox(b, "SpindleFoot%d" % i, (0.18, 0.20, 0.035), (x + dx, y + 0.12, top + 0.05), p["plum_low"], r=0.012)
        spin = b.empty("SpinZ_%d_Rewind%d" % (-speed, i), (x + dx, y + 0.02, top + 0.38))
        projector.film_reel(b, "Rewind%d" % i, (0, 0, 0), radius, spin, mats, full=0.76 if i == 0 else 0.55)
    film = rbox(b, "RewindFilm", (0.80, 0.030, 0.008), (x - 0.01, y + 0.02, top + 0.175), p["film"], r=0.002)
    film.rotation_euler = (0, -0.03, 0)
    rbox(b, "Splicer", (0.22, 0.15, 0.055), (x + 0.0, y - 0.02, top + 0.065), p["teal"], r=0.014)
    rbox(b, "SplicerArm", (0.030, 0.17, 0.022), (x + 0.05, y - 0.02, top + 0.115), p["chrome"], r=0.006).rotation_euler = (0.30, 0, 0)
    b.sphere("SplicerKnob", 0.022, (x + 0.05, y - 0.105, top + 0.145), p["red"])
    rk.mug(b, (x + 0.55, y - 0.17, top + 0.036), p, "teal", turn=-0.7)
    can = projector.film_can(b, "BenchCan", 0.17, (x - 0.48, y - 0.10, top + 0.036), p, "pink")
    can.scale = (0.85, 0.85, 0.75)


def dial(b, name, loc, radius, p, rim, hour, minute, face="face", depth=0.05):
    """Циферблат на левой стене: обод, лицо, засечки, две стрелки."""
    x, y, z = loc
    lathe(b, name + "Rim", [(radius + 0.030, 0.0), (radius + 0.030, depth), (radius + 0.010, depth + 0.020), (radius - 0.004, depth + 0.012), (radius - 0.004, depth - 0.010)], loc, p[rim], axis="X", sides=44)
    b.cylinder(name + "Face", radius, 0.008, (x + depth - 0.006, y, z), p[face], axis="X", segments=40)
    marks = []
    for k in range(12):
        a = k * math.pi / 6
        far = radius * 0.82
        marks.append((name, a, far, k % 3 == 0))
    for _, a, far, big in marks:
        tick = b.box(name + "TickNoInk", (0.006, 0.013 if big else 0.008, radius * (0.20 if big else 0.12)), (x + depth + 0.001, y + math.sin(a) * far, z + math.cos(a) * far), p["iron_low"], bevel=0.0)
        tick.rotation_euler = (-a, 0, 0)
    for a, long, wide in ((hour, 0.50, 0.020), (minute, 0.74, 0.013)):
        hand = b.box(name + "HandNoInk", (0.008, wide, radius * long), (x + depth + 0.006, y + math.sin(a) * radius * long * 0.42, z + math.cos(a) * radius * long * 0.42), p["red" if wide < 0.015 else "iron_low"], bevel=0.0)
        hand.rotation_euler = (-a, 0, 0)
    b.sphere(name + "Hub", 0.014, (x + depth + 0.012, y, z), p["brass"])


def wall_clocks(b, room, p):
    """Часы всех мастей на левой стене: каждые показывают своё время. У ходиков качается маятник."""
    x = -2.88
    # Ходики с кукушкой: домик, маятник-диск, гири-шишки.
    y, z = 2.52, 1.18
    house = [(-0.17, -0.20), (0.17, -0.20), (0.17, 0.10), (0.0, 0.27), (-0.17, 0.10)]
    rk.plate(b, "CuckooHouse", house, 0.11, (x, y, z), p["walnut"], facing="+X")
    for side in (-1, 1):
        roof = rbox(b, "CuckooRoof", (0.19, 0.30, 0.036), (x + 0.085, y + side * 0.105, z + 0.200), p["red"], r=0.010)
        roof.rotation_euler = (side * -0.79, 0, 0)
    dial(b, "Cuckoo", (x + 0.085, y, z - 0.055), 0.098, p, "brass", 1.2, 4.4, depth=0.036)
    rk.plate(b, "CuckooDoor", [(-0.040, -0.035), (0.040, -0.035), (0.040, 0.030), (0.0, 0.058), (-0.040, 0.030)], 0.020, (x + 0.112, y, z + 0.115), p["iron_low"], facing="+X")
    b.sphere("CuckooBird", 0.026, (x + 0.150, y, z + 0.112), p["mustard"])
    beak = b.cylinder("CuckooBeak", 0.010, 0.030, (x + 0.182, y, z + 0.110), p["red"], axis="X", top=0.001, segments=8)
    beak.location.x += 0.004
    swing = b.empty("Sway_16_Cuckoo", (x + 0.060, y, z - 0.18))
    b.box("PendulumRod", (0.012, 0.014, 0.30), (0, 0, -0.15), p["brass_low"], swing, bevel=0.0)
    b.cylinder("PendulumDisc", 0.052, 0.018, (0.004, 0, -0.31), p["brass"], swing, axis="X", segments=24, bevel=0.004)
    for dy, low in ((-0.09, 0.46), (0.09, 0.34)):
        b.cylinder("WeightChain", 0.006, low, (x + 0.05, y + dy, z - 0.19 - low / 2), p["brass_low"], segments=6)
        b.sphere("WeightCone", 0.034, (x + 0.05, y + dy, z - 0.22 - low), p["walnut_low"], scale=(1, 1, 1.7))
    dial(b, "RoundA", (x, 1.86, 1.30), 0.20, p, "teal", 5.2, 1.9)
    dial(b, "RoundB", (x, 1.32, 1.55), 0.135, p, "pink", 2.8, 5.5)
    dial(b, "RoundC", (x, 0.92, 1.20), 0.17, p, "brass", 0.6, 3.4)
    dial(b, "RoundD", (x, 1.40, 1.05), 0.115, p, "violet", 4.0, 0.7, face="mustard")
    dial(b, "RoundE", (x, 0.50, 1.52), 0.15, p, "red", 3.3, 2.4)
    dial(b, "RoundF", (x, 0.22, 1.12), 0.12, p, "blue", 1.8, 5.0)
    # Будильник на печной полке стоит отдельно — в stove().


def stove(b, room, p):
    """Буржуйка у левого края: огонь за решёткой, чайник, труба в стену, рядом дрова."""
    x, y = -2.46, 0.40
    for dx in (-0.17, 0.17):
        for dy in (-0.15, 0.15):
            lathe(b, "StoveLeg", [(0.028, 0.0), (0.022, 0.05), (0.036, 0.13)], (x + dx, y + dy, 0.055), p["iron_low"], sides=12)
    lathe(b, "StoveBody", [(0.215, 0.0), (0.250, 0.05), (0.265, 0.24), (0.250, 0.46), (0.225, 0.50)], (x, y, 0.17), p["iron"], sides=44)
    for z in (0.215, 0.625):
        b.torus("StoveBand", 0.250, 0.016, (x, y, z), p["brass_low"], segments=44, sides=8)
    lathe(b, "StoveTop", [(0.270, 0.0), (0.285, 0.020), (0.270, 0.045), (0.10, 0.050)], (x, y, 0.655), p["iron_low"], sides=44)
    # Дверца смотрит на героя: на угол комнаты.
    door = rk.turned(b, "StoveDoor", (x, y, 0.40), -math.pi / 4)
    rbox(b, "DoorFrame", (0.07, 0.28, 0.25), (0.245, 0, 0), p["iron_low"], door, r=0.03)
    b.box("FireNoInk", (0.02, 0.205, 0.175), (0.275, 0, 0), room["fire"], door, bevel=0.0)
    for k, (dy, high) in enumerate(((-0.062, 0.085), (-0.012, 0.130), (0.045, 0.100))):
        flame = rk.plate(b, "FlameNoInk%d" % k, [(-0.032, 0), (0.032, 0), (0.018, high * 0.55), (0.0, high), (-0.020, high * 0.5)], 0.006, (0.286, dy, -0.085), room["fire_hot"], door, facing="+X")
        flame.location.x += 0.0
    for dy in (-0.075, -0.025, 0.025, 0.075):
        b.cylinder("Grate", 0.0085, 0.19, (0.300, dy, 0), p["iron_low"], door, segments=8)
    b.sphere("DoorKnob", 0.022, (0.300, 0.128, 0.0), p["brass"], door)
    b.light("#ff7a2a", 1.9, 2.6, (x + 0.55, y - 0.55, 0.55), shadow=False)
    # Труба с коленом.
    for z0, z1 in ((0.70, 1.02), (1.05, 2.60)):
        b.cylinder("Pipe", 0.075, z1 - z0, (x - 0.09, y + 0.05, (z0 + z1) / 2), p["iron"], segments=28)
    for z in (0.72, 1.035, 1.70):
        b.torus("PipeRing", 0.078, 0.014, (x - 0.09, y + 0.05, z), p["brass_low"], segments=28, sides=8)
    # Чайник.
    k = rk.turned(b, "Kettle", (x + 0.10, y - 0.08, 0.705), -0.9)
    lathe(b, "KettleBody", [(0.080, 0.0), (0.108, 0.020), (0.112, 0.070), (0.080, 0.125), (0.040, 0.140), (0.038, 0.155), (0.012, 0.165)], (0, 0, 0), p["kettle"], k)
    b.sphere("KettleKnob", 0.016, (0, 0, 0.175), p["iron_low"], k)
    tube(b, "KettleSpout", [(0.085, 0, 0.050), (0.140, 0, 0.080), (0.165, 0, 0.130)], 0.020, p["kettle"], k)
    tube(b, "KettleHandle", [(-0.075, 0, 0.125), (-0.045, 0, 0.215), (0.045, 0, 0.215), (0.075, 0, 0.125)], 0.011, p["iron_low"], k)
    for n in range(5):  # дрова
        log = b.cylinder("Log%d" % n, 0.052, 0.34, (-2.52 + (n % 3) * 0.112 + (0.055 if n > 2 else 0), -0.22, 0.115 + (n // 3) * 0.092), p["walnut"], axis="Y", segments=14)
        b.cylinder("LogEnd%d" % n, 0.042, 0.346, tuple(log.location), p["card"], axis="Y", segments=14)


def drying(b, p):
    """Проявленная плёнка сушится на верёвке через угол: на прищепках висят куски с цветными кадрами."""
    a, c = V((-2.80, 1.62, 1.86)), V((-1.96, 2.90, 1.92))
    line = [a.lerp(c, k / 8) - V((0, 0, 0.10 * math.sin(math.pi * k / 8))) for k in range(9)]
    tube(b, "DryLine", [tuple(q) for q in line], 0.007, p["cream"])
    way = (c - a).normalized()
    turn = math.atan2(way.y, way.x)
    for n, (k, long) in enumerate(((0.16, 0.62), (0.34, 0.86), (0.52, 0.70), (0.70, 0.94), (0.87, 0.74))):
        at = a.lerp(c, k) - V((0, 0, 0.10 * math.sin(math.pi * k)))
        strip = rk.turned(b, "Strip%d" % n, tuple(at), turn)
        bend = 0.045 * (1 if n % 2 else -1)

        def edge(t, half, lift, bend=bend, long=long):  # лента чуть закручена: край на высоте t
            return tuple(V((bend * math.sin(t * 5) + side * half * math.cos(t * 2.2 * bend * 20), -0.03 * math.sin(t * 4) - lift + side * half * math.sin(t * 2.2 * bend * 20), -long * t)) for side in (-1, 1))

        b.strip("StripFilm", [edge(k / 24, 0.046, 0.0) for k in range(25)], p["film"], strip)
        count = max(5, round(long / 0.105))
        for part in range(count):
            tone = ("mustard", "teal", "pink", "cream")[(part + n) % 4]
            b.strip("StripFrameNoInk", [edge((part + q) / count, 0.030, 0.008) for q in (0.16, 0.5, 0.84)], p[tone], strip)
        rbox(b, "Peg", (0.026, 0.040, 0.075), (0, 0, 0.0), p["wood"], strip, r=0.006)


def hourglass(b, room, p, loc):
    """Песочные часы в полроста: песок светится и сыплется тонкой струйкой."""
    x, y, z = loc
    for low in (0.0, 0.72):
        lathe(b, "GlassPlate", [(0.225, 0.0), (0.240, 0.015), (0.240, 0.045), (0.215, 0.060)], (x, y, z + low), p["walnut"], sides=40)
        b.torus("PlateBand", 0.238, 0.010, (x, y, z + low + 0.030), p["brass"], segments=40, sides=6)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2 + 0.25
        lathe(b, "Pillar", [(0.018, 0.05), (0.028, 0.14), (0.015, 0.25), (0.030, 0.39), (0.015, 0.53), (0.028, 0.64), (0.018, 0.73)], (x + math.cos(a) * 0.190, y + math.sin(a) * 0.190, z), p["brass"], sides=16)
    # Песок: сверху воронка, снизу горка; стекло — светлый обвод по краям колб.
    lathe(b, "SandTopNoInk", [(0.018, 0.415), (0.105, 0.530), (0.128, 0.585), (0.128, 0.592)], (x, y, z), room["sand"], sides=32)
    lathe(b, "SandLowNoInk", [(0.138, 0.062), (0.136, 0.110), (0.070, 0.190), (0.010, 0.225)], (x, y, z), room["sand"], sides=32)
    b.cylinder("SandFallNoInk", 0.007, 0.20, (x, y, z + 0.315), room["sand"], segments=8)
    for high, radius in ((0.075, 0.140), (0.215, 0.128), (0.300, 0.085), (0.392, 0.026), (0.485, 0.085), (0.565, 0.128), (0.705, 0.140)):
        b.torus("GlassLine", radius, 0.0065, (x, y, z + high), p["cream"], segments=36, sides=6)


def cans(b, p, rng, r):
    """Стопки коробок с плёнкой: под пультом, у стены и у правого края."""
    wx, wy = r.WEAPON[0], r.WEAPON[1]
    tones = ("pink", "teal", "mustard", "red", "green")
    for i in range(9):
        shift = ((i * 37) % 7 - 3) * 0.009
        projector.film_can(b, "StackCan%d" % i, 0.345, (wx + shift, wy - shift, 0.06 + i * 0.1035), p, tones[i % 5], label="ВЧЕРА" if i == 8 else None, turn=i * 0.7 if i < 8 else 0.55)
    for i in range(4):
        projector.film_can(b, "CornerCan%d" % i, 0.27, (-0.42 + (i % 2) * 0.03, 2.30, 0.06 + i * 0.1035), p, tones[(i + 2) % 5], turn=i * 0.9)
    open_can = projector.lathe(b, "OpenCan", [(0.26, 0.0), (0.27, 0.01), (0.27, 0.085), (0.245, 0.085), (0.24, 0.03), (0.05, 0.03)], (0.02, 1.52, 0.06), p["tin"], sides=48)
    open_can.rotation_euler = (0, 0, 0)
    b.cylinder("OpenFilm", 0.200, 0.05, (0.02, 1.52, 0.115), p["film"], segments=40)
    b.cylinder("OpenHub", 0.055, 0.056, (0.02, 1.52, 0.118), p["mustard"], segments=24)


def papers(b, p):
    """На полу у стола — чертежи и шестерни: он всё время что-то чинит."""
    for n, (x, y, turn, tone) in enumerate(((-0.55, 1.20, 0.4, "cream"), (-0.72, 1.02, -0.5, "ivory"))):
        sheet = rbox(b, "Sheet%d" % n, (0.34, 0.24, 0.006), (x, y, 0.068 + n * 0.005), p[tone], r=0.002)
        sheet.rotation_euler = (0, 0, turn)
        for k in range(3):
            line = b.box("SheetLineNoInk", (0.24, 0.010, 0.003), (x + math.sin(turn) * (k - 1) * -0.055, y + math.cos(turn) * (k - 1) * 0.055, 0.074 + n * 0.005), p["blue"], bevel=0.0)
            line.rotation_euler = (0, 0, turn)
    for n, (x, y, radius, tone) in enumerate(((-0.34, 0.92, 0.095, "brass"), (-0.20, 1.08, 0.060, "steel"))):
        bm = bmesh.new()
        for k in range(10):
            a = k * math.pi / 5
            bmesh.ops.create_cube(bm, size=1.0, matrix=mathutils.Matrix.Rotation(a, 4, "Z") @ mathutils.Matrix.Translation((radius, 0, 0)) @ mathutils.Matrix.Diagonal((0.034, 0.026, 0.028, 1)))
        teeth = b._object("GearTeeth%d" % n, bm, p[tone])
        teeth.location = (x, y, 0.080)
        lathe(b, "Gear%d" % n, [(radius, 0.0), (radius, 0.028), (radius * 0.55, 0.030), (radius * 0.50, 0.018), (radius * 0.30, 0.018), (radius * 0.28, 0.036), (radius * 0.12, 0.036)], (x, y, 0.066), p[tone], sides=32)


__all__ = ["build", "kit"]
