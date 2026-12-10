"""Жесты левой руки и сколько в них кадров: общее для съёмки (left_hand.py) и листов (tools/art/hero_sheets.py).

Ключевые позы жестов — в left_hand.py, кадров вдвое больше: между позами — промежуточные. Когда какой кадр — moment().
"""

# Лист героя: какие ряды в нём лежат. Бросок и удар отдельно: они нужны не каждому оружию.
SHEETS = {
    "left": (("aim", 7), ("aimdash", 16), ("gain", 3)),
    "throw": (("throw", 8), ("winddash", 16), ("throwdash", 16)),
    "hit": (("hit", 11), ("hitwind", 16), ("hitdash", 16)),
}
GAIN = ("gain", 3)
# В каких рядах виден предмет: брошенный — только пока он ещё в руке (номера кадров вместо их числа).
ITEMS = {
    "camera": SHEETS["left"],
    "popcorn": SHEETS["left"],
    "remote": SHEETS["left"],
    "torch": SHEETS["left"],
    "tags": (("throw", (0, 1, 7)), ("winddash", 16), GAIN),
    "tape": (("throw", (0, 1, 7)), ("winddash", 16), GAIN),
    "bat": (*SHEETS["hit"], GAIN),
    "rewind": (("throw", (0, 1, 7)), ("winddash", 16), GAIN),
    "clearance": (("throw", (0, 1, 7)), ("winddash", 16), GAIN),
    "homerun": (*SHEETS["hit"], GAIN),
    "stopframe": SHEETS["left"],
}
BATS = ("bat", "homerun")
# Своё оружие после монтажа (montage.py) ложится поверх правой руки: для каждого листа героя — свой лист оружия.
WORN = ("own_fight", "own_between", *("own_" + name for name in SHEETS))
# Удар: занёс (3 — рука опущена, 0 — бита за плечом), на пятом кадре попал (1), пронёс (2), опустил (3).
HIT_TIMES = (3.3, 3.65, 0.0, 0.15, 0.5, 1.0, 1.45, 1.9, 2.35, 2.7, 3.0)
STANDING = ("aim", "gain", "throw", "hit")
ELBOW_ROOM = 0.90  # м: на столько кадр удара шире, иначе бита уходит за край
BAT_ROOM = 0.68  # м: у кадров с битой столько же вверх, она выше руки с любой другой обновкой
HEADROOM = 0.30  # м: на столько кадр съёмки выше обычного боя, иначе не влезет поднятая рука


def moment(action, number):
    """Какому мигу между ключевыми позами отвечает кадр. На бегу поза одна, номер — кадр бега."""
    if action == "hit":
        return HIT_TIMES[number]
    return number / 2 if action in STANDING else number


def jobs(rows):
    """Что снимать: движение, номер кадра, сколько кадров во всём ряду."""
    whole = {name: count for sheet in SHEETS.values() for name, count in sheet}
    return [(name, i, whole[name]) for name, count in rows for i in (range(count) if isinstance(count, int) else count)]
