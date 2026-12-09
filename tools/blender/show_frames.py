"""Какие кадры сценок на экране выбора снимать. Сценка идёт двенадцать кадров в секунду, как у Лео: через кадр она заметно дёргалась.

Все кадры в один лист не влезают (предел 4096 точек), поэтому листов два: <герой>_show.webp — FIRST, <герой>_show2.webp — остальные.
Отдельным файлом: листы собирает tools/art/hero_sheets.py без Blender.
"""

LENGTH = {"courier": 78, "guard": 90, "projectionist": 71}
FIRST = {
    "courier": (*range(0, 28, 2), *range(28, 46), *range(46, 60, 2), *range(60, 73), 74, 76),
    "guard": (*range(0, 28, 2), *range(28, 54), *range(54, 64, 2), *range(64, 71), *range(72, 90, 2)),
    "projectionist": (*range(0, 51, 2), 51, *range(52, 63, 2), *range(63, 71)),
}
REST = {hero: tuple(t for t in range(LENGTH[hero]) if t not in first) for hero, first in FIRST.items()}
