"""Листы героя из съёмки tools/blender/heroes.py.

    python tools/art/hero_sheets.py <герой> <папка с кадрами> show|fight|photo|movie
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
MOVIE = {"shot": 800, "stored": 400.0, "low": -0.70, "high": 1.50}
FIGHT = {"shot": 300, "stored": 110.0, "low": -0.24, "high": 1.94}
WIDTH = 2560  # высота листа не должна перерасти 4096: крупнее старые телефоны не берут
GAP = 2
# Кадры, на которых глаз отдыхает: сколько долей (1/12 с) держится каждый; остальные — по одной.
HOLDS = {"clerk": {5: 2, 6: 2, 12: 2, 22: 2, 28: 3, 30: 3, 31: 3, 32: 3, 33: 2}}


def draw(task):
    base, number, shot = task
    done = base + "_done.png"
    if not os.path.exists(done):
        printed(base + "_ink.png", base + "_lit.png", base + "_flow.png", shot, number * 31, shot > FIGHT["shot"]).save(done)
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


# Сценка в кресле: в спокойных местах хватает каждого второго кадра, в быстрых нужны все. На некоторых глаз отдыхает.
MOVIE_SCALE = 0.8  # лист мельче рисунка: он не должен перерасти 4096 точек
MOVIE_FRAMES = [*range(0, 10, 2), *range(10, 30), *range(30, 44, 2), *range(44, 49), *range(50, 64, 2)]
MOVIE_HOLDS = {0: 5, 24: 3, 38: 4, 48: 6}


def draw_still(task):
    """Кадр сценки в кресле: шум и дрожь пера одинаковы на всех кадрах, поэтому неподвижное не шевелится совсем."""
    done = task + "_done.png"
    if not os.path.exists(done):
        printed(task + "_ink.png", task + "_lit.png", task + "_flow.png", MOVIE["shot"], 7, True).save(done)
    return done


def movie(hero, folder, out):
    """Лео в кресле на стартовом экране. Кресло, ящик и ноги неподвижны: они лежат отдельной картинкой <герой>_booth.webp,
    а в листе <герой>_booth_show.webp — только середина, где что-то меняется."""
    bases = [p[: -len("_ink.png")] for p in sorted(glob.glob(os.path.join(folder, hero + "_movie_booth_*_ink.png")))]
    with ProcessPoolExecutor(5) as pool:
        frames = [np.asarray(Image.open(p).convert("RGBA")).copy() for p in pool.map(draw_still, bases)]
    for frame in frames:  # по самому краю лежит след сдвига красок
        frame[:6], frame[-6:], frame[:, :6], frame[:, -6:] = 0, 0, 0, 0
    moves = np.zeros(frames[0].shape[:2], bool)
    for frame in frames[1:]:
        moves |= np.abs(frame.astype(np.int16) - frames[0]).max(2) > 10
    rows, cols = np.flatnonzero(moves.any(1)), np.flatnonzero(moves.any(0))
    x0, x1, y0, y1 = cols[0] - 2, cols[-1] + 3, rows[0] - 2, rows[-1] + 3
    under = frames[0].copy()
    under[y0:y1, x0:x1] = 0
    h, w = under.shape[:2]
    cell = (round((x1 - x0) * MOVIE_SCALE), round((y1 - y0) * MOVIE_SCALE))
    columns = 4000 // (cell[0] + GAP)
    lines = (len(MOVIE_FRAMES) + columns - 1) // columns
    sheet = Image.new("RGBA", (columns * (cell[0] + GAP), lines * (cell[1] + GAP)), (0, 0, 0, 0))
    for i, n in enumerate(MOVIE_FRAMES):
        part = smaller(Image.fromarray(frames[n][y0:y1, x0:x1], "RGBA"), MOVIE_SCALE)
        sheet.paste(part, (i % columns * (cell[0] + GAP), i // columns * (cell[1] + GAP)))
    sheet.save(os.path.join(out, hero + "_booth_show.webp"), quality=94, method=6)
    Image.fromarray(under, "RGBA").save(os.path.join(out, hero + "_booth.webp"), quality=94, method=6)
    foot = (w / 2, h * MOVIE["high"] / (MOVIE["high"] - MOVIE["low"]))
    beats = [MOVIE_HOLDS.get(n, (MOVIE_FRAMES + [len(frames)])[i + 1] - n) for i, n in enumerate(MOVIE_FRAMES)]
    print("FOOT := Vector2(%.1f, %.1f)\nPART := Rect2(%d, %d, %d, %d)\nCELL := Vector2(%d, %d)\nCOLUMNS := %d\nBEATS := %s\nsheet %s" % (*foot, x0, y0, x1 - x0, y1 - y0, *cell, columns, beats, sheet.size))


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
    {"show": show, "fight": fight, "photo": photo, "movie": movie}[part](hero, folder, out)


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
