"""Рука Цензора с ножницами: комиксовый рисунок поверх съёмки tools/blender/censor_arm.py.

    python tools/art/censor_arm.py <папка со съёмкой>
Пишет assets/cut/censor_arm_0..6.webp (от раскрытых ножниц до сомкнутых) одного размера; винт ножниц у всех в одной точке (ARM_PIVOT в fx/film_cut.gd).
"""

import os
import sys

from hero_print import printed
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def main():
    for i in range(7):
        base = os.path.join(sys.argv[1], "cutarm%d_idle_cut_00_" % i)
        picture = printed(base + "ink.png", base + "lit.png", base + "flow.png", 1500, 3, True, True)
        picture = picture.crop((6, 100, picture.width, picture.height - 100))  # пустые поля и след сдвига красок
        picture.save(os.path.join(ROOT, "assets", "cut", "censor_arm_%d.webp" % i), quality=93, method=6)
        print(i, picture.size)


if __name__ == "__main__":
    main()
