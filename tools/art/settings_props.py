"""Пульт настроек: щиток проекционной с телевизором, ручкой помех, движками громкости и рубильниками.

    python tools/art/settings_props.py
Сам щиток — одна картинка; всё, что двигается (движок, ручка, шарик рубильника, кнопка), лежит отдельно, стрелки
и лампы рисует игра (ui/settings_ui.gd). Размеры здесь — в единицах игры, готовое в полтора раза крупнее.
"""

import os

import numpy as np
from covers import INK, ROOT, draw_big, rgb, word
from menu_props import raster, worn
from PIL import Image, ImageDraw

PROPS = os.path.join(ROOT, "assets", "menu", "props")
W, H = 692, 1190
K = 2  # рисунок вдвое крупнее единиц игры
SAVE = 0.75  # готовое — полтора к одному: на телефоне в 1080 точек экран шириной 720 растянут ровно так
BODY, TOP, LOW, PIT, EDGE = "#4a2f86", "#7a55c0", "#35206a", "#1c0d33", "#8a68c4"
CREAM, BONE, STEEL = "#fff4e0", "#d9bfa0", "#b9b2d6"
PINK, CYAN, YELLOW, TEAL = "#ff2e88", "#00d8e8", "#ffd23a", "#0a86a4"


def paint(w, h, draw):
    """Холст в единицах игры: draw(d, s), где s переводит единицы в точки."""
    return draw_big(w * K, h * K, lambda d, s: draw(d, lambda *v: s(*(n * K for n in v))))


def wide(n):
    return round(n * K * 2)


def write(image, text, height, middle, colour, weight=900, turn=0.0, width=0):
    """Надпись по центру точки; width — не шире этого."""
    mark = word(text, round(height * K * 1.4), weight)
    k = height * K / mark.height
    if width:
        k = min(k, width * K / mark.width)
    mark = mark.resize((max(1, round(mark.width * k)), max(1, round(mark.height * k))), Image.LANCZOS)
    if turn:
        mark = mark.rotate(turn, Image.BICUBIC, expand=True)
    at = (round(middle[0] * K - mark.width / 2), round(middle[1] * K - mark.height / 2))
    image.paste(Image.new("RGBA", mark.size, (*(int(v) for v in rgb(colour)), 255)), at, mark)


def screw(d, s, x, y, r=8, turn=0.7):
    d.ellipse(s(x - r - 2.5, y - r - 2.5, x + r + 2.5, y + r + 2.5), fill=INK)
    d.ellipse(s(x - r, y - r, x + r, y + r), fill=STEEL)
    c, z = np.cos(turn) * r * 0.8, np.sin(turn) * r * 0.8
    d.line(s(x - c, y - z, x + c, y + z), fill=INK, width=wide(3))


def pit(d, s, x0, y0, x1, y1, r=20, fill=LOW):
    """Углубление в щитке: тушь, тёмный верх, светлая нижняя кромка."""
    d.rounded_rectangle(s(x0, y0 + 4, x1, y1 + 4), wide(r), fill=EDGE)
    d.rounded_rectangle(s(x0, y0, x1, y1), wide(r), fill=INK)
    d.rounded_rectangle(s(x0 + 5, y0 + 10, x1 - 5, y1 - 5), wide(r - 4), fill=fill)


def tape(image, text, middle, size, fill, ink, turn=0.0):
    """Наклейка от ленточного принтера: рваные концы, выдавленные буквы."""
    w, h = size
    rng = np.random.default_rng(len(text) * 7)

    def strip(d, s):
        left = [(2 + rng.uniform(0, 5), y) for y in np.linspace(2, h - 2, 6)]
        right = [(w - 2 - rng.uniform(0, 5), y) for y in np.linspace(h - 2, 2, 6)]
        d.polygon(s(*[v for p in left + right for v in p]), fill=INK)
        d.polygon(s(*[v for p in [(x + 4, np.clip(y, 6, h - 6)) for x, y in left] + [(x - 4, np.clip(y, 6, h - 6)) for x, y in right] for v in p]), fill=fill)

    label = paint(w, h, strip)
    shade = np.asarray(label, np.float32).copy()
    shade[: round(h * K * 0.24), :, :3] += 26 * (shade[: round(h * K * 0.24), :, :3].sum(2, keepdims=True) > 140)
    label = Image.fromarray(np.uint8(np.clip(shade, 0, 255)), "RGBA")
    write(label, text, h * 0.44, (w / 2, h / 2), ink, 850, width=w - 26)
    label = label.rotate(turn, Image.BICUBIC, expand=True)
    image.alpha_composite(label, (round(middle[0] * K - label.width / 2), round(middle[1] * K - label.height / 2)))


# ---------------------------------------------------------------- щиток


def panel():
    def body(d, s):
        for x in (92, 600):  # вводы проводов
            d.rounded_rectangle(s(x - 34, 0, x + 34, 40), wide(8), fill=INK)
            d.rounded_rectangle(s(x - 28, 5, x + 28, 40), wide(5), fill="#5a4a8a")
            d.rectangle(s(x - 28, 5, x - 16, 40), fill=STEEL)
        d.rounded_rectangle(s(0, 22, W, H), wide(36), fill=INK)
        d.rounded_rectangle(s(6, 28, W - 6, H - 6), wide(31), fill=LOW)
        d.rounded_rectangle(s(6, 28, W - 6, H - 18), wide(31), fill=TOP)
        d.rounded_rectangle(s(6, 40, W - 6, H - 18), wide(31), fill=BODY)
        # табличка с названием
        d.rounded_rectangle(s(156, 42, 536, 110), wide(12), fill=INK)
        d.rounded_rectangle(s(161, 47, 531, 105), wide(8), fill=CREAM)
        d.rounded_rectangle(s(167, 53, 525, 99), wide(5), outline=BONE, width=wide(2))
        for x, turn in ((180, 0.4), (512, 1.9)):
            screw(d, s, x, 76, 6, turn)
        for x, y, turn in ((32, 62, 0.5), (W - 32, 62, 2.2), (32, H - 46, 1.2), (W - 32, H - 46, 2.8)):
            screw(d, s, x, y, 10, turn)
        # телевизор
        d.rounded_rectangle(s(24, 126, 468, 432), wide(34), fill=EDGE)
        d.rounded_rectangle(s(24, 122, 468, 428), wide(34), fill=INK)
        d.rounded_rectangle(s(30, 128, 462, 422), wide(29), fill="#2f1a54")
        d.rounded_rectangle(s(40, 138, 452, 412), wide(24), fill=INK)
        # ручка помех: шкала
        pit(d, s, 484, 122, 668, 428, 24)
        for i, a in enumerate((-0.95, 0.0, 0.95)):
            way = np.array([np.sin(a), -np.cos(a)])
            a0, a1 = np.array([576, 306]) + way * 76, np.array([576, 306]) + way * 90
            d.line(s(*a0, *a1), fill=PINK, width=wide(7))
        # движки
        pit(d, s, 24, 446, 668, 756, 24)
        d.line(s(44, 603, 648, 603), fill=INK, width=wide(5))
        d.line(s(44, 607, 648, 607), fill=BODY, width=wide(3))
        for y in (456, 611):
            meter(d, s, 42, y + 14)
            d.rounded_rectangle(s(212, y + 84, 646, y + 104), wide(10), fill=EDGE)
            d.rounded_rectangle(s(212, y + 81, 646, y + 101), wide(10), fill=INK)
            d.rounded_rectangle(s(220, y + 88, 638, y + 95), wide(3), fill="#0a0418")
            for i in range(5):
                x = 244 + i * 92.5
                tall = 8 + i * 3
                d.line(s(x, y + 113, x, y + 113 + tall), fill=CYAN if i else PINK, width=wide(6))
        # рубильники
        for i in range(3):
            x = 24 + i * 218
            pit(d, s, x, 772, x + 208, 1026, 22)
            d.ellipse(s(x + 80, 786, x + 128, 834), fill=INK)
            d.ellipse(s(x + 86, 792, x + 122, 828), fill="#5a4a8a")
            d.rounded_rectangle(s(x + 58, 842, x + 150, 970), wide(20), fill=INK)
            d.rounded_rectangle(s(x + 64, 848, x + 144, 964), wide(15), fill=STEEL)
            d.rounded_rectangle(s(x + 64, 848, x + 144, 860), wide(6), fill="#efeaff")
            d.rounded_rectangle(s(x + 88, 862, x + 120, 950), wide(16), fill=INK)
            d.rounded_rectangle(s(x + 93, 867, x + 115, 945), wide(11), fill="#0a0418")
        # гнездо кнопки, вентиляция по бокам
        pit(d, s, 116, 1042, 576, 1156, 26, PIT)
        for x0 in (62, 592):
            for k in range(3):
                d.rounded_rectangle(s(x0 + k * 15, 1054, x0 + k * 15 + 8, 1128), wide(4), fill=INK)

    image = paint(W, H, body)
    solid = np.asarray(image, np.float32)
    base = np.abs(solid[..., :3] - rgb(BODY)).sum(2) < 10
    deep = np.abs(solid[..., :3] - rgb(LOW)).sum(2) < 10
    image = shaded(image, base, LOW, lambda u, v: 0.10 + 0.42 * np.clip(v * 1.1 - 0.1, 0, 1) + 0.25 * np.clip(u - 0.75, 0, 1))
    image = shaded(image, deep, "#26144e", lambda u, v: 0.20 + 0.32 * np.clip(u * 0.5 + v * 0.7, 0, 1))
    write(image, "НАСТРОЙКИ", 35, (346, 77), "#120a26", 900)
    tape(image, "ПОМЕХИ", (576, 162), (150, 42), PINK, "#ffffff", 1.6)
    tape(image, "МУЗЫКА", (306, 479), (166, 42), TEAL, "#ffffff", -1.0)
    tape(image, "ЗВУКИ", (294, 634), (142, 42), TEAL, "#ffffff", 1.2)
    for i, (text, turn) in enumerate((("ТРЯСКА", 1.4), ("ВИБРАЦИЯ", -1.0), ("ЦИФРЫ УРОНА", 0.8))):
        tape(image, text, (128 + i * 218, 996), (184, 42), YELLOW, "#120a26", turn)
    return worn(scuffed(image, base), 31)


def meter(d, s, x, y):
    """Стрелочный прибор: светлая шкала, красный край. Стрелку рисует игра от точки (x + 74, y + 106)."""
    d.rounded_rectangle(s(x, y, x + 148, y + 118), wide(16), fill=INK)
    d.rounded_rectangle(s(x + 6, y + 6, x + 142, y + 112), wide(11), fill=YELLOW)
    d.rounded_rectangle(s(x + 12, y + 12, x + 136, y + 106), wide(7), fill=INK)
    d.rounded_rectangle(s(x + 16, y + 16, x + 132, y + 102), wide(5), fill=CREAM)
    cx, cy = x + 74, y + 106
    d.arc(s(cx - 72, cy - 72, cx + 72, cy + 72), 222, 294, fill=INK, width=wide(4))
    d.arc(s(cx - 72, cy - 72, cx + 72, cy + 72), 294, 318, fill="#e2204e", width=wide(9))
    for k in range(6):
        a = np.radians(222 + k * 19.2)
        r = 58 if k % 5 else 54
        d.line(s(cx + np.cos(a) * r, cy + np.sin(a) * r, cx + np.cos(a) * 69, cy + np.sin(a) * 69), fill=INK, width=wide(4))


def shaded(image, where, colour, amount):
    """Растр только по краске where."""
    dotted = np.asarray(raster(image, colour, amount, 12))
    a = np.asarray(image).copy()
    a[where] = dotted[where]
    return Image.fromarray(a, "RGBA")


def scuffed(image, where):
    """Сколы и царапины на краске щитка."""
    rng = np.random.default_rng(5)
    marks = Image.new("L", image.size, 0)
    d = ImageDraw.Draw(marks)
    for _ in range(46):
        x, y = rng.uniform(10, W - 10) * K, rng.uniform(40, H - 20) * K
        if rng.uniform() < 0.6:
            a, long = rng.uniform(-0.9, 0.3), rng.uniform(10, 44)
            d.line((x, y, x + np.cos(a) * long, y + np.sin(a) * long), fill=170, width=3)
        else:
            d.polygon([(x + np.cos(t) * rng.uniform(4, 13), y + np.sin(t) * rng.uniform(3, 9)) for t in np.linspace(0, 6.28, 8)[:-1]], fill=255)
    k = (np.asarray(marks, np.float32) / 255.0 * where)[..., None]
    a = np.asarray(image, np.float32).copy()
    a[..., :3] = a[..., :3] * (1 - k * 0.8) + rgb("#9a7ad8") * k * 0.8
    return Image.fromarray(np.uint8(a), "RGBA")


# ---------------------------------------------------------------- то, что двигается


def fader():
    """Колпачок движка: рёбра под палец и розовая черта-указатель."""

    def cap(d, s):
        d.rounded_rectangle(s(0, 0, 60, 76), wide(13), fill=INK)
        d.rounded_rectangle(s(5, 5, 55, 70), wide(9), fill="#a99fcb")
        d.rounded_rectangle(s(5, 5, 55, 60), wide(9), fill="#f4f0ff")
        for y in (12, 19, 46, 53):
            d.line(s(12, y, 48, y), fill="#a99fcb", width=wide(3.4))
        d.rectangle(s(5, 27, 55, 39), fill=PINK)
        d.rectangle(s(5, 25, 55, 27.5), fill=INK)
        d.rectangle(s(5, 38.5, 55, 41), fill=INK)

    return worn(raster(paint(60, 76, cap), "#c9bfe6", lambda u, v: np.clip((u + v - 0.9) * 0.8, 0, 0.5) * ((v < 0.32) | (v > 0.54)) * (u > 0.1) * (u < 0.9) * (v < 0.78), 9), 32)


def knob():
    """Ручка помех: гранёный край, указатель смотрит вверх."""
    n, c = 140, 70

    def draw(d, s):
        def ring(r, fill):
            d.ellipse(s(c - r, c - r, c + r, c + r), fill=fill)

        turn = np.linspace(0, 2 * np.pi, 121)
        for mean, fill in ((64, INK), (58, "#e8a51e")):  # волнистый край под пальцы
            r = mean + 5 * np.cos(turn * 12)
            d.polygon(s(*[v for a, q in zip(turn, r) for v in (c + np.sin(a) * q, c - np.cos(a) * q)]), fill=fill)
        ring(52, YELLOW)
        ring(43, INK)
        ring(38, "#ffe27a")
        d.rounded_rectangle(s(c - 9, 5, c + 9, 62), wide(9), fill=INK)
        d.rounded_rectangle(s(c - 4.5, 10, c + 4.5, 57), wide(4), fill=PINK)

    return worn(raster(paint(n, n, draw), "#e8861a", lambda u, v: np.clip((u + v - 0.95) * 0.9, 0, 0.6) * (np.hypot(u - 0.5, v - 0.5) < 0.40), 9), 33)


def ball():
    """Шарик на рычаге рубильника."""

    def draw(d, s):
        d.ellipse(s(0, 0, 60, 60), fill=INK)
        d.ellipse(s(5, 5, 55, 55), fill="#d3176c")
        d.ellipse(s(5, 4, 53, 50), fill=PINK)
        d.ellipse(s(15, 11, 31, 23), fill="#ffd0e4")

    return raster(paint(60, 60, draw), "#d3176c", lambda u, v: np.clip((u + v - 0.9) * 1.1, 0, 0.7) * (np.hypot(u - 0.5, v - 0.5) < 0.40), 8)


def done():
    """Кнопка «Готово»: такая же розовая плита, как у табельных часов."""
    w, h = 440, 98

    def draw(d, s):
        d.rounded_rectangle(s(0, 0, w, h), wide(20), fill=INK)
        d.rounded_rectangle(s(5, 5, w - 5, h - 5), wide(15), fill="#a80f55")
        d.rounded_rectangle(s(5, 5, w - 5, h - 14), wide(15), fill="#ff74ae")
        d.rounded_rectangle(s(5, 13, w - 5, h - 14), wide(15), fill=PINK)

    image = raster(paint(w, h, draw), "#d3176c", lambda u, v: np.clip((v - 0.35) * 1.1, 0, 0.5) * (u > 0.03) * (u < 0.97) * (v < 0.80) * (v > 0.2), 11)
    write(image, "ГОТОВО", 29, (w / 2, 46), "#fff8ff", 900)
    return worn(image, 34)


# ---------------------------------------------------------------- испытательная таблица


def test_card():
    """Настроечная таблица на экране: сетка, цветные полосы, в круге Лео."""
    w, h = 408, 272
    bars = ("#fff4e0", "#ffd23a", "#00d8e8", "#3ad88a", "#ff2e88", "#e2204e", "#5a3ad8")

    def draw(d, s):
        d.rectangle(s(0, 0, w, h), fill="#4a3a78")
        for x in range(12, w, 32):
            d.line(s(x, 0, x, h), fill="#cfc4ee", width=wide(1.6))
        for y in range(8, h, 32):
            d.line(s(0, y, w, y), fill="#cfc4ee", width=wide(1.6))
        for i, c in enumerate(bars):
            d.rectangle(s(44 + i * 45.7, 40, 44 + (i + 1) * 45.7, 136), fill=c)
        for i in range(8):
            v = round(20 + i * 30)
            d.rectangle(s(44 + i * 40, 136, 44 + (i + 1) * 40, 184), fill=(v, round(v * 0.95), min(255, v + 18)))
        d.rectangle(s(44, 184, 364, 232), fill="#120a26")
        d.ellipse(s(w / 2 - 117, h / 2 - 117, w / 2 + 117, h / 2 + 117), outline="#fff8ff", width=wide(5))
        d.ellipse(s(w / 2 - 76, h / 2 - 82, w / 2 + 76, h / 2 + 70), fill="#fff8ff")
        d.ellipse(s(w / 2 - 70, h / 2 - 76, w / 2 + 70, h / 2 + 64), fill="#7a55c0")

    image = paint(w, h, draw)
    leo = Image.open(os.path.join(ROOT, "assets", "heroes", "clerk.png")).convert("RGBA")
    leo = leo.crop(leo.getbbox())
    leo = leo.crop((0, 0, leo.width, round(leo.height * 0.42)))
    wide_to = 168 * K
    leo = leo.resize((wide_to, round(leo.height * wide_to / leo.width)), Image.LANCZOS)
    hole = Image.new("L", image.size, 0)
    ImageDraw.Draw(hole).ellipse([(w / 2 - 70) * K, (h / 2 - 76) * K, (w / 2 + 70) * K, (h / 2 + 64) * K], fill=255)
    ImageDraw.Draw(hole).rectangle([(w / 2 - 100) * K, 0, (w / 2 + 100) * K, (h / 2 - 6) * K], fill=255)
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    layer.paste(leo, (round(w * K / 2 - leo.width / 2), round((h / 2 - 90) * K)), leo)
    layer.putalpha(Image.fromarray(np.uint8(np.asarray(layer.getchannel("A"), np.float32) * np.asarray(hole, np.float32) / 255)))
    image.alpha_composite(layer)
    write(image, "ECHO", 22, (w / 2, 217), "#fff8ff", 900)
    return image


def main():
    for name, image in (("panel", panel()), ("fader", fader()), ("knob", knob()), ("ball", ball()), ("done", done()), ("card", test_card())):
        size = (round(image.width * SAVE), round(image.height * SAVE))
        image.resize(size, Image.LANCZOS).save(os.path.join(PROPS, "settings_%s.webp" % name), quality=94, method=6)
        print(name, size)


if __name__ == "__main__":
    main()
