"""Лист декораций арены: картинки предметов на одном листе, чтобы видеокарта рисовала всё кладбище разом.

    python tools/art/set_atlas.py <биом> <папка с картинками из tools/blender/<биом>_set.py>
Пишет assets/biomes/<биом>/set.png и fx/sets/<биом>_cells.gd: ячейка на листе и точка, которой предмет стоит на земле.
Туда же попадает нарисованный реквизит assets/biomes/<биом>_prop_1..4.png.
"""

import os
import sys

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
WIDTH = 1280
GAP = 6
# Ступня предмета на картинке из Blender, в точках: печатает сам скрипт съёмки (строки SET … foot x y).
PROPS = {  # нарисованный реквизит: имя и рост в игре
    "horror": [("seat", 104), ("reel", 64), ("candle", 74), ("ticket", 44)],
    "action": [("oil", 70), ("sandbags", 58), ("ammo", 62), ("cone", 46)],
    "western": [("cactus", 124), ("wheel", 74), ("skull", 52), ("crate", 76)],
    "cyber": [("monitor", 64), ("cables", 46), ("server_small", 78), ("bolt", 92)],
}


# Нарисованный реквизит холодный; в тёплом биоме он подкрашивается, чтобы не выпадать из света.
TINT = {"western": (1.12, 0.92, 0.78)}


def tinted(image, tint):
    bands = image.split()
    warm = [band.point(lambda v, k=k: min(255, round(v * k))) for band, k in zip(bands[:3], tint)]
    return Image.merge("RGBA", (*warm, bands[3]))


def main():
    biome, folder = sys.argv[1], sys.argv[2]
    items = []
    with open(os.path.join(folder, "feet.txt"), encoding="utf-8") as feet:
        for line in feet:
            name, x, y = line.split()
            items.append((name, Image.open(os.path.join(folder, name + ".png")).convert("RGBA"), float(x), float(y)))
    for i, (name, tall) in enumerate(PROPS.get(biome, [])):
        image = Image.open(os.path.join(ROOT, "assets", "biomes", "%s_prop_%d.png" % (biome, i + 1))).convert("RGBA")
        image = image.resize((round(tall * 2 * image.width / image.height), tall * 2), Image.LANCZOS)
        if biome in TINT:
            image = tinted(image, TINT[biome])
        items.append((name, image, image.width / 2, image.height * 0.94))
    items.sort(key=lambda item: -item[1].height)
    x = y = GAP
    row = 0
    places = []
    for name, image, fx, fy in items:
        if x + image.width + GAP > WIDTH:
            x, y, row = GAP, y + row + GAP, 0
        places.append((name, image, fx, fy, x, y))
        x += image.width + GAP
        row = max(row, image.height)
    sheet = Image.new("RGBA", (WIDTH, y + row + GAP), (0, 0, 0, 0))
    lines = []
    for name, image, fx, fy, px, py in places:
        sheet.paste(image, (px, py))
        lines.append('\t"%s": [Rect2(%d, %d, %d, %d), Vector2(%.1f, %.1f)],' % (name, px, py, *image.size, fx, fy))
    sheet.save(os.path.join(ROOT, "assets", "biomes", biome, "set.png"), optimize=True)
    out = os.path.join(ROOT, "fx", "sets", "%s_cells.gd" % biome)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("extends RefCounted\n## Лист декораций: ячейка и точка опоры, в точках листа (две на единицу игры).\n")
        f.write("## Пишет tools/art/set_atlas.py, руками не правится.\n\nconst CELLS := {\n%s\n}\n" % "\n".join(sorted(lines)))
    print(sheet.size)


main()
