"""Съёмка врагов для боя: blender -b -P tools/blender/foes.py -- <папка> <враг> 0/3

Фигура врага — foe_<враг>.py, движения — foe_<враг>_act.py (GAME и act). Ракурсов пять, от лица до спины, левую половину круга
игра получает отражением. Падение снимается с двух сторон: лежачего рассматривать некогда. Лист собирает tools/art/foe_sheets.py.
"""

import importlib
import os
import sys
import types

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import foe_sets  # noqa: E402
import heroes  # noqa: E402

FRAME = (3.4, foe_sets.LOW, foe_sets.HIGH)  # м: ширина, низ и верх кадра — с занесённым тесаком и упавшим телом


def main():
    folder, foe, share = sys.argv[sys.argv.index("--") + 1 :][:3]
    folder = os.path.abspath(folder)
    os.makedirs(folder, exist_ok=True)
    part, parts = (int(n) for n in share.split("/"))
    body, moves = importlib.import_module("foe_" + foe), importlib.import_module("foe_%s_act" % foe)
    jobs = [(action, i, count, view) for action, count in moves.GAME for i in range(count) for view in foe_sets.views(action)]
    ink = heroes.outline_material()
    for action, i, count, view in jobs[part::parts]:
        name = os.path.join(folder, "%s_%s_%s_%02d_%%s.png" % (foe, action, view, i))
        if os.path.exists(name % "flow"):
            continue  # снято раньше
        heroes.VIEWS[view] = (*heroes.VIEWS[view][:2], foe_sets.SHOT, *FRAME)
        heroes.MEET[foe] = types.SimpleNamespace(build=body.build, portrait=lambda: moves.act(action, i, count))  # noqa: B023
        own = os.path.join(folder, "part%d" % part)  # процессов несколько, а имя у снимка до переноса одно
        os.makedirs(own, exist_ok=True)
        heroes.shoot(foe, "meet", view, i, 0, own, ink)
        for ending in ("ink", "lit", "flow"):
            os.replace(os.path.join(own, "%s_meet_%s_%02d_%s.png" % (foe, view, i, ending)), name % ending)


if __name__ == "__main__":
    main()
