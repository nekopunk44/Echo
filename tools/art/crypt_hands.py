"""Костяные руки, которые хватают из пола склепа: три кадра в ряд, assets/biomes/crypt/hands.png (fx/grave_hands.gd).

    python tools/art/crypt_hands.py <папка с hand_a..c.png из tools/blender/crypt_set.py -- <папка> hand_a hand_b hand_c>
"""

import os
import sys

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "biomes", "crypt", "hands.png")
CELL = (110, 150)  # место одной руки; низ картинки — там, где она выходит из пола


def main():
    sheet = Image.new("RGBA", (CELL[0] * 3, CELL[1]), (0, 0, 0, 0))
    for k, name in enumerate("abc"):
        hand = Image.open(os.path.join(sys.argv[1], "hand_%s.png" % name)).convert("RGBA")
        hand = hand.crop(hand.getbbox())
        assert hand.width <= CELL[0] and hand.height <= CELL[1], "рука %s не влезла: %s" % (name, hand.size)
        sheet.paste(hand, (k * CELL[0] + (CELL[0] - hand.width) // 2, CELL[1] - hand.height))
    sheet.save(OUT, optimize=True)


main()
