"""Общий лист врагов фильма из съёмки tools/blender/foes.py.

    python tools/art/foe_sheets.py <фильм> <папка с кадрами>
Пишет assets/crowd/foes_<фильм>.webp и actors/foes_<фильм>.gd: все кадры подряд и где в этом ряду чьё движение. Нарисованное остаётся
в папке съёмки (*_done.png), повторный запуск его не перерисовывает.
"""

import os
import re
import subprocess
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import hero_sheets  # noqa: E402

sys.path.append(os.path.join(hero_sheets.ROOT, "tools", "blender"))
import foe_sets  # noqa: E402

WIDTH = 4000
ABOUT = """## Кадры врагов фильма: лист assets/crowd/foes_%s.webp. Пишет tools/art/foe_sheets.py, руками не правится.
## Кадр: место в листе (x, y, ширина, высота), сдвиг от точки между ступнями (x, y), в точках листа.
## Ряд движения: номер первого кадра и сколько кадров; ракурсы лежат друг за другом, от лица до спины (у fall их два).
# gdlint: disable=max-file-lines
"""


def game_of(foe):
    """Движения врага и сколько в них кадров: берутся из файла движений без запуска Blender."""
    with open(os.path.join(hero_sheets.ROOT, "tools", "blender", "foe_%s_act.py" % foe), encoding="utf-8") as f:
        return eval(re.search(r"^GAME = (.+)$", f.read(), re.M).group(1))  # noqa: S307 — свой же файл


def main():
    film, folder = sys.argv[1:3]
    bases, rows = [], {}
    for foe in foe_sets.FILMS[film]:
        rows[foe] = {}
        for action, count in game_of(foe):
            rows[foe][action] = [len(bases), count]
            bases += [os.path.join(folder, "%s_%s_%s_%02d" % (foe, action, view, i)) for view in foe_sets.views(action) for i in range(count)]
    view = {"shot": foe_sets.SHOT, "stored": foe_sets.STORED, "low": foe_sets.LOW, "high": foe_sets.HIGH, "mood": foe_sets.MOODS.get(film)}
    frames, foot = hero_sheets.frames_of(bases, view)
    sheet, cells, _ = hero_sheets.pack(frames, foot, WIDTH)
    assert sheet.height <= 4096, "лист врагов выше предела: %d" % sheet.height
    hero_sheets.store(sheet, os.path.join(hero_sheets.ROOT, "assets", "crowd", "foes_%s.webp" % film))
    path = os.path.join(hero_sheets.ROOT, "actors", "foes_%s.gd" % film)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("extends RefCounted\n\nconst PX_PER_METER := %.1f\nconst ROWS := %s\nconst CELLS := %s\n" % (foe_sets.STORED, str(rows).replace("'", '"'), cells))
    subprocess.run(["gdformat", "--line-length", "120", path], check=False)
    with open(path, "rb") as f:
        body = f.read().replace(b"\r\n", b"\n")
    with open(path, "wb") as f:
        f.write(body.replace(b"extends RefCounted\n", b"extends RefCounted\n" + (ABOUT % film).encode(), 1))
    print(film, len(frames), sheet.size)


if __name__ == "__main__":
    main()
