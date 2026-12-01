"""Шесть рабочих мест кинотеатра для экрана выбора героя ECHO: по комнате на героя, в каждой — его оружие.

Запуск в Blender (5.x): exec(open(r"<repo>/tools/blender/menu_rooms.py", encoding="utf-8").read())
Строит сцены ECHO_Room_<герой> и сохраняет assets/menu/room_<герой>.glb. ROOMS ниже — какие комнаты собрать.

Кадр общий для всех комнат: ортокамера из угла (+x, -y), как у стартовой проекционной, но ближе. Герой
(плоский спрайт поверх 3D) стоит слева на HeroSpot, оружие висит справа над подставкой на WeaponSpot —
обе точки вычислены из экранных координат интерфейса, поэтому совпадают с табличками меню.

Договорённости об именах, которые читает room_3d.gd:
  HeroSpot, WeaponSpot — пустышки героя и оружия (Godot качает и поворачивает WeaponSpot);
  Light_<цвет>_<яркость*100>_<радиус*100> — лампа, LightShadow_… — лампа с тенью, Spot_… — прожектор вдоль +Y;
  SpinY_<скорость*100>_… / SpinZ_<скорость*100>_… — узел крутится вокруг своей оси (Y Godot = Z Blender);
  Sway_<амплитуда*100>_… — узел качается, как маятник;
  материалы Neon… мерцают, Blink… мигают, Screen… получают шейдер экрана с помехами, Glass… — прозрачные.
"""

import importlib
import math
import os
import random
import sys

from mathutils import Vector

_HERE = os.path.dirname(globals().get("__file__", "") or "")
if not os.path.isfile(os.path.join(_HERE, "kit.py")):
    _HERE = r"C:\Users\Admin\Desktop\echo\tools\blender"
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import kit  # noqa: E402

importlib.reload(kit)

ROOMS = ("clerk", "courier", "guard", "projectionist", "popcorn", "critic")

# Камера экрана выбора — те же числа стоят в room_3d.gd.
VIEW_SIZE = 6.2
TARGET = Vector((0.5, -0.5, 1.8))
EYE = Vector((1.0, -1.0, 0.88)).normalized()
FWD = -EYE
RIGHT = FWD.cross(Vector((0, 0, 1))).normalized()
UP = RIGHT.cross(FWD).normalized()
PX = 1280 / VIEW_SIZE


def screen(p):
    """Точка мира в пиксели экрана 720x1280."""
    d = Vector(p) - TARGET
    return (round(360 + d.dot(RIGHT) * PX), round(640 - d.dot(UP) * PX))


def _ray(px, py):
    return TARGET + RIGHT * ((px - 360) / PX) + UP * ((640 - py) / PX)


def at_height(px, py, z):
    """Точка на высоте z, которая видна в пикселе (px, py)."""
    o = _ray(px, py)
    return tuple(o + FWD * ((z - o.z) / FWD.z))


def on_back(px, py, y=3.0):
    o = _ray(px, py)
    return tuple(o + FWD * ((y - o.y) / FWD.y))


def on_left(px, py, x=-2.9):
    o = _ray(px, py)
    return tuple(o + FWD * ((x - o.x) / FWD.x))


# Ступни героя и центр оружия — там, где их ждёт интерфейс (run_menu.gd): герой слева над лентой,
# оружие справа над табличкой «Стартовое оружие».
HERO = at_height(214, 856, 0.0)
WEAPON = at_height(552, 632, 1.58)
TOP = 1.0  # высота подставки под оружием: стойка, ящик, стол
WEAPON_SCALE = 1.3  # оружие крупнее жизни: на телефоне его надо узнать с первого взгляда


def palette(rid, spec):
    """Материалы комнаты: имя получает суффикс героя, чтобы комнаты не перекрашивали друг друга."""
    out = {}
    for key, args in spec.items():
        out[key] = kit.material("%s_%s" % (args[0], rid), *args[1:])
    return out


COMMON = {
    "metal": ("Metal", "#6a6290", 0.38, 0.6),
    "metal_dark": ("MetalDark", "#3a3352", 0.45, 0.55),
    "metal_light": ("MetalLight", "#b8b0d8", 0.3, 0.8),
    "chrome": ("Chrome", "#d8d4ea", 0.15, 0.95),
    "black": ("BlackPlastic", "#16121c", 0.45),
    "white": ("White", "#e8e2f0", 0.6),
    "ink": ("Ink", "#120c18", 0.7),
    "pink": ("Pink", "#ff2e88", 0.5),
    "cyan": ("Cyan", "#00d8e8", 0.5),
    "yellow": ("Yellow", "#ffe94a", 0.5),
    "film": ("Film", "#1a1222", 0.3),
    "reel": ("Reel", "#b6aed6", 0.28, 0.85),
    "wood": ("Wood", "#6b4636", 0.7),
    "wood_dark": ("WoodDark", "#3e2620", 0.8),
    "cardboard": ("Cardboard", "#7a5236", 0.9),
    "tape": ("Tape", "#b08a5a", 0.6),
    "can": ("Can", "#8a84a8", 0.35, 0.75),
    "key_grey": ("KeyGrey", "#8a86a0", 0.5),
}


# ---------------------------------------------------------------- оболочка комнаты


def walls(b, mt, back_cut=None, wainscot=None):
    """Две стены за край кадра и тёмная подложка пола. back_cut — (x0, x1, z0, z1) проём в задней стене."""
    b.box("FloorBase", (13.0, 13.0, 0.1), (2.5, -3.5, -0.05), mt["grout"], bevel=0.0)
    b.box("WallLeft", (0.3, 11.0, kit.WALL_H), (-3.05, -2.2, kit.WALL_H / 2), mt["wall"], bevel=0.02)
    back = b.box("WallBack", (11.0, 0.3, kit.WALL_H), (2.2, 3.15, kit.WALL_H / 2), mt["wall"], bevel=0.02)
    if back_cut is not None:
        x0, x1, z0, z1 = back_cut
        cutter = b.box("BackCut", (x1 - x0, 0.6, z1 - z0), ((x0 + x1) / 2, 3.15, (z0 + z1) / 2), None, cutter=True)
        b.cut(back, cutter)
    if wainscot is not None:
        b.box("WainscotLeft", (0.05, 10.0, wainscot), (-2.875, -2.0, wainscot / 2), mt["wainscot"], bevel=0.01)
        b.box("WainscotBack", (10.0, 0.05, wainscot), (2.0, 2.975, wainscot / 2), mt["wainscot"], bevel=0.01)
        b.box("RailLeft", (0.09, 10.0, 0.06), (-2.86, -2.0, wainscot), mt["trim"], bevel=0.01)
        b.box("RailBack", (10.0, 0.09, 0.06), (2.0, 2.96, wainscot), mt["trim"], bevel=0.01)
    b.box("SkirtLeft", (0.07, 10.0, 0.12), (-2.865, -2.0, 0.06), mt["trim"], bevel=0.008)
    b.box("SkirtBack", (10.0, 0.07, 0.12), (2.0, 2.965, 0.06), mt["trim"], bevel=0.008)


def floor_checker(b, a, c, size=0.5):
    parts = []
    x0, y0 = -2.9, -4.5
    for i in range(int(7.4 / size) + 1):
        for j in range(int(7.5 / size) + 1):
            parts.append(((size - 0.012, size - 0.012, 0.04), (x0 + (i + 0.5) * size, y0 + (j + 0.5) * size, 0.02), (i + j) % 2))
    b.merged("FloorTiles", parts, [a, c])


def floor_planks(b, a, c):
    for i in range(16):
        y = -4.75 + i * 0.5
        b.box("Plank%02d" % i, (7.6, 0.47, 0.06), (0.9, y + 0.25, 0.03), a if i % 2 else c, bevel=0.012)


def floor_slabs(b, mats, rng):
    parts = []
    for i in range(8):
        for j in range(8):
            parts.append(((0.97, 0.97, 0.05), (-2.4 + i, -4.0 + j, 0.025), rng.randrange(len(mats))))
    b.merged("FloorSlabs", parts, mats, bevel=0.01)


def place_hero(b):
    b.empty("HeroSpot", HERO)


def weapon_spot(b):
    """Пустышка оружия и повёрнутая к камере подвеска модели: лицо оружия смотрит в -Y модели."""
    spot = b.empty("WeaponSpot", WEAPON)
    model = b.empty("WeaponModel", (0, 0, 0), spot)
    model.rotation_euler = (0, 0, math.pi / 4)
    model.scale = (WEAPON_SCALE, WEAPON_SCALE, WEAPON_SCALE)
    return model


def hanging_lamp(b, mt, loc, shade_mat, bulb_mat, light, cage=False):
    """Лампа на шнуре, качается (Sway); свет висит на ней же и качается вместе."""
    pivot = b.empty("Sway_5_Lamp", (loc[0], loc[1], loc[2] + 2.0))
    b.cylinder("LampCord", 0.012, 4.0, (0, 0, 0.0), mt["black"], pivot, segments=8)
    if cage:
        b.cylinder("LampCap", 0.07, 0.08, (0, 0, -1.9), mt["metal_dark"], pivot, segments=16)
        for i in range(6):
            a = i * math.pi / 3
            wire = b.box("CageWire", (0.012, 0.012, 0.26), (math.cos(a) * 0.1, math.sin(a) * 0.1, -2.05), mt["metal_dark"], pivot, bevel=0.0)
            wire.rotation_euler = (0, 0, a)
        b.torus("CageRing", 0.1, 0.008, (0, 0, -2.17), mt["metal_dark"], pivot, segments=20, sides=6)
        b.sphere("LampBulb", 0.075, (0, 0, -2.05), bulb_mat, pivot)
    else:
        b.cylinder("LampShade", 0.3, 0.26, (0, 0, -1.92), shade_mat, pivot, top=0.06, segments=32, bevel=0.01)
        b.sphere("LampBulb", 0.08, (0, 0, -2.06), bulb_mat, pivot)
    b.light(light[0], light[1], light[2], (0, 0, -2.18), pivot, shadow=light[3])
    return pivot


# ---------------------------------------------------------------- оружие (витринный размер: ~0,7 м)


def weapon_cassette(b, parent, mt):
    """Кассета-бумеранг: корпус, жёлтая наклейка ECHO, окошко с плёнкой и две катушки."""
    b.box("CassetteBody", (0.74, 0.1, 0.47), (0, 0, 0), mt["black"], parent, bevel=0.035)
    b.box("CassetteLip", (0.5, 0.11, 0.08), (0, 0, -0.205), mt["metal_dark"], parent, bevel=0.012)
    for side in (-1, 1):
        y = 0.052 * side
        b.box("CassetteLabel", (0.62, 0.012, 0.2), (0, y, 0.09), mt["yellow"], parent, bevel=0.006)
        b.box("CassetteStripe", (0.62, 0.014, 0.045), (0, y * 1.02, 0.035), mt["pink"], parent, bevel=0.0)
    b.text("CassetteText", "ECHO", 0.12, (0, -0.062, 0.125), mt["ink"], parent, extrude=0.005, bold=0.004)
    b.box("CassetteWindow", (0.36, 0.014, 0.12), (0, -0.052, -0.085), mt["glass_dark"], parent, bevel=0.006)
    for i, x in enumerate((-0.13, 0.13)):
        b.cylinder("CassetteTape%d" % i, 0.075 if i == 0 else 0.055, 0.108, (x, 0, -0.085), mt["tape_brown"], parent, axis="Y", segments=24)
        b.cylinder("CassetteHub%d" % i, 0.038, 0.115, (x, 0, -0.085), mt["white"], parent, axis="Y", segments=16)
        for t in range(6):
            a = t * math.pi / 3
            tooth = b.box("CassetteTooth", (0.012, 0.12, 0.016), (x + math.cos(a) * 0.026, 0, -0.085 + math.sin(a) * 0.026), mt["ink"], parent, bevel=0.0)
            tooth.rotation_euler = (0, -a, 0)
    for x, z in ((-0.33, 0.19), (0.33, 0.19), (-0.33, -0.19), (0.33, -0.19)):
        b.cylinder("CassetteScrew", 0.014, 0.112, (x, 0, z), mt["metal_light"], parent, axis="Y", segments=10)


def weapon_bat(b, parent, mt):
    """Бейсбольная бита с чёрной обмоткой и розовой полосой, наискосок."""
    tilt = b.empty("BatTilt", (0, 0, 0), parent)
    tilt.rotation_euler = (0, 0.95, 0)
    b.cylinder("BatHandle", 0.026, 0.36, (0, 0, -0.27), mt["grip"], tilt, segments=20)
    b.cylinder("BatTaper", 0.026, 0.3, (0, 0, 0.06), mt["bat_wood"], tilt, top=0.062, segments=24)
    b.cylinder("BatBarrel", 0.062, 0.26, (0, 0, 0.34), mt["bat_wood"], tilt, segments=24)
    b.sphere("BatEnd", 0.062, (0, 0, 0.47), mt["bat_wood"], tilt, scale=(1, 1, 0.45))
    b.cylinder("BatKnob", 0.042, 0.035, (0, 0, -0.46), mt["grip"], tilt, segments=20, bevel=0.01)
    for z in (-0.38, -0.16):
        b.cylinder("BatStripe", 0.028, 0.025, (0, 0, z), mt["pink"], tilt, segments=20)
    b.cylinder("BatBand", 0.0625, 0.03, (0, 0, 0.24), mt["yellow"], tilt, segments=24)


def weapon_flashlight(b, parent, mt):
    """Фонарь охранника: рифлёный корпус, раструб, светящееся стекло; луч Godot ставит на WeaponBeam."""
    tilt = b.empty("FlashTilt", (0, 0, 0), parent)
    tilt.rotation_euler = (0, 0.32, 0)
    b.cylinder("FlashBody", 0.055, 0.5, (-0.08, 0, 0), mt["metal_dark"], tilt, axis="X", segments=24, bevel=0.005)
    for i in range(6):
        b.cylinder("FlashGrip", 0.059, 0.022, (-0.26 + i * 0.045, 0, 0), mt["black"], tilt, axis="X", segments=24)
    b.cylinder("FlashTail", 0.06, 0.05, (-0.345, 0, 0), mt["metal"], tilt, axis="X", segments=24, bevel=0.008)
    b.cylinder("FlashHead", 0.058, 0.16, (0.25, 0, 0), mt["metal"], tilt, axis="X", top=0.095, segments=28, bevel=0.006)
    b.cylinder("FlashRim", 0.1, 0.04, (0.345, 0, 0), mt["chrome"], tilt, axis="X", segments=28, bevel=0.006)
    b.cylinder("FlashLens", 0.085, 0.02, (0.36, 0, 0), mt["lens"], tilt, axis="X", segments=28)
    b.box("FlashButton", (0.05, 0.03, 0.025), (0.05, 0, 0.058), mt["pink"], tilt, bevel=0.006)
    b.box("FlashClip", (0.16, 0.02, 0.012), (-0.1, -0.058, 0.0), mt["chrome"], tilt, bevel=0.004)
    beam = b.empty("WeaponBeam", (0.37, 0, 0), tilt)
    beam.rotation_euler = (0, 0, -math.pi / 2)  # +Y пустышки смотрит вдоль фонаря


def weapon_remote(b, parent, mt):
    """Пульт киномеханика: корпус, сетка кнопок, красная кнопка питания и ИК-окошко."""
    tilt = b.empty("RemoteTilt", (0, 0, 0), parent)
    tilt.rotation_euler = (0, -0.5, 0)
    b.box("RemoteBody", (0.2, 0.07, 0.7), (0, 0, 0), mt["remote_body"], tilt, bevel=0.03)
    b.box("RemoteFace", (0.17, 0.01, 0.62), (0, -0.036, -0.01), mt["black"], tilt, bevel=0.01)
    b.box("RemoteIR", (0.1, 0.05, 0.035), (0, -0.01, 0.345), mt["ir"], tilt, bevel=0.008)
    b.cylinder("RemotePower", 0.024, 0.03, (0.05, -0.042, 0.27), mt["red_button"], tilt, axis="Y", segments=16)
    b.box("RemoteScreen", (0.13, 0.012, 0.06), (-0.015, -0.042, 0.19), mt["lcd"], tilt, bevel=0.0)
    for row in range(4):
        for col in range(3):
            b.cylinder("RemoteKey", 0.017, 0.022, (-0.05 + col * 0.05, -0.044, 0.1 - row * 0.055), mt["key_grey"], tilt, axis="Y", segments=12)
    for col, key in enumerate(("pink", "cyan", "yellow")):
        b.box("RemoteColor", (0.036, 0.022, 0.024), (-0.05 + col * 0.05, -0.044, -0.13), mt[key], tilt, bevel=0.006)
    b.box("RemotePlay", (0.06, 0.022, 0.04), (0, -0.044, -0.2), mt["key_grey"], tilt, bevel=0.01)
    b.box("RemoteRing", (0.13, 0.022, 0.012), (0, -0.044, -0.25), mt["key_grey"], tilt, bevel=0.004)


def weapon_popgun(b, parent, mt, rng):
    """Попкорн-пушка: красно-белый корпус, ствол, рукоять и полосатое ведёрко с попкорном сверху."""
    body = b.empty("PopgunBody", (0, 0, -0.05), parent)
    b.box("PopgunFrame", (0.42, 0.12, 0.15), (0, 0, 0), mt["red"], body, bevel=0.03)
    b.box("PopgunStripe", (0.43, 0.125, 0.035), (0, 0, 0.0), mt["cream"], body, bevel=0.0)
    b.cylinder("PopgunBarrel", 0.045, 0.3, (0.34, 0, 0.02), mt["chrome"], body, axis="X", segments=20, bevel=0.004)
    b.cylinder("PopgunMuzzle", 0.062, 0.06, (0.49, 0, 0.02), mt["yellow"], body, axis="X", segments=20, bevel=0.008)
    grip = b.box("PopgunGrip", (0.09, 0.1, 0.24), (-0.12, 0, -0.17), mt["red"], body, bevel=0.025)
    grip.rotation_euler = (0, -0.3, 0)
    b.box("PopgunGuard", (0.12, 0.03, 0.02), (-0.01, 0, -0.14), mt["metal_dark"], body, bevel=0.005)
    b.box("PopgunTrigger", (0.02, 0.025, 0.06), (-0.03, 0, -0.105), mt["yellow"], body, bevel=0.005)
    b.box("PopgunStock", (0.16, 0.1, 0.11), (-0.27, 0, 0.0), mt["cream"], body, bevel=0.025)
    b.striped_cylinder("PopgunBucket", 0.085, 0.22, (0.02, 0, 0.18), [mt["red"], mt["cream"]], body, top=0.13, segments=16, every=1)
    kernels = []
    for _ in range(26):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, 0.11)
        kernels.append(((0.02 + math.cos(a) * r, math.sin(a) * r, 0.3 + rng.uniform(0, 0.08) - r * 0.4), rng.uniform(0.024, 0.034), rng.randrange(2)))
    for x, z in ((0.6, 0.08), (0.7, 0.0), (0.66, 0.15)):
        kernels.append(((x, rng.uniform(-0.03, 0.03), z), 0.028, 0))
    b.blobs("PopgunCorn", kernels, [mt["corn"], mt["corn_butter"]], body)


def weapon_pricetags(b, parent, mt):
    """Ценники веером на кольце: розовый, жёлтый, голубой, с проушинами и надписями скидок."""
    b.torus("TagsRing", 0.06, 0.008, (0, 0, 0.3), mt["chrome"], parent, axis="Y", segments=24, sides=8)
    for i, (key, label) in enumerate((("pink", "-50%"), ("yellow", "-70%"), ("cyan", "-90%"))):
        turn = (i - 1) * 0.42
        tag = b.empty("Tag%d" % i, (0, 0.03 * (i - 1), 0.28), parent)
        tag.rotation_euler = (0, turn, 0)
        b.box("TagCard", (0.25, 0.012, 0.36), (0, 0, -0.27), mt[key], tag, bevel=0.01)
        b.cylinder("TagEyelet", 0.026, 0.016, (0, 0, -0.13), mt["chrome"], tag, axis="Y", segments=16)
        b.cylinder("TagHole", 0.014, 0.02, (0, 0, -0.13), mt["ink"], tag, axis="Y", segments=12)
        b.box("TagString", (0.006, 0.006, 0.13), (0, 0, -0.065), mt["white"], tag, bevel=0.0)
        b.text("TagText", label, 0.085, (0, -0.008, -0.3), mt["ink"], tag, extrude=0.003, bold=0.003)
        b.box("TagLine", (0.17, 0.004, 0.012), (0, -0.007, -0.39), mt["ink"], tag, bevel=0.0)


# ---------------------------------------------------------------- полки, кассеты, коробки


SPINES = ("#ff2e88", "#00b8d0", "#ffd84a", "#8a5cff", "#ff8a3c", "#2ed8a0", "#d8d0e8", "#3a3352", "#c22a5a")


def spine_mats(rid):
    return [kit.material("Spine%d_%s" % (i, rid), color, 0.55) for i, color in enumerate(SPINES)] + [
        kit.material("SpineLabel_%s" % rid, "#f2eef8", 0.7)
    ]


def cassettes_along_y(parts, rng, x_front, y0, y1, z):
    """Ряд кассет корешками к комнате вдоль левой стены."""
    y = y0
    label = len(SPINES)
    while y < y1 - 0.07:
        if rng.random() < 0.05:
            y += 0.08
            continue
        w = rng.uniform(0.05, 0.068)
        h = rng.uniform(0.32, 0.37)
        parts.append(((0.28, w, h), (x_front - 0.14, y + w / 2, z + h / 2), rng.randrange(len(SPINES))))
        parts.append(((0.006, w * 0.8, 0.05), (x_front + 0.002, y + w / 2, z + h * 0.74), label))
        y += w + 0.004


def cassettes_along_x(parts, rng, y_front, x0, x1, z):
    """Ряд кассет корешками к комнате вдоль задней стены."""
    x = x0
    label = len(SPINES)
    while x < x1 - 0.07:
        if rng.random() < 0.05:
            x += 0.08
            continue
        w = rng.uniform(0.05, 0.068)
        h = rng.uniform(0.32, 0.37)
        parts.append(((w, 0.28, h), (x + w / 2, y_front + 0.14, z + h / 2), rng.randrange(len(SPINES))))
        parts.append(((w * 0.8, 0.006, 0.05), (x + w / 2, y_front - 0.002, z + h * 0.74), label))
        x += w + 0.004


def carton(b, name, size, loc, mt, turn=0.0, stamp=None):
    """Картонная коробка со скотчем по крышке."""
    box = b.box(name, size, loc, mt["cardboard"], bevel=0.012)
    box.rotation_euler = (0, 0, turn)
    b.box(name + "Tape", (size[0] + 0.004, 0.08, 0.006), (0, 0, size[2] / 2 + 0.002), mt["tape"], box, bevel=0.0)
    b.box(name + "TapeSide", (0.006, 0.08, size[2] * 0.4), (size[0] / 2 + 0.002, 0, size[2] * 0.3), mt["tape"], box, bevel=0.0)
    if stamp:
        b.text(name + "Stamp", stamp, 0.075, (0, -size[1] / 2 - 0.004, 0.0), mt["stamp"], box, extrude=0.002, bold=0.002)
    return box


# ---------------------------------------------------------------- комнаты


def build_clerk(b, rid, rng):
    mt = palette(rid, dict(COMMON, **{
        "wall": ("Wall", "#2d2350", 0.9),
        "trim": ("Trim", "#5d4a9e", 0.6),
        "grout": ("Grout", "#0e0a18", 0.9),
        "tile_a": ("TileA", "#2c1f4c", 0.35),
        "tile_b": ("TileB", "#161028", 0.35),
        "shelf": ("Shelf", "#3d2a5e", 0.7),
        "shelf_edge": ("ShelfEdge", "#7a5cb8", 0.5),
        "counter": ("Counter", "#3a2560", 0.6),
        "counter_top": ("CounterTop", "#6e5a9a", 0.35),
        "register": ("Register", "#b9b2c8", 0.5),
        "neon_pink": ("NeonPink", "#ff2e88", 0.4, 0.0, "#ff2e88", 3.2),
        "neon_cyan": ("NeonCyan", "#00f0ff", 0.4, 0.0, "#00f0ff", 2.4),
        "neon_yellow": ("NeonYellow", "#fff44f", 0.4, 0.0, "#fff44f", 1.8),
        "sign_board": ("SignBoard", "#140c22", 0.6),
        "lcd": ("ScreenLcd", "#4dff9a", 0.4, 0.0, "#4dff9a", 2.5),
        "shade": ("LampShade", "#8a2a52", 0.6),
        "bulb": ("Bulb", "#ffd28a", 0.2, 0.0, "#ffc46a", 10.0),
        "glass_dark": ("GlassDark", "#3a2a4a", 0.1),
        "tape_brown": ("TapeBrown", "#4a2a1a", 0.4),
    }))
    floor_checker(b, mt["tile_a"], mt["tile_b"])
    walls(b, mt)
    spines = spine_mats(rid)

    # Стеллажи с кассетами вдоль обеих стен: прокат.
    parts = []
    for y in (0.1, 1.5, 2.95):
        b.box("ShelfSideL", (0.42, 0.04, 2.45), (-2.69, y, 1.225), mt["shelf"], bevel=0.01)
    for z in (0.06, 0.56, 1.06, 1.56, 2.06, 2.43):
        b.box("ShelfL", (0.42, 2.9, 0.04), (-2.69, 1.52, z), mt["shelf"], bevel=0.008)
        b.box("ShelfEdgeL", (0.02, 2.9, 0.04), (-2.475, 1.52, z), mt["shelf_edge"], bevel=0.0)
    for z in (0.08, 0.58, 1.08, 1.58, 2.08):
        cassettes_along_y(parts, rng, -2.5, 0.13, 1.48, z)
        cassettes_along_y(parts, rng, -2.5, 1.53, 2.93, z)
    for x in (-2.48, -1.4, -0.3):
        b.box("ShelfSideB", (0.04, 0.42, 1.48), (x, 2.79, 0.74), mt["shelf"], bevel=0.01)
    for z in (0.06, 0.53, 1.0, 1.46):
        b.box("ShelfB", (2.22, 0.42, 0.04), (-1.39, 2.79, z), mt["shelf"], bevel=0.008)
        b.box("ShelfEdgeB", (2.22, 0.02, 0.04), (-1.39, 2.575, z), mt["shelf_edge"], bevel=0.0)
    for z in (0.08, 0.55, 1.02):
        cassettes_along_x(parts, rng, 2.6, -2.46, -1.42, z)
        cassettes_along_x(parts, rng, 2.6, -1.38, -0.32, z)
    b.merged("Cassettes", parts, spines)
    b.text("GenreHorror", "УЖАСЫ", 0.12, (-2.46, 0.8, 2.25), mt["neon_cyan"], extrude=0.01, facing="+X", bold=0.004)
    b.text("GenreAction", "БОЕВИКИ", 0.12, (-2.46, 2.2, 2.25), mt["neon_yellow"], extrude=0.01, facing="+X", bold=0.004)
    b.text("GenreNew", "НОВИНКИ", 0.11, (-1.9, 2.56, 1.3), mt["neon_yellow"], extrude=0.01, bold=0.004)

    # Неоновая вывеска над стеллажом задней стены.
    sign = on_back(588, 214, 2.97)
    b.box("SignBoard", (1.96, 0.04, 0.7), (sign[0], 2.97, sign[2]), mt["sign_board"], bevel=0.01)
    b.text("SignRental", "ПРОКАТ", 0.4, (sign[0], 2.93, sign[2]), mt["neon_pink"], extrude=0.03, bold=0.012)
    for name, size, dx, dz in (
        ("SignFrameTop", (1.86, 0.03, 0.035), 0, 0.3),
        ("SignFrameBottom", (1.86, 0.03, 0.035), 0, -0.3),
        ("SignFrameA", (0.035, 0.03, 0.6), -0.93, 0),
        ("SignFrameB", (0.035, 0.03, 0.6), 0.93, 0),
    ):
        b.box(name, size, (sign[0] + dx, 2.95, sign[2] + dz), mt["neon_cyan"], bevel=0.0)
    b.light("#ff2e88", 1.1, 3.0, (sign[0], 2.4, sign[2]))
    b.box("NeonStripLeft", (0.03, 6.0, 0.04), (-2.88, -0.05, 2.62), mt["neon_cyan"], bevel=0.0)
    b.light("#3fd8ff", 0.55, 3.6, (-1.9, 0.4, 2.2))

    # Прилавок справа: на нём касса, над ним висит оружие.
    b.box("Counter", (3.4, 0.72, 0.94), (1.45, WEAPON[1] + 0.02, 0.47), mt["counter"], bevel=0.02)
    b.box("CounterTop", (3.5, 0.84, 0.06), (1.45, WEAPON[1] + 0.02, TOP - 0.03), mt["counter_top"], bevel=0.015)
    for i, key in enumerate(("neon_pink", "neon_cyan")):
        b.box("CounterNeon%d" % i, (3.4, 0.025, 0.03), (1.45, WEAPON[1] - 0.35, 0.86 - i * 0.07), mt[key], bevel=0.0)
    reg = b.empty("Register", (-0.02, WEAPON[1] + 0.12, TOP))
    reg.rotation_euler = (0, 0, 0.15)
    b.box("RegisterBase", (0.42, 0.38, 0.16), (0, 0, 0.08), mt["register"], reg, bevel=0.02)
    keys = b.box("RegisterKeys", (0.36, 0.2, 0.05), (0, -0.07, 0.18), mt["metal_dark"], reg, bevel=0.01)
    keys.rotation_euler = (0.35, 0, 0)
    b.box("RegisterHead", (0.3, 0.1, 0.16), (0, 0.12, 0.27), mt["register"], reg, bevel=0.015)
    b.box("RegisterDisplay", (0.22, 0.01, 0.07), (0, 0.068, 0.29), mt["lcd"], reg, bevel=0.0)
    b.box("RegisterDrawer", (0.38, 0.02, 0.06), (0, -0.19, 0.06), mt["metal"], reg, bevel=0.006)
    for i in range(3):
        b.box("ReturnTape%d" % i, (0.2, 0.32, 0.06), (0.42, WEAPON[1] + 0.2, TOP + 0.03 + i * 0.062), spines[i * 2], bevel=0.006)

    hanging_lamp(b, mt, (0.0, 0.38, 2.6), mt["shade"], mt["bulb"], ("#ffb36a", 1.8, 4.2, True))
    place_hero(b)
    weapon_cassette(b, weapon_spot(b), mt)


def bricks(parts, rng, along, fixed, a0, a1, z0, z1, holes=()):
    """Кладка: along="x" — задняя стена (fixed = y лица), along="y" — левая (fixed = x лица)."""
    bw, bh = 0.42, 0.14
    row = 0
    z = z0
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


def build_courier(b, rid, rng):
    mt = palette(rid, dict(COMMON, **{
        "wall": ("Mortar", "#24141f", 0.95),
        "trim": ("Trim", "#3a2a3e", 0.7),
        "grout": ("Grout", "#121018", 0.9),
        "slab_a": ("SlabA", "#3a3450", 0.8),
        "slab_b": ("SlabB", "#342f49", 0.85),
        "slab_c": ("SlabC", "#403a58", 0.75),
        "brick_a": ("BrickA", "#6b2f3a", 0.9),
        "brick_b": ("BrickB", "#5a2733", 0.9),
        "brick_c": ("BrickC", "#7a3a46", 0.85),
        "shutter": ("Shutter", "#7a7694", 0.45, 0.6),
        "shutter_dark": ("ShutterDark", "#4e4a66", 0.5, 0.6),
        "hazard": ("Hazard", "#ffd23a", 0.6),
        "paint": ("Paint", "#e8e0f0", 0.9),
        "street": ("Street", "#1d2f78", 0.9, 0.0, "#2a4cc8", 0.9),
        "asphalt": ("Asphalt", "#22263a", 0.2),
        "glint": ("StreetGlint", "#3a5ad8", 0.2, 0.0, "#5a8aff", 1.4),
        "window": ("NeonWindow", "#ffcf6a", 0.5, 0.0, "#ffcf6a", 3.0),
        "puddle": ("Puddle", "#1a2440", 0.04, 0.3),
        "bag": ("Bag", "#ff2e88", 0.55),
        "bag_dark": ("BagDark", "#a01a5a", 0.6),
        "stamp": ("Stamp", "#c22a3a", 0.8),
        "pallet": ("Pallet", "#8a6a4a", 0.85),
        "bulb": ("NeonBulb", "#ffd28a", 0.2, 0.0, "#ffc46a", 10.0),
        "pipe": ("Pipe", "#5a5478", 0.4, 0.5),
        "grip": ("Grip", "#18141e", 0.6),
        "bat_wood": ("BatWood", "#d8a868", 0.45),
    }))
    floor_slabs(b, [mt["slab_a"], mt["slab_b"], mt["slab_c"]], rng)
    gate = (-2.35, -0.85, 0.0, 2.35)
    walls(b, mt, back_cut=gate)
    parts = []
    bricks(parts, rng, "x", 3.0, -2.95, 0.6, 0.0, 4.2, holes=(gate,))
    bricks(parts, rng, "y", -2.9, -1.0, 3.0, 0.0, 4.2)
    b.merged("Bricks", parts, [mt["brick_a"], mt["brick_b"], mt["brick_c"]])

    # Подъёмные ворота, приоткрытые снизу: под ними ночная улица.
    x0, x1 = gate[0], gate[1]
    cx = (x0 + x1) / 2
    slats = []
    for i in range(13):
        slats.append(((x1 - x0 + 0.12, 0.06, 0.09), (cx, 3.0, 1.12 + i * 0.095), i % 2))
    b.merged("ShutterSlats", slats, [mt["shutter"], mt["shutter_dark"]])
    b.box("ShutterBar", (x1 - x0 + 0.1, 0.1, 0.07), (cx, 2.98, 1.1), mt["hazard"], bevel=0.01)
    for x in (x0 - 0.05, x1 + 0.05):
        b.box("ShutterGuide", (0.09, 0.14, 2.4), (x, 2.95, 1.2), mt["metal_dark"], bevel=0.01)
    b.box("ShutterHousing", (x1 - x0 + 0.3, 0.42, 0.36), (cx, 2.84, 2.55), mt["metal_dark"], bevel=0.03)
    b.text("GateTextA", "СЛУЖЕБНЫЙ", 0.15, (cx, 2.955, 1.92), mt["paint"], extrude=0.004, bold=0.004)
    b.text("GateTextB", "ВХОД", 0.26, (cx, 2.955, 1.6), mt["paint"], extrude=0.004, bold=0.006)
    stripes = []
    for i in range(9):
        stripes.append(((0.16, 0.3, 0.012), (x0 + 0.1 + i * 0.18, 2.6, 0.056), i % 2, 0.5))
    b.merged("HazardStripes", stripes, [mt["hazard"], mt["ink"]])
    b.box("Street", (2.4, 3.0, 0.04), (cx, 4.6, -0.02), mt["asphalt"], bevel=0.0)
    b.box("StreetBack", (3.4, 0.1, 2.4), (cx, 5.8, 1.2), mt["street"], bevel=0.0)
    windows = []
    for i in range(7):
        for j in range(2):
            if rng.random() < 0.7:
                windows.append(((0.16, 0.04, 0.12), (x0 + 0.05 + i * 0.22, 5.74, 0.45 + j * 0.3), 0))
    b.merged("StreetWindows", windows, [mt["window"]])
    # Фонарь улицы светит снаружи: мокрый асфальт блестит, свет затекает под ворота.
    b.light("#5a9bff", 2.4, 4.0, (cx, 3.7, 0.9))
    marks = []
    for i in range(4):
        marks.append(((0.5, 0.08, 0.01), (x0 - 0.2 + i * 0.75, 4.1, 0.005), 0))
    b.merged("RoadMarks", marks, [mt["paint"]])
    b.box("Curb", (3.0, 0.2, 0.12), (cx, 3.35, 0.06), mt["slab_c"], bevel=0.01)
    glints = []
    for i in range(6):
        glints.append(((rng.uniform(0.25, 0.6), 0.05, 0.004), (x0 + 0.15 + i * 0.26, 3.6 + rng.uniform(0, 0.5), 0.004), 0))
    b.merged("StreetGlints", glints, [mt["glint"]])

    # Лужа у ворот ловит голубой свет улицы.
    for i, (dx, dy, r) in enumerate(((0, 0, 0.45), (0.35, -0.2, 0.3), (-0.3, 0.1, 0.28))):
        b.cylinder("Puddle%d" % i, r, 0.006, (cx + dx - 0.2, 2.0 + dy, 0.053), mt["puddle"], segments=24)

    # Трубы по левой стене и лампа в сетке на шнуре.
    b.cylinder("PipeV", 0.06, 6.0, (-2.8, 0.85, 3.0), mt["pipe"], segments=16)
    b.cylinder("PipeH", 0.05, 4.0, (-2.8, 1.0, 1.9), mt["pipe"], axis="Y", segments=16)
    for y in (0.85, 2.3):
        b.box("PipeClamp", (0.1, 0.16, 0.05), (-2.84, y, 1.9), mt["metal_dark"], bevel=0.005)
    hanging_lamp(b, mt, (-0.42, 2.25, 2.3), None, mt["bulb"], ("#ffc46a", 2.0, 5.0, True), cage=True)

    # Коробки в углу, термосумка курьера, поддон с коробками под оружием.
    carton(b, "BoxA", (0.62, 0.55, 0.5), (-2.45, 2.55, 0.3), mt, 0.05, "ECHO")
    carton(b, "BoxB", (0.5, 0.48, 0.42), (-2.5, 2.5, 0.76), mt, -0.12)
    carton(b, "BoxC", (0.55, 0.5, 0.45), (-2.5, 1.85, 0.28), mt, 0.2, "ХРУПКО")
    carton(b, "BoxD", (0.4, 0.4, 0.34), (-2.45, 2.55, 1.15), mt, 0.3)
    bag = b.empty("CourierBag", (-1.15, 1.75, 0.0))
    bag.rotation_euler = (0, 0, 0.35)
    b.box("BagBody", (0.5, 0.42, 0.5), (0, 0, 0.3), mt["bag"], bag, bevel=0.05)
    b.box("BagLid", (0.52, 0.44, 0.06), (0, 0, 0.56), mt["bag_dark"], bag, bevel=0.02)
    b.box("BagStripe", (0.51, 0.43, 0.06), (0, 0, 0.3), mt["hazard"], bag, bevel=0.0)
    b.text("BagLogo", "ECHO", 0.1, (0, -0.215, 0.42), mt["ink"], bag, extrude=0.004, bold=0.004)
    for x in (-0.15, 0.15):
        b.box("BagStrap", (0.05, 0.02, 0.46), (x, 0.22, 0.32), mt["ink"], bag, bevel=0.005)
    wx, wy = WEAPON[0], WEAPON[1]
    pallet = []
    for i in range(5):
        pallet.append(((1.0, 0.12, 0.03), (wx, wy - 0.36 + i * 0.18, 0.135), 0))
    for i in range(3):
        pallet.append(((1.0, 0.12, 0.09), (wx, wy - 0.36 + i * 0.36, 0.06), 0))
    b.merged("Pallet", pallet, [mt["pallet"]], bevel=0.006)
    carton(b, "BoxE", (0.78, 0.62, 0.5), (wx, wy, 0.4), mt, 0.0, "ECHO")
    carton(b, "BoxF", (0.58, 0.5, 0.35), (wx - 0.02, wy + 0.02, 0.825), mt, 0.12)

    b.light("#ff2e88", 0.6, 2.6, (-1.6, 1.4, 1.0))
    place_hero(b)
    weapon_bat(b, weapon_spot(b), mt)


def build_guard(b, rid, rng):
    mt = palette(rid, dict(COMMON, **{
        "wall": ("Wall", "#2b3f58", 0.9),
        "wainscot": ("Wainscot", "#1d3346", 0.7),
        "trim": ("Trim", "#4a7590", 0.5),
        "grout": ("Grout", "#0e141c", 0.9),
        "tile_a": ("TileA", "#26364a", 0.4),
        "tile_b": ("TileB", "#1c2734", 0.4),
        "desk": ("Desk", "#3a4658", 0.6),
        "desk_top": ("DeskTop", "#5a6478", 0.45),
        "crt": ("Crt", "#2a2e3a", 0.5),
        "bezel": ("Bezel", "#3c4252", 0.45),
        "screen_a": ("ScreenCyan", "#8ff0ff", 0.3, 0.0, "#8ff0ff", 1.5),
        "screen_b": ("ScreenGreen", "#7dffa8", 0.3, 0.0, "#7dffa8", 1.3),
        "screen_c": ("ScreenBlue", "#7aa8ff", 0.3, 0.0, "#7aa8ff", 1.5),
        "locker": ("Locker", "#4a5a72", 0.45, 0.4),
        "board": ("KeyBoard", "#7a5236", 0.7),
        "brass": ("Brass", "#e0b04a", 0.3, 0.8),
        "red": ("Red", "#d0203a", 0.4),
        "beacon": ("BeaconGlass", "#ff2a3a", 0.3, 0.0, "#ff2a3a", 3.0),
        "blink_red": ("BlinkRed", "#ff3b3b", 0.4, 0.0, "#ff3b3b", 5.0),
        "blink_green": ("BlinkGreen", "#3bff8a", 0.4, 0.0, "#3bff8a", 4.0),
        "lamp_green": ("LampGreen", "#1f7a4a", 0.35),
        "bulb": ("Bulb", "#ffe0a0", 0.2, 0.0, "#ffd890", 6.0),
        "clock_face": ("ClockFace", "#e8e4f0", 0.6),
        "lens": ("Lens", "#fff4d0", 0.1, 0.0, "#fff4d0", 6.0),
        "cap": ("Cap", "#1f2a44", 0.7),
        "chair": ("Chair", "#202838", 0.6),
        "paper": ("Paper", "#d9d4e8", 0.9),
    }))
    floor_checker(b, mt["tile_a"], mt["tile_b"], 0.6)
    walls(b, mt, wainscot=1.2)

    # Шкафчик в углу и стол с пультом и стеной мониторов.
    b.box("Locker", (0.5, 0.55, 1.95), (-2.62, 2.68, 0.975), mt["locker"], bevel=0.02)
    for z in (0.5, 1.3):
        for y in (2.5, 2.86):
            b.box("LockerVent", (0.01, 0.12, 0.012), (-2.365, y, z), mt["metal_dark"], bevel=0.0)
    b.box("LockerHandle", (0.02, 0.03, 0.12), (-2.36, 2.45, 1.0), mt["chrome"], bevel=0.005)
    b.box("Desk", (2.1, 0.62, 0.8), (-1.25, 2.67, 0.4), mt["desk"], bevel=0.02)
    b.box("DeskTop", (2.2, 0.7, 0.05), (-1.25, 2.65, 0.825), mt["desk_top"], bevel=0.01)
    console = b.box("Console", (1.3, 0.3, 0.12), (-1.3, 2.5, 0.9), mt["bezel"], bevel=0.02)
    console.rotation_euler = (0.4, 0, 0)
    lamps = []
    for i in range(10):
        lamps.append(((0.05, 0.03, 0.03), (-1.85 + i * 0.12, 2.43, 0.93), i % 3))
    b.merged("ConsoleKeys", lamps, [mt["blink_red"], mt["blink_green"], mt["key_grey"]])
    screens = ("screen_a", "screen_b", "screen_c", "screen_c", "screen_a", "screen_b")
    for row in range(2):
        for col in range(3):
            cx, cz = -1.95 + col * 0.66, 1.15 + row * 0.53
            b.box("Crt", (0.6, 0.5, 0.48), (cx, 2.78, cz), mt["crt"], bevel=0.04)
            b.box("CrtBezel", (0.56, 0.03, 0.44), (cx, 2.52, cz), mt["bezel"], bevel=0.02)
            b.box("CrtScreen", (0.44, 0.02, 0.33), (cx - 0.03, 2.505, cz), mt[screens[row * 3 + col]], bevel=0.02)
            b.cylinder("CrtKnob", 0.018, 0.03, (cx + 0.23, 2.5, cz - 0.1), mt["metal_light"], axis="Y", segments=10)
    b.box("MonitorShelf", (2.1, 0.55, 0.04), (-1.3, 2.75, 1.42), mt["metal_dark"], bevel=0.005)
    b.light("#8fe8ff", 1.6, 3.6, (-1.3, 1.9, 1.4))
    # Мигалка на мониторах: крутится, красный прожектор бегает по стенам.
    b.cylinder("BeaconBase", 0.09, 0.06, (-1.3, 2.75, 1.98), mt["metal_dark"], segments=20)
    b.cylinder("BeaconDome", 0.075, 0.14, (-1.3, 2.75, 2.08), mt["beacon"], segments=20, top=0.05)
    spin = b.empty("SpinY_350_Beacon", (-1.3, 2.75, 2.08))
    b.box("BeaconMirror", (0.05, 0.01, 0.08), (0, 0, 0), mt["chrome"], spin, bevel=0.0)
    b.light("#ff2a3a", 3.0, 6.0, (0, 0.06, 0), spin, kind="Spot")
    # Лампа на столе, кружка, журнал.
    b.cylinder("DeskLampBase", 0.09, 0.03, (-0.6, 2.75, 0.87), mt["brass"], segments=16)
    b.cylinder("DeskLampStem", 0.012, 0.26, (-0.6, 2.75, 1.0), mt["brass"], segments=8)
    shade = b.cylinder("DeskLampShade", 0.07, 0.3, (-0.6, 2.7, 1.14), mt["lamp_green"], axis="X", segments=16, top=0.07)
    shade.rotation_euler = (0, math.pi / 2, 0)
    b.box("DeskLampGlow", (0.26, 0.02, 0.02), (-0.6, 2.67, 1.08), mt["bulb"], bevel=0.0)
    b.light("#ffd890", 1.4, 3.0, (-0.6, 2.55, 1.0), shadow=True)
    b.cylinder("Mug", 0.045, 0.1, (-0.38, 2.5, 0.9), mt["red"], segments=16)
    b.box("Logbook", (0.32, 0.24, 0.03), (-2.0, 2.4, 0.865), mt["paper"], bevel=0.005)
    # Ключница на левой стене и часы на задней.
    b.box("KeyBoard", (0.04, 0.72, 0.46), (-2.87, 1.75, 1.45), mt["board"], bevel=0.01)
    for i in range(10):
        y = 1.48 + (i % 5) * 0.13
        z = 1.58 - (i // 5) * 0.22
        b.cylinder("KeyHook", 0.008, 0.05, (-2.83, y, z), mt["brass"], axis="X", segments=6)
        b.box("Key", (0.012, 0.03, 0.07), (-2.81, y, z - 0.05), mt["brass"], bevel=0.0)
        b.box("KeyTag", (0.01, 0.045, 0.035), (-2.81, y, z - 0.1), mt[("red", "yellow", "cyan")[i % 3]], bevel=0.0)
    b.cylinder("Clock", 0.2, 0.05, (-0.75, 2.97, 2.15), mt["crt"], axis="Y", segments=32, bevel=0.01)
    b.cylinder("ClockFace", 0.17, 0.02, (-0.75, 2.94, 2.15), mt["clock_face"], axis="Y", segments=32)
    hand = b.box("ClockHour", (0.02, 0.01, 0.1), (-0.75, 2.925, 2.19), mt["ink"], bevel=0.0)
    hand.rotation_euler = (0, -0.5, 0)
    hand = b.box("ClockMinute", (0.015, 0.01, 0.14), (-0.75, 2.925, 2.2), mt["ink"], bevel=0.0)
    hand.rotation_euler = (0, 0.1, 0)
    # Огнетушитель у правого края кадра.
    b.cylinder("Extinguisher", 0.1, 0.55, (-0.5, 2.78, 0.33), mt["red"], segments=20, bevel=0.01)
    b.sphere("ExtinguisherTop", 0.1, (-0.5, 2.78, 0.6), mt["red"], scale=(1, 1, 0.5))
    b.box("ExtinguisherValve", (0.05, 0.05, 0.08), (-0.5, 2.78, 0.68), mt["metal_dark"], bevel=0.005)
    b.box("ExtinguisherLabel", (0.14, 0.01, 0.16), (-0.5, 2.675, 0.32), mt["white"], bevel=0.0)
    # Кресло охранника.
    chair = b.empty("Chair", (-1.55, 1.85, 0.0))
    chair.rotation_euler = (0, 0, 0.35)
    b.box("ChairSeat", (0.5, 0.5, 0.1), (0, 0, 0.5), mt["chair"], chair, bevel=0.04)
    back = b.box("ChairBack", (0.48, 0.09, 0.55), (0, -0.25, 0.85), mt["chair"], chair, bevel=0.04)
    back.rotation_euler = (-0.12, 0, 0)
    b.cylinder("ChairPost", 0.03, 0.4, (0, 0, 0.27), mt["chrome"], chair, segments=10)
    for i in range(5):
        a = i * 2 * math.pi / 5
        leg = b.box("ChairLeg", (0.3, 0.04, 0.03), (math.cos(a) * 0.15, math.sin(a) * 0.15, 0.06), mt["metal_dark"], chair, bevel=0.005)
        leg.rotation_euler = (0, 0, a)
    # Столик под фонарём: журнал и фуражка.
    wx, wy = WEAPON[0], WEAPON[1]
    b.box("Stand", (0.7, 0.55, 0.92), (wx, wy, 0.46), mt["locker"], bevel=0.02)
    b.box("StandTop", (0.78, 0.62, 0.05), (wx, wy, TOP - 0.025), mt["desk_top"], bevel=0.01)
    b.box("StandDoor", (0.6, 0.01, 0.6), (wx, wy - 0.28, 0.42), mt["metal_dark"], bevel=0.005)
    b.box("StandStripe", (0.72, 0.012, 0.06), (wx, wy - 0.28, 0.84), mt["yellow"], bevel=0.0)
    b.text("StandText", "ОХРАНА", 0.09, (wx, wy - 0.29, 0.62), mt["white"], extrude=0.003, bold=0.003)

    place_hero(b)
    weapon_flashlight(b, weapon_spot(b), mt)


def build_projectionist(b, rid, rng):
    mt = palette(rid, dict(COMMON, **{
        "wall": ("Wall", "#3b2149", 0.92),
        "wainscot": ("Wainscot", "#251330", 0.8),
        "trim": ("Trim", "#7d5a92", 0.6),
        "grout": ("Grout", "#140a18", 0.9),
        "plank_a": ("PlankA", "#5a3343", 0.7),
        "plank_b": ("PlankB", "#4d2b3b", 0.75),
        "bench": ("Bench", "#6b4636", 0.65),
        "sign": ("SignBox", "#1a0a12", 0.5),
        "poster": ("Poster", "#a0206a", 0.7, 0.0, "#c22a7a", 0.9),
        "poster_sun": ("PosterSun", "#ffe94a", 0.5, 0.0, "#ffe94a", 1.6),
        "sign_text": ("NeonRed", "#ff3b3b", 0.4, 0.0, "#ff3b3b", 5.0),
        "lamp": ("LampMetal", "#8a2a52", 0.5),
        "bulb": ("Bulb", "#ffd28a", 0.2, 0.0, "#ffc46a", 8.0),
        "remote_body": ("RemoteBody", "#2a2638", 0.45),
        "ir": ("BlinkIr", "#ff3b3b", 0.3, 0.0, "#ff3b3b", 4.0),
        "red_button": ("RedButton", "#ff3b3b", 0.4),
        "lcd": ("ScreenLcd", "#4dff9a", 0.4, 0.0, "#4dff9a", 2.0),
        "key_grey": ("KeyGrey", "#8a86a0", 0.5),
        "label_a": ("LabelPink", "#ff2e88", 0.6, 0.0, "#ff2e88", 0.5),
        "label_b": ("LabelCyan", "#00d8e8", 0.6, 0.0, "#00d8e8", 0.5),
        "label_c": ("LabelYellow", "#ffe94a", 0.6, 0.0, "#ffe94a", 0.5),
    }))
    floor_planks(b, mt["plank_a"], mt["plank_b"])
    walls(b, mt, wainscot=1.2)
    labels = ("label_a", "label_b", "label_c")

    # Перемоточный стол вдоль задней стены: две бобины перематывают плёнку.
    b.box("BenchTop", (2.6, 0.62, 0.06), (-1.2, 2.66, 0.92), mt["bench"], bevel=0.015)
    for x in (-2.4, 0.0):
        for y in (2.42, 2.9):
            b.box("BenchLeg", (0.07, 0.07, 0.9), (x, y, 0.45), mt["wood_dark"], bevel=0.01)
    b.box("BenchShelf", (2.5, 0.55, 0.04), (-1.2, 2.66, 0.3), mt["wood_dark"], bevel=0.01)
    for i in range(4):
        b.cylinder("BenchCan%d" % i, 0.25, 0.08, (-2.1 + i * 0.32, 2.6, 0.36 + (i % 2) * 0.0), mt["can"], bevel=0.008)
    for i, (x, speed) in enumerate(((-1.95, 260), (-0.75, 380))):
        b.box("Spindle%d" % i, (0.06, 0.1, 0.5), (x, 2.75, 1.2), mt["metal_dark"], bevel=0.01)
        reel = b.empty("SpinZ_%d_Rewind%d" % (-speed, i), (x, 2.64, 1.42))
        kit.build_reel(b, "Rewind%d" % i, (0, 0, 0), 0.36 if i == 0 else 0.3, reel, mt)
    strip = b.box("RewindFilm", (1.2, 0.012, 0.035), (-1.35, 2.64, 1.74), mt["film"], bevel=0.0)
    strip.rotation_euler = (0, 0.04, 0)
    b.box("Splicer", (0.3, 0.18, 0.08), (-1.35, 2.5, 0.99), mt["metal"], bevel=0.01)
    b.cylinder("Crank", 0.02, 0.18, (-0.75, 2.5, 1.42), mt["metal_light"], axis="Y", segments=8)
    # Лампа над столом и полка с коробками плёнки.
    b.cylinder("BenchLampBase", 0.1, 0.03, (-2.3, 2.75, 0.96), mt["metal_dark"], segments=16)
    arm = b.cylinder("BenchLampArm", 0.018, 0.6, (-2.25, 2.72, 1.25), mt["metal_dark"], segments=8)
    arm.rotation_euler = (0.3, 0.2, 0)
    shade = b.cylinder("BenchLampShade", 0.18, 0.2, (-2.15, 2.6, 1.52), mt["lamp"], top=0.05, segments=24)
    shade.rotation_euler = (0.5, 0.4, 0)
    b.sphere("BenchLampBulb", 0.05, (-2.13, 2.56, 1.47), mt["bulb"])
    b.light("#ffb357", 2.0, 3.6, (-2.0, 2.4, 1.35), shadow=True)
    # «Идёт сеанс» — красное табло справа.
    b.box("SessionSign", (0.95, 0.08, 0.3), (-1.5, 2.95, 2.1), mt["sign"], bevel=0.02)
    b.text("SessionText", "ИДЁТ СЕАНС", 0.13, (-1.5, 2.9, 2.1), mt["sign_text"], extrude=0.01, bold=0.004)
    b.light("#ff3b3b", 0.8, 2.2, (-1.5, 2.5, 2.0))
    # Афиша на левой стене над головой героя: фильм, который крутит киномеханик.
    poster = on_left(236, 372, -2.88)
    py, pz = poster[1], poster[2]
    b.box("PosterFrame", (0.05, 0.9, 1.25), (-2.87, py, pz), mt["sign"], bevel=0.01)
    b.box("Poster", (0.02, 0.78, 1.12), (-2.84, py, pz), mt["poster"], bevel=0.0)
    b.cylinder("PosterSun", 0.2, 0.02, (-2.83, py, pz + 0.2), mt["poster_sun"], axis="X", segments=32)
    b.box("PosterBand", (0.012, 0.6, 0.05), (-2.825, py, pz - 0.08), mt["white"], bevel=0.0)
    b.text("PosterTitle", "ЭХО", 0.2, (-2.82, py, pz - 0.3), mt["white"], extrude=0.006, facing="+X", bold=0.006)
    b.light("#ff2e88", 0.7, 2.0, (-2.4, py, pz))
    # Стопка коробок с плёнкой в углу и под оружием.
    for i in range(7):
        b.cylinder("FloorCan%d" % i, 0.3, 0.1, (-2.3 + (i % 2) * 0.04, 2.0, 0.06 + i * 0.105), mt["can"], bevel=0.01)
        b.cylinder("FloorCanBand%d" % i, 0.305, 0.03, (-2.3 + (i % 2) * 0.04, 2.0, 0.06 + i * 0.105), mt[labels[i % 3]])
    wx, wy = WEAPON[0], WEAPON[1]
    for i in range(9):
        jitter = ((i * 37) % 7 - 3) * 0.008
        b.cylinder("StackCan%d" % i, 0.36, 0.105, (wx + jitter, wy - jitter, 0.055 + i * 0.11), mt["can"], bevel=0.01)
        b.cylinder("StackCanBand%d" % i, 0.365, 0.03, (wx + jitter, wy - jitter, 0.055 + i * 0.11), mt[labels[i % 3]])
    b.cylinder("StackTop", 0.36, 0.02, (wx, wy, TOP - 0.01), mt["metal_light"], bevel=0.004)

    place_hero(b)
    weapon_remote(b, weapon_spot(b), mt)


def build_popcorn(b, rid, rng):
    mt = palette(rid, dict(COMMON, **{
        "wall": ("Wall", "#a88a74", 0.85),
        "stripe": ("WallStripe", "#86182f", 0.8),
        "wainscot": ("Wainscot", "#4a1020", 0.6),
        "trim": ("Trim", "#d8a84a", 0.35, 0.6),
        "grout": ("Grout", "#140810", 0.9),
        "tile_a": ("TileA", "#5e2a3c", 0.3),
        "tile_b": ("TileB", "#2a0f1e", 0.3),
        "red": ("Red", "#d0203a", 0.45),
        "cream": ("Cream", "#c8b096", 0.6),
        "counter_top": ("CounterTop", "#b89c84", 0.35),
        "gold": ("Gold", "#e0b04a", 0.3, 0.8),
        "glass": ("Glass", "#d8f0ff", 0.05),
        "corn": ("Corn", "#fff0c8", 0.8),
        "corn_butter": ("CornButter", "#ffd870", 0.7),
        "neon_yellow": ("NeonYellow", "#fff44f", 0.4, 0.0, "#fff44f", 2.4),
        "neon_cyan": ("NeonCyan", "#00f0ff", 0.4, 0.0, "#00f0ff", 1.4),
        "neon_pink": ("NeonPink", "#ff2e88", 0.4, 0.0, "#ff2e88", 1.4),
        "menu": ("MenuLight", "#fff0d8", 0.6, 0.0, "#ffe8c8", 0.55),
        "menu_ink": ("MenuInk", "#2a0f1e", 0.7),
        "bulb": ("Bulb", "#ffe0a0", 0.2, 0.0, "#ffcf6a", 6.0),
        "soda": ("Soda", "#3a3a52", 0.4, 0.4),
    }))
    floor_checker(b, mt["tile_a"], mt["tile_b"])
    walls(b, mt, wainscot=1.1)
    stripes = []
    for i in range(14):
        stripes.append(((0.012, 0.2, 3.0), (-2.892, -0.85 + i * 0.4, 2.6), 0))
        stripes.append(((0.2, 0.012, 3.0), (-2.75 + i * 0.4, 2.992, 2.6), 0))
    b.merged("WallStripes", stripes, [mt["stripe"]])

    # Задний прилавок: аппарат попкорна, автомат газировки, меню над ним.
    b.box("BackCounter", (3.3, 0.6, 0.86), (-1.2, 2.68, 0.43), mt["red"], bevel=0.02)
    b.box("BackCounterTop", (3.4, 0.68, 0.05), (-1.2, 2.66, 0.885), mt["counter_top"], bevel=0.01)
    b.box("BackCounterTrim", (3.3, 0.02, 0.05), (-1.2, 2.37, 0.7), mt["gold"], bevel=0.0)
    mx = -1.95
    b.box("MachineBase", (0.72, 0.5, 0.22), (mx, 2.68, 1.02), mt["red"], bevel=0.02)
    b.box("MachineGlass", (0.68, 0.46, 0.56), (mx, 2.68, 1.41), mt["glass"], bevel=0.0)
    for dx in (-0.35, 0.35):
        for dy in (-0.24, 0.24):
            b.box("MachinePost", (0.04, 0.04, 0.58), (mx + dx, 2.68 + dy, 1.41), mt["red"], bevel=0.005)
    b.box("MachineRoof", (0.78, 0.56, 0.08), (mx, 2.68, 1.73), mt["red"], bevel=0.02)
    b.box("MachineSignBox", (0.66, 0.1, 0.2), (mx, 2.6, 1.88), mt["red"], bevel=0.02)
    b.text("MachineSign", "ПОПКОРН", 0.12, (mx, 2.545, 1.88), mt["neon_yellow"], extrude=0.008, bold=0.004)
    b.cylinder("Kettle", 0.12, 0.12, (mx, 2.68, 1.58), mt["chrome"], segments=20, bevel=0.01)
    b.cylinder("KettleRod", 0.012, 0.1, (mx, 2.68, 1.68), mt["chrome"], segments=8)
    corn = []
    for _ in range(90):
        corn.append(((mx + rng.uniform(-0.3, 0.3), 2.68 + rng.uniform(-0.2, 0.2), 1.16 + abs(rng.gauss(0, 0.07))), rng.uniform(0.024, 0.036), rng.randrange(2)))
    b.blobs("MachineCorn", corn, [mt["corn"], mt["corn_butter"]])
    b.light("#ffcf6a", 1.4, 2.6, (mx, 2.3, 1.4))
    for i in range(4):
        b.striped_cylinder("Bucket%d" % i, 0.09, 0.22, (-2.65, 2.55, 1.02 + i * 0.07), [mt["red"], mt["cream"]], top=0.13, segments=16, every=1)
    sx = -0.95
    b.box("Soda", (0.62, 0.45, 0.62), (sx, 2.7, 1.22), mt["soda"], bevel=0.03)
    for i, key in enumerate(("neon_pink", "neon_cyan", "neon_yellow")):
        b.box("SodaPanel%d" % i, (0.15, 0.02, 0.2), (sx - 0.19 + i * 0.19, 2.47, 1.36), mt[key], bevel=0.01)
        b.box("SodaNozzle%d" % i, (0.04, 0.06, 0.06), (sx - 0.19 + i * 0.19, 2.45, 1.16), mt["chrome"], bevel=0.005)
    b.box("SodaTray", (0.58, 0.18, 0.03), (sx, 2.46, 0.93), mt["chrome"], bevel=0.005)
    for i in range(5):
        b.striped_cylinder("Cup%d" % i, 0.05, 0.12, (-0.4, 2.55, 0.97 + i * 0.03), [mt["red"], mt["cream"]], top=0.06, segments=12, every=1)
    b.light("#7fe8ff", 0.7, 2.0, (sx, 2.3, 1.3))
    # Световое меню над газировкой.
    board = on_back(615, 190, 2.95)
    bx, bz = board[0], board[2]
    b.box("MenuFrame", (1.0, 0.08, 0.62), (bx, 2.95, bz), mt["ink"], bevel=0.02)
    b.box("MenuPanel", (0.9, 0.02, 0.52), (bx, 2.905, bz), mt["menu"], bevel=0.0)
    for i, (item, price) in enumerate((("ПОПКОРН", "90"), ("КОЛА", "60"), ("НАЧОС", "120"))):
        z = bz + 0.15 - i * 0.15
        b.text("MenuItem%d" % i, item, 0.09, (bx - 0.4, 2.89, z), mt["menu_ink"], extrude=0.003, align="LEFT", bold=0.003)
        b.text("MenuPrice%d" % i, price, 0.09, (bx + 0.4, 2.89, z), mt["red"], extrude=0.003, align="RIGHT", bold=0.003)
    b.box("MenuNeon", (1.04, 0.02, 0.025), (bx, 2.9, bz + 0.33), mt["neon_pink"], bevel=0.0)
    b.light("#ffe2b0", 0.6, 2.4, (bx, 2.3, bz))

    # Передний прилавок в полоску; над ним висит пушка.
    wx, wy = WEAPON[0], WEAPON[1]
    b.box("Counter", (3.4, 0.72, 0.94), (1.45, wy + 0.02, 0.47), mt["cream"], bevel=0.02)
    fronts = []
    for i in range(12):
        fronts.append(((0.14, 0.02, 0.8), (-0.12 + i * 0.28, wy - 0.345, 0.47), 0))
    b.merged("CounterStripes", fronts, [mt["red"]])
    b.box("CounterTop", (3.5, 0.84, 0.06), (1.45, wy + 0.02, TOP - 0.03), mt["counter_top"], bevel=0.015)
    b.box("CounterGold", (3.5, 0.02, 0.04), (1.45, wy - 0.4, TOP - 0.06), mt["gold"], bevel=0.0)
    b.box("Napkins", (0.18, 0.1, 0.16), (0.02, wy + 0.1, TOP + 0.08), mt["chrome"], bevel=0.01)
    b.box("NapkinPaper", (0.16, 0.06, 0.04), (0.02, wy + 0.1, TOP + 0.17), mt["white"], bevel=0.005)
    b.striped_cylinder("Straws", 0.06, 0.16, (-0.02, wy + 0.32, TOP + 0.08), [mt["red"], mt["cream"]], segments=12, every=1)
    for i in range(5):
        straw = b.cylinder("Straw%d" % i, 0.006, 0.3, (-0.02 + (i - 2) * 0.015, wy + 0.32, TOP + 0.2), mt[("pink", "cyan", "yellow", "pink", "cyan")[i]], segments=6)
        straw.rotation_euler = ((i - 2) * 0.08, (i - 2) * 0.06, 0)
    spilled = []
    for _ in range(14):
        spilled.append(((rng.uniform(-1.6, -0.3), rng.uniform(0.9, 2.2), 0.06), rng.uniform(0.025, 0.035), rng.randrange(2)))
    b.blobs("SpilledCorn", spilled, [mt["corn"], mt["corn_butter"]])
    place_hero(b)
    weapon_popgun(b, weapon_spot(b), mt, rng)


def seat_row(parts, y, x0, x1, pitch, z_lift=0.0):
    """Ряд кресел спинками к камере: подушка, спинка, подлокотники, ножки. Материалы: бархат, дерево, золото."""
    x = x0
    while x <= x1 + 0.001:
        parts.append(((0.5, 0.46, 0.14), (x, y + 0.04, 0.45 + z_lift), 0))
        parts.append(((0.52, 0.12, 0.62), (x, y - 0.24, 0.8 + z_lift), 0))
        parts.append(((0.54, 0.15, 0.05), (x, y - 0.24, 1.12 + z_lift), 1))
        parts.append(((0.12, 0.02, 0.05), (x, y - 0.305, 0.98 + z_lift), 2))
        parts.append(((0.08, 0.3, 0.4), (x - 0.3, y, 0.2 + z_lift), 1))
        parts.append(((0.07, 0.5, 0.06), (x - 0.3, y - 0.02, 0.64 + z_lift), 1))
        x += pitch
    parts.append(((0.07, 0.5, 0.06), (x - 0.3, y - 0.02, 0.64 + z_lift), 1))
    parts.append(((0.08, 0.3, 0.4), (x - 0.3, y, 0.2 + z_lift), 1))


def build_critic(b, rid, rng):
    mt = palette(rid, dict(COMMON, **{
        "wall": ("Wall", "#2c0c1a", 0.95),
        "wainscot": ("Wainscot", "#1c0812", 0.8),
        "trim": ("Trim", "#c89a4a", 0.35, 0.6),
        "grout": ("Grout", "#12040a", 1.0),
        "carpet": ("Carpet", "#4a0f22", 1.0),
        "carpet_line": ("CarpetLine", "#6a1a30", 1.0),
        "velvet": ("Velvet", "#8a1030", 0.9),
        "velvet_dark": ("VelvetDark", "#5a0a20", 0.95),
        "gold": ("Gold", "#e0b04a", 0.3, 0.8),
        "stage": ("Stage", "#2a1418", 0.6),
        "screen": ("ScreenFilm", "#e8f4ff", 0.5, 0.0, "#c8e0ff", 0.85),
        "foot": ("NeonFoot", "#ffcf6a", 0.4, 0.0, "#ffcf6a", 4.0),
        "aisle": ("BlinkAisle", "#ffb357", 0.4, 0.0, "#ffb357", 1.4),
        "panel": ("Panel", "#3a1022", 0.9),
        "sconce": ("Sconce", "#c88a4a", 0.3, 0.0, "#ffb060", 0.8),
        "paper": ("Paper", "#ece6f4", 0.9),
        "red": ("Red", "#d0203a", 0.45),
        "cream": ("Cream", "#f2e2c4", 0.6),
        "corn": ("Corn", "#fff0c8", 0.8),
        "corn_butter": ("CornButter", "#ffd870", 0.7),
    }))
    b.box("Carpet", (8.0, 8.0, 0.04), (0.9, -1.0, 0.02), mt["carpet"], bevel=0.0)
    lines = []
    for i in range(12):
        lines.append(((7.6, 0.03, 0.004), (0.9, -3.8 + i * 0.6, 0.042), 0))
    b.merged("CarpetLines", lines, [mt["carpet_line"]])
    walls(b, mt, wainscot=0.9)
    # Стеновые панели с золотыми рейками.
    panels = []
    for i in range(6):
        panels.append(((0.03, 0.62, 1.6), (-2.885, -0.4 + i * 0.75, 1.75), 0))
        panels.append(((0.035, 0.03, 1.6), (-2.88, -0.07 + i * 0.75, 1.75), 1))
    b.merged("WallPanels", panels, [mt["panel"], mt["gold"]])

    # Сцена и экран на задней стене, кулисы по бокам.
    b.box("Stage", (5.0, 0.6, 0.4), (-0.4, 2.7, 0.2), mt["stage"], bevel=0.02)
    b.box("StageEdge", (5.0, 0.04, 0.05), (-0.4, 2.39, 0.38), mt["gold"], bevel=0.0)
    foot = []
    for i in range(9):
        foot.append(((0.08, 0.04, 0.04), (-2.6 + i * 0.4, 2.38, 0.26), 0))
    b.merged("FootLights", foot, [mt["foot"]])
    b.box("ScreenFrame", (2.9, 0.06, 1.62), (-1.35, 2.97, 1.55), mt["ink"], bevel=0.01)
    b.box("Screen", (2.8, 0.02, 1.52), (-1.35, 2.94, 1.55), mt["screen"], bevel=0.0)
    b.light("#bfe4ff", 1.6, 5.5, (-1.35, 2.0, 1.6), shadow=True)
    folds = []
    for side_x in (-2.82, 0.02):
        for i in range(5):
            folds.append(((0.11, 0.12, 2.6), (side_x + i * 0.085, 2.86 - (i % 2) * 0.05, 1.7), i % 2))
    b.merged("Curtains", folds, [mt["velvet"], mt["velvet_dark"]], bevel=0.04)
    b.box("Valance", (3.6, 0.2, 0.32), (-1.35, 2.85, 2.5), mt["velvet"], bevel=0.04)
    b.box("ValanceFringe", (3.6, 0.21, 0.04), (-1.35, 2.85, 2.34), mt["gold"], bevel=0.0)

    # Два ряда кресел; над креслом критика висят ценники.
    wx, wy = WEAPON[0], WEAPON[1]
    parts = []
    seat_row(parts, 1.75, wx - 0.62 * 5, wx + 0.62 * 2, 0.62)
    seat_row(parts, wy, wx - 0.62 * 4, wx + 0.62 * 3, 0.62)
    b.merged("Seats", parts, [mt["velvet"], mt["wood_dark"], mt["gold"]], bevel=0.02)
    aisle = []
    for i in range(4):
        aisle.append(((0.05, 0.03, 0.03), (wx - 0.62 * 4 - 0.45, wy - 0.5 + i * 0.6, 0.06), 0))
    b.merged("AisleLights", aisle, [mt["aisle"]])
    # Блокнот критика на подлокотнике и ведёрко попкорна в первом ряду.
    note = b.box("Notebook", (0.18, 0.24, 0.02), (wx - 0.3, wy - 0.05, 0.69), mt["paper"], bevel=0.003)
    note.rotation_euler = (0, 0, 0.3)
    b.striped_cylinder("Bucket", 0.1, 0.24, (wx - 1.86, 1.8, 0.64), [mt["red"], mt["cream"]], top=0.14, segments=16, every=1)
    corn = []
    for _ in range(20):
        corn.append(((wx - 1.86 + rng.uniform(-0.1, 0.1), 1.8 + rng.uniform(-0.1, 0.1), 0.78 + rng.uniform(0, 0.05)), 0.028, rng.randrange(2)))
    b.blobs("BucketCorn", corn, [mt["corn"], mt["corn_butter"]])
    # Бра на левой стене.
    for y in (0.35, 1.85):
        b.box("SconcePlate", (0.03, 0.14, 0.24), (-2.87, y, 1.5), mt["gold"], bevel=0.005)
        b.cylinder("SconceShade", 0.06, 0.12, (-2.82, y, 1.58), mt["sconce"], top=0.09, segments=16)
        b.light("#ffb357", 0.8, 2.0, (-2.65, y, 1.6))
    place_hero(b)
    weapon_pricetags(b, weapon_spot(b), mt)


BUILDERS = {
    "clerk": build_clerk,
    "courier": build_courier,
    "guard": build_guard,
    "projectionist": build_projectionist,
    "popcorn": build_popcorn,
    "critic": build_critic,
}


def build(rid):
    scene = kit.new_scene("ECHO_Room_" + rid)
    b = kit.Builder(scene)
    rng = random.Random(rid)
    BUILDERS[rid](b, rid, rng)
    b.finish()
    kit.preview_camera(scene, TARGET, VIEW_SIZE)
    return scene


for _rid in ROOMS:
    kit.export(build(_rid), os.path.join("assets", "menu", "room_%s.glb" % _rid))
print("hero", tuple(round(v, 3) for v in HERO), "weapon", tuple(round(v, 3) for v in WEAPON))
