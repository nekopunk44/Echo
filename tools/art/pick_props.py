"""Экран выбора плёнки: билеты четырёх цветов, заголовки с кругом киноотсчёта и рулон переброса.

    python tools/art/pick_props.py
Картинку вещи, текст, пробитые уровни, цифру и лампочки рисует игра (ui/ticket.gd, ui/levelup_ui.gd). Размеры — в единицах
игры, готовое в полтора раза крупнее.
"""

import os

import numpy as np
from covers import INK, rgb, word
from menu_props import raster, worn
from PIL import Image, ImageDraw, ImageFilter
from settings_props import PROPS, SAVE, K, paint, wide

W, H = 672, 250
STUB = 214  # корешок с картинкой, дальше линия отрыва
PAPER, SHADE, LINE = "#fdf0d8", "#ecd2a8", "#d9bfa0"
KINDS = {  # цвет корешка, его светлая полоса, тёмный растр
    "weapon": ("#12b4c6", "#7ff0f4", "#0a7f96"),
    "film": ("#ff2e88", "#ff8abb", "#c4155f"),
    "echo": ("#8a62ea", "#c3a8ff", "#5e3cb4"),
    "gold": ("#ffbe26", "#fff0a0", "#e08a14"),
}


def ticket(kind):
    face, light, deep = KINDS[kind]

    def shape(d, s, grow, stub, paper):
        g = grow
        d.rounded_rectangle(s(8 - g, 8 - g, W - 8 + g, H - 12 + g), wide(12), fill=paper)
        d.rounded_rectangle(s(8 - g, 8 - g, STUB, H - 12 + g), wide(12), fill=stub)
        d.rectangle(s(STUB - 20, 8 - g, STUB, H - 12 + g), fill=stub)

    def draw(d, s):
        shape(d, s, 6, INK, INK)
        d.rounded_rectangle(s(2, 14, W - 2, H - 2), wide(16), fill=INK)
        shape(d, s, 0, face, PAPER)
        d.rectangle(s(20, 14, STUB - 14, 22), fill=light)
        d.rounded_rectangle(s(24, 34, STUB - 26, H - 34), wide(18), outline=light, width=wide(3))
        d.rectangle(s(STUB + 26, 60, W - 74, 62), fill=LINE)
        d.rectangle(s(STUB + 2, H - 22, W - 10, H - 13), fill=SHADE)
        # штрихкод на правом крае
        rng = np.random.default_rng(3)
        y = 30.0
        while y < H - 40:
            t = rng.choice((2.0, 3.0, 5.0))
            d.rectangle(s(W - 50, y, W - 24, y + t), fill="#3a2a4a")
            y += t + rng.choice((2.0, 3.0, 4.5))
        for k in range(13):  # линия отрыва
            d.ellipse(s(STUB - 3.5, 24 + k * 16.4, STUB + 3.5, 31 + k * 16.4), fill=INK)

    image = paint(W, H, draw)
    a = np.asarray(image, np.float32)
    stub = np.abs(a[..., :3] - rgb(face)).sum(2) < 12
    page = np.abs(a[..., :3] - rgb(PAPER)).sum(2) < 12
    dotted = np.asarray(raster(image, deep, lambda u, v: np.clip((v - 0.25) * 0.9, 0, 0.55), 13))
    paper = np.asarray(raster(image, SHADE, lambda u, v: np.clip((v - 0.55) * 0.8, 0, 0.3), 11))
    out = np.asarray(image).copy()
    out[stub], out[page] = dotted[stub], paper[page]
    # выкусы по краям и у линии отрыва
    cut = Image.new("L", image.size, 255)
    d = ImageDraw.Draw(cut)
    rim = Image.new("L", image.size, 0)
    e = ImageDraw.Draw(rim)
    bites = [(STUB, 0, 15), (STUB, H, 17)] + [(x, 30 + k * 31.5, 8) for x in (0, W) for k in range(7)]
    for x, y, r in bites:
        d.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=0)
        e.ellipse([(x - r - 6) * K, (y - r - 6) * K, (x + r + 6) * K, (y + r + 6) * K], fill=255)
    edge = np.asarray(rim) > 128
    out[edge & (out[..., 3] > 0), :3] = INK
    out[..., 3] = np.minimum(out[..., 3], np.asarray(cut))
    return worn(Image.fromarray(out, "RGBA"), 71)


def heading(small, large, width):
    """Заголовок выбора двумя строками: кремовые буквы с растром, тушь, голубой и розовый сдвиг, как на экране смерти."""
    w, h = width * K, 168 * K
    letters = Image.new("L", (w, h), 0)
    for text, tall, x, y in ((small, 44, 16, 14), (large, 78, 16, 70)):
        mark = word(text, 400, 900, lean=0.10)
        wide_to = round(mark.width * tall * K / mark.height * (1.0 if text == small else 0.94))
        letters.paste(mark.resize((min(wide_to, w - 34 * K), tall * K), Image.LANCZOS), (x * K, y * K))

    def fat(mask, r):
        return mask.filter(ImageFilter.GaussianBlur(r * 0.55)).point(lambda n: 255 if n > 14 else 0).filter(ImageFilter.GaussianBlur(1.2))

    page = np.zeros((h, w, 4), np.float32)

    def lay(mask, colour, shift=(0, 0)):
        m = np.roll(np.asarray(mask, np.float32) / 255.0, (shift[1] * K, shift[0] * K), (0, 1))[..., None]
        page[..., :3] = page[..., :3] * (1 - m) + rgb(colour) * m
        page[..., 3:] = np.maximum(page[..., 3:], m * 255)

    rim = fat(letters, 9 * K)
    lay(rim, "#00d8e8", (-5, 3))
    lay(rim, "#ff2e88", (5, 3))
    lay(rim, "#120a26")
    lay(letters, "#fff4e0")
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    p, q = (u * 0.83 + v * 0.56) / 13, (v * 0.83 - u * 0.56) / 13
    top = np.where(v < 64 * K, (v / K - 14) / 44, (v / K - 70) / 78)
    low = np.clip(top - 0.30, 0, 0.60)
    dot = np.clip((low * 1.15 - np.hypot(p - np.round(p), q - np.round(q)) * 1.42) / 0.14 + 0.5, 0, 1) * (low > 0.02)
    lay(Image.fromarray(np.uint8(dot * np.asarray(letters, np.float32))), "#ffb02e")
    return Image.fromarray(np.uint8(np.clip(page, 0, 255)), "RGBA")


def leader():
    """Круг киноотсчёта в золотой раме с гнёздами под лампочки: цифру, стрелку и свет рисует игра."""
    n, c = 176, 88

    def draw(d, s):
        def disc(r, fill):
            d.ellipse(s(c - r, c - r, c + r, c + r), fill=fill)

        disc(87, INK)
        disc(81, "#c46a10")
        disc(80, "#ffbe26")
        disc(64, INK)
        disc(58, "#fff4e0")
        for r in (50, 41):
            d.ellipse(s(c - r, c - r, c + r, c + r), outline="#cdb48c", width=wide(2.6))
        d.rectangle(s(c - 1.4, c - 58, c + 1.4, c + 58), fill="#cdb48c")
        d.rectangle(s(c - 58, c - 1.4, c + 58, c + 1.4), fill="#cdb48c")
        for k in range(16):
            a = k * np.pi / 8
            x, y = c + np.sin(a) * 72, c - np.cos(a) * 72
            d.ellipse(s(x - 6, y - 6, x + 6, y + 6), fill=INK)

    return worn(raster(paint(n, n, draw), "#e08a14", lambda u, v: np.clip((u + v - 0.8) * 0.7, 0, 0.5) * (np.hypot(u - 0.5, v - 0.5) > 0.37), 10), 74)


def roll():
    """Клавиша переброса: рулон билетов сбоку и сам билет-кнопка."""
    w, h = 372, 96

    def draw(d, s):
        d.rounded_rectangle(s(40, 10, w, h - 4), wide(14), fill=INK)
        d.rounded_rectangle(s(40, 16, w - 6, h - 10), wide(9), fill="#a3123f")
        d.rounded_rectangle(s(40, 16, w - 6, h - 17), wide(9), fill="#ff5a5f")
        d.rectangle(s(90, 21, w - 22, 26), fill="#ffa8a0")
        d.ellipse(s(0, 0, 92, 92), fill=INK)
        d.ellipse(s(6, 6, 86, 86), fill="#ff5a5f")
        for r in (33, 26):
            d.ellipse(s(46 - r, 46 - r, 46 + r, 46 + r), outline="#a3123f", width=wide(2.4))
        d.ellipse(s(28, 28, 64, 64), fill=INK)
        d.ellipse(s(34, 34, 58, 58), fill=PAPER)

    image = raster(paint(w, h, draw), "#c4203c", lambda u, v: np.clip((v - 0.45) * 0.9, 0, 0.4) * (u > 0.24) * (u < 0.96) * (v < 0.8), 11)
    a = np.asarray(image).copy()
    cut = Image.new("L", image.size, 255)
    for k in range(4):
        y = 24 + k * 17
        ImageDraw.Draw(cut).ellipse([(w - 6) * K, (y - 5) * K, (w + 6) * K, (y + 5) * K], fill=0)
    a[..., 3] = np.minimum(a[..., 3], np.asarray(cut))
    return worn(Image.fromarray(a, "RGBA"), 73)


def main():
    made = {"ticket_" + kind: ticket(kind) for kind in KINDS} | {"ticket_roll": roll(), "pick_leader": leader(), "pick_level": heading("НОВЫЙ", "УРОВЕНЬ", 500), "pick_film": heading("СВЕЖАЯ", "ПЛЁНКА", 500)}
    for name, image in made.items():
        size = (round(image.width * SAVE), round(image.height * SAVE))
        image.resize(size, Image.LANCZOS).save(os.path.join(PROPS, name + ".webp"), quality=94, method=6)
        print(name, size)


if __name__ == "__main__":
    main()
