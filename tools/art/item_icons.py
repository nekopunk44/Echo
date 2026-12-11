"""Лист картинок вещей assets/upgrades.webp: комиксовый рисунок поверх съёмки tools/blender/item_icons.py, 6 в ряд.

    python tools/art/item_icons.py <папка со съёмкой>
Номер клетки — поле icon в weapons/upgrades.gd, порядок — ORDER.
"""

import os
import sys

import numpy as np
from hero_print import printed
from PIL import Image, ImageChops, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
CELL = 256
INK = (18, 10, 38)
ORDER = (
    "cassette", "bat", "remote", "flashlight", "popgun", "pricetags", "flash", "rewind", "homerun", "stopframe", "clearance", "brightness", "highspeed", "wide", "fastrewind",
    "magnet", "armor", "syncmode", "echoamp", "resonance", "overclock_speed", "intermission", "overclock_damage", "overclock_rate",
)


def framed(picture, side):
    """Вещь вырезана по себе и вписана в клетку, вокруг — ровная тушь: на пёстром фоне контур не теряется."""
    edge = Image.new("L", picture.size, 0)  # по краю съёмки лежит след сдвига красок
    edge.paste(255, (6, 6, picture.width - 6, picture.height - 6))
    picture.putalpha(ImageChops.multiply(picture.getchannel("A"), edge))
    picture = picture.crop(picture.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    room = side - 14
    k = room / max(picture.size)
    picture = picture.resize((round(picture.width * k), round(picture.height * k)), Image.LANCZOS)
    page = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    page.paste(picture, ((side - picture.width) // 2, (side - picture.height) // 2))
    solid = page.getchannel("A")
    fat = np.asarray(solid.filter(ImageFilter.GaussianBlur(2.2)), np.float32)
    rim = Image.new("RGBA", page.size, (*INK, 0))
    rim.putalpha(Image.fromarray(np.uint8(np.clip((fat - 26) * 6, 0, 255))))
    return Image.alpha_composite(rim, page)


def main():
    sheet = Image.new("RGBA", (CELL * 6, CELL * 4), (0, 0, 0, 0))
    for i, name in enumerate(ORDER):
        base = os.path.join(sys.argv[1], "item_%s_idle_icon_00_" % name)
        picture = printed(base + "ink.png", base + "lit.png", base + "flow.png", 1520, 3, True, True)
        sheet.paste(framed(picture, CELL), ((i % 6) * CELL, (i // 6) * CELL))
    sheet.save(os.path.join(ROOT, "assets", "upgrades.webp"), quality=94, method=6)
    print(sheet.size)


if __name__ == "__main__":
    main()
