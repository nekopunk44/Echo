"""Вырезает персонажа с ровного цветного фона (картинки из генератора) и готовит спрайт врага для игры.

Фон — область цвета фона, связанная с краями картинки: розовые детали внутри персонажа обведены тёмным
контуром и не пропадают. Край маски поджимается на 2 px (там фон смешан с контуром) и сглаживается.
Рядом пишется силуэт: белая заливка той же формы, ею игра подсвечивает врага при попадании.

    python tools/art/cutout.py <исходник.png> <имя>   ->  assets/enemy_<имя>.png и _silhouette.png
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HEIGHT = 420  # как у старых спрайтов врагов
CLOSE = 70  # насколько цвет может отличаться от фона, чтобы считаться фоном
ENCLOSED = 35  # фон, запертый внутри (между спицами, руками): только почти точный цвет фона


def cutout(src):
    img = Image.open(src).convert("RGB")
    a = np.asarray(img).astype(int)
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = np.median(border, axis=0)
    dist = np.linalg.norm(a - bg, axis=2)
    close = dist < CLOSE
    mask = Image.fromarray(np.where(close, 255, 0).astype(np.uint8)).copy()  # без copy() заливка не пишет в массив
    w, h = mask.size
    for x in range(0, w, 8):  # заливка от всех краёв: фон — только то, что связано с краем
        for y in (0, h - 1):
            if mask.getpixel((x, y)) == 255:
                ImageDraw.floodfill(mask, (x, y), 128)
    for y in range(0, h, 8):
        for x in (0, w - 1):
            if mask.getpixel((x, y)) == 255:
                ImageDraw.floodfill(mask, (x, y), 128)
    hole = (np.asarray(mask) == 128) | (dist < ENCLOSED)
    alpha = Image.fromarray(np.where(hole, 0, 255).astype(np.uint8))
    alpha = alpha.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.0))
    out = img.convert("RGBA")
    out.putalpha(alpha)
    return out.crop(alpha.getbbox())


def main():
    src, name = sys.argv[1], sys.argv[2]
    root = os.path.join(os.path.dirname(__file__), "..", "..", "assets")
    sprite = cutout(src)
    sprite = sprite.resize((round(sprite.width * HEIGHT / sprite.height), HEIGHT), Image.LANCZOS)
    sprite.save(os.path.join(root, "enemy_%s.png" % name))
    sil = Image.new("RGBA", sprite.size, (255, 255, 255, 0))
    sil.putalpha(sprite.getchannel("A"))
    sil.save(os.path.join(root, "enemy_%s_silhouette.png" % name))
    print(name, sprite.size)


if __name__ == "__main__":
    main()
