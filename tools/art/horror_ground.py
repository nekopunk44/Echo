"""Земля арены «Ужасы»: два бесшовных квадрата, трава и старая плитка, пучки травы и карта тумана.

    python tools/art/horror_ground.py   ->  assets/biomes/horror/grass.png, stones.png, tufts.png, mist.png

Квадраты в игре лежат ромбами, а пучки травы стоят прямо, поэтому они отдельной картинкой.

Всё считается на торе: края совпадают сами. Свет — луна слева сверху, как на предметах (tools/blender/horror_set.py).
Шейдер пола (fx/night_ground.gdshader) перемешивает квадраты по большой карте пятен, поэтому повтор не бросается в глаза.
"""

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024  # точек; в игре квадрат занимает 512 единиц
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "biomes", "horror")
rng = np.random.default_rng(1331)


def cloud(n, roughness, cut=0):
    """Бесшовный шум 0..1: спектр 1/f^roughness."""
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2
    f[0, 0] = 1.0
    spectrum = np.fft.fft2(rng.normal(size=(n, n))) / f ** (roughness / 2.0)
    spectrum[0, 0] = 0.0
    if cut:
        spectrum[f < (cut / n) ** 2] = 0.0
    x = np.real(np.fft.ifft2(spectrum))
    lo, hi = np.percentile(x, [1, 99])
    return np.clip((x - lo) / (hi - lo), 0, 1)


def rgb(hex_color):
    return np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)], dtype=float)


def ramp(x, stops):
    """Ступени тона с мягкой границей: рисованный вид, а не фотография."""
    out = np.zeros(x.shape + (3,)) + rgb(stops[0][1])
    for at, color in stops[1:]:
        k = np.clip((x - at) / 0.035 + 0.5, 0, 1)[..., None]
        out = out * (1 - k) + rgb(color) * k
    return out


def cells(count, jitter):
    """Плитки: ближайшие две точки сетки с разбросом. Возвращает номер, F1, F2."""
    step = SIZE / count
    gx, gy = np.meshgrid(np.arange(count), np.arange(count))
    px = (gx + 0.5 + (gy % 2) * 0.5 + rng.uniform(-jitter, jitter, gx.shape)) * step
    py = (gy + 0.5 + rng.uniform(-jitter, jitter, gx.shape)) * step
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(float)
    best = np.full((SIZE, SIZE), 1e9)
    second = best.copy()
    index = np.zeros((SIZE, SIZE), int)
    for i, (cx, cy) in enumerate(zip(px.ravel(), py.ravel())):
        dx = np.abs(xx - cx % SIZE)
        dy = np.abs(yy - cy % SIZE)
        d = np.hypot(np.minimum(dx, SIZE - dx), np.minimum(dy, SIZE - dy))
        closer = d < best
        second = np.where(closer, best, np.minimum(second, d))
        index = np.where(closer, i, index)
        best = np.where(closer, d, best)
    return index, best, second


def slope_light(height):
    """Свет слева сверху по рельефу, -1..1."""
    dx = np.roll(height, -1, 1) - np.roll(height, 1, 1)
    dy = np.roll(height, -1, 0) - np.roll(height, 1, 0)
    return np.clip((dx + dy) * 0.5, -1, 1)


def wrapped(draw_fn):
    """Рисует на холсте 3 на 3 и берёт середину: фигуры, выходящие за край, продолжаются с другой стороны."""
    layer = Image.new("RGBA", (SIZE * 3, SIZE * 3), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for ox in range(3):
        for oy in range(3):
            draw_fn(draw, ox * SIZE, oy * SIZE)
    return layer.crop((SIZE, SIZE, SIZE * 2, SIZE * 2))


def tufts(count, colors, tall):
    spots = [
        (rng.uniform(0, SIZE), rng.uniform(0, SIZE), rng.integers(len(colors)), rng.uniform(0.6, 1.2)) for _ in range(count)
    ]
    blades = [[(rng.uniform(-1, 1), rng.uniform(0.5, 1.0)) for _ in range(6)] for _ in spots]

    def paint(draw, ox, oy):
        for (x, y, c, k), fan in zip(spots, blades):
            for lean, h in fan:
                bx, by = ox + x + lean * 7 * k, oy + y
                tip = (bx + lean * 13 * k, by - tall * h * k)
                draw.polygon([(bx - 2.4 * k, by), (bx + 2.4 * k, by), tip], fill=colors[c])

    return wrapped(paint)


def leaves(count, colors):
    items = [
        (rng.uniform(0, SIZE), rng.uniform(0, SIZE), rng.uniform(0, 6.28), rng.uniform(5, 10), rng.integers(len(colors)))
        for _ in range(count)
    ]

    def paint(draw, ox, oy):
        for x, y, a, r, c in items:
            u = np.array([np.cos(a), np.sin(a)]) * r
            v = np.array([-u[1], u[0]]) * 0.45
            o = np.array([ox + x, oy + y])
            draw.polygon([tuple(o - u), tuple(o + v), tuple(o + u), tuple(o - v)], fill=colors[c])

    return wrapped(paint)


def save(array, name, *layers):
    image = Image.fromarray(np.clip(array, 0, 255).astype(np.uint8)).convert("RGBA")
    for layer in layers:
        image.alpha_composite(layer)
    image.convert("RGB").save(os.path.join(OUT, name), optimize=True)


def grass():
    soil = cloud(SIZE, 2.0, 3) * 0.75 + cloud(SIZE, 1.2, 12) * 0.25
    base = ramp(soil, [(0, "#1a1430"), (0.3, "#211a3a"), (0.48, "#232544"), (0.62, "#23344c"), (0.8, "#284654")])
    index, near, far = cells(26, 0.45)
    pebble = (near < 9) & (rng.uniform(size=26 * 26)[index] < 0.05)
    base[pebble] = rgb("#4a4470")
    base[pebble & (np.roll(near, (4, 4), (0, 1)) < 8)] = rgb("#6a649a")
    save(base, "grass.png", leaves(46, ["#5a3050ff", "#6e3a4aff", "#43285cff"]))


def stones():
    index, near, far = cells(7, 0.24)
    crack = cloud(SIZE, 1.6, 6)
    edge = far - near + (crack - 0.5) * 12.0  # ширина шва
    lift = np.clip(edge / 16.0, 0, 1)
    tone = rng.uniform(-0.12, 0.12, 200)[index]
    worn = cloud(SIZE, 1.8, 5)
    shade = 0.46 + tone + (worn - 0.5) * 0.42 + slope_light(lift * 7.0) * 0.42
    face = ramp(shade, [(0, "#1d1838"), (0.24, "#2a2448"), (0.4, "#352f58"), (0.56, "#403a69"), (0.76, "#565086")])
    seam = np.clip((edge - 5.0) / 3.0, 0, 1)[..., None]
    ground = ramp(worn, [(0, "#120d24"), (0.5, "#171a30"), (0.72, "#1c3242")])
    out = ground * (1 - seam) + face * seam
    vein = np.abs(cloud(SIZE, 2.2, 4) - 0.5) < 0.006  # трещины через плиты
    out[vein & (edge > 9)] = rgb("#1d1838")
    moss = np.clip((cloud(SIZE, 2.2, 3) - 0.66) / 0.05, 0, 1)[..., None] * np.clip(1.4 - edge / 40.0, 0.25, 1)[..., None]
    out = out * (1 - moss) + ramp(worn, [(0, "#1c3a48"), (0.55, "#26505a")]) * moss
    save(out, "stones.png", leaves(20, ["#5a3050ff", "#6e3a4aff"]))


def blades():
    dark = tufts(130, ["#182c40ff", "#1c3548ff"], 30)
    dark.alpha_composite(tufts(110, ["#2c5a62ff", "#346a68ff", "#25495aff"], 28))
    dark.save(os.path.join(OUT, "tufts.png"), optimize=True)


def mist():
    """R — клубы, G — большие пятна (трава или плитка, лунный свет), B — мелкая рябь."""
    n = 256
    layers = [cloud(n, 2.4, 2), cloud(n, 3.0, 2), cloud(n, 1.7, 5)]
    Image.fromarray((np.stack(layers, 2) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(
        os.path.join(OUT, "mist.png"), optimize=True
    )


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    grass()
    stones()
    blades()
    mist()
