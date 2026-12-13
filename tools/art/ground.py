"""Земля арены: два бесшовных квадрата, то, что торчит из земли прямо (трава, мусор), и карта пятен.

    python tools/art/ground.py [биом ...]   ->  assets/biomes/<биом>/ground_a.png, ground_b.png, tufts.png, mist.png

Квадраты в игре лежат ромбами, а трава и мусор стоят прямо, поэтому они отдельной картинкой.
Всё считается на торе: края совпадают сами. Свет — слева сверху, как на предметах (tools/blender/set_kit.py).
Шейдер пола (fx/night_ground.gdshader) перемешивает квадраты по большой карте пятен, поэтому повтор не бросается в глаза.
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024  # точек; в игре квадрат занимает 512 единиц
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "biomes")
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


def slabs(count, gap):
    """Квадратные плиты count на count: номер, расстояние до шва (0 в шве) и координаты внутри плиты -1..1."""
    step = SIZE / count
    yy, xx = np.mgrid[0:SIZE, 0:SIZE] + 0.5
    index = (yy // step).astype(int) * count + (xx // step).astype(int)
    u, v = (xx % step) / step * 2 - 1, (yy % step) / step * 2 - 1
    edge = (1 - np.maximum(np.abs(u), np.abs(v))) * step / 2 - gap
    return index, edge, u, v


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


def save(array, out, name, *layers):
    image = Image.fromarray(np.clip(array, 0, 255).astype(np.uint8)).convert("RGBA")
    for layer in layers:
        image.alpha_composite(layer)
    image.convert("RGB").save(os.path.join(out, name), optimize=True)


def mist(out):
    """R — клубы, G — большие пятна (какой квадрат, где светло), B — мелкая рябь."""
    n = 256
    layers = [cloud(n, 2.4, 2), cloud(n, 3.0, 2), cloud(n, 1.7, 5)]
    Image.fromarray((np.stack(layers, 2) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(
        os.path.join(out, "mist.png"), optimize=True
    )


# ---------------------------------------------------------------- «Ужасы»: трава и старая плитка


def horror(out):
    soil = cloud(SIZE, 2.0, 3) * 0.75 + cloud(SIZE, 1.2, 12) * 0.25
    base = ramp(soil, [(0, "#1a1430"), (0.3, "#211a3a"), (0.48, "#232544"), (0.62, "#23344c"), (0.8, "#284654")])
    index, near, far = cells(26, 0.45)
    pebble = (near < 9) & (rng.uniform(size=26 * 26)[index] < 0.05)
    base[pebble] = rgb("#4a4470")
    base[pebble & (np.roll(near, (4, 4), (0, 1)) < 8)] = rgb("#6a649a")
    save(base, out, "ground_a.png", leaves(46, ["#5a3050ff", "#6e3a4aff", "#43285cff"]))

    index, near, far = cells(7, 0.24)
    edge = far - near + (cloud(SIZE, 1.6, 6) - 0.5) * 12.0  # ширина шва
    tone = rng.uniform(-0.12, 0.12, 200)[index]
    worn = cloud(SIZE, 1.8, 5)
    shade = 0.46 + tone + (worn - 0.5) * 0.42 + slope_light(np.clip(edge / 16.0, 0, 1) * 7.0) * 0.42
    face = ramp(shade, [(0, "#1d1838"), (0.24, "#2a2448"), (0.4, "#352f58"), (0.56, "#403a69"), (0.76, "#565086")])
    seam = np.clip((edge - 5.0) / 3.0, 0, 1)[..., None]
    out_px = ramp(worn, [(0, "#120d24"), (0.5, "#171a30"), (0.72, "#1c3242")]) * (1 - seam) + face * seam
    vein = np.abs(cloud(SIZE, 2.2, 4) - 0.5) < 0.006  # трещины через плиты
    out_px[vein & (edge > 9)] = rgb("#1d1838")
    moss = np.clip((cloud(SIZE, 2.2, 3) - 0.66) / 0.05, 0, 1)[..., None] * np.clip(1.4 - edge / 40.0, 0.25, 1)[..., None]
    out_px = out_px * (1 - moss) + ramp(worn, [(0, "#1c3a48"), (0.55, "#26505a")]) * moss
    save(out_px, out, "ground_b.png", leaves(20, ["#5a3050ff", "#6e3a4aff"]))

    dark = tufts(130, ["#182c40ff", "#1c3548ff"], 30)
    dark.alpha_composite(tufts(110, ["#2c5a62ff", "#346a68ff", "#25495aff"], 28))
    dark.save(os.path.join(out, "tufts.png"), optimize=True)


# ---------------------------------------------------------------- «Ужасы», замок: плиты зала и шахматный мрамор


def castle(out):
    index, edge, u, v = slabs(4, 3.0)
    edge = edge + (cloud(SIZE, 1.6, 8) - 0.5) * 9.0  # края выщерблены
    tone = rng.uniform(-0.15, 0.15, 16)[index]
    worn = cloud(SIZE, 1.8, 5)
    shade = 0.46 + tone + (worn - 0.5) * 0.44 + slope_light(np.clip(edge / 14.0, 0, 1) * 7.0) * 0.42
    face = ramp(shade, [(0, "#1c1732"), (0.24, "#272040"), (0.4, "#322a4e"), (0.56, "#3d345c"), (0.78, "#524875")])
    seam = np.clip((edge - 1.0) / 3.0, 0, 1)[..., None]
    floor = rgb("#100b1e") * (1 - seam) + face * seam
    crack = (np.abs(cloud(SIZE, 2.1, 4) - 0.5) < 0.006) & (rng.uniform(size=16)[index] < 0.5)
    floor[crack & (edge > 6)] = rgb("#161028")
    soot = np.clip((cloud(SIZE, 2.4, 3) - 0.72) / 0.1, 0, 1)[..., None]
    save(floor * (1 - soot * 0.35), out, "ground_a.png")

    index, edge, u, v = slabs(8, 1.5)
    odd = ((index // 8 + index % 8) % 2)[..., None]
    veins = np.abs(cloud(SIZE, 2.0, 5) - 0.5) < 0.012
    tone = rng.uniform(-0.12, 0.12, 64)[index]
    shade = 0.5 + tone + (cloud(SIZE, 1.7, 5) - 0.5) * 0.4 + slope_light(np.clip(edge / 7.0, 0, 1) * 5.0) * 0.35
    dark = ramp(shade, [(0, "#17122b"), (0.3, "#1f1936"), (0.5, "#282042"), (0.72, "#33294f")])
    pale = ramp(shade, [(0, "#352d50"), (0.3, "#42395f"), (0.5, "#50466e"), (0.72, "#625780")])
    dark[veins], pale[veins] = rgb("#3a3058"), rgb("#453b62")
    tile = dark * (1 - odd) + pale * odd
    lost = (rng.uniform(size=64)[index] < 0.07) & (edge > 0)  # выбитые плитки: под ними земля
    tile[lost] = (ramp(cloud(SIZE, 1.2, 12), [(0, "#120d20"), (0.45, "#1a142b"), (0.7, "#241c38")]))[lost]
    seam = np.clip(edge / 2.0, 0, 1)[..., None]
    save(rgb("#0e0a1a") * (1 - seam) + tile * seam, out, "ground_b.png")
    litter = scraps(40, ["#4a4066ff", "#3a3156ff", "#574c74ff"], 9)
    litter.alpha_composite(leaves(26, ["#5c1d3cff", "#46172fff"]))  # облетевшие лепестки
    litter.save(os.path.join(out, "tufts.png"), optimize=True)


# ---------------------------------------------------------------- «Боевик»: мокрый асфальт и тротуар


def scraps(count, colors, reach):
    """Мусор: мятые листки и осколки."""
    items = [
        (rng.uniform(0, SIZE, 2), rng.uniform(reach * 0.5, reach), rng.integers(len(colors)), rng.uniform(0.55, 1.0, 5))
        for _ in range(count)
    ]

    def paint(draw, ox, oy):
        for (x, y), r, c, k in items:
            ring = [(ox + x + np.cos(a) * r * q, oy + y + np.sin(a) * r * q * 0.6) for a, q in zip(np.linspace(0, 5.0, 5), k)]
            draw.polygon(ring, fill=colors[c])

    return wrapped(paint)


def action(out):
    grain = cloud(SIZE, 0.6, 40)
    big = cloud(SIZE, 2.2, 3)
    shade = big * 0.62 + grain * 0.3
    road = ramp(shade, [(0, "#161a30"), (0.3, "#1c2138"), (0.46, "#232842"), (0.62, "#2b304c")])
    spark = (rng.uniform(size=(SIZE, SIZE)) < 0.004)[..., None]
    road = np.where(spark, rgb("#4a5078"), road)
    crack = np.abs(cloud(SIZE, 2.0, 4) - 0.5) < 0.0045
    road[crack] = rgb("#0e1022")
    wet = np.clip((cloud(SIZE, 2.6, 2) - 0.68) / 0.03, 0, 1)[..., None]  # лужи: в них отражается неон
    neon = ramp(cloud(SIZE, 2.4, 3), [(0, "#1d2c66"), (0.36, "#25459a"), (0.55, "#5a2f8c"), (0.72, "#8a3480")])
    road = road * (1 - wet) + (neon * 0.55 + road * 0.3) * wet
    save(road, out, "ground_a.png")

    index, edge, u, v = slabs(8, 2.5)
    tone = rng.uniform(-0.13, 0.13, 64)[index]
    worn = cloud(SIZE, 1.7, 5)
    shade = 0.48 + tone + (worn - 0.5) * 0.36 + slope_light(np.clip(edge / 9.0, 0, 1) * 6.0) * 0.4
    face = ramp(shade, [(0, "#222544"), (0.26, "#2d3152"), (0.42, "#383c60"), (0.58, "#454a72"), (0.78, "#5a608c")])
    seam = np.clip(edge / 2.0, 0, 1)[..., None]
    walk = rgb("#12142a") * (1 - seam) + face * seam
    broken = (rng.uniform(size=64)[index] < 0.12) & (np.abs(cloud(SIZE, 1.8, 6) - 0.5) < 0.02)
    walk[broken] = rgb("#171a32")
    wet = np.clip((cloud(SIZE, 2.4, 3) - 0.8) / 0.03, 0, 1)[..., None]
    walk = walk * (1 - wet * 0.7) + neon * wet * 0.6
    save(walk, out, "ground_b.png")
    litter = scraps(34, ["#8a90b8ff", "#6a7098ff", "#a86a50ff", "#4a5078ff"], 11)
    litter.save(os.path.join(out, "tufts.png"), optimize=True)


# ---------------------------------------------------------------- «Вестерн»: песок и растрескавшаяся земля


def western(out):
    dune = cloud(SIZE, 2.4, 2)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE] / SIZE * 2 * np.pi
    ripple = np.sin(yy * 22 + np.sin(xx * 2 + dune * 7) * 2.4 + dune * 16) * 0.5 + 0.5
    shade = dune * 0.6 + ripple * 0.2 * (0.4 + dune) + cloud(SIZE, 0.7, 40) * 0.16
    sand = ramp(shade, [(0, "#4a2c42"), (0.24, "#5a3547"), (0.4, "#6d404c"), (0.56, "#824e52"), (0.72, "#99615a")])
    index, near, far = cells(24, 0.45)
    pebble = (near < 10) & (rng.uniform(size=24 * 24)[index] < 0.07)
    sand[pebble] = rgb("#5a3a50")
    sand[pebble & (np.roll(near, (4, 4), (0, 1)) < 8)] = rgb("#b07a6c")
    save(sand, out, "ground_a.png")

    index, near, far = cells(11, 0.36)
    edge = far - near + (cloud(SIZE, 1.4, 8) - 0.5) * 9.0
    tone = rng.uniform(-0.12, 0.12, 400)[index]
    worn = cloud(SIZE, 1.8, 5)
    shade = 0.46 + tone + (worn - 0.5) * 0.4 + slope_light(np.clip(edge / 12.0, 0, 1) * 6.0) * 0.4
    face = ramp(shade, [(0, "#452a40"), (0.26, "#573446"), (0.42, "#6a3f4a"), (0.58, "#7d4b50"), (0.78, "#986058")])
    seam = np.clip((edge - 2.5) / 2.5, 0, 1)[..., None]
    save(rgb("#2a1a30") * (1 - seam) + face * seam, out, "ground_b.png")
    dry = tufts(70, ["#6a4a3aff", "#7d5a3cff"], 30)
    dry.alpha_composite(tufts(64, ["#b08a4aff", "#9a7844ff", "#c9a05aff"], 26))
    dry.save(os.path.join(out, "tufts.png"), optimize=True)


# ---------------------------------------------------------------- «Киберпанк»: стальные листы и светящаяся сетка


def cyber(out):
    index, edge, u, v = slabs(4, 3.0)
    tone = rng.uniform(-0.12, 0.12, 16)[index]
    worn = cloud(SIZE, 1.6, 6)
    shade = 0.46 + tone + (worn - 0.5) * 0.3 + slope_light(np.clip(edge / 10.0, 0, 1) * 7.0) * 0.45
    steel = ramp(shade, [(0, "#17183a"), (0.26, "#1f2146"), (0.42, "#282b54"), (0.58, "#333764"), (0.8, "#4c5290")])
    step = SIZE / 4
    for sx in (-0.84, 0.84):  # болты по углам
        for sy in (-0.84, 0.84):
            d = np.hypot((u - sx) * step / 2, (v - sy) * step / 2)
            steel[d < 7] = rgb("#5a60a0")
            steel[d < 3.4] = rgb("#1a1b3e")
    tread = (rng.uniform(size=16)[index] < 0.4) & (np.abs(u) < 0.7) & (np.abs(v) < 0.7)
    dash = (np.sin((u + v) * 34) > 0.72) & (np.sin((u - v) * 17) > 0)
    steel[tread & dash] = rgb("#3f4478")
    seam = np.clip(edge / 2.0, 0, 1)[..., None]
    save(rgb("#0a0a20") * (1 - seam) + steel * seam, out, "ground_a.png")

    index, edge, u, v = slabs(8, 0.0)
    depth = cloud(SIZE, 2.2, 3)
    glass = ramp(depth, [(0, "#0e0f2c"), (0.4, "#121538"), (0.65, "#161b46")])
    line = np.exp(-np.abs(edge) / 2.2)[..., None]
    halo = np.exp(-np.abs(edge) / 15.0)[..., None]
    grid = glass + rgb("#0a8aa8") * halo * 0.2 + rgb("#30d8f0") * line * 0.27
    lit = rng.uniform(size=64)[index]
    grid += rgb("#7a2a9c") * ((lit < 0.09) * np.clip(edge / 30, 0, 1))[..., None] * 0.42
    grid += rgb("#0a7a98") * ((lit > 0.93) * np.clip(edge / 30, 0, 1))[..., None] * 0.6

    def traces(draw, ox, oy):
        for path in paths:
            draw.line([(ox + x, oy + y) for x, y in path], fill="#c43a8890", width=4)
            for x, y in (path[0], path[-1]):
                draw.ellipse([ox + x - 8, oy + y - 8, ox + x + 8, oy + y + 8], outline="#d85aa8c0", width=4)

    paths = []
    cell = SIZE / 8
    for _ in range(7):  # дорожки схем идут по линиям сетки
        x, y = rng.integers(0, 8, 2) * cell + cell / 2
        path = [(x, y)]
        for k in range(4):
            run = rng.integers(1, 3) * cell * rng.choice([-1, 1])
            x, y = (x + run, y) if k % 2 else (x, y + run)
            path.append((x, y))
        paths.append(path)
    save(grid, out, "ground_b.png", wrapped(traces))
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(os.path.join(out, "tufts.png"))  # на крыше ничего не растёт


BIOMES = {"horror": horror, "castle": castle, "action": action, "western": western, "cyber": cyber}

if __name__ == "__main__":
    for name in sys.argv[1:] or BIOMES:
        folder = os.path.join(ROOT, name)
        os.makedirs(folder, exist_ok=True)
        rng = np.random.default_rng(1331)
        BIOMES[name](folder)
        mist(folder)
