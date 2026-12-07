"""Листы трейлеров для телевизора в видеопрокате из кадров tools/trailers/trailers.tscn.

    python tools/art/trailers.py <папка с кадрами>
Пишет assets/covers/trailer_<жанр>.webp: 36 кадров по 6 в ряд.
"""

import os
import sys

from covers import ROOT
from PIL import Image, ImageEnhance

FILMS = ("horror", "action", "western", "cyber")
COLUMNS = 6
FRAMES = 36


def main():
    for name in FILMS:
        frames = [Image.open(os.path.join(sys.argv[1], "%s_%02d.png" % (name, i))).convert("RGB") for i in range(FRAMES)]
        w, h = frames[0].size
        sheet = Image.new("RGB", (w * COLUMNS, h * (FRAMES // COLUMNS)))
        for i, frame in enumerate(frames):
            frame = ImageEnhance.Contrast(ImageEnhance.Brightness(frame).enhance(1.25)).enhance(1.1)  # экран мал: светлее, чем в бою
            sheet.paste(frame, (i % COLUMNS * w, i // COLUMNS * h))
        sheet.save(os.path.join(ROOT, "assets", "covers", "trailer_%s.webp" % name), quality=82, method=6)
        print(name, sheet.size)


if __name__ == "__main__":
    main()
