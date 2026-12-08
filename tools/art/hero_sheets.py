"""Листы героя из съёмки tools/blender/heroes.py.

    python tools/art/hero_sheets.py <герой> <папка с кадрами> show|fight|photo
show — сценка для экрана выбора: assets/heroes/<герой>_show.webp, первый кадр <герой>.png (карточки, финал, нарезка
плёнки) и ui/hero_shows.gd. fight — бой: assets/heroes/<герой>_fight.webp, белые силуэты вдвое мельче <герой>_mask.png для
копий и actors/hero_cells.gd. photo — снимок на бейдж <герой>_photo.webp. Кадры лежат вплотную, без пустых полей. Нарисованное остаётся в папке съёмки (*_done.png),
повторный запуск его не перерисовывает. Сам рисунок — в hero_print.py.
"""

import glob
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from hero_print import printed
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
# Точек на метр: при съёмке (VIEWS в heroes.py), в листе (примерно столько же герой занимает на экране 1080);
# низ и верх кадра в метрах.
SHOW = {"shot": 800, "stored": 360.0, "low": -0.16, "high": 2.10}
FIGHT = {"shot": 300, "stored": 110.0, "low": -0.24, "high": 1.94}
WIDTH = 2560  # высота листа не должна перерасти 4096: крупнее старые телефоны не берут
GAP = 2
# Кадры, на которых глаз отдыхает: сколько долей (1/12 с) держится каждый; остальные — по одной.
HOLDS = {"clerk": {5: 2, 6: 2, 12: 2, 22: 2, 28: 3, 30: 3, 31: 3, 32: 3, 33: 2}}


def draw(task):
    base, number, shot = task
    done = base + "_done.png"
    if not os.path.exists(done):
        printed(base + "_ink.png", base + "_lit.png", base + "_flow.png", shot, number * 31, shot == SHOW["shot"]).save(done)
    return done


def smaller(image, k):
    """Уменьшение с учётом прозрачности: без тёмной каймы по краю."""
    a = np.asarray(image, np.float32).copy()
    a[..., :3] *= a[..., 3:] / 255.0
    size = (round(image.width * k), round(image.height * k))
    parts = [np.asarray(Image.fromarray(a[..., i], "F").resize(size, Image.LANCZOS)) for i in range(4)]
    cover = np.clip(parts[3], 1e-3, 255.0)
    rows = [np.clip(p * 255.0 / cover, 0, 255) for p in parts[:3]] + [np.clip(parts[3], 0, 255)]
    return Image.fromarray(np.uint8(np.dstack(rows)), "RGBA")


def frames_of(bases, view):
    """Нарисованные кадры в размере листа и точка между ступнями в них."""
    with ProcessPoolExecutor(5) as pool:
        done = list(pool.map(draw, [(b, i, view["shot"]) for i, b in enumerate(bases)]))
    frames = [smaller(Image.open(p).convert("RGBA"), view["stored"] * 2 / view["shot"]) for p in done]
    return frames, (frames[0].width / 2, frames[0].height * view["high"] / (view["high"] - view["low"]))


def pack(frames, foot, width, even=False):
    """Лист и строки [x, y, ширина, высота, сдвиг от ступней x, y]. even — места на чётных точках: их делит пополам маска."""
    boxes = [f.getchannel("A").point(lambda a: 255 if a > 6 else 0).getbbox() for f in frames]
    if even:
        boxes = [(l, t, r + (r - l) % 2, b + (b - t) % 2) for l, t, r, b in boxes]
    # Высокие кадры первыми, ряд за рядом: пустот почти не остаётся.
    spots, x, y, tall = {}, 0, 0, 0
    for i in sorted(range(len(frames)), key=lambda n: boxes[n][1] - boxes[n][3]):
        w, h = boxes[i][2] - boxes[i][0], boxes[i][3] - boxes[i][1]
        if x + w > width:
            x, y, tall = 0, y + tall + GAP, 0
        spots[i] = (x, y, w, h)
        x, tall = x + w + GAP, max(tall, h)
    sheet = Image.new("RGBA", (width, y + tall), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame.crop(boxes[i]), spots[i][:2])
    return sheet, [[*spots[i], round(boxes[i][0] - foot[0], 1), round(boxes[i][1] - foot[1], 1)] for i in range(len(frames))], boxes


def show(hero, folder, out):
    bases = [p[: -len("_ink.png")] for p in sorted(glob.glob(os.path.join(folder, hero + "_show_menu_*_ink.png")))]
    frames, foot = frames_of(bases, SHOW)
    sheet, rows, boxes = pack(frames, foot, WIDTH)
    sheet.save(os.path.join(out, hero + "_show.webp"), quality=94, method=6)
    frames[0].crop(boxes[0]).save(os.path.join(out, hero + ".png"), optimize=True)
    write(hero, [row + [HOLDS.get(hero, {}).get(i, 1)] for i, row in enumerate(rows)], SHOWS_FILE)
    print(hero, len(frames), sheet.size)


def fight(hero, folder, out):
    names = sorted({os.path.basename(p)[len(hero) + 1 : -len("_00_ink.png")] for p in glob.glob(os.path.join(folder, hero + "_*_ink.png"))})
    names = [n for n in names if "menu" not in n]
    bases = {n: [p[: -len("_ink.png")] for p in sorted(glob.glob(os.path.join(folder, "%s_%s_*_ink.png" % (hero, n))))] for n in names}
    frames, foot = frames_of([b for n in names for b in bases[n]], FIGHT)
    for frame in frames:  # рука или подошва, срезанная краем съёмки, видна только в игре
        box = frame.getbbox()
        assert box[0] > 0 and box[1] > 0 and box[2] < frame.width and box[3] < frame.height, "кадр упёрся в край съёмки"
    sheet, rows, _ = pack(frames, foot, 2048, True)
    sheet = sheet.crop((0, 0, sheet.width, sheet.height + sheet.height % 2))
    sheet.save(os.path.join(out, hero + "_fight.webp"), quality=95, method=6)
    mask = Image.new("RGBA", sheet.size, (255, 255, 255, 0))
    mask.putalpha(sheet.getchannel("A"))
    mask.resize((sheet.width // 2, sheet.height // 2), Image.BOX).save(os.path.join(out, hero + "_mask.png"), optimize=True)
    data, at = {}, 0
    for n in names:
        data[n] = rows[at : at + len(bases[n])]
        at += len(bases[n])
    write(hero, data, CELLS_FILE)
    print(hero, len(frames), sheet.size)


def photo(hero, folder, out):
    base = os.path.join(folder, hero + "_photo_photo_00")
    picture = printed(base + "_ink.png", base + "_lit.png", base + "_flow.png", 1700, 5, True)
    # Кадр под рамку бейджа 104 на 109: герой посередине, макушка у верхнего края.
    picture = picture.crop((12, 12, picture.width - 12, picture.height - 12))  # по самому краю лежит след сдвига красок
    box = picture.getchannel("A").getbbox()
    wide = 0.64 * 750  # метров по 750 точек
    middle, top = (box[0] + box[2]) / 2, box[1] - 14
    picture = picture.crop((round(middle - wide / 2), round(top), round(middle + wide / 2), round(top + wide * 109 / 104)))
    picture.resize((218, 229), Image.LANCZOS).save(os.path.join(out, hero + "_photo.webp"), quality=94, method=6)
    print(hero, picture.size)


def main():
    hero, folder, part = sys.argv[1:4]
    out = os.path.join(ROOT, "assets", "heroes")
    os.makedirs(out, exist_ok=True)
    {"show": show, "fight": fight, "photo": photo}[part](hero, folder, out)


SHOWS_FILE = {
    "path": ("ui", "hero_shows.gd"), "name": "SHOWS", "px": SHOW["stored"],
    "about": "Кадры сценок героев на экране выбора. Пишет tools/art/hero_sheets.py, руками не правится.\n"
    "## Кадр: место в листе (x, y, ширина, высота), сдвиг от точки между ступнями (x, y), сколько долей держится.",
}
CELLS_FILE = {
    "path": ("actors", "hero_cells.gd"), "name": "CELLS", "px": FIGHT["stored"],
    "about": "Кадры героев в бою. Пишет tools/art/hero_sheets.py, руками не правится.\n"
    "## Кадр: место в листе (x, y, ширина, высота), сдвиг от точки между ступнями (x, y).",
}


def write(hero, data, target):
    """Дописать героя в файл с кадрами, не трогая остальных."""
    path = os.path.join(ROOT, *target["path"])
    mark = "const %s := " % target["name"]
    known = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            text = "".join(line for line in f if not line.lstrip().startswith("#"))
        known = json.loads(re.sub(r",(\s*[\]}])", r"\1", text[text.index(mark) + len(mark) :]))
    known[hero] = data
    text = "extends RefCounted\n\nconst PX_PER_METER := %.1f\n%s" % (target["px"], mark)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text + json.dumps(known) + "\n")
    subprocess.run(["gdformat", "--line-length", "120", path], check=False)
    with open(path, "rb") as f:
        body = f.read().replace(b"\r\n", b"\n")
    # Описание — после форматирования: внутри длинных списков gdformat терял ему место и вставлял посреди данных.
    head = b"extends RefCounted\n"
    body = body.replace(head, head + ("## %s\n" % target["about"]).encode(), 1)
    with open(path, "wb") as f:
        f.write(body)


if __name__ == "__main__":
    main()
