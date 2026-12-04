"""Режет лист частей героя (перекладная анимация) на отдельные PNG с прозрачным фоном.

Фон убирается так же, как у врагов (cutout.py), потом каждая связная фигура сохраняется отдельно:
    python tools/art/parts.py <лист.png> <папка>   ->  <папка>/part_<n>.png, список рамок в выводе
Номера — по строкам сверху вниз, в строке слева направо. Мелкие крошки (< 1% площади листа) пропускаются.
"""

import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

import cutout


def main():
    src, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    img = cutout.cutout(src)  # обрезано по рамке всех частей
    alpha = np.asarray(img.getchannel("A")) > 128
    mask = Image.fromarray(np.where(alpha, 255, 0).astype(np.uint8)).copy()
    boxes = []
    ys, xs = np.nonzero(alpha)
    seen = np.zeros_like(alpha)
    for y, x in zip(ys[::97], xs[::97]):  # затравки с шагом: каждая часть большая, её точно заденет
        if seen[y, x]:
            continue
        ImageDraw.floodfill(mask, (int(x), int(y)), 100)
        comp = np.asarray(mask) == 100
        seen |= comp
        if comp.sum() < alpha.size * 0.01:
            mask = Image.fromarray(np.where(comp, 0, np.asarray(mask)).astype(np.uint8)).copy()
            continue
        cy, cx = np.nonzero(comp)
        boxes.append((cy.min(), cx.min(), cy.max() + 1, cx.max() + 1, comp))
        mask = Image.fromarray(np.where(comp, 50, np.asarray(mask)).astype(np.uint8)).copy()
    row_h = img.height / 8
    boxes.sort(key=lambda b: (int(b[0] // row_h), b[1]))
    rgba = np.asarray(img)
    for i, (y0, x0, y1, x1, comp) in enumerate(boxes):
        part = rgba[y0:y1, x0:x1].copy()
        part[..., 3] = np.where(comp[y0:y1, x0:x1], part[..., 3], 0)
        Image.fromarray(part).save(os.path.join(out_dir, "part_%d.png" % (i + 1)))
        print(i + 1, "x", x0, "y", y0, "w", x1 - x0, "h", y1 - y0)


if __name__ == "__main__":
    main()
