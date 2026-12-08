"""Вещи героев для киноплёнки: комиксовый рисунок поверх съёмки tools/blender/hero_things.py.

    python tools/art/hero_things.py <папка со съёмкой>
Пишет assets/heroes/thing_<герой>.webp под кадр плёнки 158 на 106 (ui/film_strip.gd).
"""

import os
import sys

import numpy as np
from hero_print import printed
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
HEROES = ("clerk", "courier", "guard", "projectionist")


GLINTS = {"clerk": ((244, 30, 14), (86, 188, 9)), "courier": ((214, 100, 9),), "guard": ((128, 58, 10), (232, 160, 17)), "projectionist": ((62, 34, 13), (112, 118, 7))}


def dotted(mask, pitch=8.0):
    """Тень растром: точки растут вместе с маской."""
    h, w = mask.shape
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    p, q = (u + v) / pitch / 1.414, (v - u) / pitch / 1.414
    d = np.hypot(p - np.round(p), q - np.round(q)) * 1.42
    return np.clip((mask * 1.2 - d) / 0.22 + 0.5, 0, 1) * (mask > 0.03)


def star(d, x, y, far, fill, k=4):
    points = []
    for i in range(8):
        a, r = i * np.pi / 4, far if i % 2 == 0 else far * 0.24
        points.append(((x + np.cos(a) * r) * k, (y + np.sin(a) * r) * k))
    d.polygon(points, fill=fill)


def speed(size):
    """Ветер за пяткой конька и искры из-под заднего колеса: лёгкие штрихи без туши, они не спорят с ботинком."""
    layer = Image.new("RGBA", (size[0] * 4, size[1] * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x0, x1, y, thick, fill in (
        (4, 122, 34, 3.2, (255, 255, 255, 235)), (30, 118, 46, 1.6, (120, 245, 255, 220)), (-6, 124, 62, 5.0, (255, 210, 58, 255)), (44, 122, 75, 1.8, (255, 255, 255, 220)),
        (10, 120, 92, 3.6, (255, 140, 196, 250)), (52, 118, 105, 1.6, (255, 255, 255, 220)), (-6, 126, 122, 4.2, (120, 245, 255, 245)),
    ):
        rise = (x1 - x0) * 0.045  # чуть вверх, как сам конёк
        d.polygon([(x0 * 4, (y + rise) * 4), (x1 * 4, (y - thick) * 4), ((x1 + 5) * 4, y * 4), (x1 * 4, (y + thick) * 4)], fill=fill)
    for x, y, far in ((92, 178, 12), (66, 190, 8), (78, 162, 7), (50, 174, 10), (30, 192, 6), (104, 196, 7)):
        star(d, x, y, far + 2.6, (18, 10, 38, 255))
        star(d, x, y, far, (255, 236, 130, 255))
    return layer.resize(size, Image.LANCZOS)


LENS = (229, 160)  # где на картинке стекло фонаря
BEAM = ((330, 34), (420, 120), (420, 260), (300, 250))  # куда расходится луч


def beam(size):
    """Луч фонаря: у стекла плотный, дальше рассыпается растром; в нём летают пылинки."""
    layer = Image.new("L", (size[0] * 2, size[1] * 2), 0)
    d = ImageDraw.Draw(layer)
    d.polygon([((LENS[0] + 2) * 2, (LENS[1] - 21) * 2), *[(x * 2, y * 2) for x, y in BEAM], ((LENS[0] + 6) * 2, (LENS[1] + 21) * 2)], fill=255)
    cone = np.asarray(layer.resize(size, Image.LANCZOS), np.float32) / 255.0
    v, u = np.mgrid[0 : size[1], 0 : size[0]].astype(np.float32)
    far = np.hypot(u - LENS[0], v - LENS[1])
    page = np.zeros((size[1], size[0], 4), np.uint8)
    page[..., :3] = (255, 236, 120)
    page[..., 3] = np.uint8(np.clip(cone * np.maximum(np.clip(0.80 - far / 210, 0.18, 1), dotted(cone * np.clip(1.05 - far / 170, 0.12, 0.95), 7.5) * 0.9), 0, 1) * 255)
    image = Image.fromarray(page, "RGBA")
    dust = Image.new("RGBA", (size[0] * 4, size[1] * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(dust)
    for x, y, r in ((296, 112, 2.2), (312, 150, 1.6), (283, 140, 1.4), (304, 186, 2.0), (322, 92, 1.5), (318, 206, 1.4), (290, 170, 1.2)):
        d.ellipse(((x - r) * 4, (y - r) * 4, (x + r) * 4, (y + r) * 4), fill=(255, 255, 255, 255))
    image.alpha_composite(dust.resize(size, Image.LANCZOS))
    return image


def staged(picture, hero):
    """Предмет отбрасывает тень на фон кадра, на гранях искры — он выходит из плоскости плёнки."""
    solid = picture.getchannel("A")
    drop = Image.new("L", picture.size, 0)
    drop.paste(solid, (13, 15))
    drop = np.asarray(drop.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255.0
    page = np.zeros((picture.height, picture.width, 4), np.uint8)
    page[..., :3] = (18, 8, 44)
    page[..., 3] = np.uint8(dotted(np.clip(drop * 0.95, 0, 0.85)) * 190)
    page = Image.fromarray(page, "RGBA")
    if hero == "courier":
        page.alpha_composite(speed(picture.size))
    if hero == "guard":
        page.alpha_composite(beam(picture.size))
    page.alpha_composite(picture)
    glint = Image.new("RGBA", (picture.width * 4, picture.height * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(glint)
    for x, y, far in GLINTS[hero]:
        star(d, x, y, far, (255, 255, 255, 255))
    page.alpha_composite(glint.resize(picture.size, Image.LANCZOS))
    return page


def main():
    for hero in sys.argv[2:] or HEROES:
        base = os.path.join(sys.argv[1], "thing_%s_idle_thing_00_" % hero)
        if not os.path.exists(base + "ink.png"):
            continue
        picture = printed(base + "ink.png", base + "lit.png", base + "flow.png", 1320, 3, True, True)
        # По самому краю лежит след сдвига красок: он срезается, а лента и луч по-прежнему доходят до края кадра.
        edge = picture.crop((5, 4, picture.width - 5, picture.height - 4)).resize(picture.size, Image.LANCZOS)
        edge = staged(edge, hero)
        edge.save(os.path.join(ROOT, "assets", "heroes", "thing_%s.webp" % hero), quality=94, method=6)
        print(hero, picture.size)


if __name__ == "__main__":
    main()
