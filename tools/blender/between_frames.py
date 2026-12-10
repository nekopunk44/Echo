"""Промежуточные кадры боя: между каждыми двумя соседними кадрами — ещё один, чтобы бег и удары шли плавно.

Старые кадры остаются на своём листе (<герой>_fight.webp), эти лежат на втором (<герой>_between.webp): кадр i второго
листа — миг i + 0.5. Съёмка: heroes.py -- <папка> <герой> 0/3 between, лист: hero_sheets.py <герой> <папка> between.
"""

import tween

LOOPS = ("walk", "idle")  # после последнего кадра снова первый
STRIDES = {"clerk": ("dash", "snatch"), "projectionist": ("dash",)}  # бросок на бегу: по четыре кадра на каждую ногу
LIT = 2  # фонарь Потапа: первые два кадра — вскинул, дальше светит по кругу


def after(hero, action, i, count):
    """Какой кадр идёт за кадром i; пусто — движение кончилось."""
    if hero == "guard" and action == "toss" and i == count - 1:
        return LIT
    if action in LOOPS or (hero == "guard" and action == "dash"):
        return (i + 1) % count
    if action in STRIDES.get(hero, ()):
        return i + 1 if i % 4 != 3 else None
    return i + 1 if i < count - 1 else None


def moments(hero, action, count):
    return [i + 0.5 for i in range(count) if after(hero, action, i, count) is not None]


def pose(acts, hero, action, moment, count):
    """Поза героя в любой миг. Что движется по формуле (acts.EXACT), считается как есть, остальное — между соседними кадрами."""
    if moment == int(moment) or action == "show" or action in getattr(acts, "EXACT", ("walk", "dash")):
        return acts.act(action, moment, count)
    low = int(moment)
    return tween.between(acts.act(action, low, count), acts.act(action, after(hero, action, low, count), count), moment - low)
