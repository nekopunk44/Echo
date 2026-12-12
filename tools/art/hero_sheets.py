"""Листы героя из съёмки tools/blender/heroes.py.

    python tools/art/hero_sheets.py <герой> <папка с кадрами> show|show2|fight|between|left|<предмет>|photo|movie|jam|pull|arrive
show — сценка для экрана выбора: assets/heroes/<герой>_show.webp, первый кадр <герой>.png (карточки, финал, нарезка
плёнки) и ui/hero_shows.gd. fight — бой: assets/heroes/<герой>_fight.webp, белые силуэты вдвое мельче <герой>_mask.png для
копий и actors/hero_cells.gd. left — жесты левой руки <герой>_left.webp, <предмет> (camera, popcorn) — что в ней, <герой>_<предмет>.webp: тоже с масками,
кадры и точки в actors/left_cells.gd. photo — снимок на бейдж <герой>_photo.webp. Кадры лежат вплотную, без пустых полей. Нарисованное остаётся в папке съёмки (*_done.png),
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
from PIL import Image, ImageFilter

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import jam_frames  # noqa: E402
import left_sets  # noqa: E402
import rewind_frames  # noqa: E402
import show_frames  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
# Точек на метр: при съёмке (VIEWS в heroes.py), в листе (примерно столько же герой занимает на экране 1080);
# низ и верх кадра в метрах.
SHOW = {"shot": 800, "stored": 360.0, "low": -0.16, "high": 2.10}
MOVIE = {"shot": 800, "stored": 400.0, "low": -0.70, "high": 1.50}
FIGHT = {"shot": 300, "stored": 110.0, "low": -0.24, "high": 1.94}
FIGHT_VIEWS = {"courier": {**FIGHT, "low": -0.32, "high": 2.02}, "guard": {**FIGHT, "low": -0.34, "high": 2.04}, "projectionist": {**FIGHT, "low": -0.54, "high": 2.24}}  # запас как в WIDER у heroes.py
SHOW_VIEWS = {hero: {**SHOW, "high": 2.20, "stored": stored} for hero, stored in (("courier", 324.0), ("guard", 304.0))}  # у кого кадр сценки свой: мельче — чтобы лист не перерос предел
SHOW_VIEWS["projectionist"] = {**SHOW, "low": -0.18, "high": 2.44, "stored": 324.0, "aside": 0.36}  # aside — на сколько кадр съёмки сдвинут вправо
ORDERS = {"projectionist": rewind_frames.ORDER}  # кадр может повториться: отмотка — те же кадры назад
LENGTHS = {"courier": 78, "guard": 90}  # долей в сценке, если сняты не все
WIDTHS = {"courier": 4000, "guard": 4000, "projectionist": 4000}
FIGHT_WIDTHS = {"guard": 2400, "projectionist": 2600}  # широкие: пузо, хвост плёнки
WIDTH = 2560  # высота листа не должна перерасти 4096: крупнее старые телефоны не берут
GAP = 2
# Кадры, на которых глаз отдыхает: сколько долей (1/12 с) держится каждый; остальные — по одной.
HOLDS = {"clerk": {5: 2, 6: 2, 12: 2, 22: 2, 28: 3, 30: 3, 31: 3, 32: 3, 33: 2}}


def store(picture, path):
    """Записать лист. Прозрачность webp хранит без потерь, и это до трети веса: шестнадцати её ступеней глазу хватает."""
    pixels = np.asarray(picture.convert("RGBA")).copy()
    pixels[..., 3] = np.round(pixels[..., 3] / 17.0).astype(np.uint8) * 17
    Image.fromarray(pixels, "RGBA").save(path, quality=95, method=6)


def draw(task):
    base, number, shot, mood = task
    done = base + "_done.png"
    if not os.path.exists(done):
        hero = re.sub(r"-[a-z]+(?=_v\d)", "", base)
        with Image.open(base + "_ink.png") as ink:
            size, box = ink.size, ink.getbbox() if hero != base else None
        if box:  # предмет мал: рисуется только место вокруг него, по чётным точкам — рисунок вдвое мельче карт
            l, t, r, b = box
            box = (max(0, l // 2 * 2 - 40), max(0, t // 2 * 2 - 40), min(size[0], r // 2 * 2 + 42), min(size[1], b // 2 * 2 + 42))
        picture = printed(base + "_ink.png", base + "_lit.png", base + "_flow.png", shot, number * 31, shot > FIGHT["shot"], box=box, mood=mood)
        if box:
            small, picture = picture, Image.new("RGBA", (size[0] // 2, size[1] // 2), (0, 0, 0, 0))
            picture.paste(small, (box[0] // 2, box[1] // 2))
        body = base + "_body.png" if os.path.exists(base + "_body.png") else hero + "_ink.png"
        if hero != base:  # предмет в руке: его цветная кайма не ложится на самого героя
            pixels = np.asarray(picture).copy()
            own, under = (np.asarray(Image.open(b).convert("RGBA").getchannel("A").resize(picture.size, Image.BOX)) for b in (base + "_ink.png", body))
            pixels[..., 3][(under > 128) & (own <= 8)] = 0
            picture = Image.fromarray(pixels, "RGBA")
        picture.save(done)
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
        done = list(pool.map(draw, [(b, i, view["shot"], view.get("mood")) for i, b in enumerate(bases)]))
    frames = [smaller(Image.open(p).convert("RGBA"), view["stored"] * 2 / view["shot"]) for p in done]
    return frames, (frames[0].width / 2, frames[0].height * view["high"] / (view["high"] - view["low"]))


def pack(frames, foot, width, even=False):
    """Лист и строки [x, y, ширина, высота, сдвиг от ступней x, y]. even — места на чётных точках: их делит пополам маска."""
    boxes = [f.getchannel("A").point(lambda a: 255 if a > 6 else 0).getbbox() or (0, 0, 2, 2) for f in frames]  # бывают и пустые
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
    bases = [p[: -len("_ink.png")] for p in sorted(glob.glob(os.path.join(folder, hero + "_show_*_ink.png")))]
    first = show_frames.FIRST.get(hero)
    bases = [b for b in bases if not first or int(b[-2:]) in first]
    times = [int(b[-2:]) for b in bases]
    holds = [after - now for now, after in zip(times, [*times[1:], LENGTHS.get(hero, times[-1] + 1)])]
    view = SHOW_VIEWS.get(hero, SHOW)
    frames, foot = frames_of(bases, view)
    foot = (foot[0] - view.get("aside", 0.0) * view["stored"], foot[1])
    sheet, rows, boxes = pack(frames, foot, WIDTHS.get(hero, WIDTH))
    assert sheet.height <= 4096, "лист сценки выше предела: %d" % sheet.height
    grow = round(SHOW["stored"] / view["stored"], 4)
    store(sheet, os.path.join(out, hero + "_show.webp"))
    frames[0].crop(boxes[0]).save(os.path.join(out, hero + ".png"), optimize=True)
    order = ORDERS.get(hero) or [(t, HOLDS.get(hero, {}).get(i, holds[i])) for i, t in enumerate(times)]
    write(hero, [rows[times.index(t)] + [hold] + ([grow] if grow != 1 else []) for t, hold in order], SHOWS_FILE)
    print(hero, len(frames), sheet.size)
    if first and glob.glob(os.path.join(folder, "%s_show_*_%02d_ink.png" % (hero, show_frames.REST[hero][0]))):
        show2(hero, folder, out)


def known_rows(path, name):
    """Что уже записано в файле с кадрами."""
    with open(path, encoding="utf-8") as f:
        text = "".join(line for line in f if not line.lstrip().startswith("#"))
    mark = "const %s := " % name
    return json.loads(re.sub(r",(\s*[\]}])", r"\1", text[text.index(mark) + len(mark) :]))


def show2(hero, folder, out):
    """Кадры между кадрами первого листа — на втором листе. Последнее число строки — номер листа."""
    times = show_frames.REST[hero]
    view = SHOW_VIEWS.get(hero, SHOW)
    frames, foot = frames_of([glob.glob(os.path.join(folder, "%s_show_*_%02d_ink.png" % (hero, t)))[0][: -len("_ink.png")] for t in times], view)
    sheet, rows, _ = pack(frames, (foot[0] - view.get("aside", 0.0) * view["stored"], foot[1]), WIDTHS.get(hero, WIDTH))
    assert sheet.height <= 4096, "второй лист сценки выше предела: %d" % sheet.height
    store(sheet, os.path.join(out, hero + "_show2.webp"))
    old = []  # первый лист уже собран: берём его строки, повторы отмотки пропускаем
    for row in known_rows(os.path.join(ROOT, *SHOWS_FILE["path"]), SHOWS_FILE["name"])[hero]:
        if (len(row) < 9 or row[8] == 0) and row[:6] not in old:
            old.append(row[:6])
    first = show_frames.FIRST[hero]
    assert len(old) == len(first), "первый лист собран из других кадров"
    grow = round(SHOW["stored"] / view["stored"], 4)
    spots = {**{t: (row, 0) for t, row in zip(first, old)}, **{t: (row, 1) for t, row in zip(times, rows)}}
    order = ORDERS.get(hero) or [(t, 1) for t in range(show_frames.LENGTH[hero])]
    write(hero, [spots[t][0] + [hold, grow, spots[t][1]] for t, hold in order], SHOWS_FILE)
    print(hero, "show2", len(frames), sheet.size)


def fight(hero, folder, out):
    data, frames, _ = battle(hero, folder, out, hero + "_fight", "", ())
    write(hero, data, CELLS_FILE)
    print(hero, frames)


def between(hero, folder, out):
    """Второй лист боя: кадр i ряда — миг между кадрами i и i + 1 первого. Где промежутка нет, место пустое."""
    data, frames, bases = battle(hero, folder, out, hero + "_between", "", ())
    for row, shots in bases.items():
        spots = {int(shot[-2:]): cell + [1] for shot, cell in zip(shots, data[row])}
        data[row] = [spots.get(i, []) for i in range(max(spots) + 1)]
    write(hero, data, BETWEEN_FILE)
    print(hero, "between", frames)


def left(hero, folder, out, part):
    """Левая рука: жесты героя или предмет в ней. Точки из *_marks.txt ложатся рядом: ряд muzzle_aim_v0 — для кадров aim_v0."""
    name, item = hero + "_" + part, part in left_sets.ITEMS
    rows = left_sets.ITEMS[part] if item else left_sets.SHEETS[part]
    data, frames, bases = battle(hero, folder, out, name, "-" + part if item else "", [row for row, _ in rows])
    for row, shots in bases.items():
        spots = {int(shot[-2:]): cell for shot, cell in zip(shots, data[row])}  # брошенный предмет виден не во всех кадрах
        data[row] = [spots.get(i, []) for i in range(max(spots) + 1)]
        for shot in shots:
            for line in open(shot + "_marks.txt", encoding="utf-8") if os.path.exists(shot + "_marks.txt") else ():
                mark, x, y = line.split()
                if (mark in ("glass", "hand")) != item:  # стекло фонаря и ладонь — у героя, лампа камеры — у предмета
                    data.setdefault(mark + "_" + row, []).append([float(x), float(y)])
    write(name, data, LEFT_FILE)
    print(name, frames)


def own(hero, folder, out, part):
    """Своё оружие после монтажа: слой поверх листа part[4:]. Пустой кадр — оружия в руке нет."""
    name = hero + "_" + part
    rows = [row for row, _ in left_sets.SHEETS[part[4:]]] if part[4:] in left_sets.SHEETS else ("walk", "idle", "toss", "dash", "catch", "snatch", "hurt")
    data, frames, bases = battle(hero, folder, out, name, "-own", rows)
    for row, shots in bases.items():
        spots = {int(shot[-2:]): cell for shot, cell in zip(shots, data[row]) if cell[2] > 2}
        data[row] = [spots.get(i, []) for i in range(max(spots, default=-1) + 1)]
    write(name, data, OWN_FILE)
    print(name, frames)


def battle(hero, folder, out, sheet_name, tail, rows):
    """Лист боя и маска вдвое мельче; tail — хвост имени движения, у съёмок предмета он свой; rows — какие ряды взять, пусто — все."""
    names = sorted({os.path.basename(p)[len(hero) + 1 : -len("_00_ink.png")] for p in glob.glob(os.path.join(folder, hero + "_*_ink.png"))})
    names = [n for n in names if not n.startswith("show") and ("-" in n) == bool(tail) and tail in n and (not rows or re.split("-|_v", n)[0] in rows)]
    bases = {n: [p[: -len("_ink.png")] for p in sorted(glob.glob(os.path.join(folder, "%s_%s_*_ink.png" % (hero, n))))] for n in names}
    view = FIGHT_VIEWS.get(hero, FIGHT)
    if not sheet_name.endswith(("_fight", "_between")):
        view = {**view, "high": view["high"] + (left_sets.BAT_ROOM if names[0].startswith(("hit", "gain-bat", "gain-homerun")) else left_sets.HEADROOM)}
    frames, foot = frames_of([b for n in names for b in bases[n]], view)
    below = frames[0].height - foot[1]
    widest, tallest = max(frame.width for frame in frames), max(frame.height for frame in frames)
    for i, frame in enumerate(frames):  # кадры удара шире и выше остальных: середина и пол у всех одни
        if frame.size != (widest, tallest):
            frames[i] = Image.new("RGBA", (widest, tallest), (0, 0, 0, 0))
            frames[i].paste(frame, ((widest - frame.width) // 2, tallest - frame.height))
    foot = (widest / 2, tallest - below)
    for base in [b for n in names for b in bases[n]]:  # рука или подошва, срезанная краем съёмки, видна только в игре
        shot = Image.open(base + "_ink.png")
        box = shot.getbbox() or (1, 1, 2, 2)  # предмет за спиной героя не виден совсем
        if not (box[0] > 0 and box[1] > 0 and box[2] < shot.width and box[3] < shot.height):
            assert tail, "кадр упёрся в край съёмки: " + base
            print("кадр упёрся в край съёмки:", base)  # предмет переснимают отдельно, остальной лист из-за него не ждёт
    sheet, rows, _ = pack(frames, foot, 4000 if len(frames) > 330 else FIGHT_WIDTHS.get(hero, 2048), True)
    assert sheet.height <= 4096, "лист боя выше предела: %d" % sheet.height
    sheet = sheet.crop((0, 0, sheet.width, sheet.height + sheet.height % 2))
    store(sheet, os.path.join(out, sheet_name + ".webp"))
    mask = Image.new("RGBA", sheet.size, (255, 255, 255, 0))
    mask.putalpha(sheet.getchannel("A"))
    mask.resize((sheet.width // 2, sheet.height // 2), Image.BOX).save(os.path.join(out, sheet_name.replace(hero + "_fight", hero) + "_mask.png"), optimize=True)
    data, at = {}, 0
    for n in names:
        data[n.replace(tail, "")] = rows[at : at + len(bases[n])]
        at += len(bases[n])
    return data, (len(frames), sheet.size), {n.replace(tail, ""): bases[n] for n in names}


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
    store(sheet, os.path.join(out, hero + "_booth_show.webp"))
    store(Image.fromarray(under, "RGBA"), os.path.join(out, hero + "_booth.webp"))
    foot = (w / 2, h * MOVIE["high"] / (MOVIE["high"] - MOVIE["low"]))
    beats = [MOVIE_HOLDS.get(n, (MOVIE_FRAMES + [len(frames)])[i + 1] - n) for i, n in enumerate(MOVIE_FRAMES)]
    print("FOOT := Vector2(%.1f, %.1f)\nPART := Rect2(%d, %d, %d, %d)\nCELL := Vector2(%d, %d)\nCOLUMNS := %d\nBEATS := %s\nsheet %s" % (*foot, x0, y0, x1 - x0, y1 - y0, *cell, columns, beats, sheet.size))


# Заевшая плёнка (leo_jam.py): список кадров общий со съёмкой.
JAM = {"shot": 800, "stored": 400.0, "low": -0.70, "high": 1.60, "aside": 0.26}
JAM_SCALE = 0.75


def jam(hero, folder, out):
    """Лео вскочил и чинит проектор. Первая строка таблицы — пустое кресло и упавший столик, они лежат под всеми кадрами; в самих кадрах
    только то, что от него отличается: так подлокотник верно закрывает Лео, а кресло не повторяется в листе."""
    bases = [os.path.join(folder, "%s_jam_jam_%02d" % (hero, i)) for i in (*jam_frames.FRAMES, jam_frames.LENGTH)]
    with ProcessPoolExecutor(5) as pool:
        frames = [np.asarray(Image.open(p).convert("RGBA")).copy() for p in pool.map(draw_still, bases)]
    for frame in frames:
        frame[:6], frame[-6:], frame[:, :6], frame[:, -6:] = 0, 0, 0, 0
    chair = frames.pop()
    cells = [Image.fromarray(chair, "RGBA")]
    for frame in frames:
        moved = Image.fromarray(np.uint8(np.abs(frame.astype(np.int16) - chair).max(2) > 10) * 255)
        moved = np.asarray(moved.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(7))) > 0  # без пылинок
        own = frame.copy()
        own[~moved] = 0
        cells.append(Image.fromarray(own, "RGBA"))
    h, w = chair.shape[:2]
    foot = ((w / 2 - JAM["aside"] * JAM["stored"]) * JAM_SCALE, h * JAM["high"] / (JAM["high"] - JAM["low"]) * JAM_SCALE)
    sheet, rows, _ = pack([smaller(cell, JAM_SCALE) for cell in cells], foot, 4000)
    store(sheet, os.path.join(out, hero + "_jam_show.webp"))
    ends = [*jam_frames.FRAMES[1:], jam_frames.LENGTH]
    write(hero, [rows[0] + [0]] + [row + [ends[i] - jam_frames.FRAMES[i]] for i, row in enumerate(rows[1:])], JAM_FILE)
    print(hero, len(frames), sheet.size)


PULL = {"shot": 800, "stored": 270.0, "low": -0.42, "high": 2.36, "aside": -0.32}


# Свой кадр съёмки, размер в листе и порталы: место вправо и половина в метрах. Кадры с двумя фигурами крупные, в листе они мельче.
PULL_VIEWS = {"guard": {"shot": 800, "stored": 260.0, "low": -0.42, "high": 3.04, "aside": 0.42, "holes": ((0.0, 0.80), (0.98, 0.42))}, "projectionist": {"shot": 800, "stored": 260.0, "low": -0.42, "high": 2.70, "aside": 0.17, "split": 33}}  # split — с этого кадра второй лист: двое порознь занимают много места
PORTAL, PORTAL_SQUASH = 0.80, 0.46  # чуть больше, чем WIDTH и SQUASH в ui/portal_drag.gd


def pull(hero, folder, out):
    """Портал: герой вместе с Цензором <герой>_pull.webp и один Цензор censor_pull.webp — для тех, у кого сценки ещё нет."""
    for who, action in ((hero, "pull"), ("censor", "hunt")):
        found = sorted(glob.glob(os.path.join(folder, "%s_%s_pull_*_ink.png" % (hero, action))))
        if not found:
            continue
        view = PULL_VIEWS.get(who, PULL)
        metre = view["stored"]
        frames, foot = frames_of([p[: -len("_ink.png")] for p in found], view)
        foot = (foot[0] - view["aside"] * metre, foot[1])
        yy, xx = np.mgrid[0 : frames[0].height, 0 : frames[0].width]
        front = np.full(xx.shape, foot[1])
        for x, half in view.get("holes", ((0.0, PORTAL),)):
            front = np.maximum(front, foot[1] + half * metre * PORTAL_SQUASH * np.sqrt(np.clip(1 - ((xx - foot[0]) / metre - x) ** 2 / half**2, 0, None)))
        for i, frame in enumerate(frames):  # под полом ничего не видно: незачем возить это в листе
            seen = np.asarray(frame).copy()
            seen[yy > front] = 0
            seen[:3], seen[-3:], seen[:, :3], seen[:, -3:] = 0, 0, 0, 0  # по краю лежит след сдвига красок: он растягивал кадр
            frames[i] = Image.fromarray(seen, "RGBA")
        rows, cut = [], view.get("split", len(frames))
        for part, ending in ((frames[:cut], "_pull"), (frames[cut:], "_pull2")):
            if part:
                sheet, more, _ = pack(part, foot, 4000)
                assert sheet.height <= 4096, "лист %s выше предела: %d" % (who, sheet.height)
                store(sheet, os.path.join(out, who + ending + ".webp"))
                rows += more
        grow = round(PULL["stored"] / metre, 4)
        write(who, [row + ([grow] if grow != 1 else []) for row in rows], PULL_FILE)
        print(who, len(frames), sheet.size)


ARRIVE = {"shot": 440, "stored": 165.0, "low": -0.62, "high": 3.05, "aside": 0.90}  # кадр «arrive» в heroes.py
ARRIVE_SQUASH = 0.371  # наклон камеры боя


def arrive(hero, folder, out):
    """Прибытие на уровень: Цензор вышвыривает героя из портала, <герой>_arrive.webp."""
    found = sorted(glob.glob(os.path.join(folder, hero + "_arrive_arrive_*_ink.png")))
    metre = ARRIVE["stored"]
    frames, foot = frames_of([p[: -len("_ink.png")] for p in found], ARRIVE)
    foot = (foot[0] - ARRIVE["aside"] * metre, foot[1])
    yy, xx = np.mgrid[0 : frames[0].height, 0 : frames[0].width]
    side = np.abs(xx - foot[0]) / (PORTAL * metre)
    front = foot[1] + PORTAL * metre * ARRIVE_SQUASH * np.sqrt(np.clip(1 - side**2, 0, None))
    for i, frame in enumerate(frames):  # ниже переднего края портала — уже под полом
        seen = np.asarray(frame).copy()
        seen[(yy > front) & (side < 1)] = 0
        seen[:3], seen[-3:], seen[:, :3], seen[:, -3:] = 0, 0, 0, 0
        frames[i] = Image.fromarray(seen, "RGBA")
    sheet, rows, _ = pack(frames, foot, 2560)
    assert sheet.height <= 4096, "лист %s выше предела: %d" % (hero, sheet.height)
    store(sheet, os.path.join(out, hero + "_arrive.webp"))
    write(hero, rows, ARRIVE_FILE)
    print(hero, len(frames), sheet.size)


PHOTOS = {"projectionist": (0.80, 18)}  # ширина кадра в метрах и отступ сверху: у Кронида за головой бобина, она уходит за край


def photo(hero, folder, out):
    base = glob.glob(os.path.join(folder, hero + "_photo_photo*_00_ink.png"))[0][: -len("_ink.png")]
    picture = printed(base + "_ink.png", base + "_lit.png", base + "_flow.png", 1700, 5, True)
    # Кадр под рамку бейджа 104 на 109: герой посередине, макушка у верхнего края.
    picture = picture.crop((12, 12, picture.width - 12, picture.height - 12))  # по самому краю лежит след сдвига красок
    box = picture.getchannel("A").getbbox()
    metres, drop = PHOTOS.get(hero, (0.64, -14))
    wide = metres * 750  # метров по 750 точек
    middle, top = (box[0] + box[2]) / 2, box[1] + drop
    picture = picture.crop((round(middle - wide / 2), round(top), round(middle + wide / 2), round(top + wide * 109 / 104)))
    store(picture.resize((218, 229), Image.LANCZOS), os.path.join(out, hero + "_photo.webp"))
    print(hero, picture.size)


def main():
    hero, folder, part = sys.argv[1:4]
    out = os.path.join(ROOT, "assets", "heroes")
    os.makedirs(out, exist_ok=True)
    parts = {"show": show, "show2": show2, "fight": fight, "between": between, "photo": photo, "movie": movie, "jam": jam, "pull": pull, "arrive": arrive}
    if part in parts:
        parts[part](hero, folder, out)
    elif part in left_sets.WORN:
        own(hero, folder, out, part)
    else:  # левая рука: жесты (left, throw) или предмет в ней (camera, popcorn, tags)
        left(hero, folder, out, part)


SHOWS_FILE = {
    "path": ("ui", "hero_shows.gd"), "name": "SHOWS", "px": SHOW["stored"],
    "about": "Кадры сценок героев на экране выбора. Пишет tools/art/hero_sheets.py, руками не правится.\n"
    "## Кадр: место в листе (x, y, ширина, высота), сдвиг от точки между ступнями (x, y), сколько долей держится\n## и, если рисунок в листе мельче общего, во сколько раз его увеличить; последним — номер листа, если их два.",
}
CELLS_FILE = {
    "path": ("actors", "hero_cells.gd"), "name": "CELLS", "px": FIGHT["stored"],
    "about": "Кадры героев в бою. Пишет tools/art/hero_sheets.py, руками не правится.\n"
    "## Кадр: место в листе (x, y, ширина, высота), сдвиг от точки между ступнями (x, y).\n# gdlint: disable=max-file-lines",
}

BETWEEN_FILE = {
    "path": ("actors", "hero_between.gd"), "name": "CELLS", "px": FIGHT["stored"],
    "about": "Промежуточные кадры боя (tools/blender/between_frames.py). Пишет tools/art/hero_sheets.py, руками не правится.\n"
    "## Кадр i ряда показывают между кадрами i и i + 1 из hero_cells.gd: место на втором листе и сдвиг от точки между\n## ступнями. Пустой — движение здесь кончается. Последнее число — номер листа.\n# gdlint: disable=max-file-lines",
}


LEFT_FILE = {
    "path": ("actors", "left_cells.gd"), "name": "CELLS", "px": FIGHT["stored"],
    "about": "Левая рука героев (tools/blender/left_hand.py): жесты и предметы в ней. Пишет hero_sheets.py, руками не правится.\n"
    "## Кадр: место в листе (x, y, ширина, высота), сдвиг от точки между ступнями. Ряды muzzle_, glass_, hand_ — откуда\n"
    "## бьёт, где стекло фонаря и ладонь: от точки между ступнями, в единицах игры.\n# gdlint: disable=max-file-lines",
}


OWN_FILE = {
    "path": ("actors", "own_cells.gd"), "name": "CELLS", "px": FIGHT["stored"],
    "about": "Своё оружие героев после монтажа (tools/blender/montage.py): слой поверх кадров героя, ряды и номера те же.\n"
    "## Пишет tools/art/hero_sheets.py, руками не правится. Кадр: место в листе (x, y, ширина, высота), сдвиг от точки между\n"
    "## ступнями; пустой — оружия в руке нет.\n# gdlint: disable=max-file-lines",
}


JAM_FILE = {
    "path": ("ui", "booth_jam_cells.gd"), "name": "CELLS", "px": JAM["stored"] * JAM_SCALE,
    "about": "Кадры сценки с заевшей плёнкой. Пишет tools/art/hero_sheets.py, руками не правится.\n"
    "## Первый — пустое кресло. Кадр: место в листе (x, y, ширина, высота), сдвиг от точки под креслом (x, y), доли.",
}


PULL_FILE = {
    "path": ("ui", "pull_cells.gd"), "name": "CELLS", "px": PULL["stored"],
    "about": "Затягивание в портал (tools/blender/leo_pull.py), 12 кадров в секунду. Пишет hero_sheets.py, руками не правится.\n"
    "## Кадр: место в листе (x, y, ширина, высота), сдвиг от середины портала (x, y)\n## и, если рисунок в листе мельче общего, во сколько раз его увеличить.",
}


ARRIVE_FILE = {
    "path": ("fx", "arrival_cells.gd"), "name": "CELLS", "px": ARRIVE["stored"],
    "about": "Прибытие на уровень (tools/blender/arrival.py), 12 кадров в секунду. Пишет hero_sheets.py, руками не правится.\n"
    "## Кадр: место в листе (x, y, ширина, высота), сдвиг от середины портала (x, y).",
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
