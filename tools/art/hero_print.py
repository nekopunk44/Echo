"""Печатный рисунок героев в духе «Через вселенные» поверх карт из tools/blender/heroes.py.

Каждая поверхность нарисована по-своему: у джинсов плетение и строчка, у атласа острый блик, у вязаной резинки рубчик,
у волос пряди. Тени — другого цвета, край тени набран точками, штрихи в тени идут поперёк формы. Краска чуть съехала
с туши, позади разъехались розовый и голубой слои: по ним героя видно в любой толпе.
"""

import numpy as np
from PIL import Image, ImageFilter

PINK = (255, 46, 136)
CYAN = (0, 240, 255)
INK = np.array([18.0, 10.0, 38.0])
# Свет места. У героев и ночных фильмов он холодный (None); на закате тени бурые, блики медовые, а кант вместо голубого янтарный:
# с голубым злодей выглядел наклейкой на тёплом песке. left и right — кант и ореол слева и справа, gain — чем залито всё.
MOODS = {
    None: {"shade": ((0.58, 0.36, 0.80), (0.05, 0.01, 0.11)), "gum": (0.78, 0.62, 0.86), "deep": (0.52, 0.42, 0.70), "glint": (1.0, 1.0, 1.0), "sink": (-0.02, -0.01, 0.045), "left": CYAN, "right": PINK, "gain": (1.0, 1.0, 1.0)},
    "sunset": {"shade": ((0.60, 0.36, 0.50), (0.07, 0.02, 0.07)), "gum": (0.74, 0.54, 0.60), "deep": (0.56, 0.42, 0.56), "glint": (1.0, 0.90, 0.68), "sink": (0.01, -0.015, 0.005), "left": (255, 186, 104), "right": (214, 74, 78), "gain": (1.04, 0.95, 0.84)},
}
FLOW = 0.32  # метров в обороте карты течения, как в hero_kit.py
PLAIN, SKIN, HAIR, SATIN, COTTON, RIB, DENIM, CANVAS, RUBBER, TAILOR, STEEL = range(11)


def smooth_noise(shape, size, rng):
    small = rng.uniform(size=(shape[0] // size + 3, shape[1] // size + 3))
    image = Image.fromarray((small * 255).astype(np.uint8)).resize((shape[1] + size * 2, shape[0] + size * 2), Image.BICUBIC)
    return np.asarray(image, float)[size : size + shape[0], size : size + shape[1]] / 255.0


def moved(array, dx, dy):
    return np.roll(np.roll(array, dy, 0), dx, 1)


def soft(x, edge, width):
    return np.clip((x - edge) / width + 0.5, 0, 1)


def wave(x, count):
    """Полосы: count на оборот карты течения; 0 на линии, 1 посередине между ними."""
    return np.abs((x * count) % 1.0 - 0.5) * 2


def cell_noise(u, v, along, across, seed):
    """Шум в координатах детали: along и across — сколько клеток на оборот."""
    rng = np.random.default_rng(seed)
    grid = rng.uniform(size=(along, across))
    a, b = u * along, v * across
    i, j = np.floor(a).astype(int) % along, np.floor(b).astype(int) % across
    s, t = a - np.floor(a), b - np.floor(b)
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    top = grid[i, j] * (1 - t) + grid[i, (j + 1) % across] * t
    low = grid[(i + 1) % along, j] * (1 - t) + grid[(i + 1) % along, (j + 1) % across] * t
    return top * (1 - s) + low * s


def wide(mask, radius):
    return np.asarray(Image.fromarray(np.uint8(np.clip(mask, 0, 1) * 255)).filter(ImageFilter.MaxFilter(radius * 2 + 1)), float) / 255.0


def blur(field, radius):
    return np.asarray(Image.fromarray(np.uint8(np.clip(field, 0, 1) * 255)).filter(ImageFilter.GaussianBlur(radius)), float) / 255.0


def printed(ink_path, lit_path, flow_path, px, seed, is_big, is_solid=False, box=None, mood=None):
    """Готовый кадр. px — точек в метре у карт (итог вдвое мельче); is_big — крупный рисунок меню: фактуры мельче и подробнее.
    is_solid — предмет, а не человек: объём важнее ткани, поэтому тени в три ступени и твёрдый блик.
    box — рисовать только это место карт: предмет занимает в кадре немного. mood — свет места, см. MOODS."""
    air = MOODS[mood]
    glint = np.array(air["glint"])
    flat = np.asarray(Image.open(ink_path).crop(box).convert("RGBA"), float)
    lit = np.asarray(Image.open(lit_path).crop(box).convert("RGBA"), float) / 255.0
    raw = np.asarray(Image.open(flow_path).crop(box).convert("RGBA"), float) / 255.0
    rng = np.random.default_rng(seed)
    h, w = flat.shape[:2]
    alpha = flat[..., 3] / 255.0
    color = flat[..., :3]
    ink = soft(-np.abs(color - INK).sum(2), -20.0, 16.0) * alpha
    light, face, side = lit[..., 0], lit[..., 1], lit[..., 2]
    u, v = raw[..., 0], raw[..., 1]
    kind = np.where(raw[..., 3] > 0.5, np.floor(raw[..., 2] * 16.0), PLAIN).astype(int)
    unit = 5.2 if is_big else 3.6  # толщина пера в точках карты
    thin = 1 if is_big else 2  # мелкий рисунок: линий вдвое меньше, иначе сольются в шум

    base = color / 255.0
    grey = base.mean(2, keepdims=True)
    lush = np.clip(grey + (base - grey) * 1.22, 0, 1)
    shade = np.clip(lush * np.array(air["shade"][0]) + np.array(air["shade"][1]), 0, 1)
    shade = np.where((kind == SKIN)[..., None], np.clip(lush * np.array([0.86, 0.52, 0.62]) + np.array([0.04, 0, 0.04]), 0, 1), shade)
    # Резина в тени остаётся своего цвета: иначе подошва на бегу сливается с тушью.
    shade = np.where((kind == RUBBER)[..., None] & (not is_solid), np.clip(lush * np.array(air["gum"]), 0, 1), shade)
    deep = np.clip(shade * np.array(air["deep"]), 0, 1)
    bright = np.clip(lush * 1.06 + np.array([0.22, 0.18, 0.10]), 0, 1)
    out = lush.copy()

    def lay(tone, amount):
        nonlocal out
        out = out * (1 - amount[..., None]) + tone * amount[..., None]

    def on(*kinds):
        return np.isin(kind, kinds).astype(float)

    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    height = 1.0 - yy / h
    # Цвет вещи течёт: кверху теплее и светлее, книзу холоднее.
    out = np.clip(out * (0.90 + 0.16 * height[..., None]) + (1 - height[..., None]) * np.array(air["sink"]), 0, 1)

    # ---------------------------------------------------------------- фактуры
    fold = cell_noise(u, v, 5, 4, 11)
    # Джинсы: саржа по диагонали, вытертые места, двойная строчка сбоку.
    twill = wave(u + v, 40 // thin)
    lay(shade, on(DENIM) * soft(-twill, -0.42, 0.35) * (0.42 if is_big else 0.30))
    lay(bright, on(DENIM) * soft(cell_noise(u, v, 7, 6, 3) + (light - 0.62) * 1.1, 0.74, 0.16) * soft(twill, 0.45, 0.4) * 0.55)
    if is_big:
        for shift in (0.0, 0.020):
            seam = soft(-np.abs(((v * FLOW - 0.055 - shift) % FLOW)), -0.0022, 0.0016) * soft(-wave(u, 26), -0.55, 0.12)
            lay(np.array([1.0, 0.72, 0.25]), on(DENIM) * seam)
    # Вязаная резинка: рубчик вдоль.
    knit = wave(v, 24 // thin)
    lay(shade, on(RIB) * soft(-knit, -0.36, 0.3) * 0.75)
    lay(bright, on(RIB) * soft(knit, 0.86, 0.2) * 0.45)
    # Хлопок: мягкие складки поперёк рукава и редкая нить.
    lay(shade, on(COTTON) * soft(-np.abs(fold - 0.5), -0.035, 0.03) * soft(0.80 - light, 0.0, 0.3) * 0.62)
    lay(shade, on(COTTON) * soft(-wave(u, 32 // thin), -0.10, 0.12) * 0.10)
    # Парусина: редкое переплетение.
    lay(shade, on(CANVAS) * soft(-np.minimum(wave(u, 32 // thin), wave(v, 32 // thin)), -0.20, 0.2) * 0.30)
    # Атлас: острые блики-молнии и глубокие складки.
    lay(shade, on(SATIN) * soft(-np.abs(fold - 0.52), -0.03, 0.025) * 0.55)
    streak = cell_noise(u, v, 4, 9, 23)
    lay(bright, on(SATIN) * soft(streak + (light - 0.74) * 1.6, 0.80, 0.07) * 0.72)
    # Костюмная шерсть: отглажена, без складок — только тонкая полоска вдоль и заломы у краёв формы.
    lay(bright, on(TAILOR) * soft(-wave(v, 11), -0.055, 0.04) * 0.38)
    lay(shade, on(TAILOR) * soft(-np.abs(cell_noise(u, v, 3, 2, 17) - 0.5), -0.012, 0.010) * soft(0.74 - light, 0.0, 0.2) * 0.7)
    # Полированная сталь: длинные блики вдоль лезвия.
    lay(shade, on(STEEL) * soft(-np.abs(light - 0.60), -0.045, 0.03) * 0.75)
    lay(glint, on(STEEL) * soft(-np.abs(light - 0.80), -0.050, 0.02) * 0.95)
    # Волосы: пряди тёмными и светлыми штрихами вдоль локона.
    strand = cell_noise(u, v, 3, 34 // thin, 5) * 0.6 + cell_noise(u, v, 2, 13, 6) * 0.4
    lay(shade, on(HAIR) * soft(-strand, -0.36, 0.06) * 0.85)
    lay(np.array([1.0, 0.80, 0.34]), on(HAIR) * soft(strand + (light - 0.6) * 0.45, 0.70, 0.06) * 0.85)
    # Резина и пластик: один чистый блик.
    lay(glint, on(RUBBER) * soft(light, 0.93, 0.03) * 0.75)

    # ---------------------------------------------------------------- свет
    light = light + (smooth_noise((h, w), int(unit * 9), rng) - 0.5) * 0.07
    if is_solid:  # без поверхности — значит, светится само: лампа, стекло фонаря
        light = np.where(kind == PLAIN, 0.75, light)
        face = np.where(kind == PLAIN, 1.0, face)
    pitch = unit * (1.9 if is_big else 1.75)
    p, q = (xx + yy) * 0.7071 / pitch, (yy - xx) * 0.7071 / pitch
    dot = np.hypot(p - np.round(p), q - np.round(q)) * 1.42  # 0 в центре точки, 1 в углу клетки

    def screen(amount, raster, width=0.22):
        return soft(amount * 1.14 - 0.12, raster, width) * (amount > 0.03)

    edge = np.where(kind == SKIN, 0.52, 0.64)
    lay(shade, screen(np.clip((edge - light) / 0.19, 0, 1), dot))  # точки растут к тени и сливаются в сплошную
    # Штрихи поперёк формы: длина тени видна по перу, а не по градиенту.
    strokes = wave(u + 0.02 * np.sin(v * 40), 20 // thin)
    lay(deep, screen(np.clip((0.40 - light) / 0.26, 0, 0.62), strokes, 0.18) * (1 - on(SKIN, RUBBER, STEEL)) * 0.9)
    lay(bright, screen(np.clip((light - 0.90) / 0.12, 0, 0.7), dot) * (1 - on(RUBBER, SATIN, HAIR, STEEL)) * 0.8)
    if is_solid:
        lay(shade, screen(np.clip((0.70 - light) / 0.20, 0, 1), dot))
        lay(deep, screen(np.clip((0.47 - light) / 0.20, 0, 1), dot))
        lay(deep * 0.62, screen(np.clip((0.27 - light) / 0.16, 0, 0.9), dot))
        lay(bright, screen(np.clip((light - 0.80) / 0.12, 0, 1), dot) * 0.9)
        lay(np.array([1.0, 1.0, 1.0]), soft(light, 0.965, 0.02) * 0.9)
        # Снизу и сбоку предмет подсвечен голубым: край отделяется от собственной тени.
        lay(np.array([0.30, 0.75, 1.0]), screen(np.clip((0.55 - face) / 0.30, 0, 0.7) * soft(0.55 - light, 0.0, 0.2), dot) * 0.8)
    rough = smooth_noise((h, w), int(unit * 4), rng) * 0.10
    # Цветной кант держится у края: иначе плоский бок (пятка кеда, спина) заливало бы им целиком.
    near = soft(blur(np.maximum(ink, 1 - alpha), unit * 1.5), 0.13, 0.10)
    rim = soft(0.655 - face + rough - 0.05, 0.0, 0.03) * near
    lay(np.array(air["right"]) / 255.0, rim * soft(side, 0.68, 0.04) * 0.95)
    lay(np.array([0.45, 0.96, 1.0]) if mood is None else np.array(air["left"]) / 255.0, rim * soft(-side, -0.28, 0.04) * soft(light, 0.45, 0.08) * 0.85)
    out = np.clip(out * np.array(air["gain"]) + rng.normal(size=(h, w, 1)) * 0.008, 0, 1)

    # ---------------------------------------------------------------- печать
    slip = max(2, round(unit * 0.55))
    body = alpha * (1 - ink)
    late = moved(body, slip, slip // 2)
    paint = np.where((late > 0.5)[..., None], moved(out, slip, slip // 2), out)
    paint_mask = np.maximum(late, body)
    # Тушь: в тени толще, на свету тоньше, и каждый кадр чуть другая.
    wobble = smooth_noise((h, w), int(unit * 8), rng)
    low = blur(light, unit * 2.2)
    fat = wide(ink, 2 if is_big else 1)
    line = np.maximum(ink, fat * soft(wobble * 0.6 + (0.60 - low) * 1.2, 0.40, 0.16))
    line = blur(line, 0.7)
    whole = np.clip(np.maximum(paint_mask, line), 0, 1)
    pixels = paint * (1 - line[..., None]) + (INK / 255.0) * line[..., None]
    figure = Image.fromarray(np.uint8(np.clip(np.dstack([pixels, whole]), 0, 1) * 255), "RGBA")
    spread = max(3, round(unit * 1.25))
    solid = np.uint8(wide(whole, 1) * 255)
    page = Image.new("RGBA", figure.size, (0, 0, 0, 0))
    for tone, dx, dy in ((air["right"], spread, 1), (air["left"], -spread, 0), (air["left"], 0, 1 - spread)):
        layer = Image.new("RGBA", figure.size, tone + (0,))
        layer.putalpha(Image.fromarray(moved(solid, dx, dy)))
        page.alpha_composite(layer)
    page.alpha_composite(figure)
    # Уменьшение с учётом прозрачности: иначе по краю пошла бы тёмная кайма.
    small = np.asarray(page, float)
    small[..., :3] *= small[..., 3:] / 255.0
    half = [np.asarray(Image.fromarray(small[..., i].astype(np.float32), "F").resize((w // 2, h // 2), Image.LANCZOS)) for i in range(4)]
    cover = np.clip(half[3], 1e-3, 255.0)
    done = [np.clip(half[i] * 255.0 / cover, 0, 255) for i in range(3)] + [np.clip(half[3], 0, 255)]
    return Image.fromarray(np.uint8(np.dstack(done)), "RGBA")
