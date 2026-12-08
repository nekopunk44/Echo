"""Гость в зале: силуэт Цензора, который иногда проходит перед киноэкраном (assets/menu/props/guest.webp).

Запуск: python tools/art/booth_guest.py. Лист 4 кадра в ряд: два шага боком, взгляд на зрителя с раскрытыми
ножницами и со сомкнутыми. Кадр 320x400, нижний край уходит за спинки кресел. Светится только прорезь на лице.
"""

import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(REPO, "assets", "menu", "props", "guest.webp")
CELL = (320, 400)
K = 4  # рисуем крупнее и уменьшаем
DARK = (11, 4, 22)
CHECK = (38, 12, 46)
PINK = (255, 46, 136)


def cube(d, x, y, size, look, tilt):
    """Голова-куб Цензора в клетку: look — куда повёрнута (-1…1), 0 — прямо на нас."""
    def at(u, v):  # точка лицевой грани в долях
        px, py = (u - 0.5) * size, (v - 0.5) * size
        return x + px * math.cos(tilt) - py * math.sin(tilt), y + px * math.sin(tilt) + py * math.cos(tilt)

    top = [at(0, 0), at(1, 0), at(1 - 0.16 + look * 0.2, -0.24), at(0.16 + look * 0.2, -0.24)]
    d.polygon(top, fill=DARK)
    d.polygon([at(0, 0), at(1, 0), at(1, 1), at(0, 1)], fill=DARK)
    for i in range(5):
        for j in range(5):
            if (i + j) % 2:
                a, c = i / 5, j / 5
                d.polygon([at(a, c), at(a + 0.2, c), at(a + 0.2, c + 0.2), at(a, c + 0.2)], fill=CHECK)
    return at


def scissors(d, x, y, angle, spread, size):
    for side in (-1, 1):
        a = angle + side * spread
        tip = (x + math.cos(a) * size, y + math.sin(a) * size)
        n = (-math.sin(a), math.cos(a))
        w = size * 0.075
        d.polygon([(x + n[0] * w, y + n[1] * w), tip, (x - n[0] * w, y - n[1] * w)], fill=DARK)
        back = a + math.pi + side * 0.12
        cx, cy = x + math.cos(back) * size * 0.42, y + math.sin(back) * size * 0.42
        r = size * 0.19
        d.line([(x, y), (cx, cy)], fill=DARK, width=int(size * 0.09))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=DARK, width=int(size * 0.075))


def figure(kind):
    w, h = CELL[0] * K, CELL[1] * K
    im = Image.new("RGBA", (w, h), (*DARK, 0))
    d = ImageDraw.Draw(im)
    s = K
    glow = Image.new("L", (w, h), 0)
    g = ImageDraw.Draw(glow)
    if kind < 2:  # идёт вправо, ссутулившись; ножницы несёт перед собой
        d.polygon([(p[0] * s, p[1] * s) for p in ((92, 400), (86, 250), (104, 190), (150, 168), (196, 180), (214, 232), (216, 400))], fill=DARK)
        swing = 14 if kind else -8
        d.line([(188 * s, 214 * s), ((222 + swing) * s, 292 * s), ((262 + swing) * s, 262 * s)], fill=DARK, width=34 * s, joint="curve")
        d.ellipse([(246 + swing) * s, 246 * s, (278 + swing) * s, 278 * s], fill=DARK)
        scissors(d, (268 + swing) * s, 236 * s, -1.25, 0.10, 104 * s)
        d.line([(160 * s, 200 * s), (172 * s, 150 * s)], fill=DARK, width=40 * s)
        at = cube(d, (174 + kind * 3) * s, (116 + kind * 5) * s, 100 * s, 0.5, 0.10)
        slit = [at(0.42, 0.34), at(1.10, 0.34), at(1.10, 0.58), at(0.42, 0.58)]
    else:  # остановился и смотрит прямо на нас
        d.polygon([(p[0] * s, p[1] * s) for p in ((60, 400), (70, 226), (96, 190), (150, 172), (204, 190), (232, 226), (244, 400))], fill=DARK)
        d.line([(222 * s, 232 * s), (268 * s, 292 * s), (262 * s, 218 * s)], fill=DARK, width=34 * s, joint="curve")
        d.ellipse([244 * s, 196 * s, 280 * s, 232 * s], fill=DARK)
        scissors(d, 262 * s, 172 * s, -1.62, 0.42 if kind == 2 else 0.05, 128 * s)
        d.line([(150 * s, 200 * s), (150 * s, 150 * s)], fill=DARK, width=44 * s)
        at = cube(d, 150 * s, 118 * s, 108 * s, 0.0, -0.07 if kind == 2 else 0.07)
        slit = [at(-0.04, 0.32), at(1.04, 0.32), at(1.04, 0.56), at(-0.04, 0.56)]
        d.polygon([(p[0] * s, p[1] * s) for p in ((142, 176), (158, 176), (166, 262), (150, 288), (134, 262))], fill=(70, 12, 50))
    d.polygon(slit, fill=(4, 0, 8))
    if kind >= 2:  # два прищура в прорези
        for side in (0.27, 0.73):
            g.polygon([at(side - 0.13, 0.40 if side < 0.5 else 0.46), at(side + 0.13, 0.46 if side < 0.5 else 0.40), at(side + 0.11, 0.51), at(side - 0.11, 0.51)], fill=255)
    else:
        g.polygon([at(0.84, 0.42), at(1.05, 0.40), at(1.05, 0.51), at(0.84, 0.50)], fill=255)
    # Кромка, по которой бьёт свет экрана из-за спины: иначе в темноте кадра силуэт теряется.
    alpha = im.getchannel("A")
    edge = ImageChops.subtract(alpha, alpha.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(3)))
    im.paste((*PINK, 255), mask=edge.point(lambda v: int(v * 0.8)))
    im.putalpha(ImageChops.lighter(alpha, im.getchannel("A")))
    soft = glow.filter(ImageFilter.GaussianBlur(7 * K)).point(lambda v: min(255, int(v * 1.5)))
    im.paste((*PINK, 255), mask=soft)
    im.paste((255, 226, 240, 255), mask=glow)
    im.putalpha(ImageChops.lighter(alpha, ImageChops.lighter(soft, glow)))
    return im.resize(CELL, Image.LANCZOS)


def main():
    sheet = Image.new("RGBA", (CELL[0] * 4, CELL[1]))
    for i in range(4):
        sheet.paste(figure(i), (CELL[0] * i, 0))
    sheet.save(OUT, quality=92, method=6)
    print(OUT, sheet.size)


if __name__ == "__main__":
    main()
