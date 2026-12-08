"""Шесть рабочих мест кинотеатра для экрана выбора героя ECHO: по комнате на героя, в каждой — его оружие.

Запуск в Blender (5.x): exec(open(r"<repo>/tools/blender/menu_rooms.py", encoding="utf-8").read())
Строит сцены ECHO_Room_<герой> и сохраняет assets/menu/room_<герой>.glb. ROOMS ниже — какие комнаты собрать.
Сами комнаты — в room_clerk.py, room_courier.py, room_guard.py и room_projectionist.py, общие для них вещи — в room_kit.py.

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
import types

from mathutils import Vector

_HERE = os.path.dirname(globals().get("__file__", "") or "")
if not os.path.isfile(os.path.join(_HERE, "kit.py")):
    _HERE = r"C:\Users\Admin\Desktop\echo\tools\blender"
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import kit  # noqa: E402
import projector  # noqa: E402
import room_clerk  # noqa: E402
import room_courier  # noqa: E402
import room_guard  # noqa: E402
import room_kit  # noqa: E402
import room_projectionist  # noqa: E402

for _module in (kit, projector, room_kit, room_clerk, room_courier, room_guard, room_projectionist):  # запуск из открытого Blender: взять свежие правки
    importlib.reload(_module)

ROOMS = ("clerk", "courier", "guard", "projectionist")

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


# ---------------------------------------------------------------- комнаты

TOOLS = types.SimpleNamespace(**{name: value for name, value in globals().items() if not name.startswith("_")})  # для комнат в своих файлах


BUILDERS = {
    "clerk": lambda b, rid, rng: room_clerk.build(b, rid, rng, TOOLS),
    "courier": lambda b, rid, rng: room_courier.build(b, rid, rng, TOOLS),
    "guard": lambda b, rid, rng: room_guard.build(b, rid, rng, TOOLS),
    "projectionist": lambda b, rid, rng: room_projectionist.build(b, rid, rng, TOOLS),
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
