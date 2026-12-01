"""Диорама проекционной для стартового экрана меню ECHO.

Запуск в Blender (5.x): exec(open(r"<repo>/tools/blender/menu_booth.py", encoding="utf-8").read())
Строит сцену ECHO_Booth и сохраняет assets/menu/booth.glb рядом с этим репозиторием.

Оси Blender: Z вверх. Комната 6x6 м, видимые стены — левая (x = -3) и задняя (y = +3); камера в Godot
смотрит из угла (+x, -y). Узлы, которые Godot двигает или подсвечивает, названы явно: FeedReel, TakeReel,
Lens, PortWindow, LampBulb, LampHouse, Indicator, ClockFace, PosterLight, HallLight.
"""

import importlib
import math
import os
import sys

_HERE = os.path.dirname(globals().get("__file__", "") or "")
if not os.path.isfile(os.path.join(_HERE, "kit.py")):
    _HERE = r"C:\Users\Admin\Desktop\echo\tools\blender"
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import kit  # noqa: E402

importlib.reload(kit)  # в живом Blender модуль остаётся в памяти между запусками
material = kit.material

SCENE_NAME = "ECHO_Booth"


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
        "poster": material("Poster", "#a0206a", 0.7, 0.0, "#c22a7a", 1.4),
        "sun": material("PosterSun", "#ffe94a", 0.5, 0.0, "#ffe94a", 3.0),
        "frame": material("Frame", "#140a1a", 0.6),
        "hall": material("HallDark", "#050309", 1.0),
        "screen": material("HallScreen", "#d8f6ff", 0.5, 0.0, "#d8f6ff", 5.0),
        "clock": material("ClockBody", "#120a14", 0.5),
        "paper": material("Paper", "#d9cfe8", 0.9),
    }

    # --- Пол и стены уходят за края кадра: сцена занимает весь экран телефона ---
    # Комната открыта к камере: пол тянется вперёд и вправо до x = 7 и y = -7, стены высотой 7 м.
    # В левой стене окошко в зал.
    kit.shell(b, mats, port=(-0.25, 2.45, 1.3, 0.95))
    b.box("Rug", (2.8, 2.0, 0.02), (0.5, -1.0, 0.07), mats["rug"], bevel=0.0)
    b.box("RugInner", (2.4, 1.6, 0.02), (0.5, -1.0, 0.075), mats["rug_in"], bevel=0.0)
    for i in range(9):
        b.box("BattenBack%d" % i, (0.06, 0.05, 3.2), (-2.2 + i * 1.15, 2.98, 2.95), mats["batten"], bevel=0.0)
    for i in range(9):
        y = 2.2 - i * 1.15
        if abs(y + 0.25) < 0.8:
            continue  # окошко
        b.box("BattenLeft%d" % i, (0.05, 0.06, 3.2), (-2.88, y, 2.95), mats["batten"], bevel=0.0)
    # Вентиляционная решётка и трубы под потолком: верх кадра не пустой.
    b.box("Duct", (0.5, 10.4, 0.5), (-2.6, -1.9, 5.6), mats["metal_dark"], bevel=0.04)
    b.box("DuctBack", (10.4, 0.5, 0.5), (2.05, 2.7, 5.6), mats["metal_dark"], bevel=0.04)
    for i in range(6):
        b.box("DuctRing%d" % i, (0.56, 0.08, 0.56), (-2.6, 1.8 - i * 1.6, 5.6), mats["metal"], bevel=0.01)
        b.box("DuctRingBack%d" % i, (0.08, 0.56, 0.56), (-1.2 + i * 1.6, 2.7, 5.6), mats["metal"], bevel=0.01)
    # Рамка окошка и зал за ним: темнота, далёкий светящийся экран, головы последнего ряда.
    for name, size, loc in (
        ("PortFrameTop", (0.4, 1.46, 0.08), (-2.9, -0.25, 2.96)),
        ("PortFrameBottom", (0.44, 1.46, 0.1), (-2.88, -0.25, 1.94)),
        ("PortFrameA", (0.4, 0.08, 1.04), (-2.9, -0.94, 2.45)),
        ("PortFrameB", (0.4, 0.08, 1.04), (-2.9, 0.44, 2.45)),
    ):
        b.box(name, size, loc, mats["metal_dark"], bevel=0.01)
    b.box("Hall", (0.1, 2.4, 1.8), (-3.9, -0.25, 2.45), mats["hall"], bevel=0.0)
    b.box("HallScreen", (0.02, 0.9, 0.5), (-3.84, -0.25, 2.6), mats["screen"], bevel=0.0)
    for i in range(4):
        b.sphere("HallHead%d" % i, 0.11, (-3.5, -0.75 + i * 0.33, 2.05), mats["hall"])
    b.empty("PortWindow", (-3.2, -0.25, 2.5))
    b.empty("HallLight", (-3.6, -0.25, 2.5))

    # --- Проектор ---
    proj = b.empty("Projector", (0.55, -0.25, 0.0))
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
    b.cylinder("Chimney", 0.15, 4.5, (1.08, 0.0, 4.8), mats["metal_dark"], proj, bevel=0.01)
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
    b.box("TableTop", (1.5, 0.95, 0.08), (-2.0, -1.75, 0.98), mats["wood"], bevel=0.02)
    for dx, dy in ((-0.65, -0.38), (0.65, -0.38), (-0.65, 0.38), (0.65, 0.38)):
        b.box("TableLeg", (0.08, 0.08, 0.94), (-2.0 + dx, -1.75 + dy, 0.47), mats["wood_dark"], bevel=0.01)
    labels = ("pink", "cyan", "yellow")
    for i in range(3):
        z = 1.07 + i * 0.105
        b.cylinder("TableCan%d" % i, 0.34, 0.09, (-2.25 + i * 0.03, -1.75, z), mats["can"], bevel=0.01)
        b.cylinder("TableCanBand%d" % i, 0.345, 0.03, (-2.25 + i * 0.03, -1.75, z), mats[labels[i]])
    b.cylinder("LampBase", 0.15, 0.05, (-1.55, -1.55, 1.05), mats["metal_dark"], bevel=0.01)
    arm = b.cylinder("LampArm", 0.025, 0.55, (-1.6, -1.55, 1.3), mats["metal_dark"])
    arm.rotation_euler = (0, -0.35, 0)
    shade = b.cylinder("LampShade", 0.24, 0.26, (-1.72, -1.55, 1.56), mats["shade"], top=0.07)
    shade.rotation_euler = (0, 0.5, 0)
    b.sphere("Bulb", 0.07, (-1.75, -1.55, 1.5), mats["bulb"])
    b.empty("LampBulb", (-1.78, -1.55, 1.42))
    # Табурет механика.
    b.cylinder("StoolSeat", 0.3, 0.07, (-1.1, -0.6, 0.66), mats["wood"], bevel=0.015)
    for i in range(3):
        a = i * 2 * math.pi / 3
        leg = b.cylinder("StoolLeg%d" % i, 0.03, 0.64, (-1.1 + math.cos(a) * 0.18, -0.6 + math.sin(a) * 0.18, 0.32), mats["wood_dark"])
        leg.rotation_euler = (math.sin(a) * 0.18, -math.cos(a) * 0.18, 0)

    # --- Задняя стена: афиша, часы, полка с коробками ---
    b.box("PosterFrame", (1.3, 0.06, 1.8), (-0.15, 2.95, 2.75), mats["frame"], bevel=0.01)
    b.box("Poster", (1.16, 0.02, 1.66), (-0.15, 2.91, 2.75), mats["poster"], bevel=0.0)
    b.cylinder("PosterSun", 0.27, 0.02, (-0.15, 2.895, 3.05), mats["sun"], axis="Y")
    b.empty("PosterLight", (-0.15, 2.4, 2.75))
    b.empty("PosterText", (-0.15, 2.88, 2.25))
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
    cart = b.empty("Cart", (2.95, -1.55, 0.0))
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

    b.finish()
    return scene


kit.export(build(), os.path.join("assets", "menu", "booth.glb"))
