"""Делает плитку пола бесшовной: края берутся из копии, сдвинутой на полплитки (её края — бывшая середина,
они стыкуются сами), середина остаётся исходной, между ними плавный переход.

    python tools/art/seamless.py <исходник.png> <биом> [контраст]   ->  assets/biomes/<биом>_floor.png (512×512)
Контраст < 1 приглушает яркие пятна (песок вестерна спорил с врагами).
"""

import os
import sys

import numpy as np
from PIL import Image

SIZE = 512


def main():
    src, biome = sys.argv[1], sys.argv[2]
    contrast = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    a = np.asarray(Image.open(src).convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)).astype(float)
    rolled = np.roll(a, (SIZE // 2, SIZE // 2), axis=(0, 1))
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    d = np.maximum(np.abs(xx - SIZE / 2), np.abs(yy - SIZE / 2)) / (SIZE / 2)
    k = np.clip((d - 0.55) / 0.45, 0.0, 1.0)
    k = (k * k * (3 - 2 * k))[..., None]
    out = a * (1 - k) + rolled * k
    mean = out.mean(axis=(0, 1))
    out = mean + (out - mean) * contrast
    path = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "biomes", "%s_floor.png" % biome)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(path)
    print(biome, "ok")


if __name__ == "__main__":
    main()
