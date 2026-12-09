"""Предметы меню вместо рамок: кассеты к афишам, бейдж сотрудника, ценник, маленькие коробки для кнопки видеопроката.

    python tools/art/menu_props.py
Берёт готовые афиши из assets/covers (tools/art/covers.py). Надписи, которые меняются, пишет сама игра.
"""

import os

import numpy as np
from covers import INK, ROOT, draw_big, rgb, word
from PIL import Image, ImageDraw, ImageFilter

COVERS = os.path.join(ROOT, "assets", "covers")
PROPS = os.path.join(ROOT, "assets", "menu", "props")
# Жанр: цвет пластика, цвет его светлой грани, откуда на афише взять картинку для наклейки (доли высоты).
TAPES = {
    "horror": ("#7a1a5a", "#d9327f", 0.12, 0.42),
    "action": ("#8a3a10", "#ff9a3a", 0.16, 0.46),
    "western": ("#7a3020", "#e08a4a", 0.42, 0.72),
    "cyber": ("#2a5a20", "#8cff4a", 0.12, 0.42),
    "random": ("#6a5010", "#ffd23a", 0.32, 0.62),
}


def raster(image, color, amount, pitch=9.0):
    """Растр поверх рисунка: amount(u, v) — сила от 0 до 1 в долях картинки."""
    a = np.asarray(image, np.float32).copy()
    h, w = a.shape[:2]
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    p, q = (u + v) / pitch / 1.414, (v - u) / pitch / 1.414
    d = np.hypot(p - np.round(p), q - np.round(q)) * 1.42
    mask = np.clip((np.clip(amount(u / w, v / h), 0, 1) * 1.15 - d) / 0.2 + 0.5, 0, 1)[..., None]
    a[..., :3] = a[..., :3] * (1 - mask) + rgb(color) * mask
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA")


def tape(name):
    """Кассета VHS лицом: пластик цвета жанра, наклейка с куском афиши, окошки. Втулки катушек крутит игра."""
    shell, light, top, low = TAPES[name]
    w, h = 660, 364
    poster = Image.open(os.path.join(COVERS, name + ".webp")).convert("RGB")

    def body(d, s):
        d.rounded_rectangle(s(0, 0, w - 1, h - 1), 44, fill=INK)
        d.rounded_rectangle(s(12, 12, w - 12, h - 12), 32, fill=shell)
        d.rounded_rectangle(s(12, 12, w - 12, 44), 28, fill=light)
        d.rectangle(s(12, 34, w - 12, 46), fill=shell)
        for x in range(40, w - 40, 16):  # рёбра пластика по краям
            d.line(s(x, h - 44, x, h - 20), fill=INK, width=5)
        for x in (54, w - 210):
            d.rounded_rectangle(s(x, 96, x + 156, 268), 30, fill=INK)
            d.rounded_rectangle(s(x + 9, 105, x + 147, 259), 24, fill="#24123f")
            d.ellipse(s(x + 8, 112, x + 148, 252), fill="#3a1c30")  # намотанная плёнка
            d.ellipse(s(x + 20, 124, x + 136, 240), outline="#5a2a3a", width=5)
            d.ellipse(s(x + 34, 138, x + 122, 226), outline="#5a2a3a", width=4)
        d.rounded_rectangle(s(222, 60, 438, 304), 22, fill=INK)

    image = draw_big(w, h, body)
    image = raster(image, INK_HEX, lambda u, v: np.clip((v - 0.55) * 1.1, 0, 0.45) * (np.abs(u - 0.5) > 0.18))
    crop = poster.crop((0, round(poster.height * top), poster.width, round(poster.height * low)))
    k = max(200 / crop.width, 228 / crop.height)
    crop = crop.resize((round(crop.width * k), round(crop.height * k)), Image.LANCZOS)
    x = (crop.width - 200) // 2
    image.paste(crop.crop((x, 0, x + 200, 228)), (230, 68))
    shine = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shine).polygon([(60, 50), (150, 50), (80, 320), (24, 320), (24, 190)], fill=(255, 255, 255, 38))
    return Image.alpha_composite(image, shine)


INK_HEX = "#%02x%02x%02x" % INK


def small_box(name):
    """Коробка вполоборота для кнопки видеопроката: афиша, торец, блик."""
    poster = Image.open(os.path.join(COVERS, name + ".webp")).convert("RGBA").resize((236, 408), Image.LANCZOS)
    image = Image.new("RGBA", (270, 424), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.polygon([(238, 8), (266, 22), (266, 408), (238, 420)], fill=INK)
    d.polygon([(241, 14), (261, 25), (261, 404), (241, 413)], fill=TAPES[name][0])
    d.rectangle((0, 4, 243, 419), fill=INK)
    image.paste(poster, (4, 8))
    shine = Image.new("RGBA", image.size, (0, 0, 0, 0))
    s = ImageDraw.Draw(shine)
    s.polygon([(150, 8), (194, 8), (60, 416), (16, 416)], fill=(255, 255, 255, 34))
    s.polygon([(206, 8), (218, 8), (84, 416), (72, 416)], fill=(255, 255, 255, 26))
    return Image.alpha_composite(image, shine)


def worn(image, seed):
    """Картон и пластик, который долго носили: затёртые края и мелкие царапины."""
    a = np.asarray(image, np.float32).copy()
    h, w = a.shape[:2]
    rng = np.random.default_rng(seed)
    noise = np.asarray(Image.fromarray(np.uint8(rng.uniform(size=(h // 9 + 1, w // 9 + 1)) * 255)).resize((w, h), Image.BICUBIC), np.float32) / 255.0
    solid = np.asarray(image.getchannel("A").filter(ImageFilter.GaussianBlur(5)), np.float32) / 255.0
    a[..., :3] = a[..., :3] + (rng.normal(size=(h, w, 1)) * 4 + (noise[..., None] - 0.5) * 10) * (a[..., 3:] > 200)
    scuffs = np.clip((noise - 0.72) * 8, 0, 1) * (solid < 0.995) * 0.35
    a[..., :3] = a[..., :3] * (1 - scuffs[..., None]) + 255 * scuffs[..., None]
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA")


def badge():
    """Бейдж сотрудника на шнурке: шапка проката, место под фото и подпись, штрихкод. 1 единица игры — 2 точки."""
    w, h = 920, 392
    rng = np.random.default_rng(3)

    def paint(d, s):
        d.rounded_rectangle(s(0, 24, w - 1, h - 1), 60, fill=INK)
        d.rounded_rectangle(s(10, 34, w - 11, h - 11), 50, fill="#f1e8ff")
        d.rounded_rectangle(s(10, 34, w - 11, 150), 50, fill="#ff2e88")
        d.rectangle(s(10, 100, w - 11, 150), fill="#f1e8ff")
        d.rectangle(s(10, 100, w - 11, 108), fill=INK)
        d.rounded_rectangle(s(380, 46, 540, 74), 28, fill=INK)  # прорезь под шнурок
        d.rounded_rectangle(s(30, 130, 254, 364), 26, fill=INK)  # рамка фото
        d.rounded_rectangle(s(38, 138, 246, 356), 20, fill="#7a4ae0")
        x = 700
        while x < 872:  # штрихкод
            bar = int(rng.integers(3, 10))
            d.rectangle(s(x, 124, x + bar, 170), fill=INK)
            x += bar + int(rng.integers(4, 10))

    image = raster(draw_big(w, h, paint), "#d9c4f8", lambda u, v: np.clip((v - 0.35) * 0.9, 0, 0.55) * (u > 0.29) * (u < 0.985) * (v < 0.965), 11)
    image = raster(image, "#00d8f0", lambda u, v: np.clip((v - 0.40) * 1.1, 0, 0.6) * (u > 0.043) * (u < 0.267) * (v > 0.355) * (v < 0.905), 11)
    logo = word("ECHO ВИДЕО", 44, 900)
    image.paste(Image.new("RGBA", logo.size, (255, 255, 255, 255)), (40, 46), logo)
    kind = word("СОТРУДНИК", 32, 800)
    image.paste(Image.new("RGBA", kind.size, (*INK, 255)), (w - 50 - kind.width, 54), kind)
    return worn(image, 1)


def price():
    """Картонный ценник на верёвочке: название оружия пишет игра."""
    w, h = 640, 190

    def paint(d, s):
        d.polygon(s(74, 8, w - 10, 8, w - 10, h - 10, 74, h - 10, 6, h / 2 + 22, 6, h / 2 - 24), fill=INK)
        d.polygon(s(80, 18, w - 20, 18, w - 20, h - 20, 80, h - 20, 17, h / 2 + 18, 17, h / 2 - 20), fill="#ffd23a")
        d.rectangle(s(96, 74, w - 40, 78), fill="#c98a1e")
        d.ellipse(s(38, h / 2 - 20, 78, h / 2 + 20), fill=INK)
        d.ellipse(s(48, h / 2 - 10, 68, h / 2 + 10), fill="#7a3f86")

    return worn(raster(draw_big(w, h, paint), "#ffae2e", lambda u, v: np.clip((v - 0.45) * 1.0, 0, 0.5) * (u > 0.13) * (u < 0.965) * (v < 0.89), 10), 2)


def pass_card():
    """Карточка абонемента на двух кусках скотча: строки пишет игра."""
    w, h = 580, 236

    def paint(d, s):
        d.rounded_rectangle(s(8, 14, w - 8, h - 8), 14, fill=INK)
        d.rounded_rectangle(s(15, 21, w - 15, h - 15), 10, fill="#f6ecd6")
        for y in (88, 152):
            d.line(s(34, y, w - 34, y), fill="#d8c0a8", width=5)
        d.line(s(26, 21, 26, h - 15), fill="#ff8ab0", width=4)

    image = worn(raster(draw_big(w, h, paint), "#ecd8b4", lambda u, v: np.clip((v - 0.4) * 0.8, 0, 0.5) * (u > 0.03) * (u < 0.97) * (v < 0.93) * (v > 0.1), 10), 5)
    tapes = Image.new("RGBA", image.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(tapes)
    for x, lean in ((46, 10), (w - 150, -8)):
        d.polygon([(x, 4 + lean), (x + 104, 4 - lean), (x + 108, 36 - lean), (x + 4, 36 + lean)], fill=(190, 235, 255, 150))
    return Image.alpha_composite(image, tapes)


def stamp():
    """Печать за снятый финал: набита вкривь, краска легла не везде."""
    mark = word("СНЯТО!", 84, 900)
    w, h = mark.width + 60, mark.height + 56
    image = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((4, 4, w - 5, h - 5), 18, outline=255, width=9)
    d.rounded_rectangle((18, 18, w - 19, h - 19), 10, outline=255, width=3)
    image.paste(mark, (30, 28), mark)
    rng = np.random.default_rng(4)
    dry = np.asarray(Image.fromarray(np.uint8(rng.uniform(size=(h // 5 + 1, w // 5 + 1)) * 255)).resize((w, h), Image.BICUBIC), np.float32) / 255.0
    ink = np.asarray(image, np.float32) * np.clip((dry - 0.16) * 7, 0.15, 1)
    solid = np.zeros((h, w, 4), np.uint8)
    solid[..., :3] = (226, 32, 84)
    solid[..., 3] = np.uint8(np.clip(ink * 0.92, 0, 255))
    return Image.fromarray(solid, "RGBA").rotate(9, Image.BICUBIC, expand=True)


def clapper():
    """Хлопушка-кнопка «Кампания»: доска и планка отдельно, планку поднимает и хлопает игра."""
    w, h = 904, 356

    def face(d, s):
        d.rounded_rectangle(s(0, 0, w - 1, h - 1), 34, fill=INK)
        d.rounded_rectangle(s(11, 11, w - 12, h - 12), 25, fill="#ff2e88")
        d.rounded_rectangle(s(11, 11, w - 12, 60), 25, fill="#ff6aa8")
        d.rectangle(s(11, 36, w - 12, 62), fill="#ff2e88")
        for y in (194,):
            d.line(s(34, y, w - 34, y + 1), fill="#ffd0e4", width=6)
        d.line(s(452, 204, 451, h - 30), fill="#ffd0e4", width=6)
        for x, y in ((30, 30), (w - 30, 30), (30, h - 30), (w - 30, h - 30)):
            d.ellipse(s(x - 9, y - 9, x + 9, y + 9), fill="#a81258")

    board = raster(draw_big(w, h, face), "#d3176c", lambda u, v: np.clip((v - 0.38) * 0.95, 0, 0.55) * (u > 0.02) * (u < 0.98) * (v < 0.955), 12)
    sw, sh = 904, 92

    def bar(d, s):
        d.rounded_rectangle(s(0, 0, sw - 1, sh - 1), 24, fill=INK)
        d.rounded_rectangle(s(10, 10, sw - 11, sh - 11), 15, fill="#fff4fa")
        for x in range(-40, sw, 148):
            d.polygon(s(x + 44, 10, x + 118, 10, x + 74, sh - 11, x, sh - 11), fill="#2a1240")
        d.rounded_rectangle(s(0, 0, sw - 1, sh - 1), 24, outline=INK, width=22)
        d.ellipse(s(22, 22, 70, 70), fill=INK)
        d.ellipse(s(32, 32, 60, 60), fill="#ffd23a")

    return worn(board, 6), worn(draw_big(sw, sh, bar), 7)


def reel():
    """Бобина бесконечного режима: пять отверстий, намотанная плёнка по краю. Середину и знак рисует игра."""
    n = 420
    image = Image.new("RGBA", (n * 2, n * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    c = n

    def ring(r, fill):
        d.ellipse((c - r, c - r, c + r, c + r), fill=fill)

    ring(416, INK)
    ring(396, "#8a5ae0")
    ring(372, "#6a3fc0")
    ring(330, INK)
    ring(318, "#a878ff")
    for k in range(5):
        a = np.pi / 2 + k * 2 * np.pi / 5
        x, y = c + np.cos(a) * 208, c - np.sin(a) * 208
        d.ellipse((x - 92, y - 92, x + 92, y + 92), fill=INK)
        d.ellipse((x - 76, y - 76, x + 76, y + 76), fill="#2a1550")
        d.ellipse((x - 76, y - 76, x + 76, y + 30), fill="#1c0d38")
    for k in range(40):  # перфорация намотанной плёнки
        a = k * np.pi / 20
        x, y = c + np.cos(a) * 384, c + np.sin(a) * 384
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=INK)
    image = image.resize((n, n), Image.LANCZOS)
    return worn(raster(image, "#7a4ad8", lambda u, v: np.clip((u + v - 0.9) * 0.6, 0, 0.5) * (np.hypot(u - 0.5, v - 0.5) < 0.375), 11), 8)


def seal():
    """Лента с замком поперёк бобины, пока бесконечный режим закрыт."""
    w, h = 440, 150

    def paint(d, s):
        d.polygon(s(4, 52, 436, 34, 432, 104, 8, 122), fill=INK)
        d.polygon(s(10, 60, 430, 42, 426, 96, 14, 114), fill="#ffd23a")
        for x in range(20, 420, 56):
            d.polygon(s(x + 22, 59 - x * 0.043, x + 46, 58 - x * 0.043, x + 24, 113 - x * 0.043, x, 114 - x * 0.043), fill="#2a1240")
        d.arc(s(188, 4, 252, 80), 180, 360, fill=INK, width=34)
        d.arc(s(192, 8, 248, 76), 180, 360, fill="#e8dcff", width=16)
        d.rounded_rectangle(s(170, 46, 270, 134), 26, fill=INK)
        d.rounded_rectangle(s(178, 54, 262, 126), 18, fill="#e8dcff")
        d.ellipse(s(208, 70, 232, 94), fill=INK)
        d.polygon(s(214, 86, 226, 86, 231, 114, 209, 114), fill=INK)

    return worn(draw_big(w, h, paint), 9)


def frame_dots():
    """Растр для фона кадра с героем: белым, цвет кладёт игра."""
    w, h = 316, 220
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    p, q = (u + v) / 15.5, (v - u) / 15.5
    d = np.hypot(p - np.round(p), q - np.round(q)) * 1.42
    mask = np.clip((np.clip((v / h - 0.15) * 0.95, 0, 0.8) * 1.15 - d) / 0.2 + 0.5, 0, 1)
    a = np.full((h, w, 4), 255, np.uint8)
    a[..., 3] = np.uint8(mask * 255)
    return Image.fromarray(a, "RGBA")


# ---------------------------------------------------------------- вывеска ECHO

NEON = (1240, 420)  # две точки на единицу вёрстки
LETTERS = ("#ff2e88", "#ff2e88", "#ff2e88", "#ffd23a")


def tubes():
    """Трубки вывески: у каждой буквы свои ломаные; «О» — бобина с прорезями. Последняя запись — голубая рамка."""
    def arc(cx, cy, rx, ry, a0, a1, n=48):
        return [(cx + rx * np.cos(np.radians(a0 + (a1 - a0) * k / n)), cy + ry * np.sin(np.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]

    top, low, mid = 96, 316, 206
    e = [[(330, top), (190, top), (170, top + 20), (170, low - 20), (190, low), (330, low)], [(204, mid), (306, mid)]]
    c = [arc(500, mid, 98, 110, -52, -308)]
    h = [[(668, top), (668, low)], [(824, top), (824, low)], [(668, mid), (824, mid)]]
    o = [arc(1002, mid, 110, 110, 0, 360)] + [arc(1002 + 58 * np.cos(np.radians(a)), mid + 58 * np.sin(np.radians(a)), 21, 21, 0, 360, 24) for a in (-90, 30, 150)] + [arc(1002, mid, 13, 13, 0, 360, 16)]
    frame = [[(96, 40), (1144, 40), (1180, 76), (1180, 336), (1144, 372), (96, 372), (60, 336), (60, 76), (96, 40)]]
    return [e, c, h, o, frame]


def stroke(lines, wide, k=2):
    image = Image.new("L", (NEON[0] * k, NEON[1] * k), 0)
    d = ImageDraw.Draw(image)
    for line in lines:
        points = [(x * k, y * k) for x, y in line]
        d.line(points, fill=255, width=round(wide * k), joint="curve")
        r = wide * k / 2
        for x, y in (points[0], points[-1]):
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return np.asarray(image.resize(NEON, Image.LANCZOS), np.float32) / 255.0


def neon():
    """Вывеска тремя листами: щит с погасшими трубками, розовая часть света по буквам и рамка. Свет лежит отдельно:
    игра зажигает и гасит буквы поодиночке. Лист света — буквы одна под другой, последней рамка."""
    w, h = NEON

    def board(d, s):
        for x in (250, 990):  # подвес
            d.line(s(x, 0, x, 40), fill=INK, width=18)
            d.line(s(x, 0, x, 40), fill="#5a4a8a", width=8)
        d.polygon(s(84, 16, 1156, 16, 1204, 64, 1204, 348, 1156, 396, 84, 396, 36, 348, 36, 64), fill=INK)
        d.polygon(s(90, 28, 1150, 28, 1192, 70, 1192, 342, 1150, 384, 90, 384, 48, 342, 48, 70), fill="#24123f")

    back = raster(draw_big(w, h, board), "#1a0b30", lambda u, v: np.clip((v - 0.3) * 0.9, 0, 0.6) * (u > 0.045) * (u < 0.955) * (v < 0.9) * (v > 0.08), 12)
    a = np.asarray(back, np.float32).copy()
    parts = tubes()
    for part in parts:  # погасшая трубка: стекло и тень под ней
        wide = 20 if part is not parts[-1] else 9
        shadow, glass, shine = stroke([[(x + 7, y + 9) for x, y in line] for line in part], wide), stroke(part, wide), stroke([[(x - wide * 0.16, y - wide * 0.18) for x, y in line] for line in part], wide * 0.28)
        for mask, colour, power in ((shadow, "#0c0418", 0.8), (glass, "#5a4478", 1.0), (shine, "#a894c8", 0.8)):
            m = (mask * power)[..., None] * (a[..., 3:] / 255.0)
            a[..., :3] = a[..., :3] * (1 - m) + rgb(colour) * m
    back = worn(Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA"), 12)

    lights = []
    for part, colour in zip(parts, (*LETTERS, "#00e0ff")):
        wide = 20 if part is not parts[-1] else 9
        tube, core = stroke(part, wide), stroke(part, wide * 0.52)

        def blur(mask, r):
            return np.asarray(Image.fromarray(np.uint8(mask * 255)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0

        halo = np.clip(blur(stroke(part, wide * 1.6), 10) * 0.75 + blur(stroke(part, wide * 2.4), 30) * 0.55, 0, 1)
        cover = np.clip(np.maximum(tube, halo * 0.85), 0, 1)
        colour = rgb(colour)
        hot = colour * 0.25 + 255 * 0.75
        body = colour * (1 - core[..., None]) + hot * core[..., None]
        page = np.dstack([body, cover * 255])
        lights.append(Image.fromarray(np.uint8(np.clip(page, 0, 255)), "RGBA"))
    sheet = Image.new("RGBA", (w, h * len(lights)), (0, 0, 0, 0))
    for i, light in enumerate(lights):
        sheet.paste(light, (0, i * h))
    return back, sheet


# ---------------------------------------------------------------- табельные часы


def punch_clock():
    """Табельные часы: корпус с циферблатом (стрелки рисует игра), щель для карточки сверху и розовая плита-кнопка."""
    w, h = 1240, 372

    def body(d, s):
        d.rounded_rectangle(s(0, 24, w - 1, h - 1), 60, fill=INK)
        d.rounded_rectangle(s(12, 36, w - 13, h - 13), 48, fill="#4a2f86")
        d.rounded_rectangle(s(12, 36, w - 13, 92), 48, fill="#7a55c0")
        d.rectangle(s(12, 66, w - 13, 94), fill="#4a2f86")
        d.rounded_rectangle(s(396, 6, 1140, 54), 22, fill=INK)  # щель
        d.rounded_rectangle(s(410, 18, 1126, 40), 10, fill="#0a0418")
        d.ellipse(s(34, 58, 316, 340), fill=INK)
        d.ellipse(s(46, 70, 304, 328), fill="#ffd23a")
        d.ellipse(s(62, 86, 288, 312), fill=INK)
        d.ellipse(s(70, 94, 280, 304), fill="#fff4e0")
        for k in range(12):
            a = k * np.pi / 6
            r0, r1 = (70, 94) if k % 3 == 0 else (82, 94)
            d.line(s(175 + np.sin(a) * r0, 199 - np.cos(a) * r0, 175 + np.sin(a) * r1, 199 - np.cos(a) * r1), fill=INK, width=14 if k % 3 == 0 else 8)
        d.rounded_rectangle(s(344, 110, w - 40, h - 44), 44, fill=INK)
        d.rounded_rectangle(s(356, 122, w - 52, h - 64), 34, fill="#ff2e88")
        d.rounded_rectangle(s(356, 122, w - 52, 168), 34, fill="#ff74ae")
        d.rectangle(s(356, 146, w - 52, 170), fill="#ff2e88")
        for x, y in ((348, 86), (w - 40, 86)):
            d.ellipse(s(x - 9, y - 9, x + 9, y + 9), fill=INK)

    image = draw_big(w, h, body)
    image = raster(image, "#d3176c", lambda u, v: np.clip((v - 0.52) * 1.5, 0, 0.55) * (u > 0.292) * (u < 0.955) * (v < 0.82), 12)
    return worn(raster(image, "#35206a", lambda u, v: np.clip((v - 0.45) * 1.1, 0, 0.5) * (((u > 0.02) & (u < 0.255) & (np.hypot((u - 0.141) * 3.33, v - 0.535) > 0.40)) | ((v > 0.90) & (v < 0.955) & (u > 0.05) & (u < 0.95))), 12), 13)


def time_card():
    """Карточка учёта: клетки, имя, прошлые отметки. Новую отметку пробивает игра."""
    w, h = 660, 330

    def paper(d, s):
        d.polygon(s(6, 4, 612, 4, 654, 46, 654, h - 4, 6, h - 4), fill=INK)
        d.polygon(s(15, 13, 608, 13, 645, 50, 645, h - 13, 15, h - 13), fill="#fbefd8")
        d.rectangle(s(15, 13, 600, 62), fill="#00b8d8")
        for y in (112, 162, 212, 262):
            d.line(s(26, y, 634, y), fill="#d9bfa0", width=5)
        for x in (150, 392):
            d.line(s(x, 66, x, 312), fill="#d9bfa0", width=5)

    image = worn(draw_big(w, h, paper), 14)

    def write(text, size, x, y, colour):
        mark = word(text, size, 800)
        image.paste(Image.new("RGBA", mark.size, (*(int(v) for v in rgb(colour)), 255)), (x, y), mark)

    write("ЛЕО", 40, 34, 24, "#ffffff")
    write("НОЧНАЯ СМЕНА", 32, 190, 28, "#0a2a4a")
    for row, (day, hour, note) in enumerate((("ПН", "23:04", "опоздал"), ("ВТ", "23:11", "опоздал"), ("СР", "", ""))):
        for text, x, colour in ((day, 40, INK_HEX), (hour, 176, "#8a2a9a"), (note, 412, "#d81e4e")):
            if text:
                write(text, 30, x, 76 + row * 50, colour)
    return image


# ---------------------------------------------------------------- шестерёнка, выход, конец фильма


def cog():
    """Шестерёнка проектора вместо кнопки настроек: зубцы, обод, спицы и болт."""
    n = 208
    turn = np.linspace(0, 2 * np.pi, 9)[:-1]

    def teeth(r0, r1, half0, half1):
        return [[(n / 2 + np.cos(a + da) * r, n / 2 + np.sin(a + da) * r) for r, da in ((r0, -half0), (r1, -half1), (r1, half1), (r0, half0))] for a in turn]

    def paint(d, s):
        def ring(r, fill):
            d.ellipse(s(n / 2 - r, n / 2 - r, n / 2 + r, n / 2 + r), fill=fill)

        for tooth in teeth(56, 100, 0.34, 0.20):
            d.polygon(s(*[v for p in tooth for v in p]), fill=INK)
        ring(82, INK)
        for tooth in teeth(56, 92, 0.24, 0.135):
            d.polygon(s(*[v for p in tooth for v in p]), fill="#ffd23a")
        ring(74, "#ffd23a")
        ring(54, INK)
        ring(47, "#7a4ae0")
        for a in turn[::2] + np.pi / 8:  # спицы
            d.line(s(n / 2, n / 2, n / 2 + np.cos(a) * 50, n / 2 + np.sin(a) * 50), fill=INK, width=30)
            d.line(s(n / 2, n / 2, n / 2 + np.cos(a) * 56, n / 2 + np.sin(a) * 56), fill="#ffd23a", width=15)
        ring(27, INK)
        ring(20, "#fff1b8")
        d.line(s(n / 2 - 13, n / 2 - 9, n / 2 + 13, n / 2 + 9), fill=INK, width=8)

    image = raster(draw_big(n, n, paint), "#e8861a", lambda u, v: np.clip((u + v - 0.85) * 0.9, 0, 0.6) * (np.hypot(u - 0.5, v - 0.5) > 0.27), 9)
    return worn(image, 21)


def exit_sign():
    """Световой короб, как «ВЫХОД» в кинозале: стрелка и надпись «В МЕНЮ»."""
    w, h = 460, 190

    def paint(d, s):
        for x in (96, 364):
            d.line(s(x, 0, x, 34), fill=INK, width=16)
            d.line(s(x, 0, x, 34), fill="#5a4a8a", width=7)
        d.rounded_rectangle(s(2, 24, w - 3, h - 3), 30, fill=INK)
        d.rounded_rectangle(s(12, 34, w - 13, h - 13), 22, fill="#0b5a58")
        d.rounded_rectangle(s(24, 46, w - 25, h - 25), 14, fill="#12d8b8")
        d.rounded_rectangle(s(24, 46, w - 25, 92), 14, fill="#6affdc")
        d.rectangle(s(24, 78, w - 25, 94), fill="#12d8b8")
        d.polygon(s(44, 106, 92, 66, 92, 90, 128, 90, 128, 122, 92, 122, 92, 146), fill="#fffbe8")

    image = raster(draw_big(w, h, paint), "#0a9a90", lambda u, v: np.clip((v - 0.5) * 1.3, 0, 0.55) * (u > 0.055) * (u < 0.945) * (v < 0.86), 10)
    text = word("В МЕНЮ", 84, 900)
    text = text.resize((274, round(text.height * 274 / text.width)), Image.LANCZOS)
    image.paste(Image.new("RGBA", text.size, (255, 251, 232, 255)), (146, 106 - text.height // 2), text)
    return worn(image, 22)


def final_card():
    """Карточка смены после победы: заголовок и три строки. Имя, цифры и печать «СНЯТО!» кладёт игра."""
    w, h = 860, 560

    def paper(d, s):
        d.polygon(s(6, 4, 800, 4, 854, 58, 854, h - 4, 6, h - 4), fill=INK)
        d.polygon(s(16, 14, 796, 14, 844, 62, 844, h - 14, 16, h - 14), fill="#fbefd8")
        d.rectangle(s(16, 14, 786, 100), fill="#ff2e88")
        for y in (196, 276, 356):
            d.line(s(34, y, 826, y), fill="#d9bfa0", width=5)
        for y in range(120, 470, 46):  # отверстия перфокарты по краю
            d.rounded_rectangle(s(806, y, 822, y + 26), 5, fill="#d9bfa0")

    image = worn(draw_big(w, h, paper), 23)

    def write(text, size, x, y, colour):
        mark = word(text, size, 800)
        image.paste(Image.new("RGBA", mark.size, (*(int(v) for v in rgb(colour)), 255)), (x, y), mark)

    write("СМЕНА ОКОНЧЕНА", 62, 44, 34, "#ffffff")
    for row, text in enumerate(("снято дублей", "вырезано врагов", "уровень")):
        write(text, 42, 44, 138 + row * 80, "#7a4a10")
    return image


def end_card():
    """Последний кадр фильма на экране в зале: лучи, рамка и «КОНЕЦ»."""
    w, h = 720, 480
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = (u - w / 2) / h, (v - h / 2) / h
    turn, far = np.arctan2(y, x), np.hypot(x, y)
    rays = (np.sin(turn * 14 + far * 1.6) > 0)[..., None]
    a = np.where(rays, rgb("#ff4a7a"), rgb("#ffb03a")) * (1.05 - 0.55 * far[..., None])
    image = Image.fromarray(np.dstack([np.uint8(np.clip(a, 0, 255)), np.full((h, w), 255, np.uint8)]), "RGBA")
    image = raster(image, "#7a1a5a", lambda p, q: np.clip((np.hypot(p - 0.5, q - 0.5) - 0.25) * 1.2, 0, 0.6), 13)
    d = ImageDraw.Draw(image)
    for inset, colour, width in ((14, INK, 10), (30, "#fff1d0", 5)):
        d.rounded_rectangle((inset, inset, w - inset, h - inset), 26, outline=colour, width=width)
    text = word("КОНЕЦ", 170, 900, lean=0.10)
    text = text.resize((540, round(text.height * 540 / text.width)), Image.LANCZOS)
    page = Image.new("L", (w, h), 0)
    page.paste(text, ((w - text.width) // 2, (h - text.height) // 2 - 26))
    for dx, dy, grow, colour in ((9, 12, 13, "#5a0c48"), (0, 0, 13, INK), (0, 0, 0, "#fff6dc")):
        mark = page.filter(ImageFilter.MaxFilter(grow * 2 + 1)) if grow else page
        image.paste(Image.new("RGBA", (w, h), (*(int(c) for c in rgb(colour)), 255) if isinstance(colour, str) else (*colour, 255)), (dx, dy), mark)
    small = word("снято без ведома Цензора", 34, 800)
    image.paste(Image.new("RGBA", small.size, (*INK, 255)), ((w - small.width) // 2, 338), small)
    return image.convert("RGB")


def main():
    os.makedirs(PROPS, exist_ok=True)
    for name in TAPES:
        tape(name).save(os.path.join(COVERS, "tape_%s.webp" % name), quality=94, method=6)
        small_box(name).save(os.path.join(PROPS, "box_%s.webp" % name), quality=93, method=6)
    badge().save(os.path.join(PROPS, "badge.webp"), quality=94, method=6)
    pass_card().save(os.path.join(PROPS, "pass.webp"), quality=94, method=6)
    stamp().save(os.path.join(PROPS, "stamp.webp"), quality=94, method=6)
    board, stick = clapper()
    board.save(os.path.join(PROPS, "clapper.webp"), quality=94, method=6)
    stick.save(os.path.join(PROPS, "clapper_stick.webp"), quality=94, method=6)
    reel().save(os.path.join(PROPS, "reel.webp"), quality=94, method=6)
    seal().save(os.path.join(PROPS, "seal.webp"), quality=94, method=6)
    frame_dots().save(os.path.join(PROPS, "frame_dots.webp"), quality=90, method=6)
    back, lights = neon()
    back.save(os.path.join(PROPS, "neon.webp"), quality=94, method=6)
    lights.save(os.path.join(PROPS, "neon_lights.webp"), quality=94, method=6)
    punch_clock().save(os.path.join(PROPS, "punch_clock.webp"), quality=94, method=6)
    time_card().save(os.path.join(PROPS, "time_card.webp"), quality=94, method=6)
    cog().save(os.path.join(PROPS, "cog.webp"), quality=94, method=6)
    exit_sign().save(os.path.join(PROPS, "exit.webp"), quality=94, method=6)
    final_card().save(os.path.join(PROPS, "final_card.webp"), quality=94, method=6)
    end_card().save(os.path.join(PROPS, "end_card.webp"), quality=94, method=6)
    price().save(os.path.join(PROPS, "price.webp"), quality=94, method=6)


if __name__ == "__main__":
    main()
