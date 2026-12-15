"""Что снимать у врагов: общее для съёмки (foes.py) и листов (tools/art/foe_sheets.py)."""

SHOT = 230  # точек на метр при съёмке; рисунок вдвое мельче
STORED = 84.0  # точек на метр в листе: примерно столько враг занимает на экране 1080
LOW, HIGH = -1.10, 2.70  # м: низ и верх кадра съёмки
# Фильмы и места: у врагов, которые живут в одном месте (castle, crypt, lab, parking, port, helipad), лист свой, он ложится поверх листа фильма.
FILMS = {"horror": ("butcher", "phantom", "stalker", "doll"), "action": ("extra", "grenadier", "biker", "drone"), "western": ("bandit", "gunslinger", "tumbleweed"), "castle": ("knight",), "crypt": ("mummy",), "lab": ("assistant",), "parking": ("stuntman",), "port": ("diver",), "helipad": ("rocketeer",)}

MOODS = {"western": "sunset"}  # свет места, см. tools/art/hero_print.py; остальные фильмы ночные


def views(action):
    """Ракурсы движения: v0 — лицом, v4 — боком, v8 — спиной."""
    return ("v2", "v6") if action == "fall" else ("v0", "v2", "v4", "v6", "v8")
