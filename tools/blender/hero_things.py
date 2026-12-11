"""Вещи героев для киноплёнки на экране выбора: кассета, роликовый конёк, фуражка с фонарём, бобина.

    blender -b -P tools/blender/hero_things.py -- <папка> [герой ...] [rough]
Камера смотрит сверху вдоль +Y: X вправо, Z вверх. Вещи стоят вполоборота: видны толщина, грани и тени. Рисунок кладёт tools/art/hero_things.py.
"""

import math
import os
import sys

import mathutils

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import heroes  # noqa: E402
from covers import plate  # noqa: E402
import hero_kit  # noqa: E402
from hero_kit import CANVAS, COTTON, RUBBER, SATIN, V, curve, flat, place  # noqa: E402

FACING = -math.pi / 2  # плоские вещи собраны лицом вдоль +X: поворот к камере
heroes.VIEWS["thing"] = (0.0, 0.42, 1320, 0.50, -0.168, 0.167)
hero_kit.SHADOWS["far"] = 0.09


def scaled(frame, k):
    return frame @ mathutils.Matrix.Scale(k, 4)


def film(f, points, wide=0.021):
    """Плёнка плашмя к зрителю: тёмная лента, перфорация по краям и окошки кадров."""
    f.tube([V(p) for p in points], (wide, wide), flat("ThFilm", "#7a3420", SATIN), line=0.006, squash=0.10, up=(0, -1, 0), sides=12, per=14)
    path, _ = curve([V(p) for p in points], 40)
    walked, step, count = 0.0, 0.0105, 0
    for a, b in zip(path, path[1:]):
        walked += (b - a).length
        if walked < step:
            continue
        walked -= step
        count += 1
        way = (b - a).normalized()
        turn = -math.atan2(way.z, way.x)
        for side in (1, -1):
            at = b + V((-way.z, 0, way.x)) * wide * 0.74 * side
            f.box(place((at.x, at.y - 0.0045, at.z), pitch=turn), (0, 0, 0), (0.0056, 0.002, 0.0046), flat("White", "#ffffff", RUBBER), line=0, bevel=0)
        if count % 2 == 0:
            f.box(place((b.x, b.y - 0.0045, b.z), pitch=turn), (0, 0, 0), (0.0165, 0.002, 0.0175), flat("ThCell", "#f0a050", RUBBER), line=0, bevel=0)


def ring(f, a, x, radius, thick, material, squash=0.6, line=0.008, turns=48):
    """Обод в плоскости YZ системы a."""
    points = [a @ V((x, math.cos(2 * math.pi * k / turns) * radius, math.sin(2 * math.pi * k / turns) * radius)) for k in range(turns + 1)]
    f.tube(points, (thick, thick), material, line=line, squash=squash, up=a.to_3x3() @ V((1, 0, 0)), sides=14, per=2, caps=False)


def screw(f, a, y, z, x):
    steel, dark = flat("ThSteel", "#cfd6ff", RUBBER), flat("Dark", "#1c1236", RUBBER)
    f.disc(a, (x, y, z), 0.0068, 0.005, steel, line=0.003, sides=24)
    f.box(a, (x + 0.0028, y, z), (0.0014, 0.0092, 0.0022), dark, line=0, bevel=0, turn=(0.7, 0, 0))


def cassette(f, *_):
    """Кассета лежит вполоборота: видны толщина, винты, окошко с катушками и рельефная нижняя накладка."""
    film(f, [(0.02, 0.05, -0.085), (0.075, 0.03, -0.128), (0.140, 0.0, -0.122), (0.172, -0.01, -0.070), (0.158, 0.0, -0.015), (0.180, 0.02, 0.035), (0.235, 0.03, 0.050), (0.290, 0.03, 0.020)], 0.0175)
    film(f, [(-0.02, 0.09, 0.075), (-0.075, 0.08, 0.128), (-0.140, 0.07, 0.122), (-0.172, 0.05, 0.070), (-0.160, 0.04, 0.012), (-0.185, 0.03, -0.040), (-0.240, 0.02, -0.055), (-0.300, 0.02, -0.020)], 0.0175)
    tape(f, place((0.006, -0.02, -0.002), yaw=FACING + 0.46, pitch=-0.20, roll=0.12))


def tape(f, a):
    """Сама кассета, лицом вдоль +X системы a."""
    shell, side_, dark = flat("ThShell", "#ffc81e", RUBBER), flat("ThShellLow", "#e89a10", RUBBER), flat("Dark", "#1c1236", RUBBER)
    paper, pink, white = flat("ThPaper", "#fff6e8", COTTON), flat("LeoPlastic", "#ff2e88", RUBBER), flat("White", "#ffffff", RUBBER)
    # Корпус из двух половин со швом между ними: бок и верх видны, поэтому кассета толстая.
    f.box(a, (-0.040, 0, 0), (0.040, 0.290, 0.186), side_, line=0.009, bevel=0.011)
    f.box(a, (-0.0175, 0, 0), (0.007, 0.280, 0.176), dark, line=0, bevel=0)
    f.box(a, (0.004, 0, 0), (0.042, 0.296, 0.192), shell, line=0.009, bevel=0.012)
    f.box(a, (0.0235, 0, 0), (0.006, 0.280, 0.176), side_, line=0, bevel=0.004)
    for y in (-0.143, 0.143):  # насечка по бокам, чтобы не выскользнула
        for k in range(5):
            f.box(a, (-0.018, y * 1.012, -0.030 + k * 0.015), (0.060, 0.006, 0.006), dark, line=0, bevel=0.001)
    f.box(a, (0.0275, 0, 0.020), (0.008, 0.262, 0.112), paper, line=0.005, bevel=0.004)
    f.box(a, (0.0325, 0, 0.058), (0.005, 0.262, 0.030), pink, line=0, bevel=0.001)
    for w, z in ((0.17, 0.063), (0.11, 0.052)):
        f.box(a, (0.0355, -0.015, z), (0.002, w, 0.0045), white, line=0, bevel=0)
    # Окошко утоплено: рамка сверху, внутри тёмная глубина и катушки.
    f.box(a, (0.0335, 0, 0.004), (0.008, 0.176, 0.058), shell, line=0.004, bevel=0.003)
    f.box(a, (0.0365, 0, 0.004), (0.004, 0.160, 0.044), dark, line=0, bevel=0.001)
    for y, roll in ((-0.050, 0.028), (0.050, 0.019)):
        f.disc(a, (0.0385, y, 0.004), min(roll, 0.0215), 0.003, flat("ThCoil", "#7a3a24", SATIN), line=0, sides=40)
        f.disc(a, (0.0410, y, 0.004), 0.0145, 0.007, white, line=0.0035, sides=36)
        f.disc(a, (0.0450, y, 0.004), 0.0085, 0.003, dark, line=0, sides=28)
        for k in range(6):
            t = k * math.pi / 3 + 0.3
            f.box(a, (0.0455, y + math.cos(t) * 0.0085, 0.004 + math.sin(t) * 0.0085), (0.004, 0.0042, 0.0042), white, line=0, bevel=0, turn=(t, 0, 0))
    # Трапеция внизу с отверстиями.
    plate(f, a @ place((0.030, 0, -0.072), yaw=math.pi / 2), [(-0.092, -0.024), (0.092, -0.024), (0.080, 0.018), (-0.080, 0.018)], 0.018, shell, line=0.006)
    for y, r in ((-0.055, 0.0075), (-0.020, 0.005), (0.020, 0.005), (0.055, 0.0075)):
        f.disc(a, (0.0395, y, -0.076), r, 0.002, dark, line=0, sides=24)
    for y in (-0.138, 0.138):
        for z in (-0.084, 0.086):
            screw(f, a, y, z, 0.0265)


def skate(f, *_):
    """Ролик на четырёх колёсах срывается с места: нос вверх. Ветер и искры за ним дорисовывает tools/art/hero_things.py."""
    boot, low, trim = flat("SkBoot", "#ff2e88", SATIN), flat("SkBootLow", "#c4186e", SATIN), flat("SkTrim", "#fff4e0", COTTON)
    wheel, steel, dark = flat("SkWheel", "#ffd23a", RUBBER), flat("ThSteel", "#cfd6ff", RUBBER), flat("Dark", "#1c1236", RUBBER)
    cyan, white, plate_ = flat("SkCyan", "#00c8f0", RUBBER), flat("White", "#ffffff", RUBBER), flat("SkPlate", "#6a3fc0", RUBBER)
    a = scaled(place((0.034, 0, 0.010), pitch=-0.13, yaw=-0.55), 0.90)
    # Ботинок. Голенище полое: внутри подкладка и темнота.
    f.tube([a @ V((-0.060, 0, 0.112)), a @ V((-0.052, 0, 0.058)), a @ V((-0.042, 0, 0.0))], (0.048, 0.043, 0.047), boot, line=0.010, caps=False)
    mouth = a @ place((-0.0605, 0, 0.114), pitch=-math.pi / 2 - 0.10)
    f.disc(mouth, (-0.002, 0, 0), 0.044, 0.004, low, line=0, sides=48)
    f.disc(mouth, (0.001, 0, 0), 0.036, 0.004, dark, line=0, sides=48)
    ring(f, mouth, 0.000, 0.0445, 0.0105, trim, squash=1.0, line=0.007)
    f.tube([a @ V((-0.055, 0, -0.014)), a @ V((0.030, 0, -0.012)), a @ V((0.104, 0, -0.026))], (0.046, 0.046, 0.038), boot, squash=0.90, line=0.010)
    f.ball(a, (0.108, 0, -0.027), (0.042, 0.0415, 0.031), trim, line=0.008)
    for k in range(7):  # дырочки на носке
        f.ball(a, (0.108 + (k % 2) * 0.012, -0.022 + k * 0.0073, 0.0035 - abs(k - 3) * 0.0010 - (k % 2) * 0.0015), (0.0026, 0.0026, 0.0022), low, line=0, detail=10)
    f.loft([(a, -0.056, 0, -0.045, 0.053, 0.050, 2.4), (a, -0.056, 0, -0.002, 0.055, 0.051, 2.4), (a, -0.053, 0, 0.022, 0.050, 0.048, 2.4)], low, line=0.006)
    for k in range(8):  # строчка по заднику
        t = -1.35 + k * 0.30
        f.box(a, (-0.054 - math.cos(t) * 0.0525 * -0.2 + 0.010 + math.sin(t) * 0.040, -0.0505 + abs(math.sin(t)) * 0.004, 0.012), (0.0085, 0.003, 0.0028), trim, line=0, bevel=0)
    # Язычок, люверсы, шнурки, бант.
    f.tube([a @ V((-0.022, 0, 0.142)), a @ V((-0.010, 0, 0.085)), a @ V((0.014, 0, 0.033))], (0.024, 0.027, 0.024), trim, squash=0.42, up=(1, 0, 0.4), line=0.007)
    for i in range(5):
        x, z = 0.026 - i * 0.0085, 0.032 + i * 0.0195
        f.tube([a @ V((x - 0.018, -0.035, z - 0.005)), a @ V((x + 0.011, 0, z + 0.009)), a @ V((x - 0.018, 0.035, z - 0.005))], (0.0050, 0.0062, 0.0050), white, line=0.0035, sides=8)
        for side in (1, -1):
            f.ball(a, (x - 0.021, side * 0.0375, z - 0.006), (0.0058, 0.0058, 0.0058), steel, line=0.003, detail=16)
    knot = V((-0.002, 0, 0.122))
    for loop in (1, -1):
        f.tube([a @ knot, a @ (knot + V((0.016, loop * 0.024, 0.022))), a @ (knot + V((0.020, loop * 0.044, 0.006))), a @ (knot + V((0.008, loop * 0.024, -0.006))), a @ knot], (0.0046, 0.0056, 0.0060, 0.0056, 0.0046), white, line=0.0035, sides=8)
        f.tube([a @ knot, a @ (knot + V((0.020, loop * 0.012, -0.018))), a @ (knot + V((0.026, loop * 0.024, -0.036)))], (0.0046, 0.0050, 0.0040), white, line=0.0035, sides=8)
    f.ball(a, knot, (0.0085, 0.0095, 0.0085), white, line=0.004)
    plate(f, a @ place((-0.052, -0.0440, 0.060)), [(0.009, 0.036), (-0.023, 0.0), (-0.003, 0.0), (-0.013, -0.036), (0.023, 0.007), (0.003, 0.007)], 0.012, wheel, line=0.005)
    # Платформа и колёса: резина, цветной диск, подшипник, ось с гайкой.
    f.box(a, (0.018, 0, -0.058), (0.246, 0.082, 0.014), trim, line=0.007, bevel=0.006)
    f.box(a, (0.018, 0, -0.073), (0.238, 0.074, 0.018), plate_, line=0.007, bevel=0.006)
    for x in (-0.062, 0.090):
        f.box(a, (x, 0, -0.090), (0.042, 0.036, 0.024), steel, line=0.006, bevel=0.005)
        f.tube([a @ V((x, -0.070, -0.108)), a @ V((x, 0.070, -0.108))], (0.0075, 0.0075), steel, line=0.004)
        for side in (1, -1):
            axle = a @ place((x, side * 0.050, -0.108), yaw=side * math.pi / 2)
            f.disc(axle, (0, 0, 0), 0.0365, 0.036, wheel, line=0.008, sides=56)
            ring(f, axle, 0.0170, 0.0320, 0.0048, wheel, squash=1.0, line=0)
            ring(f, axle, 0.0185, 0.0255, 0.0014, flat("SkWheelLow", "#d98a10", RUBBER), squash=1.0, line=0)
            f.disc(axle, (0.0185, 0, 0), 0.0225, 0.004, cyan, line=0.004, sides=40)
            for k in range(5):
                q = k * 2 * math.pi / 5
                f.disc(axle, (0.0212, math.cos(q) * 0.0165, math.sin(q) * 0.0165), 0.0036, 0.002, dark, line=0, sides=16)
            f.disc(axle, (0.0225, 0, 0), 0.0110, 0.007, steel, line=0.003, sides=6)
            f.disc(axle, (0.0270, 0, 0), 0.0050, 0.006, dark, line=0, sides=16)
    f.tube([a @ V((0.128, 0, -0.068)), a @ V((0.154, 0, -0.084))], (0.012, 0.011), steel, line=0.005)
    f.ball(a, (0.166, 0, -0.092), (0.021, 0.026, 0.023), cyan, line=0.008)


def cap(f, *_):
    """Фуражка бляхой к зрителю: высокая тулья с заломом, околыш, витой шнур, лаковый козырёк. Рядом фонарь светит в угол;
    сам луч дорисовывает tools/art/hero_things.py."""
    blue, blue_low, band = flat("GuBlue", "#3f7cf4", COTTON), flat("GuBlueLow", "#2f62d8", COTTON), flat("GuBand", "#1c2c74", SATIN)
    gold, steel, dark, white = flat("GuGold", "#ffc81e", RUBBER), flat("GuSteel", "#b4c0fa", RUBBER), flat("Dark", "#1c1236", RUBBER), flat("White", "#ffffff", RUBBER)
    gold_low, visor = flat("GuGoldLow", "#d98a10", RUBBER), flat("GuVisor", "#2a1c52", RUBBER)
    c = scaled(place((-0.050, 0.03, 0.000), roll=0.13, pitch=-0.50, yaw=FACING + 0.40), 0.98)
    # Тулья: спереди выше, чем сзади, верх чуть вогнут, по краю кант.
    f.loft([(c, 0, 0, 0.000, 0.084, 0.084), (c, 0, 0, 0.034, 0.086, 0.086), (c @ place((0, 0, 0), pitch=-0.10), 0.004, 0, 0.056, 0.100, 0.106), (c @ place((0, 0, 0), pitch=-0.18), 0.008, 0, 0.080, 0.122, 0.130)], blue_low, line=0.010, sides=80)
    top = c @ place((0, 0, 0), pitch=-0.19)
    f.loft([(top, 0.008, 0, 0.078, 0.124, 0.132), (top, 0.009, 0, 0.088, 0.125, 0.133), (top, 0.006, 0, 0.098, 0.108, 0.114), (top, 0.004, 0, 0.099, 0.070, 0.074), (top, 0.002, 0, 0.095, 0.020, 0.020)], blue, line=0.009, sides=80)
    ring(f, top @ place((0.008, 0, 0.080), pitch=-math.pi / 2), 0, 0.1275, 0.0048, gold, squash=1.0, line=0.004, turns=72)
    for y, lean in ((-0.062, 0.3), (-0.030, 0.1), (0.034, -0.1), (0.066, -0.3)):  # складки ткани под кантом
        f.crease([c @ V((0.094 - abs(y) * 0.35, y * 0.86, 0.040)), c @ V((0.108 - abs(y) * 0.4, y, 0.058)), c @ V((0.120 - abs(y) * 0.45, y * 1.10 + lean * 0.01, 0.076))], 0.0032)
    # Околыш с двумя кантами.
    f.loft([(c, 0, 0, -0.004, 0.0880, 0.0880), (c, 0, 0, 0.032, 0.0900, 0.0900)], band, line=0.007, sides=72)
    for z in (0.000, 0.0285):
        ring(f, c @ place((0, 0, z), pitch=-math.pi / 2), 0, 0.0902, 0.0028, gold, squash=1.0, line=0, turns=64)
    # Козырёк: лак, по краю светлая кромка.
    f.loft([(c, 0.066, 0, -0.034, 0.072, 0.080, 2.2), (c, 0.062, 0, -0.026, 0.082, 0.088, 2.2), (c, 0.040, 0, -0.003, 0.064, 0.087, 2.2)], visor, line=0.009, sides=72)
    f.tube([c @ V((0.064 + math.cos(a) * 0.080, math.sin(a) * 0.087, -0.0265)) for a in [-1.35 + 2.7 * k / 12 for k in range(13)]], (0.0030,) * 13, gold_low, line=0, sides=8, per=3)
    # Витой шнур над козырьком и пуговицы.
    for shift in (0, 1):
        cord = []
        for k in range(29):
            a = -1.28 + 2.56 * k / 28
            twist = k * 1.35 + shift * math.pi
            cord.append(c @ V((math.cos(a) * (0.0955 + 0.003 * math.cos(twist)), math.sin(a) * (0.0945 + 0.003 * math.cos(twist)), 0.0075 + 0.003 * math.sin(twist))))
        f.tube(cord, (0.0040, 0.0040), gold if shift else gold_low, line=0.0025, sides=8, per=2)
    for side in (1, -1):
        f.ball(c, (0.030, side * 0.090, 0.0095), (0.0095, 0.0095, 0.0095), gold, line=0.004)
    # Бляха: щит на лучистой звезде.
    b = c @ place((0.112, 0, 0.049), pitch=-0.40)
    rays = [(math.cos(math.pi / 2 + k * math.pi / 8) * (0.038 if k % 2 == 0 else 0.026), math.sin(math.pi / 2 + k * math.pi / 8) * (0.038 if k % 2 == 0 else 0.026)) for k in range(16)]
    plate(f, b @ place((0, 0, 0), yaw=math.pi / 2), rays, 0.010, gold, line=0.007)
    shield = [(-0.017, 0.019), (0.0, 0.023), (0.017, 0.019), (0.018, -0.002), (0.010, -0.016), (0.0, -0.024), (-0.010, -0.016), (-0.018, -0.002)]
    plate(f, b @ place((0.007, 0, 0), yaw=math.pi / 2), shield, 0.010, steel, line=0.004)
    star = [(math.cos(math.pi / 2 + k * math.pi / 5) * (0.0125 if k % 2 == 0 else 0.0055), math.sin(math.pi / 2 + k * math.pi / 5) * (0.0125 if k % 2 == 0 else 0.0055)) for k in range(10)]
    plate(f, b @ place((0.0135, 0, 0.001), yaw=math.pi / 2), star, 0.006, gold, line=0.0025)
    # Фонарь: рукоять с насечкой, кнопка, раструб, стекло.
    L = scaled(place((0.022, -0.10, -0.066), yaw=-0.46, pitch=-0.32), 0.92)
    f.tube([L @ V((-0.150, 0, 0)), L @ V((0.026, 0, 0))], (0.0235, 0.0235), dark, line=0.009)
    f.disc(L, (-0.158, 0, 0), 0.0255, 0.018, steel, line=0.006)
    ring(f, L, -0.146, 0.0250, 0.0040, gold, squash=1.0, line=0.003, turns=36)
    for k in range(9):
        ring(f, L, -0.130 + k * 0.0115, 0.0242, 0.0040, visor, squash=1.0, line=0, turns=32)
    ring(f, L, -0.018, 0.0255, 0.0052, gold, squash=1.0, line=0.003, turns=36)
    f.tube([L @ V((-0.004, 0, 0)), L @ V((0.022, 0, 0)), L @ V((0.040, 0, 0)), L @ V((0.078, 0, 0))], (0.0265, 0.0265, 0.034, 0.048), steel, line=0.009, caps=False)
    for k in range(3):
        ring(f, L, 0.004 + k * 0.008, 0.0268, 0.0022, visor, squash=1.0, line=0, turns=32)
    ring(f, L, 0.080, 0.0465, 0.0095, dark, squash=1.0, line=0.005)
    f.disc(L, (0.076, 0, 0), 0.0420, 0.006, flat("GuGlass", "#ffe05a"), line=0, sides=56)
    f.disc(L, (0.0805, 0, 0), 0.0270, 0.004, flat("GuGlow", "#fff6c0"), line=0, sides=48)
    f.disc(L, (0.0840, 0, 0), 0.0150, 0.004, flat("GuCore", "#ffffff"), line=0, sides=40)
    f.box(L, (0.010, -0.006, 0.0285), (0.030, 0.017, 0.011), gold, line=0.004, bevel=0.004)


VIEW = V((0.0, -1.0, 0.42)).normalized()


def pictures(f, points, axis, stays, turns_by, wide=0.0255):
    """Плёнка с кадриками, которая сходит с катушки. Первые stays метров она лежит поперёк оси бобины (axis), как
    намотана, и за turns_by метров разворачивается лицом к зрителю. На кадрах луна, солнце, человечек, глаз."""
    path, _ = curve([V(q) for q in points], 40)
    frames, walked = [], 0.0
    for i, at in enumerate(path):
        way = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        if i:
            walked += (at - path[i - 1]).length
        wound = axis if way.cross(axis).dot(VIEW) > 0 else -axis
        k = min(1.0, max(0.0, (walked - stays) / turns_by))
        k = k * k * (3 - 2 * k)
        across = (wound * (1 - k) + VIEW.cross(way).normalized() * k)
        across = (across - way * across.dot(way)).normalized()
        frames.append((walked, at, way, across, way.cross(across)))
    bm = bmesh.new()
    rings = [[bm.verts.new(at + across * wide * a + out * 0.0014 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for _, at, way, across, out in frames]
    f.skin(bm, rings, flow=[(row[0], 0.1) for row in frames])
    f.mesh(bm, flat("ThFilmDark", "#5a2a1c", SATIN), 0.006, smooth=False)

    paper, skies = flat("White", "#ffffff", RUBBER), (("#7a3ae0", "#fff4c0"), ("#ff7a2a", "#ffe24a"), ("#00a8c8", "#ffffff"), ("#ff2e88", "#1c1236"))
    next_hole, next_cell, cells = 0.004, 0.018, 0
    for walked, at, way, across, out in frames:
        turn = mathutils.Matrix((way, -out, across)).transposed().to_4x4()
        frame = mathutils.Matrix.Translation(at + out * 0.002) @ turn
        if walked > next_hole:
            next_hole += 0.0100
            for side in (1, -1):
                f.box(frame, (0, 0, side * wide * 0.80), (0.0054, 0.0016, 0.0048), paper, line=0, bevel=0)
        if walked > next_cell:
            next_cell += 0.0340
            n = cells % 4
            cells += 1
            f.box(frame, (0, 0, 0), (0.0292, 0.0016, 0.0300), flat("ThSky%d" % n, skies[n][0]), line=0, bevel=0)
            face = frame @ place((0, -0.0012, 0), yaw=-math.pi / 2)
            light, hill = flat("ThSpot%d" % n, skies[n][1]), flat("ThHill%d" % n, ("#34e0a0", "#c81e4a", "#0b4a78", "#1c1236")[n])
            if n == 3:  # глаз
                f.disc(face, (0, 0, 0), 0.0105, 0.001, paper, line=0, sides=28)
                f.disc(face, (0.0008, 0, 0), 0.0058, 0.001, light, line=0, sides=24)
                continue
            f.disc(face, (0, -0.004 if n % 2 else 0.005, 0.0045), 0.0072, 0.001, light, line=0, sides=28)
            plate(f, frame @ place((0, -0.0018, 0)), [(-0.0146, -0.0150), (0.0146, -0.0150), (0.0146, -0.0060), (0.005, -0.0095), (-0.006, -0.0030), (-0.0146, -0.0080)], 0.001, hill, line=0)
            if n == 2:
                f.box(frame, (0.004, -0.0026, -0.0045), (0.0030, 0.001, 0.0110), hill, line=0, bevel=0)
                f.ball(frame, (0.004, -0.0026, 0.0030), (0.0026, 0.001, 0.0026), hill, line=0, detail=12)


def reel(f, *_):
    """Стальная бобина вполоборота: две щеки со сквозными вырезами, между ними катушка плёнки, лента сходит с неё через зазор."""
    steel, low, back = flat("ReSteel", "#bccbee", RUBBER), flat("ReSteelLow", "#6478b8", RUBBER), flat("ReBack", "#7f9ad0", RUBBER)
    gold, dark, coil = flat("GuGold", "#ffc81e", RUBBER), flat("Dark", "#1c1236", RUBBER), flat("ReCoil", "#c2602a", SATIN)
    a = scaled(place((-0.082, 0.0, 0.006), yaw=FACING - 0.62, pitch=-0.10, roll=-0.06), 0.96)
    # Лента лежит на намотке, сходит с неё по касательной и выходит из зазора между щеками.
    coil_radius, leaves = 0.100, 0.72
    wound = [a @ V((0, math.cos(q) * coil_radius, math.sin(q) * coil_radius)) for q in [2.6 - k * (2.6 - leaves) / 6 for k in range(7)]]
    down = a.to_3x3().normalized() @ V((0, math.sin(leaves), -math.cos(leaves)))
    out = wound[-1] + down * 0.105
    loose = [wound[-1] + down * 0.05, out, out + V((0.018, -0.02, -0.052)), V((0.128, -0.06, -0.105)), V((0.186, -0.06, -0.092)), V((0.206, -0.06, -0.030)), V((0.172, -0.05, 0.030)), V((0.178, -0.05, 0.092)), V((0.228, -0.05, 0.112)), V((0.290, -0.05, 0.092))]
    pictures(f, wound + loose, a.to_3x3().normalized() @ V((1, 0, 0)), coil_radius * (2.6 - leaves) + 0.080, 0.090)

    def flange(x, face, rim, is_front):
        ring(f, a, x, 0.119, 0.0165, rim, squash=0.55, line=0.008, turns=80)
        if is_front:
            ring(f, a, x + 0.0075, 0.1255, 0.0034, face, squash=1.0, line=0, turns=80)
            ring(f, a, x + 0.0080, 0.1090, 0.0024, low, squash=1.0, line=0, turns=80)
        for k in range(5):
            t = math.pi / 2 + (k + 0.5) * 2 * math.pi / 5
            y, z = math.cos(t), math.sin(t)
            f.tube([a @ V((x, y * 0.026, z * 0.026)), a @ V((x, y * 0.066, z * 0.066)), a @ V((x, y * 0.114, z * 0.114))], (0.024, 0.0125, 0.027), face, squash=0.30, up=a.to_3x3() @ V((1, 0, 0)), line=0.006)
            if is_front:
                f.tube([a @ V((x + 0.0050, y * 0.044, z * 0.044)), a @ V((x + 0.0046, y * 0.090, z * 0.090))], (0.0028, 0.0028), low, line=0, sides=8)
                f.disc(a, (x + 0.0085, y * 0.1175, z * 0.1175), 0.0052, 0.005, gold, line=0.003, sides=20)
        f.disc(a, (x, 0, 0), 0.040, 0.014, face, line=0.006, sides=56)

    flange(-0.036, back, back, False)
    f.disc(a, (0, 0, 0), 0.098, 0.054, coil, line=0.006, sides=80)
    for k in range(9):  # витки: через вырезы видно, сколько плёнки намотано
        ring(f, a, 0.0275, 0.046 + k * 0.0062, 0.0013, flat("ReTurn", "#ffb060", RUBBER), squash=1.0, line=0, turns=72)
    for k in range(6):
        ring(f, a, -0.020 + k * 0.008, 0.0985, 0.0014, flat("ReTurnLow", "#7a3014", RUBBER), squash=1.0, line=0, turns=72)
    flange(0.036, steel, steel, True)
    f.disc(a, (0.046, 0, 0), 0.029, 0.012, gold, line=0.006, sides=48)
    ring(f, a, 0.0525, 0.0245, 0.0026, flat("GuGoldLow", "#d98a10", RUBBER), squash=1.0, line=0)
    f.disc(a, (0.0535, 0, 0), 0.0150, 0.010, steel, line=0.004, sides=36)
    f.box(a, (0.0590, 0, 0), (0.004, 0.0125, 0.0125), dark, line=0, bevel=0, turn=(0.4, 0, 0))
    for k in range(3):
        t = k * 2 * math.pi / 3 + 0.4
        f.disc(a, (0.0530, math.cos(t) * 0.0210, math.sin(t) * 0.0210), 0.0030, 0.004, dark, line=0, sides=14)


THINGS = {"clerk": cassette, "courier": skate, "guard": cap, "projectionist": reel}


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = os.path.abspath(args[0])
    os.makedirs(folder, exist_ok=True)
    ink = heroes.outline_material()
    for name in [n for n in args[1:] if n in THINGS] or list(THINGS):
        heroes.HEROES["thing_" + name] = THINGS[name]
        heroes.shoot("thing_" + name, "idle", "thing", 0, 1, folder, ink, "rough" in args)


if __name__ == "__main__":
    main()
