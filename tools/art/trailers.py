"""Листы трейлеров для телевизора в видеопрокате из кадров tools/trailers/trailers.tscn.

    python tools/art/trailers.py <папка с кадрами>
Пишет assets/covers/trailer_<жанр>.webp: 36 кадров по 6 в ряд, и menu3d/film_light.gd — каким светом каждый кадр и каждая
афиша заливает комнату на стартовом экране.
"""

import os
import sys

import numpy as np
from covers import ROOT
from PIL import Image, ImageEnhance

FILMS = ("horror", "action", "western", "cyber")
COLUMNS = 6
FRAMES = 36


def glow(picture):
    """Цвет света от картинки: средний, но сочнее, и не темнее трети — чёрная комната скучна."""
    mean = (np.asarray(picture.convert("RGB").resize((48, 32)), np.float32) / 255.0) ** 1.4
    mean = mean.reshape(-1, 3).mean(0) ** (1 / 1.4)
    grey = mean.mean()
    lush = np.clip(grey + (mean - grey) * 1.55, 0.02, None)
    lush = lush / lush.max() * np.clip(grey * 1.9, 0.38, 1.0)
    return "Color(%.2f, %.2f, %.2f)" % tuple(lush)


def cells(name):
    sheet = Image.open(os.path.join(ROOT, "assets", "covers", "trailer_%s.webp" % name)).convert("RGB")
    w, h = sheet.width // COLUMNS, sheet.height // (FRAMES // COLUMNS)
    return [sheet.crop((i % COLUMNS * w, i // COLUMNS * h, (i % COLUMNS + 1) * w, (i // COLUMNS + 1) * h)) for i in range(FRAMES)]


def write_light(trailers):
    posters = {name: glow(Image.open(os.path.join(ROOT, "assets", "covers", name + ".webp"))) for name in FILMS}
    text = "extends RefCounted\n## Свет киноэкрана: цвет каждого кадра трейлеров и афиш. Пишет tools/art/trailers.py, руками не правится.\n\n"
    text += "const POSTERS := {\n%s}\n" % "".join('\t"%s": %s,\n' % row for row in posters.items())
    text += "const TRAILERS := {\n"
    for name, colours in trailers.items():
        text += '\t"%s":\n\t[\n%s\t],\n' % (name, "".join("\t\t%s,\n" % c for c in colours))
    with open(os.path.join(ROOT, "menu3d", "film_light.gd"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text + "}\n")


def main():
    if len(sys.argv) == 1:  # без папки: только свет, по готовым листам
        write_light({name: [glow(frame) for frame in cells(name)] for name in FILMS})
        return
    trailers = {}
    for name in FILMS:
        frames = [Image.open(os.path.join(sys.argv[1], "%s_%02d.png" % (name, i))).convert("RGB") for i in range(FRAMES)]
        w, h = frames[0].size
        sheet = Image.new("RGB", (w * COLUMNS, h * (FRAMES // COLUMNS)))
        for i, frame in enumerate(frames):
            frame = ImageEnhance.Contrast(ImageEnhance.Brightness(frame).enhance(1.25)).enhance(1.1)  # экран мал: светлее, чем в бою
            sheet.paste(frame, (i % COLUMNS * w, i // COLUMNS * h))
            trailers.setdefault(name, []).append(glow(frame))
        sheet.save(os.path.join(ROOT, "assets", "covers", "trailer_%s.webp" % name), quality=82, method=6)
        print(name, sheet.size)
    write_light(trailers)


if __name__ == "__main__":
    main()
