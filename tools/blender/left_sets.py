"""Жесты левой руки и сколько в них кадров: общее для съёмки (left_hand.py) и листов (tools/art/hero_sheets.py)."""

# Лист героя: какие ряды в нём лежат. Бросок и удар отдельно: они нужны не каждому оружию.
SHEETS = {
    "left": (("aim", 4), ("aimdash", 8), ("gain", 2)),
    "throw": (("throw", 4), ("winddash", 8), ("throwdash", 8)),
    "hit": (("hit", 4), ("hitwind", 8), ("hitdash", 8)),
}
GAIN = ("gain", 2)
# В каких рядах виден предмет: брошенный — только пока он ещё в руке.
ITEMS = {
    "camera": SHEETS["left"],
    "popcorn": SHEETS["left"],
    "remote": SHEETS["left"],
    "torch": SHEETS["left"],
    "tags": (("throw", 1), ("winddash", 8), GAIN),
    "tape": (("throw", 1), ("winddash", 8), GAIN),
    "bat": (("hit", 4), ("hitwind", 8), ("hitdash", 8), GAIN),
}
ELBOW_ROOM = 0.90  # м: на столько кадр удара шире, иначе бита уходит за край
BAT_ROOM = 0.68  # м: у кадров удара столько же вверх, замах биты выше руки с обновкой
HEADROOM = 0.30  # м: на столько кадр съёмки выше обычного боя, иначе не влезет поднятая рука
