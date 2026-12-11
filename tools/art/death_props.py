"""Экран смерти: лента с последним кадром, липкая лента-склейка, хлопушка «ЗАНОВО» и порванный заголовок.

    python tools/art/death_props.py
Снимок боя в окне кадра, разрыв, огонь и надписи рисует игра (ui/torn_film.gd, ui/splice_tape.gd, ui/rewind_ui.gd).
Размеры — в единицах игры, готовое в полтора раза крупнее.
"""

import os

import numpy as np
from covers import INK, rgb, word
from menu_props import raster, worn
from PIL import Image, ImageDraw, ImageFilter
from settings_props import PROPS, SAVE, K, paint, wide

FILM_W, PITCH = 600, 660  # ширина ленты и шаг кадра
WINDOW = (65, 20, 535, 640)  # окно кадра на плитке


def film():
    """Плитка ленты на один кадр: перфорация, окно насквозь, краевая печать. Сверху и снизу стыкуется сама с собой."""

    def body(d, s):
        d.rectangle(s(0, 0, FILM_W, PITCH), fill=INK)
        d.rectangle(s(7, 0, FILM_W - 7, PITCH), fill="#43203f")
        d.rectangle(s(7, 0, 13, PITCH), fill="#8a4a68")
        d.rectangle(s(FILM_W - 13, 0, FILM_W - 7, PITCH), fill="#2c1230")
        for k in range(12):
            y = 27.5 + k * 55
            for x in (35, FILM_W - 35):
                d.rounded_rectangle(s(x - 17, y - 16, x + 17, y + 16), wide(9), fill=INK)
                d.rounded_rectangle(s(x - 12, y - 11, x + 12, y + 11), wide(5), fill="#ffe2ae")
                d.rounded_rectangle(s(x - 12, y - 11, x + 12, y - 5), wide(3), fill="#c98a5a")
        x0, y0, x1, y1 = WINDOW
        d.rounded_rectangle(s(x0 - 7, y0 - 7, x1 + 7, y1 + 7), wide(22), fill=INK)

    image = paint(FILM_W, PITCH, body)
    solid = np.abs(np.asarray(image, np.float32)[..., :3] - rgb("#43203f")).sum(2) < 10
    dotted = np.asarray(raster(image, "#2c1230", lambda u, v: 0.16 + 0.3 * u, 12))
    a = np.asarray(image).copy()
    a[solid] = dotted[solid]
    rng = np.random.default_rng(61)
    for _ in range(26):  # царапины вдоль хода ленты
        x, y, long = rng.integers(20, FILM_W * K - 20), rng.integers(0, PITCH * K - 200), rng.integers(40, 200)
        strip = a[y : y + long, x : x + 2, :3]
        a[y : y + long, x : x + 2, :3] = np.uint8(strip * 0.6 + rgb("#b07a94") * 0.4)
    hole = Image.new("L", image.size, 255)
    x0, y0, x1, y1 = (n * K for n in WINDOW)
    ImageDraw.Draw(hole).rounded_rectangle((x0, y0, x1, y1), 16 * K, fill=0)
    a[..., 3] = np.uint8(np.asarray(hole.filter(ImageFilter.GaussianBlur(1)), np.float32))
    return Image.fromarray(a, "RGBA")


def tape(face, light, deep, seed):
    """Кусок липкой ленты для склейки: концы оторваны зубчиками, по верху блик."""
    w, h = 612, 138
    rng = np.random.default_rng(seed)
    ends = [[(8 + (13 if i % 2 else 0) + rng.uniform(-3, 3), y) for i, y in enumerate(np.linspace(6, h - 10, 13))] for _ in range(2)]

    def draw(d, s):
        def sheet(grow, drop, fill):
            left = [(x - grow, y + drop) for x, y in ends[0]]
            right = [(w - x + grow, y + drop) for x, y in reversed(ends[1])]
            left[0], left[-1] = (left[0][0], left[0][1] - grow), (left[-1][0], left[-1][1] + grow)
            right[0], right[-1] = (right[0][0], right[0][1] + grow), (right[-1][0], right[-1][1] - grow)
            d.polygon(s(*[v for p in left + right for v in p]), fill=fill)

        sheet(6, 4, INK)
        sheet(6, 0, INK)
        sheet(0, 0, face)
        d.rectangle(s(26, 13, w - 26, 24), fill=light)
        d.rectangle(s(26, h - 25, w - 26, h - 19), fill=deep)

    image = paint(w, h, draw)
    solid = np.abs(np.asarray(image, np.float32)[..., :3] - rgb(face)).sum(2) < 10
    dotted = np.asarray(raster(image, deep, lambda u, v: np.clip((v - 0.30) * 0.8, 0, 0.42), 12))
    a = np.asarray(image).copy()
    a[solid] = dotted[solid]
    return worn(Image.fromarray(a, "RGBA"), seed)


def slate():
    """Хлопушка «ЗАНОВО»: чёрная доска в деревянной раме; планку игра рисует отдельно."""
    w, h = 320, 150

    def draw(d, s):
        d.rounded_rectangle(s(0, 0, w, h), wide(16), fill=INK)
        d.rounded_rectangle(s(6, 6, w - 6, h - 6), wide(11), fill="#c0563a")
        d.rounded_rectangle(s(6, 6, w - 6, 16), wide(6), fill="#f08a55")
        d.rounded_rectangle(s(16, 18, w - 16, h - 16), wide(8), fill=INK)
        d.rounded_rectangle(s(20, 22, w - 20, h - 20), wide(6), fill="#2b2350")
        for x, y in ((11, 12), (w - 11, 12), (11, h - 11), (w - 11, h - 11)):
            d.ellipse(s(x - 3.5, y - 3.5, x + 3.5, y + 3.5), fill=INK)

    image = paint(w, h, draw)
    a = np.asarray(image, np.float32).copy()
    board = np.abs(a[..., :3] - rgb("#2b2350")).sum(2) < 10
    rng = np.random.default_rng(8)
    fog = Image.fromarray(np.uint8(rng.uniform(size=(9, 20)) * 255)).resize((image.width, image.height), Image.BICUBIC)  # стёртый мел
    a[board, :3] += (np.asarray(fog, np.float32)[board, None] / 255.0 - 0.35) * 34
    return worn(Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA"), 62)


def stick():
    w, h = 320, 44

    def draw(d, s):
        d.rounded_rectangle(s(0, 0, w, h), wide(12), fill=INK)
        d.rounded_rectangle(s(6, 6, w - 6, h - 6), wide(7), fill="#fff4fa")
        for x in range(-30, w, 62):
            d.polygon(s(x + 22, 6, x + 52, 6, x + 32, h - 6, x + 2, h - 6), fill="#2a1240")
        d.rounded_rectangle(s(1, 1, w - 1, h - 1), wide(11), outline=INK, width=wide(10))
        d.ellipse(s(10, 11, 32, 33), fill=INK)
        d.ellipse(s(14, 15, 28, 29), fill="#ffd23a")

    return worn(paint(w, h, draw), 63)


def title():
    """«ОБРЫВ ПЛЁНКИ» двумя строками; буквы разорваны, края рваные и обожжённые, правая часть сползла."""
    w, h = 660 * K, 300 * K
    letters = Image.new("L", (w, h), 0)
    for text, wide_to, x, y in (("ОБРЫВ", 480, 34, 26), ("ПЛЁНКИ", 580, 44, 150)):
        mark = word(text, 400, 900, lean=0.10)
        tall = (118 if text == "ОБРЫВ" else 128) * K
        letters.paste(mark.resize((wide_to * K, tall), Image.LANCZOS), (x * K, y * K))

    def fat(mask, r):
        return mask.filter(ImageFilter.GaussianBlur(r * 0.55)).point(lambda v: 255 if v > 14 else 0).filter(ImageFilter.GaussianBlur(1.2))

    page = np.zeros((h, w, 4), np.float32)

    def lay(mask, colour, shift=(0, 0)):
        m = np.asarray(mask, np.float32) / 255.0
        m = np.roll(m, (shift[1] * K, shift[0] * K), (0, 1))[..., None]
        page[..., :3] = page[..., :3] * (1 - m) + rgb(colour) * m
        page[..., 3:] = np.maximum(page[..., 3:], m * 255)

    rim = fat(letters, 11 * K)
    lay(rim, "#00d8e8", (-6, 3))
    lay(rim, "#ff2e88", (6, 3))
    lay(rim, "#120a26")
    lay(letters, "#fff4e0")
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    p, q = (u * 0.83 + v * 0.56) / 15, (v * 0.83 - u * 0.56) / 15
    low = np.clip((v / h * 2) % 1 - 0.25, 0, 0.62)
    dot = np.clip((low * 1.15 - np.hypot(p - np.round(p), q - np.round(q)) * 1.42) / 0.14 + 0.5, 0, 1) * (low > 0.02)
    lay(Image.fromarray(np.uint8(dot * np.asarray(letters, np.float32))), "#ff9a4a")
    image = Image.fromarray(np.uint8(np.clip(page, 0, 255)), "RGBA")
    # разрыв: ломаная сверху вниз наискось
    rng = np.random.default_rng(12)
    line = [(400 * K + rng.uniform(-15, 15) * K - i * 9 * K, y) for i, y in enumerate(np.linspace(0, h, 17))]
    side = Image.new("L", (w, h), 0)
    ImageDraw.Draw(side).polygon([(0, 0), *line, (0, h)], fill=255)
    left = np.asarray(side, np.float32) / 255.0
    right = 1 - left
    out = Image.new("RGBA", (w, h + 24 * K), (0, 0, 0, 0))
    for part, turn, at in ((left, 1.2, (-6, 0)), (right, -2.4, (12, 16))):
        a = np.asarray(image, np.float32).copy()
        near = np.asarray(Image.fromarray(np.uint8((1 - part) * 255)).filter(ImageFilter.GaussianBlur(5 * K)), np.float32) / 255.0
        for edge, colour in ((0.10, "#7a2a12"), (0.24, "#ff7a1a"), (0.38, "#ffe27a")):
            k = np.clip((near - edge) / 0.04, 0, 1)[..., None]
            a[..., :3] = a[..., :3] * (1 - k) + rgb(colour) * k
        a[..., 3] *= part
        piece = Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA").rotate(turn, Image.BICUBIC)
        place = Image.new("RGBA", out.size, (0, 0, 0, 0))
        place.paste(piece, (at[0] * K, at[1] * K))
        out = Image.alpha_composite(out, place)
    return out


def main():
    made = {
        "film": film(),
        "tape": tape("#ffd23a", "#fff0a0", "#e8961e", 64),
        "tape_off": tape("#6a5a8e", "#8a7ab0", "#4a3a6c", 64),
        "slate": slate(),
        "stick": stick(),
        "title": title(),
    }
    for name, image in made.items():
        size = (round(image.width * SAVE), round(image.height * SAVE))
        image.resize(size, Image.LANCZOS).save(os.path.join(PROPS, "death_%s.webp" % name), quality=94, method=6)
        print(name, size)


if __name__ == "__main__":
    main()
