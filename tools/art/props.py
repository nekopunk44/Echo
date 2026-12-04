"""Режет картинку 2x2 с четырьмя предметами биома на отдельные спрайты с прозрачным фоном.

    python tools/art/props.py <исходник.png> <биом>   ->  assets/biomes/<биом>_prop_1..4.png
Порядок: левый верхний, правый верхний, левый нижний, правый нижний. Длинная сторона — 256 px.
"""

import os
import sys
import tempfile

from PIL import Image

import cutout

SIZE = 256


def main():
    src, biome = sys.argv[1], sys.argv[2]
    out_dir = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "biomes")
    img = Image.open(src).convert("RGB")
    w, h = img.size
    tmp = os.path.join(tempfile.gettempdir(), "echo_prop.png")
    for i, (x, y) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        img.crop((x * w // 2, y * h // 2, (x + 1) * w // 2, (y + 1) * h // 2)).save(tmp)
        prop = cutout.cutout(tmp)
        k = SIZE / max(prop.size)
        prop = prop.resize((round(prop.width * k), round(prop.height * k)), Image.LANCZOS)
        prop.save(os.path.join(out_dir, "%s_prop_%d.png" % (biome, i + 1)))
    os.remove(tmp)
    print(biome, "ok")


if __name__ == "__main__":
    main()
