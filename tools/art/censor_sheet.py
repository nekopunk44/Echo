"""Лист Цензора в бою из съёмки tools/blender/censor_act.py.

    python tools/art/censor_sheet.py <папка с кадрами>
Пишет assets/crowd/censor.webp и actors/censor_cells.gd. Нарисованное остаётся в папке съёмки (*_done.png), повторный запуск его не
перерисовывает. В кадрах портала (SUNK) всё, что ниже его переднего края, стирается: это уже под полом.
"""

import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import hero_sheets  # noqa: E402

sys.path.append(os.path.join(hero_sheets.ROOT, "tools", "blender"))
import censor_set as kit  # noqa: E402

WIDTH = 4000
ABOUT = """## Кадры Цензора в бою: лист assets/crowd/censor.webp. Пишет tools/art/censor_sheet.py, руками не правится.
## Ряд: сколько в нём кадров и номера первых кадров по ракурсам, от лица до спины; один ракурс — лицом к зрителю.
## Кадр: место в листе (x, y, ширина, высота), сдвиг от точки между ступнями (x, y), в точках листа.
# gdlint: disable=max-file-lines
"""


def main():
    folder = sys.argv[1]
    bases, rows, sunk = [], {}, set()
    for action, count in kit.GAME:
        firsts = []
        for view in kit.views(action):
            firsts.append(len(bases))
            sunk.update(len(bases) + i for i in range(kit.SUNK.get(action, count), count))
            bases += [os.path.join(folder, "censor_%s_%s_%02d" % (action, view, i)) for i in range(count)]
        rows[action] = [count, firsts]
    frames, foot = hero_sheets.frames_of(bases, {"shot": kit.SHOT, "stored": kit.STORED, "low": kit.LOW, "high": kit.HIGH})
    yy, xx = np.mgrid[0 : frames[0].height, 0 : frames[0].width]
    reach = kit.PORTAL * kit.STORED
    side = np.abs(xx - foot[0]) / reach
    front = foot[1] + reach * kit.SQUASH * np.sqrt(np.clip(1 - side**2, 0, None))
    for i in sunk:
        seen = np.asarray(frames[i]).copy()
        seen[yy > np.where(side < 1, front, foot[1] + 4)] = 0
        frames[i] = Image.fromarray(seen, "RGBA")
    sheet, cells, _ = hero_sheets.pack(frames, foot, WIDTH)
    assert sheet.height <= 4096, "лист Цензора выше предела: %d" % sheet.height
    hero_sheets.store(sheet, os.path.join(hero_sheets.ROOT, "assets", "crowd", "censor.webp"))
    path = os.path.join(hero_sheets.ROOT, "actors", "censor_cells.gd")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("extends RefCounted\n\nconst UNITS := %.4f\nconst PORTAL := %.1f\nconst ROWS := %s\nconst CELLS := %s\n" % (kit.UNITS / kit.STORED, kit.PORTAL * kit.UNITS, str(rows).replace("'", '"'), cells))
    subprocess.run(["gdformat", "--line-length", "120", path], check=False)
    with open(path, "rb") as f:
        body = f.read().replace(b"\r\n", b"\n")
    with open(path, "wb") as f:
        f.write(body.replace(b"extends RefCounted\n", b"extends RefCounted\n" + ABOUT.encode(), 1))
    print(len(frames), sheet.size)


if __name__ == "__main__":
    main()
