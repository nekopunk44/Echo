"""Рука Цензора с ножницами для перемотки «Заново»: рукав фрака справа, лезвия влево, семь кадров от раскрытых до сомкнутых.

Большой палец продет в верхнее кольцо, средний и безымянный — в нижнее, указательный лежит вдоль ручки, мизинец подпирает
кольцо снизу: пальцы и кисть едут вместе с кольцами.

    blender -b -P tools/blender/censor_arm.py -- <папка> [rough]
Рисунок кладёт tools/art/censor_arm.py в assets/cut/. Винт ножниц стоит в начале координат.
"""

import math
import os
import sys

import mathutils

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import censor  # noqa: E402
import heroes  # noqa: E402
from hero_kit import V, place  # noqa: E402

OPEN, COUNT = 0.52, 7  # раствор, рад, и число кадров
heroes.VIEWS["cut"] = (0.0, 0.16, 1500, 2.2, -0.46, 0.46)
heroes.ASIDE["cut"] = 0.34  # кадр сдвинут вправо: там рукав


def arm(gap):
    def draw(f, *_):
        m = censor.paints()
        glove = m["glove"]
        blades = mathutils.Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        censor.scissors(f, m, blades, -gap)
        lean, wide = gap / 2, gap / OPEN
        # Середины колец: расходятся вместе с лезвиями.
        low = V((0.295 * math.cos(lean) - 0.092 * math.sin(lean), 0, -0.092 * math.cos(lean) - 0.295 * math.sin(lean)))
        high = V((low.x, 0, -low.z))
        palm = place((0.505 + 0.006 * wide, 0.004, -0.016), pitch=0.10 * wide)
        # Кисть тыльной стороной к зрителю: от запястья к костяшкам шире и площе.
        side = palm @ place((0, 0, 0), pitch=-math.pi / 2)
        f.loft([(side, 0, 0, z, high_, thick) for z, high_, thick in ((-0.125, 0.056, 0.044), (-0.080, 0.070, 0.050), (-0.020, 0.086, 0.052), (0.040, 0.088, 0.046), (0.078, 0.074, 0.036))], glove, line=0.013, sides=44)

        def finger(points, radii):
            f.tube(points, radii, glove, line=0.012, sides=18, per=7)

        knuckle = lambda z: palm @ V((-0.066, -0.020, z))  # noqa: E731
        rim = 0.094  # ближний к кисти край кольца
        # Мизинец снаружи, подпирает кольцо снизу; безымянный и средний уходят в кольцо; указательный — поверх ручки.
        finger([knuckle(-0.062), low + V((rim + 0.012, -0.040, -0.082)), low + V((0.036, -0.030, -0.108)), low + V((-0.012, 0.018, -0.100))], (0.024, 0.024, 0.022, 0.018))
        finger([knuckle(-0.026), low + V((rim + 0.030, -0.062, -0.026)), low + V((rim - 0.026, -0.058, -0.024)), low + V((0.018, 0.036, -0.018))], (0.027, 0.027, 0.026, 0.022))
        finger([knuckle(0.014), low + V((rim + 0.030, -0.064, 0.022)), low + V((rim - 0.028, -0.060, 0.020)), low + V((0.016, 0.036, 0.022))], (0.028, 0.028, 0.027, 0.022))
        along = V((-math.cos(lean), 0, math.sin(lean)))
        rest = low + V((0.0, 0, 0.088))
        finger([knuckle(0.052), rest + V((0.070, -0.050, 0.014)), rest + along * 0.030 + V((0, -0.056, 0.004)), rest + along * 0.105 + V((0, -0.040, -0.014))], (0.028, 0.027, 0.025, 0.020))
        # Большой палец: толстое основание на кисти, сустав, подушечка в верхнем кольце.
        base = palm @ V((0.030, -0.034, 0.052))
        f.ball(place(base), (0, 0, 0), (0.056, 0.034, 0.046), glove, line=0.012)
        finger([base, high + V((rim + 0.052, -0.066, 0.010)), high + V((rim - 0.022, -0.062, 0.004)), high + V((0.014, 0.034, 0.0))], (0.040, 0.035, 0.033, 0.027))
        for z in (-0.046, -0.010, 0.026):  # три стрелки на перчатке
            f.crease([palm @ V((0.052, -0.050, z * 0.72)), palm @ V((0.012, -0.053, z * 0.92)), palm @ V((-0.026, -0.047, z))], 0.007)
        wrist = palm @ V((0.095, 0.004, 0.004))
        way = (V((1.9, 0.02, -0.075)) - wrist).normalized()
        f.tube([wrist - way * 0.020, wrist + way * 0.060], (0.074, 0.082), m["shirt"], line=0.013, sides=36)
        f.tube([wrist + way * 0.040, wrist + way * 0.120], (0.098, 0.102), m["shoe"], line=0.014, sides=36)
        f.tube([wrist + way * 0.110, wrist + way * 0.42, wrist + way * 0.80, wrist + way * 1.30], (0.106, 0.124, 0.136, 0.150), m["suit"], line=0.016, sides=40)
        for q in (0.0, 1.0):
            f.ball(place(wrist + way * (0.170 + q * 0.075) + V((0, -0.104, -0.036))), (0, 0, 0), (0.021, 0.018, 0.021), m["gold"], line=0.009)
        for q, rise, long in ((0.36, 0.060, 0.11), (0.47, 0.020, 0.07), (0.78, 0.075, 0.13)):  # складки рукава
            at = wrist + way * q
            f.crease([at + V((0, -0.118, rise)), at + V((0.035, -0.132, rise - long * 0.5)), at + V((0.050, -0.130, rise - long))], 0.007)

    return draw


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    folder = os.path.abspath(args[0])
    os.makedirs(folder, exist_ok=True)
    ink = heroes.outline_material()
    for i in range(COUNT):
        name = "cutarm%d" % i
        heroes.HEROES[name] = arm(OPEN * (1 - i / (COUNT - 1)))
        heroes.shoot(name, "idle", "cut", 0, 1, folder, ink, "rough" in args)


if __name__ == "__main__":
    main()
