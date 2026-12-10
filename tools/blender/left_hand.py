"""Левая рука героев: ею они по очереди берут всё оружие, кроме своего. Жесты общие, предмет снимается отдельно.

aim — навёл: поднял к глазу, выстрелил, отдача, опустил; aimdash — то же на бегу: предмет у глаза, ноги идут как шли;
throw — бросил, hit — ударил с размаха; winddash и hitwind — замах на бегу, throwdash и hitdash — сам бросок и удар на бегу;
gain — новое оружие: поднял над головой. Сам предмет (ITEMS) снимается отдельным проходом, герой в нём только вырезает то, что
закрыл собой: пальцы ложатся поверх предмета, а новое оружие не требует переснимать героя. Точки (лампа камеры, стекло фонаря
Потапа) heroes.py кладёт рядом со снимком (*_marks.txt), а hero_sheets.py — в actors/left_cells.gd.
"""

import math

import bmesh
import bpy
import mathutils
import montage
import tween
from hero_kit import CANVAS, COTTON, RUBBER, V, flat, place
from left_sets import SHEETS

NAMES = [name for rows in SHEETS.values() for name, _ in rows]
SIZE = 1.85  # в бою аппарат крупнее настоящего: издали видно, что у героя в руках
LAMP = V((0.062, -0.048, 0.092))  # место лампы на аппарате
HOLD = ((0.85, 0.9), (0.9, 0.9), (0.95, 0.9), (1.0, 0.9))
PRESS = ((0.35, 0.35), (0.9, 0.9), (1.0, 0.9), (1.1, 0.9))
# Глаз, к которому подносят аппарат, от середины головы: вперёд, вбок, вверх. Щурит правый.
EYE = {"clerk": (0.260, 0.050, -0.010), "courier": (0.260, 0.050, -0.015), "guard": (0.315, 0.060, 0.000), "projectionist": (0.295, 0.050, 0.000)}
CHEST = {"guard": (0.520, 0.120, -0.040), "projectionist": (0.390, 0.080, 0.000)}  # до съёмки и после аппарат у груди
STEPS = (  # присел, наклон тела, головы; аппарат: у глаза или у груди, сдвиг, задран; плечи; веки, брови
    {"dip": -0.025, "lean": 0.10, "nod": 0.10, "at": "chest", "shift": (0.0, 0.0, 0.03), "tilt": 0.10, "shrug": 0.0, "lids": (0.10, 0.10), "brow": 0.012},
    {"dip": -0.065, "lean": 0.07, "nod": -0.02, "at": "eye", "shift": (0.0, 0.0, 0.0), "tilt": 0.0, "shrug": 0.02, "lids": (0.0, 1.0), "brow": 0.020},
    {"dip": 0.012, "lean": -0.13, "nod": -0.10, "at": "eye", "shift": (0.02, 0.0, 0.035), "tilt": -0.32, "shrug": 0.05, "lids": (0.0, 0.0), "brow": 0.034},
    {"dip": 0.0, "lean": 0.02, "nod": 0.12, "at": "chest", "shift": (0.02, 0.0, 0.05), "tilt": -0.10, "shrug": 0.0, "lids": (0.22, 0.22), "brow": 0.010},
)


def mark(f, name, spot):
    """Точка, которая нужна игре: она едет вместе с героем."""
    point = bpy.data.objects.new("Mark_" + name, None)
    f.scene.collection.objects.link(point)
    point.parent, point.location = f.root, spot


def camera(f, frame):
    """Аппарат смотрит вдоль +X: корпус с цветной полосой, объектив, лампа и кнопка."""
    a = frame @ mathutils.Matrix.Scale(SIZE, 4)
    body, cream, dark = flat("SnapBody", "#7a3df0", RUBBER), flat("SnapCream", "#fff6e2", RUBBER), flat("Dark", "#1c1236", RUBBER)
    f.box(a, (0, 0, 0), (0.090, 0.176, 0.124), body, line=0.014, bevel=0.016)
    for z, name, color in ((-0.012, "SnapSun", "#ffc81e"), (-0.030, "SnapPink", "#ff2e88")):
        f.box(a, (0, 0, z), (0.094, 0.180, 0.017), flat(name, color, COTTON), line=0, bevel=0)
    f.disc(a, (0.062, 0.012, -0.006), 0.047, 0.040, dark, sides=36)
    f.disc(a, (0.084, 0.012, -0.006), 0.034, 0.008, cream, line=0, sides=30)
    f.disc(a, (0.089, 0.012, -0.006), 0.026, 0.006, flat("SnapGlass", "#18d4e8", RUBBER), line=0, sides=30)
    f.disc(a, (0.093, 0.022, 0.006), 0.008, 0.004, cream, line=0, sides=14)
    f.box(a, (0.018, LAMP.y, LAMP.z), (0.062, 0.074, 0.060), cream, line=0.012, bevel=0.008)
    f.box(a, (0.050, LAMP.y, LAMP.z), (0.006, 0.054, 0.040), flat("SnapLamp", "#ffffff"), line=0, bevel=0)
    f.disc(a, (0.0, 0.052, 0.068), 0.014, 0.016, flat("SnapPink", "#ff2e88", COTTON), line=0.007, turn=(0, math.pi / 2, 0), sides=18)
    f.box(a, (0.047, 0.0, -0.052), (0.006, 0.120, 0.012), dark, line=0, bevel=0)
    mark(f, "muzzle", a @ LAMP)


def corn(f, frame, at, size, color):
    """Зерно попкорна: три дольки."""
    x, y, z = at
    for dx, dy, dz in ((0.0, 0.55, 0.0), (0.2, -0.45, 0.25), (0.35, 0.0, -0.45)):
        f.ball(frame, (x + dx * size, y + dy * size, z + dz * size), size * 0.72, color, line=0.007, detail=14)


def popcorn(f, frame):
    """Попкорн-пушка: полосатое ведро лежит раструбом вперёд, сверху воронка с горкой зёрен, за донышком — казённик с рычагом."""
    white, red, dark = flat("PopWhite", "#fff6e2", CANVAS), flat("PopRed", "#ff2f4e", CANVAS), flat("Dark", "#1c1236", RUBBER)
    gold, warm, light = flat("PopGold", "#ffc81e", RUBBER), flat("PopWarm", "#ffd97a", COTTON), flat("PopLight", "#fff3cf", COTTON)
    side = frame @ place((0, 0, 0), pitch=math.pi / 2)  # ось сечений ложится вдоль +X
    shape = ((-0.100, 0.088), (0.020, 0.112), (0.140, 0.140), (0.225, 0.188))
    f.loft([(side, 0, 0, x, r, r) for x, r in shape], white, line=0.015)
    for i in range(7):
        a = math.tau * i / 7 + 0.25
        f.tube([frame @ V((x, (r + 0.001) * math.cos(a), (r + 0.001) * math.sin(a))) for x, r in shape], [r * 0.225 for _, r in shape], red, line=0, squash=0.18, up=frame.to_3x3() @ V((0, math.cos(a), math.sin(a))), caps=False)
    f.loft([(side, 0, 0, x, r, r) for x, r in ((0.215, 0.196), (0.245, 0.200))], gold, line=0.013)
    f.disc(frame, (0.244, 0, 0), 0.172, 0.010, dark, line=0)
    for i, (y, z) in enumerate(((0.0, 0.0), (0.085, 0.05), (-0.085, 0.045), (0.05, -0.085), (-0.055, -0.08), (0.0, 0.105))):
        corn(f, frame, (0.250, y, z), 0.043, warm if i % 2 else light)
    f.loft([(side, 0, 0, x, r, r) for x, r in ((-0.150, 0.060), (-0.095, 0.092))], gold, line=0.013)
    hopper = frame @ place((0.030, 0, 0.100))
    f.loft([(hopper, 0, 0, z, r, r) for z, r in ((0.0, 0.045), (0.050, 0.060), (0.095, 0.105))], red, line=0.013)
    f.loft([(hopper, 0, 0, z, r, r) for z, r in ((0.090, 0.110), (0.108, 0.110))], gold, line=0.010)
    for i, (x, y, z) in enumerate(((0.05, 0.04, 0.12), (-0.05, 0.045, 0.12), (0.04, -0.05, 0.12), (-0.05, -0.04, 0.12), (0.0, 0.0, 0.165))):
        corn(f, hopper, (x, y, z), 0.040, light if i % 2 else warm)
    mark(f, "muzzle", frame @ V((0.330, 0, 0)))


def tags(f, frame):
    """Веер ценников между пальцами: три розовые бирки с процентом (средняя жёлтая), у каждой дырочка и верёвочка."""
    pink, gold = flat("TagPink", "#ff2e88", CANVAS), flat("TagGold", "#ffe03a", CANVAS)
    dark, thread = flat("Dark", "#1c1236", RUBBER), flat("TagThread", "#fff0d2", COTTON)
    root = frame @ place((-0.080, 0.0, -0.125), yaw=-0.62)  # вполоборота: веер виден и спереди, и сбоку
    outline = ((-0.066, 0.0), (0.066, 0.0), (0.066, 0.150), (0.030, 0.196), (-0.030, 0.196), (-0.066, 0.150))
    for i, lean in enumerate((0.80, 0.0, -0.80)):
        tag = root @ place((0.020 * i, 0, 0), roll=lean) @ place((0, 0, 0.040)) @ mathutils.Matrix.Scale(1.42, 4)
        bm = bmesh.new()
        near, far = ([bm.verts.new(tag @ V((x, y, z))) for y, z in outline] for x in (0.008, -0.008))
        bm.faces.new(near)
        bm.faces.new(list(reversed(far)))
        for k in range(len(outline)):
            n = (k + 1) % len(outline)
            bm.faces.new((near[k], far[k], far[n], near[n]))
        f.mesh(bm, gold if i == 1 else pink, 0.014, smooth=False)
        for side in (1, -1):
            x = side * 0.0095
            f.tube([tag @ V((x, 0.036 * side, 0.030)), tag @ V((x, -0.036 * side, 0.122))], (0.0125, 0.0125), pink if i == 1 else gold, line=0, sides=8)
            for y, z in ((-0.030, 0.044), (0.030, 0.108)):
                f.ball(tag, (x, y * side, z), (0.004, 0.0215, 0.0215), pink if i == 1 else gold, line=0, detail=14)
            f.disc(tag, (x, 0, 0.165), 0.012, 0.004, dark, line=0, sides=14)
        f.tube([tag @ V((0.010, 0, 0.165)), tag @ V((0.020, 0.030, 0.225)), tag @ V((0.010, 0.075 * (i - 1) + 0.010, 0.262))], (0.008, 0.008, 0.006), thread, line=0.007, sides=8)


def remote(f, frame, shown=False):
    """Пульт Кронида: лежит вдоль взгляда кнопками вверх; shown — обновка над головой, кнопками к зрителю и наискосок."""
    import projectionist  # noqa: PLC0415 — он сам берёт позы отсюда

    k = 1.5
    L = frame @ place((0.030, 0.0, -0.060), roll=-1.22) if shown else frame @ place((0.070, 0.050, 0.0)) @ mathutils.Matrix(((0, 0, 1, 0), (0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
    projectionist.remote(f, projectionist.paints(), L, k)
    mark(f, "muzzle", L @ V((0, 0, 0.21 * k)))


def torch(f, frame, shown=False):
    """Фонарь Потапа, поменьше: рукоять в кулаке, раструб вперёд; shown — обновка над головой, наискосок."""
    import guard  # noqa: PLC0415

    k = 2.45
    L = frame @ place((0.030, 0.060, 0.050), roll=-1.05) @ place((0, 0, 0), pitch=-1.15) if shown else frame @ place((0.170, 0.060, 0.0))
    guard.torch(f, guard.paints(), L, k, True)
    mark(f, "muzzle", L @ V((0.085 * k, 0, 0)))


def tape(f, frame):
    """Кассета Лео: та же, что у него в руках, и крупнее."""
    import heroes  # noqa: PLC0415

    L = frame @ place((-0.040, 0.0, -0.040), yaw=-0.62) @ mathutils.Matrix.Scale(1.55, 4)
    heroes.tape(f, L, flat("LeoTape", "#ffd23a", RUBBER), flat("Dark", "#1c1236", RUBBER), flat("White", "#ffffff", RUBBER), flat("LeoPlastic", "#ff2e88", RUBBER))


def bat(f, frame, shown=False):
    """Бита Искры: ось Z системы — вдоль биты, начало — в кулаке; shown — обновка над головой, наискосок."""
    import courier  # noqa: PLC0415

    L = frame @ place((-0.060, 0.0, -0.130), roll=-1.15) if shown else frame
    low, high = (-0.30, 0.50) if shown else (-0.12, 0.70)
    courier.club(f, courier.paints(), L @ V((0, 0, low)), L @ V((0, 0, high)), 1.35)


def rewind(f, frame):
    montage.rewind(f, frame @ place((-0.040, 0.0, -0.040), yaw=-0.62) @ mathutils.Matrix.Scale(1.55, 4))


def homerun(f, frame, shown=False):
    L = frame @ place((-0.060, 0.0, -0.130), roll=-1.15) if shown else frame
    low, high = (-0.30, 0.50) if shown else (-0.12, 0.70)
    montage.homerun(f, L @ V((0, 0, low)), L @ V((0, 0, high)), 1.35)


def stopframe(f, frame, shown=False):
    k = 1.5
    L = frame @ place((0.030, 0.0, -0.060), roll=-1.22) if shown else frame @ place((0.070, 0.050, 0.0)) @ mathutils.Matrix(((0, 0, 1, 0), (0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
    montage.stopframe_remote(f, L, k)
    mark(f, "muzzle", L @ V((0, 0, 0.24 * k)))


def clearance(f, frame):
    montage.clearance(f, frame, tags, corn)


LONG = ("remote", "torch", "bat", "homerun", "stopframe")  # длинные: над головой их держат наискосок, иначе спереди виден один торец
ITEMS = {"camera": camera, "popcorn": popcorn, "tags": tags, "remote": remote, "torch": torch, "tape": tape, "bat": bat, "rewind": rewind, "homerun": homerun, "stopframe": stopframe, "clearance": clearance}


def where(hero, step, C, D):
    pose = STEPS[step]
    x, y, z = EYE[hero] if pose["at"] == "eye" else CHEST.get(hero, (0.330, 0.060, -0.015))
    dx, dy, dz = pose["shift"]
    return (D if pose["at"] == "eye" else C) @ place((x + dx, y + dy, z + dz), pitch=pose["tilt"])


def grip(frame, side):
    """Кисть на предмете: место запястья, куда пальцы, куда тыльная сторона."""
    turn = frame.to_3x3()
    return frame @ V((-0.095, side * 0.196, -0.030)), turn @ V((1.0, -side * 0.30, 0.05)), turn @ V((0.25, side, 0.10))


def squint(face, step):
    lids, brow = STEPS[step]["lids"], STEPS[step]["brow"]
    return (face[0], *lids, brow, brow if lids[1] < 1 else -0.004, 0.0, (0.05, 0.0 if step != 3 else -0.5), face[7])


def bow(H, step, running):
    """Присел и наклонился вокруг таза; на бегу только наклон."""
    pivot = mathutils.Matrix.Translation(H.translation)
    down = mathutils.Matrix.Translation((0, 0, 0.0 if running else STEPS[step]["dip"]))
    return down, down @ pivot @ mathutils.Matrix.Rotation(STEPS[step]["lean"], 4, "Y") @ pivot.inverted()


def swing(p, down, turn, nod=0.0, yaw=0.0):
    """Повернуть всё, что выше таза, вместе с оружием в правой руке."""
    p["H"] = down @ p["H"]
    for key in ("C", "torch", "remote"):
        if p.get(key):
            p[key] = turn @ p[key]
    p["D"] = turn @ p["D"] @ place((0, 0, 0), pitch=nod, yaw=yaw)
    if p.get("bat"):
        p["bat"] = tuple(turn @ q for q in p["bat"])
    right, flat_turn = p["hands"][-1], turn.to_3x3()
    p["hands"][-1] = {**right, "at": turn @ right["at"], **{k: flat_turn @ right[k] for k in ("pole", "facing", "back")}}
    p["watch"], p["gum"] = None, 0.0


def aim(hero, p, step, running):
    """Навёл: поверх готовой позы. Правая рука занята своим оружием, предмет держит левая."""
    pose = STEPS[step]
    down, turn = bow(p["H"], step, running)
    swing(p, down, turn, pose["nod"])
    p["item"] = where(hero, step, p["C"], p["D"])
    at, facing, back = grip(p["item"], 1)
    p["hands"][1] = {"at": at, "pole": p["C"].to_3x3() @ V((-0.2, 0.9, -0.7)), "facing": facing, "back": back, "fingers": HOLD, "thumb": 0.5}
    p["shrug"] = p.get("shrug", 0.0) + pose["shrug"]
    p["face"] = squint(p["face"], step)
    return p


JOY = {"courier": "grin", "guard": "laugh", "projectionist": "laugh"}
LIFT = (0.62, 0.97)  # на какую долю вытянута рука над головой


ABOVE = {"guard": 0.235, "projectionist": 0.200}  # предмет от запястья: у кого кисть крупнее, у того дальше, иначе пальцы его закроют


def raised(shoulder, C, reach, step, above=0.165):
    """Рука с обновкой над головой: место запястья, куда пальцы, тыльная сторона и сам предмет."""
    turn = C.to_3x3()
    up = (turn @ V((0.24, 0.16, 1.0))).normalized()
    at = shoulder + up * reach * LIFT[step]
    item = mathutils.Matrix.Translation(at + up * above + turn @ V((0.095, 0.0, 0.020))) @ turn.to_4x4() @ place((0, 0, 0), pitch=-0.12, roll=0.10)
    return at, up, turn @ V((-1.0, 0.2, 0.1)), item


def gain(hero, p, step, shoulder, reach):
    """Новое оружие: привстал и поднял его над головой."""
    down = mathutils.Matrix.Translation((0, 0, (-0.050, 0.015)[step]))
    pivot = mathutils.Matrix.Translation(p["H"].translation)
    turn = down @ pivot @ mathutils.Matrix.Rotation((0.05, -0.10)[step], 4, "Y") @ pivot.inverted()
    swing(p, down, turn, (0.0, -0.20)[step])
    at, facing, back, p["item"] = raised(p["C"] @ shoulder, p["C"], reach, step, ABOVE.get(hero, 0.165))
    p["hands"][1] = {"at": at, "pole": p["C"].to_3x3() @ V((-0.1, 1.0, -0.2)), "facing": facing, "back": back, "fingers": HOLD, "thumb": 0.7}
    p["shown"] = True
    p["face"] = (JOY[hero], 0.05, 0.05, 0.030, 0.030, 0.0, (0.1, 0.6), 1.08)
    return p


OPEN = ((0.05, 0.15), (0.0, 0.15), (0.05, 0.2), (0.15, 0.25))
PINCH = ((0.25, 0.35), (0.25, 0.40), (0.30, 0.45), (0.45, 0.6))
# Бросок левой: замах, выпустил, рука ушла вниз, выпрямился. Присел, наклон и разворот тела, голова, рука от плеча (куда и на какую
# долю вытянута), куда пальцы и тыльная сторона.
THROW = (
    {"dip": -0.020, "lean": -0.10, "yaw": 0.50, "nod": 0.04, "arm": (-0.40, 0.42, 0.85), "far": 0.88, "facing": (-0.20, 0.15, 1.0), "back": (-0.9, 0.3, 0.0), "fingers": PINCH, "thumb": 0.6},
    {"dip": -0.050, "lean": 0.16, "yaw": -0.40, "nod": -0.10, "arm": (1.0, -0.10, 0.30), "far": 0.98, "facing": (1.0, 0.0, 0.15), "back": (0.0, 0.3, 1.0), "fingers": OPEN, "thumb": 0.9},
    {"dip": -0.055, "lean": 0.22, "yaw": -0.55, "nod": -0.14, "arm": (0.75, -0.42, -0.32), "far": 0.94, "facing": (0.7, -0.5, -0.5), "back": (0.4, 0.5, 0.8), "fingers": OPEN, "thumb": 0.8},
    {"dip": -0.015, "lean": 0.04, "yaw": -0.12, "nod": -0.02, "arm": (0.55, 0.45, -0.70), "far": 0.85, "facing": (0.7, 0.0, -0.3), "back": (0.0, 0.9, 0.4), "fingers": OPEN, "thumb": 0.7},
)


FIST = ((1.15, 1.20), (1.15, 1.20), (1.20, 1.20), (1.25, 1.20))
# Удар с размаха левой: замах за плечо, удар, пронёс, опустил. Вместо пальцев — куда смотрит бита (bar) и тыльная сторона кулака.
HIT = (
    {"dip": -0.030, "lean": -0.06, "yaw": 0.62, "nod": 0.04, "arm": (-0.30, 0.70, 0.45), "far": 0.80, "bar": (-0.45, 0.20, 0.87), "back": (-0.7, 0.7, 0.0), "fingers": FIST, "thumb": 0.4},
    {"dip": -0.065, "lean": 0.14, "yaw": -0.20, "nod": -0.10, "arm": (1.0, 0.22, 0.02), "far": 0.93, "bar": (0.88, 0.45, 0.10), "back": (-0.3, 0.95, 0.0), "fingers": FIST, "thumb": 0.4},
    {"dip": -0.060, "lean": 0.16, "yaw": -0.70, "nod": -0.12, "arm": (0.72, -0.55, 0.02), "far": 0.86, "bar": (0.10, -0.98, 0.15), "back": (0.9, 0.0, 0.3), "fingers": FIST, "thumb": 0.4},
    {"dip": -0.015, "lean": 0.03, "yaw": -0.15, "nod": -0.02, "arm": (0.60, 0.42, -0.62), "far": 0.82, "bar": (0.30, 0.25, 0.92), "back": (-0.1, 1.0, 0.0), "fingers": FIST, "thumb": 0.4},
)
# Движение по имени: какие позы и какая из них, если на бегу она одна.
STROKES = {"throw": (THROW, None), "winddash": (THROW, 0), "throwdash": (THROW, 1), "hit": (HIT, None), "hitwind": (HIT, 0), "hitdash": (HIT, 1)}
HAND = {"guard": 1.86, "projectionist": 1.42, "courier": 1.22, "clerk": 1.12}


def stroke(action, moment):
    """Поза броска или удара в любой миг. step — между какими она ключевыми, held — предмет ещё в руке."""
    poses, only = STROKES[action]
    step = float(moment if only is None else only)
    return {**tween.at(lambda i: poses[i], step, len(poses)), "step": step, "held": poses is HIT or step < 0.75 or step > 3.25}


def of_step(values, step):
    """Значение из ряда по ключевым позам, между ними — промежуточное."""
    return tween.at(lambda i: values[i], step, len(values))


def lash(H, pose, running, share=1.0):
    """Поворот тела для броска; share — какую его долю берёт герой, которому крутиться нельзя."""
    pivot = mathutils.Matrix.Translation(H.translation)
    down = mathutils.Matrix.Translation((0, 0, 0.0 if running else pose["dip"]))
    return down, down @ pivot @ mathutils.Matrix.Rotation(pose["yaw"] * share, 4, "Z") @ mathutils.Matrix.Rotation(pose["lean"], 4, "Y") @ pivot.inverted()


def flung(hero, shoulder, C, reach, pose):
    """Рука в броске и ударе: запястье, куда пальцы, тыльная сторона, ладонь и предмет, пока он в ней. Направления — от
    поворота груди."""
    turn = C.to_3x3()
    at = shoulder + (turn @ V(pose["arm"])).normalized() * reach * pose["far"]
    if "bar" in pose:  # кулак сомкнут на бите: большой палец — к её толстому концу
        size = HAND[hero]
        bar = (turn @ V(pose["bar"])).normalized()
        back = turn @ V(pose["back"])
        back = (back - bar * back.dot(bar)).normalized()
        facing = back.cross(bar)
        fist = at + facing * 0.085 * size - back * 0.034 * size
        item = mathutils.Matrix((facing, bar.cross(facing), bar)).transposed().to_4x4()
        item.translation = fist
        return at, facing, back, fist, item
    facing = (turn @ V(pose["facing"])).normalized()
    item = mathutils.Matrix.Translation(at + facing * ABOVE.get(hero, 0.165) + turn @ V((0.095, 0.0, 0.020))) @ turn.to_4x4() @ place((0, 0, 0), yaw=-0.80) if pose["held"] else None
    return at, facing, turn @ V(pose["back"]), at + facing * 0.12, item


def strike(hero, p, action, frame, shoulder, reach):
    """Бросил или ударил левой поверх готовой позы. Потап почти не крутится: в правой у него горящий фонарь."""
    share = 0.25 if hero == "guard" else 1.0
    pose, running = stroke(action, frame), action not in ("throw", "hit")
    swing(p, *lash(p["H"], pose, running, share), pose["nod"], -pose["yaw"] * share * 0.8)
    at, facing, back, p["palm"], p["item"] = flung(hero, p["C"] @ shoulder, p["C"], reach, pose)
    p["hands"][1] = {"at": at, "pole": p["C"].to_3x3() @ V((-0.3, 0.9, -0.4)), "facing": facing, "back": back, "fingers": pose["fingers"], "thumb": pose["thumb"]}
    is_loud = 0.75 <= pose["step"] <= 2.5
    p["face"] = ("shout", 0.05, 0.05, 0.0, 0.0, 0.9, (0.1, 0.0), 1.05) if is_loud else (p["face"][0], 0.20, 0.20, 0.0, 0.0, 0.6, (0.1, 0.0), 1.0)
    return p


def pose(body, acts, hero, action, moment, count):
    """Поза в любой миг: наводка и показ обновки — между двумя готовыми позами, бросок и удар считаются сами."""
    if action not in ("aim", "gain") or moment == int(moment):
        return key_pose(body, acts, hero, action, int(moment) if action not in STROKES else moment, count)
    low = int(moment)
    return tween.between(*(key_pose(body, acts, hero, action, i, count) for i in (low, low + 1)), moment - low)


def key_pose(body, acts, hero, action, frame, count):
    """Поза героя со своим файлом движений: основа — стойка или бег, у Потапа — с фонарём перед собой."""
    shoulder, reach = V((body.SHOULDER.x, body.SHOULDER.y, body.SHOULDER.z)), body.UPPER + body.FORE
    if action in ("aimdash", "winddash", "throwdash", "hitwind", "hitdash"):
        p = acts.act("dash" if hero == "guard" else "walk", frame, count)
    else:
        p = acts.act("toss", 2, 6) if hero == "guard" and action != "gain" else acts.act("idle", 0, 6)
    if action in ("aim", "aimdash"):
        p = aim(hero, p, 1 if action == "aimdash" else frame, action == "aimdash")
    elif action == "gain":
        p = gain(hero, p, frame, shoulder, reach)
    else:
        p = strike(hero, p, action, frame, shoulder, reach)
    p["lit"] = False
    return p
