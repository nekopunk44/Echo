"""Сценка героя для экрана выбора: лист кадров из съёмки tools/blender/heroes.py.

    python tools/art/hero_sheets.py <герой> <папка с кадрами>
Пишет assets/heroes/<герой>_show.webp (кадры без пустых полей, вплотную), assets/heroes/<герой>.png (первый кадр: карточки,
финал, нарезка плёнки) и ui/hero_shows.gd — где какой кадр лежит и сколько держится. Нарисованные кадры остаются в папке
съёмки (*_done.png), повторный запуск их не перерисовывает. Сам рисунок — в hero_print.py.
"""

import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from hero_print import printed
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
DRAWN = 400.0  # точек на метр у нарисованного кадра: половина съёмочных из VIEWS["menu"]
STORED = 360.0  # точек на метр в листе: на экране 1080 герой занимает примерно столько же
LOW, HIGH = -0.16, 2.10  # низ и верх кадра съёмки в метрах, как в VIEWS["menu"]
WIDTH = 2560  # высота листа не должна перерасти 4096: крупнее старые телефоны не берут
GAP = 2
# Кадры, на которых глаз отдыхает: сколько долей (1/12 с) держится каждый; остальные — по одной.
HOLDS = {"clerk": {5: 2, 6: 2, 12: 2, 22: 2, 28: 3, 30: 3, 31: 3, 32: 3, 33: 2}}


def draw(task):
    base, number = task
    done = base + "_done.png"
    if not os.path.exists(done):
        printed(base + "_ink.png", base + "_lit.png", base + "_flow.png", 800, number * 31, True).save(done)
    return done


def smaller(image):
    """Уменьшение с учётом прозрачности: без тёмной каймы по краю."""
    a = np.asarray(image, np.float32).copy()
    a[..., :3] *= a[..., 3:] / 255.0
    size = (round(image.width * STORED / DRAWN), round(image.height * STORED / DRAWN))
    parts = [np.asarray(Image.fromarray(a[..., i], "F").resize(size, Image.LANCZOS)) for i in range(4)]
    cover = np.clip(parts[3], 1e-3, 255.0)
    rows = [np.clip(p * 255.0 / cover, 0, 255) for p in parts[:3]] + [np.clip(parts[3], 0, 255)]
    return Image.fromarray(np.uint8(np.dstack(rows)), "RGBA")


def main():
    hero, folder = sys.argv[1:3]
    bases = [p[: -len("_ink.png")] for p in sorted(glob.glob(os.path.join(folder, hero + "_show_menu_*_ink.png")))]
    with ProcessPoolExecutor(5) as pool:
        frames = [smaller(Image.open(p).convert("RGBA")) for p in pool.map(draw, [(b, i) for i, b in enumerate(bases)])]
    foot = (frames[0].width / 2, frames[0].height * HIGH / (HIGH - LOW))
    boxes = [f.getchannel("A").point(lambda a: 255 if a > 6 else 0).getbbox() for f in frames]
    # Высокие кадры первыми, ряд за рядом: пустот почти не остаётся.
    spots, x, y, tall = {}, 0, 0, 0
    for i in sorted(range(len(frames)), key=lambda n: boxes[n][1] - boxes[n][3]):
        w, h = boxes[i][2] - boxes[i][0], boxes[i][3] - boxes[i][1]
        if x + w > WIDTH:
            x, y, tall = 0, y + tall + GAP, 0
        spots[i] = (x, y, w, h)
        x, tall = x + w + GAP, max(tall, h)
    sheet = Image.new("RGBA", (WIDTH, y + tall), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame.crop(boxes[i]), spots[i][:2])
    out = os.path.join(ROOT, "assets", "heroes")
    os.makedirs(out, exist_ok=True)
    sheet.save(os.path.join(out, hero + "_show.webp"), quality=94, method=6)
    frames[0].crop(boxes[0]).save(os.path.join(out, hero + ".png"), optimize=True)
    data = [[*spots[i], round(boxes[i][0] - foot[0], 1), round(boxes[i][1] - foot[1], 1), HOLDS.get(hero, {}).get(i, 1)] for i in range(len(frames))]
    write(hero, data)
    print(hero, len(frames), sheet.size)


def write(hero, data):
    """Дописать героя в ui/hero_shows.gd, не трогая остальных."""
    path = os.path.join(ROOT, "ui", "hero_shows.gd")
    shows = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        shows = json.loads(text[text.index("SHOWS := ") + len("SHOWS := ") :].replace(",\n}", "\n}").replace(",\n\t]", "\n\t]"))
    shows[hero] = data
    text = "extends RefCounted\n## Кадры сценок героев на экране выбора. Пишет tools/art/hero_sheets.py, руками не правится.\n## Кадр: место в листе (x, y, ширина, высота), сдвиг от точки между ступнями (x, y), сколько долей держится.\n\n"
    text += "const PX_PER_METER := %.1f\nconst SHOWS := {\n" % STORED
    for name, rows in shows.items():
        text += '\t"%s":\n\t[\n%s\t],\n' % (name, "".join("\t\t%s,\n" % json.dumps(row) for row in rows))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text + "}\n")
    subprocess.run(["gdformat", "--line-length", "120", path], check=False)


if __name__ == "__main__":
    main()
