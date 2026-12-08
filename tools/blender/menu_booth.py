"""Диорама проекционной для стартового экрана меню ECHO.

Запуск в Blender (5.x): exec(open(r"<repo>/tools/blender/menu_booth.py", encoding="utf-8").read())
Строит сцену ECHO_Booth и сохраняет assets/menu/booth.glb рядом с этим репозиторием.

Оси Blender: Z вверх. Комната 6x6 м, видимые стены — левая (x = -3) и задняя (y = +3); камера в Godot
смотрит из угла (+x, -y). Узлы, которые Godot двигает или подсвечивает, названы явно: FeedReel, TakeReel,
Lens, PortWindow, HallFilm, LampBulb, LampHouse, Indicator, ClockFace, PosterLight, HallLight.
"""

import importlib
import math
import os
import random
import sys

_HERE = os.path.dirname(globals().get("__file__", "") or "")
if not os.path.isfile(os.path.join(_HERE, "kit.py")):
    _HERE = r"C:\Users\Admin\Desktop\echo\tools\blender"
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import kit  # noqa: E402
import mathutils  # noqa: E402

importlib.reload(kit)  # в живом Blender модуль остаётся в памяти между запусками
material = kit.material

SCENE_NAME = "ECHO_Booth"
# Окно в зал на левой стене: середина и размер. За ним по линии взгляда камеры стоит экран.
WINDOW_Y, WINDOW_Z, WINDOW_W, WINDOW_H = 0.6, 2.45, 3.0, 1.8


def build():
    scene = kit.new_scene(SCENE_NAME)
    b = kit.Builder(scene)

    mats = {
        "slab": material("Slab", "#1e0d26", 0.85),
        "wall": material("Wall", "#3b2149", 0.92),
        "wainscot": material("Wainscot", "#251330", 0.8),
        "trim": material("Trim", "#7d5a92", 0.6),
        "cap": material("WallCap", "#a888c2", 0.55),
        "batten": material("Batten", "#2c1637", 0.9),
        "floor_a": material("PlankB", "#4d2b3b", 0.75),
        "floor_b": material("PlankA", "#5a3343", 0.7),
        "rug": material("Rug", "#4a1532", 0.95),
        "rug_in": material("RugInner", "#6e1d46", 0.95),
        "metal": material("Metal", "#6a6290", 0.38, 0.6),
        "metal_dark": material("MetalDark", "#3a3352", 0.45, 0.55),
        "metal_light": material("MetalLight", "#b8b0d8", 0.3, 0.8),
        "reel": material("Reel", "#b6aed6", 0.28, 0.85),
        "film": material("Film", "#1a1222", 0.3),
        "lens_glass": material("LensGlass", "#fff0cc", 0.1, 0.0, "#fff0cc", 6.0),
        "vent": material("Vent", "#ff9a3c", 0.5, 0.0, "#ff9a3c", 4.0),
        "indicator": material("IndicatorRed", "#ff3b3b", 0.4, 0.0, "#ff3b3b", 6.0),
        "wood": material("Wood", "#6b4636", 0.7),
        "wood_dark": material("WoodDark", "#3e2620", 0.8),
        "can": material("Can", "#8a84a8", 0.35, 0.75),
        "pink": material("LabelPink", "#ff2e88", 0.6, 0.0, "#ff2e88", 0.6),
        "cyan": material("LabelCyan", "#00d8e8", 0.6, 0.0, "#00d8e8", 0.6),
        "yellow": material("LabelYellow", "#ffe94a", 0.6, 0.0, "#ffe94a", 0.6),
        "shade": material("LampShade", "#8a2a52", 0.6),
        "bulb": material("Bulb", "#ffd28a", 0.2, 0.0, "#ffc46a", 10.0),
        "frame": material("Frame", "#140a1a", 0.6),
        "hall": material("HallDark", "#0d0618", 1.0),
        "hall_trim": material("HallTrim", "#241238", 0.7),
        "hall_head": material("HallHead", "#07030e", 1.0),
        "seat": material("HallSeat", "#3a0d24", 0.9),
        "curtain": material("HallCurtain", "#8a1636", 0.85),
        "curtain_dark": material("HallCurtainDark", "#5a0c28", 0.9),
        "film_screen": material("ScreenHall", "#d8f6ff", 0.5, 0.0, "#d8f6ff", 2.0),
        "screen": material("HallScreen", "#d8f6ff", 0.5, 0.0, "#d8f6ff", 5.0),
        "clock": material("ClockBody", "#120a14", 0.5),
        "paper": material("Paper", "#d9cfe8", 0.9),
        "wire": material("InkWire", "#0c0714", 0.8),
        # Погасшие лампочки: горят они ореолами, которые рисует игра, иначе мигание не заметно.
        "bulb_pink": material("BulbPink", "#8a1f52", 0.3, 0.0, "#ff2e88", 0.10),
        "bulb_yellow": material("BulbYellow", "#8a7426", 0.3, 0.0, "#ffd84a", 0.10),
        "bulb_cyan": material("BulbCyan", "#0f6d76", 0.3, 0.0, "#00d8e8", 0.10),
        "red": material("CupRed", "#c81e48", 0.6),
        "cream": material("CupCream", "#f2e6d0", 0.6),
        "teal": material("ThermosTeal", "#0e8f9c", 0.45),
        "corn": material("Popcorn", "#ffe08a", 0.9),
        "corn_pale": material("PopcornPale", "#fff3cf", 0.9),
        "card": material("CardboardBox", "#b98350", 0.9),
        "card_in": material("CardboardIn", "#d8a56c", 0.9),
        "crust": material("PizzaCrust", "#c9772e", 0.9),
        "cheese": material("PizzaCheese", "#ffc63f", 0.7),
        "salami": material("PizzaSalami", "#b8202f", 0.7),
        "leaf": material("CactusGreen", "#2f9c5a", 0.8),
        "tape": material("TapeShell", "#17101f", 0.5),
        "kraft": material("TapeKraft", "#e9d9a4", 0.9),
    }

    # --- Пол и стены уходят за края кадра: сцена занимает весь экран телефона ---
    # Комната открыта к камере: пол тянется вперёд и вправо до x = 7 и y = -7, стены высотой 7 м.
    # В левой стене окошко в зал.
    kit.shell(b, mats, port=(WINDOW_Y, WINDOW_Z, WINDOW_W, WINDOW_H))
    b.box("Rug", (2.8, 2.0, 0.02), (-1.0, -0.6, 0.07), mats["rug"], bevel=0.0)
    b.box("RugInner", (2.4, 1.6, 0.02), (-1.0, -0.6, 0.075), mats["rug_in"], bevel=0.0)
    for i in range(9):
        b.box("BattenBack%d" % i, (0.06, 0.05, 3.2), (-2.2 + i * 1.15, 2.98, 2.95), mats["batten"], bevel=0.0)
    for i in range(9):
        y = 2.2 - i * 1.15
        if abs(y - WINDOW_Y) < WINDOW_W / 2 + 0.15:
            continue  # окно
        b.box("BattenLeft%d" % i, (0.05, 0.06, 3.2), (-2.88, y, 2.95), mats["batten"], bevel=0.0)
    # Вентиляционная решётка и трубы под потолком: верх кадра не пустой.
    b.box("Duct", (0.5, 10.4, 0.5), (-2.6, -1.9, 5.6), mats["metal_dark"], bevel=0.04)
    b.box("DuctBack", (10.4, 0.5, 0.5), (2.05, 2.7, 5.6), mats["metal_dark"], bevel=0.04)
    for i in range(6):
        b.box("DuctRing%d" % i, (0.56, 0.08, 0.56), (-2.6, 1.8 - i * 1.6, 5.6), mats["metal"], bevel=0.01)
        b.box("DuctRingBack%d" % i, (0.08, 0.56, 0.56), (-1.2 + i * 1.6, 2.7, 5.6), mats["metal"], bevel=0.01)
    # Окно: толстая рама со скруглёнными углами, подоконник, на который удобно ставить попкорн.
    y0, y1 = WINDOW_Y - WINDOW_W / 2, WINDOW_Y + WINDOW_W / 2
    z0, z1 = WINDOW_Z - WINDOW_H / 2, WINDOW_Z + WINDOW_H / 2
    for name, size, loc in (
        ("PortFrameTop", (0.42, WINDOW_W + 0.24, 0.12), (-2.9, WINDOW_Y, z1 + 0.05)),
        ("PortFrameBottom", (0.62, WINDOW_W + 0.32, 0.10), (-2.80, WINDOW_Y, z0 - 0.04)),
        ("PortFrameA", (0.42, 0.12, WINDOW_H), (-2.9, y0 - 0.05, WINDOW_Z)),
        ("PortFrameB", (0.42, 0.12, WINDOW_H), (-2.9, y1 + 0.05, WINDOW_Z)),
    ):
        b.box(name, size, loc, mats["metal_dark"], bevel=0.03)
    for y in (y0 + 0.05, y1 - 0.05):
        for z in (z0 + 0.05, z1 - 0.05):
            b.cylinder("PortBolt", 0.035, 0.06, (-2.67, y + (0.1 if y > WINDOW_Y else -0.1), z), mats["metal_light"], axis="X")
    # Зал: экран стоит ровно за окном по линии взгляда камеры, вокруг занавес, внизу затылки зрителей.
    far = 2.2
    sx, sy, sz = -3.0 - far, WINDOW_Y + far, WINDOW_Z - 0.88 * far
    b.box("HallWall", (0.1, 14.0, 12.0), (sx - 0.35, sy, sz), mats["hall"], bevel=0.0)
    b.box("HallScreenFrame", (0.08, 2.16, 1.50), (sx - 0.05, sy, sz + 0.10), mats["hall_trim"], bevel=0.02)
    b.box("HallFilm", (0.02, 2.00, 1.334), (sx + 0.02, sy, sz + 0.10), mats["film_screen"], bevel=0.0)
    for side in (-1, 1):
        for i in range(9):
            y = sy + side * (1.16 + i * 0.17)
            b.cylinder("Curtain", 0.10, 2.9, (sx + 0.10 - 0.05 * (i % 2), y, sz + 0.2), mats["curtain" if i % 2 else "curtain_dark"], segments=14)
    b.box("CurtainTop", (0.24, 6.2, 0.42), (sx + 0.14, sy, sz + 1.20), mats["curtain_dark"], bevel=0.08)
    for i in range(15):
        b.sphere("CurtainScallop", 0.17, (sx + 0.24, sy - 2.45 + i * 0.35, sz + 1.02), mats["curtain"], scale=(0.5, 1.0, 0.9))
    for row, (back, low) in enumerate(((1.45, 0.86), (0.75, 0.90))):
        rx, ry, rz = -3.0 - back, WINDOW_Y + back, WINDOW_Z - 0.88 * back - low
        for i in range(9):
            y = ry - 1.9 + i * 0.46 + row * 0.21
            b.box("HallSeat", (0.16, 0.38, 0.62), (rx, y, rz - 0.18), mats["seat"], bevel=0.07)
            if (i * 5 + row * 3) % 4 != 0:  # зал полупустой: сеанс ночной
                b.sphere("HallHead", 0.125, (rx + 0.02, y, rz + 0.24), mats["hall_head"], scale=(0.95, 0.9, 1.1))
    b.empty("PortWindow", (-3.05, WINDOW_Y + 0.35, WINDOW_Z + 0.05))
    b.empty("HallLight", (-2.2, WINDOW_Y, WINDOW_Z))

    # --- Проектор ---
    proj = b.empty("Projector", (-0.10, 1.20, 0.0))
    b.box("ProjBase", (1.8, 1.25, 0.14), (0, 0, 0.07), mats["metal_dark"], proj, bevel=0.03)
    b.box("ProjColumn", (0.7, 0.7, 1.35), (0.05, 0.05, 0.8), mats["metal"], proj, bevel=0.05)
    b.box("ProjBody", (1.5, 0.92, 1.0), (0.0, 0.0, 1.95), mats["metal"], proj, bevel=0.08)
    b.box("ProjDoor", (1.2, 0.05, 0.74), (-0.05, -0.47, 1.95), mats["metal_dark"], proj, bevel=0.02)
    for i, (x, z) in enumerate(((-0.42, 2.14), (0.3, 2.14), (-0.06, 1.74))):
        b.cylinder("Sprocket%d" % i, 0.13, 0.08, (x, -0.52, z), mats["metal_light"], proj, axis="Y", bevel=0.01)
        b.cylinder("SprocketHub%d" % i, 0.05, 0.1, (x, -0.53, z), mats["metal_dark"], proj, axis="Y")
    b.cylinder("LensBarrel", 0.17, 0.62, (-1.05, 0.0, 2.02), mats["metal_dark"], proj, axis="X", bevel=0.01)
    b.cylinder("LensRing", 0.21, 0.1, (-1.38, 0.0, 2.02), mats["metal_light"], proj, axis="X", bevel=0.01)
    b.cylinder("LensGlass", 0.15, 0.02, (-1.44, 0.0, 2.02), mats["lens_glass"], proj, axis="X")
    b.empty("Lens", (-1.46, 0.0, 2.02), proj)
    house = b.box("LampHouse", (0.72, 0.82, 1.12), (1.08, 0.0, 1.98), mats["metal_dark"], proj, bevel=0.06)
    house.name = "LampHouseBody"
    b.empty("LampHouse", (1.08, -0.6, 1.98), proj)
    for i in range(5):
        b.box("Vent%d" % i, (0.5, 0.03, 0.05), (1.08, -0.415, 1.66 + i * 0.15), mats["vent"], proj, bevel=0.0)
    b.cylinder("Chimney", 0.13, 0.7, (1.08, 0.0, 2.9), mats["metal_dark"], proj, bevel=0.01)
    b.sphere("ChimneyElbow", 0.15, (1.08, 0.0, 3.25), mats["metal_dark"], proj)
    b.cylinder("ChimneyPipe", 0.13, 1.9, (1.08, 0.95, 3.25), mats["metal_dark"], proj, axis="Y", bevel=0.01)
    b.cylinder("ChimneyCollar", 0.2, 0.1, (1.08, 0.0, 2.62), mats["metal_light"], proj, bevel=0.01)
    b.cylinder("Knob", 0.07, 0.12, (1.48, -0.25, 2.2), mats["metal_light"], proj, axis="X", bevel=0.01)
    b.sphere("Indicator", 0.045, (0.58, -0.48, 2.34), mats["indicator"], proj)
    # Кронштейн подающей бобины и сама бобина.
    b.box("ReelArm", (0.12, 0.12, 0.85), (-0.12, 0.05, 2.85), mats["metal_dark"], proj, bevel=0.02)
    kit.build_reel(b, "FeedReel", (-0.12, -0.05, 3.42), 0.82, proj, mats)
    # Приёмная бобина внизу, на кронштейне колонны.
    b.box("TakeArm", (0.1, 0.5, 0.1), (-0.5, -0.4, 0.78), mats["metal_dark"], proj, bevel=0.02)
    kit.build_reel(b, "TakeReel", (-0.62, -0.62, 0.78), 0.58, proj, mats)
    # Плёнка: из верхней бобины в тракт и из тракта в нижнюю.
    for name, size, loc, rot in (
        ("FilmA", (0.012, 0.07, 0.6), (-0.82, -0.08, 2.72), 0.25),
        ("FilmB", (0.012, 0.07, 0.62), (-0.86, -0.55, 1.3), -0.2),
    ):
        strip = b.box(name, size, loc, mats["film"], proj, bevel=0.0)
        strip.rotation_euler = (0, rot, 0)

    # --- Столик у левой стены: коробки с плёнкой и лампа ---
    b.box("TableTop", (1.1, 0.95, 0.08), (-2.42, -1.35, 0.98), mats["wood"], bevel=0.02)
    for dx, dy in ((-0.65, -0.38), (0.65, -0.38), (-0.65, 0.38), (0.65, 0.38)):
        b.box("TableLeg", (0.08, 0.08, 0.94), (-2.42 + dx * 0.7, -1.35 + dy, 0.47), mats["wood_dark"], bevel=0.01)
    labels = ("pink", "cyan", "yellow")
    for i in range(3):
        z = 1.07 + i * 0.105
        b.cylinder("TableCan%d" % i, 0.34, 0.09, (-2.60 + i * 0.03, -1.45, z), mats["can"], bevel=0.01)
        b.cylinder("TableCanBand%d" % i, 0.345, 0.03, (-2.60 + i * 0.03, -1.45, z), mats[labels[i]])
    b.cylinder("LampBase", 0.15, 0.05, (-2.12, -1.18, 1.05), mats["metal_dark"], bevel=0.01)
    arm = b.cylinder("LampArm", 0.025, 0.55, (-2.17, -1.18, 1.3), mats["metal_dark"])
    arm.rotation_euler = (0, -0.35, 0)
    shade = b.cylinder("LampShade", 0.24, 0.26, (-2.29, -1.18, 1.56), mats["shade"], top=0.07)
    shade.rotation_euler = (0, 0.5, 0)
    b.sphere("Bulb", 0.07, (-2.32, -1.18, 1.5), mats["bulb"])
    b.empty("LampBulb", (-2.35, -1.18, 1.42))
    # --- Задняя стена: афиша, часы, полка с коробками ---
    b.box("PosterFrame", (1.16, 0.06, 1.90), (-1.35, 2.95, 2.95), mats["frame"], bevel=0.01)
    b.empty("PosterLight", (-1.35, 2.4, 2.95))
    b.empty("PosterText", (-1.35, 2.90, 2.95))
    b.box("Clock", (0.95, 0.08, 0.36), (1.25, 2.95, 3.85), mats["clock"], bevel=0.02)
    b.empty("ClockFace", (1.25, 2.9, 3.85))
    for z in (2.15, 2.95):
        b.box("Shelf", (1.5, 0.38, 0.05), (2.1, 2.8, z), mats["wood"], bevel=0.01)
        b.box("ShelfBracket", (0.05, 0.3, 0.2), (1.45, 2.85, z - 0.12), mats["wood_dark"], bevel=0.0)
        b.box("ShelfBracket", (0.05, 0.3, 0.2), (2.75, 2.85, z - 0.12), mats["wood_dark"], bevel=0.0)
    for i in range(4):
        can = b.cylinder("ShelfCan%d" % i, 0.27, 0.08, (1.55 + i * 0.12, 2.78, 2.45), mats["can"], axis="Y", bevel=0.01)
        can.rotation_euler = (math.pi / 2, 0, 0.12 * i)
        b.cylinder("ShelfCanBand%d" % i, 0.275, 0.025, (1.55 + i * 0.12, 2.78, 2.45), mats[labels[i % 3]], axis="Y")
    for i in range(3):
        b.box("ShelfBox%d" % i, (0.34, 0.3, 0.28 - i * 0.04), (1.6 + i * 0.4, 2.8, 3.12 - i * 0.02), mats["paper"], bevel=0.01)
    # Стопка коробок с плёнкой в углу на полу.
    for i in range(5):
        b.cylinder("FloorCan%d" % i, 0.36, 0.1, (-2.35 + (i % 2) * 0.04, 2.35, 0.11 + i * 0.105), mats["can"], bevel=0.01)
        b.cylinder("FloorCanBand%d" % i, 0.365, 0.03, (-2.35 + (i % 2) * 0.04, 2.35, 0.11 + i * 0.105), mats[labels[i % 3]])
    b.cylinder("Bin", 0.24, 0.55, (2.45, 1.9, 0.33), mats["metal_dark"], top=0.27, bevel=0.01)

    # Тележка с бобинами справа от проектора: следующая часть фильма ждёт своей очереди.
    cart = b.empty("Cart", (1.75, 0.10, 0.0))
    b.box("CartTop", (1.1, 0.7, 0.06), (0, 0, 0.95), mats["metal"], cart, bevel=0.015)
    b.box("CartShelf", (1.1, 0.7, 0.05), (0, 0, 0.35), mats["metal"], cart, bevel=0.015)
    for dx, dy in ((-0.5, -0.3), (0.5, -0.3), (-0.5, 0.3), (0.5, 0.3)):
        b.box("CartPost", (0.05, 0.05, 0.9), (dx, dy, 0.6), mats["metal_dark"], cart, bevel=0.0)
        b.sphere("CartWheel", 0.07, (dx, dy, 0.08), mats["metal_dark"], cart)
    for i in range(2):
        r = b.empty("CartReel%d" % i, (-0.25 + i * 0.5, 0.0, 1.38), cart)
        b.cylinder("CartReelFilm%d" % i, 0.32, 0.12, (0, 0, 0), mats["film"], r, axis="Y")
        b.cylinder("CartReelFlange%d" % i, 0.4, 0.02, (0, -0.07, 0), mats["reel"], r, axis="Y", bevel=0.005)
        b.cylinder("CartReelHub%d" % i, 0.07, 0.2, (0, 0, 0), mats["metal_dark"], r, axis="Y")
    for i in range(3):
        b.cylinder("CartCan%d" % i, 0.3, 0.08, (0.0, 0.0, 0.43 + i * 0.09), mats["can"], cart, bevel=0.008)
        b.cylinder("CartCanBand%d" % i, 0.305, 0.025, (0.0, 0.0, 0.43 + i * 0.09), mats[labels[i % 3]], cart)
    # Электрощиток на задней стене: тумблеры и огоньки.
    b.box("Panel", (0.7, 0.12, 0.9), (2.35, 2.92, 2.0), mats["metal_dark"], bevel=0.02)
    for i in range(3):
        b.box("PanelSwitch%d" % i, (0.08, 0.06, 0.18), (2.15 + i * 0.2, 2.84, 2.1), mats["metal_light"], bevel=0.01)
        b.sphere("PanelLamp%d" % i, 0.035, (2.15 + i * 0.2, 2.85, 1.78), mats[("indicator", "cyan", "yellow")[i]])

    lived_in(b, mats)
    b.finish()
    return scene


def lived_in(b, mats):
    """Следы ночных смен: гирлянда, афиши на скотче, еда на подоконнике и на полу, распущенная плёнка."""
    rnd = random.Random(7)
    # --- Гирлянда над окном и до афиши: провод провисает между гвоздями. Лампочки зажигает booth_3d.gd (Garland_…).
    nails = [(-2.66, -1.55, 3.62), (-2.66, -0.35, 3.78), (-2.66, 0.85, 3.70), (-2.66, 2.05, 3.80), (-2.72, 2.72, 3.95),
             (-2.05, 2.82, 4.12), (-0.75, 2.82, 4.16), (0.45, 2.82, 4.05), (1.6, 2.82, 4.2)]
    wire = []
    number = 0
    for a, c in zip(nails, nails[1:]):
        length = math.dist(a, c)
        sag = 0.20 * length
        steps = 10
        for i in range(steps + (c is nails[-1])):
            k = i / steps
            wire.append([a[j] + (c[j] - a[j]) * k - (sag * 4 * k * (1 - k) if j == 2 else 0) for j in range(3)])
        bulbs = max(1, round(length / 0.30))
        for i in range(bulbs):
            k = (i + 0.5) / bulbs
            x, y, z = (a[j] + (c[j] - a[j]) * k - (sag * 4 * k * (1 - k) if j == 2 else 0) for j in range(3))
            b.cylinder("Socket", 0.022, 0.05, (x, y, z - 0.03), mats["wire"], segments=10)
            b.sphere("GlassBulb", 0.045, (x, y, z - 0.085), mats[("bulb_pink", "bulb_yellow", "bulb_cyan")[number % 3]], scale=(1, 1, 1.35))
            b.empty("Garland_%d" % number, (x + 0.03, y - 0.03, z - 0.085))
            number += 1
    b.ribbon("Wire", wire, (0, 0, 0.011), mats["wire"])
    for nail in nails:
        b.sphere("Nail", 0.028, nail, mats["metal_light"])

    # --- Афиши на скотче: сами листы кладёт booth_3d.gd (Pinned_<жанр>), здесь места и полоски скотча ---
    for film, x, y, z, w, h, turn in (
        ("horror", -2.88, 2.56, 2.42, 0.60, 0.90, 0.05),
        ("action", -2.82, 0.42, 0.70, 0.56, 0.84, -0.07),
        ("cyber", -2.82, 1.98, 0.68, 0.56, 0.84, 0.06),
    ):
        spot = b.empty("Pinned_%s" % film, (x, y, z))
        spot.rotation_euler = (turn, 0, 0)
        for dy in (-1, 1):
            corner = b.box("Tape", (0.012, 0.17, 0.05), (0.01, dy * w * 0.46, h * 0.48), mats["kraft"], spot, bevel=0.0)
            corner.rotation_euler = (dy * 0.75, 0, 0)

    # --- Подоконник: термос с кружкой, стакан, кассеты, кактус в банке из-под плёнки ---
    top = WINDOW_Z - WINDOW_H / 2 + 0.01
    x = -2.62
    b.cylinder("Thermos", 0.085, 0.34, (x, 1.72, top + 0.17), mats["teal"], bevel=0.012)
    b.cylinder("ThermosBand", 0.088, 0.05, (x, 1.72, top + 0.12), mats["cream"])
    b.cylinder("ThermosNeck", 0.062, 0.05, (x, 1.72, top + 0.36), mats["metal_light"])
    b.cylinder("ThermosCork", 0.05, 0.05, (x, 1.72, top + 0.40), mats["red"], bevel=0.01)
    b.cylinder("ThermosCup", 0.075, 0.10, (x + 0.03, 1.46, top + 0.05), mats["red"], top=0.085, bevel=0.01)
    b.cylinder("Tea", 0.068, 0.01, (x + 0.03, 1.46, top + 0.10), mats["wood_dark"])
    b.torus("ThermosHandle", 0.045, 0.012, (x + 0.12, 1.42, top + 0.055), mats["red"], axis="Y", segments=18, sides=6)
    b.striped_cylinder("SodaCup", 0.075, 0.24, (x, 0.98, top + 0.12), (mats["red"], mats["cream"]), top=0.10)
    b.cylinder("SodaLid", 0.108, 0.025, (x, 0.98, top + 0.25), mats["cream"], bevel=0.008)
    straw = b.cylinder("Straw", 0.012, 0.22, (x + 0.02, 1.0, top + 0.35), mats["cyan"], segments=10)
    straw.rotation_euler = (0.25, 0.15, 0)
    for i, (label, turn) in enumerate((("pink", 0.1), ("yellow", -0.15), ("cyan", 0.32))):
        tape = b.empty("TapeStack%d" % i, (x, 0.42, top + 0.032 + i * 0.062))
        tape.rotation_euler = (0, 0, turn)
        b.box("Cassette", (0.24, 0.40, 0.055), (0, 0, 0), mats["tape"], tape, bevel=0.008)
        b.box("CassetteLabel", (0.012, 0.32, 0.032), (0.117, 0, 0), mats[label], tape, bevel=0.0)
        b.box("CassetteTop", (0.13, 0.24, 0.006), (0, 0, 0.028), mats["kraft"], tape, bevel=0.0)
    b.cylinder("CactusCan", 0.095, 0.13, (x, -0.12, top + 0.065), mats["can"], bevel=0.008)
    b.cylinder("CactusBand", 0.097, 0.04, (x, -0.12, top + 0.065), mats["pink"])
    b.sphere("Cactus", 0.085, (x, -0.12, top + 0.22), mats["leaf"], scale=(1, 1, 1.35))
    b.sphere("CactusArm", 0.045, (x + 0.02, -0.03, top + 0.27), mats["leaf"], scale=(1, 1, 1.4))
    b.sphere("CactusFlower", 0.03, (x + 0.01, -0.12, top + 0.345), mats["pink"])

    # --- Пол у проектора: коробка с пиццей, банка, стаканчики ---
    pizza = b.empty("PizzaBox", (0.50, -0.10, 0.06))
    pizza.rotation_euler = (0, 0, 0.35)
    b.box("PizzaBase", (0.66, 0.66, 0.05), (0, 0, 0.03), mats["card"], pizza, bevel=0.006)
    b.box("PizzaInside", (0.60, 0.60, 0.012), (0, 0, 0.055), mats["card_in"], pizza, bevel=0.0)
    lid = b.box("PizzaLid", (0.66, 0.02, 0.62), (0, 0.42, 0.32), mats["card"], pizza, bevel=0.004)
    lid.rotation_euler = (-0.36, 0, 0)
    for i, turn in enumerate((0.3, 1.1, 2.9)):  # три последних куска
        piece = b.empty("Slice%d" % i, (0.03, 0.0, 0.068), pizza)
        piece.rotation_euler = (0, 0, turn)
        slice_of(b, piece, mats)
    can = b.empty("SodaCan", (0.02, -0.52, 0.125))
    can.rotation_euler = (0, math.pi / 2, 0.75)
    b.cylinder("SodaCanBody", 0.062, 0.2, (0, 0, 0), mats["red"], can, bevel=0.014, segments=20)
    b.cylinder("SodaCanBand", 0.064, 0.06, (0, 0, 0.01), mats["cream"], can, segments=20)
    b.cylinder("SodaCanEnd", 0.05, 0.206, (0, 0, 0), mats["metal_light"], can, segments=20)
    fallen = b.striped_cylinder("FallenCup", 0.07, 0.22, (-0.05, 0.42, 0.15), (mats["red"], mats["cream"]), top=0.095)
    fallen.rotation_euler = (0.2, math.pi / 2, 0.5)
    corn = []
    for spot, spread, amount in (((-0.18, 0.28), 0.16, 14), ((-0.55, -0.55), 0.55, 26), ((-0.9, -1.5), 0.7, 22)):
        for _ in range(amount):
            px, py = rnd.gauss(spot[0], spread * 0.6), rnd.gauss(spot[1], spread * 0.6)
            size = rnd.uniform(0.018, 0.032)
            tone = rnd.randrange(2)
            corn.append(((px, py, 0.085 + size * 0.5), size, tone))
            corn.append(((px + size, py + size * 0.5, 0.085 + size), size * 0.8, 1 - tone))
    b.blobs("Crumbs", corn, (mats["corn"], mats["corn_pale"]))

    # --- Плёнка сползла с приёмной бобины и лежит кольцами; ниже — открытая банка и кассеты (видны на высоких экранах).
    loose_film(b, mats)
    b.cylinder("OpenCan", 0.36, 0.09, (0.50, -1.45, 0.12), mats["can"], bevel=0.01)
    b.cylinder("OpenCanBand", 0.365, 0.03, (0.50, -1.45, 0.12), mats["yellow"])
    b.cylinder("OpenCanFilm", 0.29, 0.03, (0.50, -1.45, 0.17), mats["film"])
    b.cylinder("OpenCanHub", 0.08, 0.05, (0.50, -1.45, 0.18), mats["metal_light"])
    lid = b.cylinder("CanLid", 0.37, 0.03, (0.90, -1.14, 0.22), mats["can"], bevel=0.008)
    lid.rotation_euler = (0.5, 0.25, 0)
    for i, (px, py, turn, label) in enumerate(((-0.25, -1.75, 0.5, "cyan"), (0.05, -1.95, -0.4, "pink"), (-0.1, -1.8, 1.2, "yellow"))):
        tape = b.empty("FloorTape%d" % i, (px, py, 0.095 + (0.058 if i == 2 else 0)))
        tape.rotation_euler = (0, 0, turn)
        b.box("Cassette", (0.24, 0.40, 0.055), (0, 0, 0), mats["tape"], tape, bevel=0.008)
        b.box("CassetteLabel", (0.14, 0.26, 0.006), (0, 0, 0.028), mats[label], tape, bevel=0.0)


def loose_film(b, mats):
    """Лента, сползшая с приёмной бобины: спуск на пол и две петли. Кадры на ней — светлые окошки."""
    marks = [(-0.62, 0.52, 0.30), (-0.42, 0.40, 0.14), (-0.20, 0.20, 0.085), (-0.12, -0.08, 0.085), (-0.34, -0.22, 0.09),
             (-0.52, -0.02, 0.095), (-0.36, 0.20, 0.105), (-0.08, 0.12, 0.115), (0.06, -0.16, 0.10), (-0.06, -0.42, 0.09),
             (0.12, -0.68, 0.085), (0.42, -0.74, 0.085), (0.60, -0.92, 0.09), (0.46, -1.10, 0.10)]
    path = [mathutils.Vector(p) for p in marks]
    smooth = []
    for i in range(1, len(path) - 2):  # сплайн Катмулла — Рома через отметки
        p0, p1, p2, p3 = path[i - 1 : i + 3]
        for step in range(12):
            t = step / 12
            smooth.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t**3))
    for name, half, lift, mat in (("LooseFilm", 0.062, 0.0, "film"), ("LooseEdgeA", 0.006, 0.006, "cream"), ("LooseEdgeB", 0.006, 0.006, "cream")):
        shift = {"LooseFilm": 0.0, "LooseEdgeA": 0.048, "LooseEdgeB": -0.048}[name]
        rows = []
        for i, point in enumerate(smooth):
            way = (smooth[min(i + 1, len(smooth) - 1)] - smooth[max(i - 1, 0)]).normalized()
            side = mathutils.Vector((-way.y, way.x, 0)).normalized()
            rows.append((point + side * (shift - half) + mathutils.Vector((0, 0, lift)), point + side * (shift + half) + mathutils.Vector((0, 0, lift))))
        b.strip(name, rows, mats[mat], dashed=name != "LooseFilm")
    windows = []
    for i in range(2, len(smooth) - 3, 4):
        way = (smooth[i + 1] - smooth[i - 1]).normalized()
        windows.append(((0.07, 0.062, 0.004), smooth[i] + mathutils.Vector((0, 0, 0.007)), (i // 4) % 3, math.atan2(way.y, way.x)))
    b.merged("LooseFrames", windows, (mats["shade"], mats["wood"], mats["reel"]))


def slice_of(b, parent, mats):
    """Кусок пиццы: корочка, сыр, три кружка колбасы."""
    for name, mat, z, inset in (("Dough", "crust", 0.0, 0.0), ("Cheese", "cheese", 0.014, 0.03)):
        points = [(0.02 + inset * 0.6, 0.0)]
        for i in range(6):
            a = -0.36 + 0.72 * i / 5
            points.append(((0.27 - inset) * math.cos(a), (0.27 - inset) * math.sin(a)))
        b.prism("Pizza" + name, points, 0.02, (0, 0, z), mats[mat], parent)
    for px, py in ((0.12, 0.01), (0.19, -0.035), (0.195, 0.045)):
        b.cylinder("Salami", 0.022, 0.01, (px, py, 0.028), mats["salami"], parent, segments=12)


kit.export(build(), os.path.join("assets", "menu", "booth.glb"))
