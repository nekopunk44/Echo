"""Промежуточные позы: между двумя ключевыми кадрами движения сколько угодно плавных. Ключевые позы в файлах движений не меняются."""

import mathutils


def between(a, b, k):
    """Поза между a и b: числа, точки и системы — плавно, слова и то, чего в одной из поз нет, — от ближней."""
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None:
        return a if k < 0.5 else b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * k
    if isinstance(a, (mathutils.Vector, mathutils.Matrix)) and type(a) is type(b):
        return a.lerp(b, k)
    if isinstance(a, dict) and isinstance(b, dict):
        return {key: between(a.get(key), b.get(key), k) for key in {**a, **b}}
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)) and len(a) == len(b):
        return type(a)(between(x, y, k) for x, y in zip(a, b))
    return a if k < 0.5 else b


def at(pose_of, t, count):
    """Поза в миг t (в ключевых кадрах). Последняя переходит в первую: так движение замыкается."""
    low = int(t)
    k = t - low
    first = pose_of(low % count)
    return first if k < 1e-6 else between(first, pose_of((low + 1) % count), k)
