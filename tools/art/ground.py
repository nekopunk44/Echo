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


# ---------------------------------------------------------------- «Ужасы», склеп: булыжник в воде и надгробные плиты


def crypt(out):
    index, near, far = cells(13, 0.34)
    edge = far - near + (cloud(SIZE, 1.5, 8) - 0.5) * 7.0
    tone = rng.uniform(-0.16, 0.16, 500)[index]
    worn = cloud(SIZE, 1.8, 5)
    shade = 0.46 + tone + (worn - 0.5) * 0.4 + slope_light(np.clip(edge / 15.0, 0, 1) * 8.0) * 0.46
    face = ramp(shade, [(0, "#16232a"), (0.24, "#1f2f37"), (0.4, "#2a3d45"), (0.56, "#364b53"), (0.78, "#4c646b")])
    seam = np.clip((edge - 3.0) / 3.0, 0, 1)[..., None]
    wet = ramp(worn, [(0, "#0a1216"), (0.5, "#0d1a1e"), (0.7, "#123029")])
    floor = wet * (1 - seam) + face * seam
    slime = np.clip((cloud(SIZE, 2.3, 3) - 0.68) / 0.06, 0, 1)[..., None] * np.clip(1.3 - edge / 34.0, 0.15, 1)[..., None]
    floor = floor * (1 - slime) + ramp(worn, [(0, "#1a3a34"), (0.55, "#245044")]) * slime
    save(floor, out, "ground_a.png")

    index, edge, u, v = slabs(8, 2.0)
    edge = edge + (cloud(SIZE, 1.6, 8) - 0.5) * 7.0
    tone = rng.uniform(-0.15, 0.15, 64)[index]
    shade = 0.46 + tone + (cloud(SIZE, 1.7, 5) - 0.5) * 0.42 + slope_light(np.clip(edge / 9.0, 0, 1) * 6.0) * 0.4
    face = ramp(shade, [(0, "#18262c"), (0.26, "#22343b"), (0.42, "#2d4148"), (0.58, "#3a5058"), (0.78, "#52696f")])
    crack = np.abs(cloud(SIZE, 2.1, 4) - 0.5) < 0.006
    face[crack & (edge > 5)] = rgb("#101a1f")
    seam = np.clip(edge / 2.5, 0, 1)[..., None]
    save(rgb("#0a1216") * (1 - seam) + face * seam, out, "ground_b.png")
    litter = scraps(30, ["#8c8878ff", "#6c6a60ff", "#3c5058ff"], 8)
    litter.alpha_composite(tufts(46, ["#1f4a3cff", "#2a5c48ff"], 17))
    litter.save(os.path.join(out, "tufts.png"), optimize=True)


# ---------------------------------------------------------------- «Ужасы», лаборатория: кафель и стальные листы


def lab(out):
    index, edge, u, v = slabs(16, 1.5)
    edge = edge + (cloud(SIZE, 1.4, 12) - 0.5) * 2.5
    tone = rng.uniform(-0.13, 0.13, 256)[index]
    worn = cloud(SIZE, 1.9, 4)
    shade = 0.5 + tone + (worn - 0.5) * 0.5 + slope_light(np.clip(edge / 5.0, 0, 1) * 4.0) * 0.38
    face = ramp(shade, [(0, "#1f2738"), (0.24, "#2c364b"), (0.4, "#39455c"), (0.56, "#48566e"), (0.78, "#606f88")])
    lost = (rng.uniform(size=256)[index] < 0.05) & (edge > 0)  # отбитый кафель, под ним бетон
    face[lost] = ramp(cloud(SIZE, 1.2, 12), [(0, "#151b28"), (0.45, "#1c2433"), (0.7, "#252f40")])[lost]
    crack = (np.abs(cloud(SIZE, 2.0, 5) - 0.5) < 0.005) & (edge > 2)
    face[crack] = rgb("#161c2a")
    grime = np.clip((cloud(SIZE, 2.3, 3) - 0.66) / 0.1, 0, 1)[..., None]
    stain = np.clip((cloud(SIZE, 2.5, 3) - 0.78) / 0.04, 0, 1)[..., None]  # въевшаяся жижа
    face = face * (1 - grime * 0.35)
    face = face * (1 - stain * 0.6) + rgb("#3a5230") * stain * 0.6
    seam = np.clip(edge / 1.6, 0, 1)[..., None]
    save(rgb("#121724") * (1 - seam) + face * seam, out, "ground_a.png")

    index, edge, u, v = slabs(4, 3.0)
    tone = rng.uniform(-0.10, 0.10, 16)[index]
    shade = 0.46 + tone + (cloud(SIZE, 1.7, 5) - 0.5) * 0.34 + slope_light(np.clip(edge / 9.0, 0, 1) * 7.0) * 0.44
    steel = ramp(shade, [(0, "#1a2133"), (0.26, "#242d42"), (0.42, "#2f3a52"), (0.58, "#3c4964"), (0.8, "#566580")])
    dash = (np.sin((u + v) * 26) > 0.66) & (np.sin((u - v) * 13) > 0) & (np.abs(u) < 0.82) & (np.abs(v) < 0.82)
    steel[dash] = rgb("#465472")
    steel[dash & (np.roll(dash, (3, 3), (0, 1)) == 0)] = rgb("#647492")
    step = SIZE / 4
    for sx in (-0.88, 0.88):
        for sy in (-0.88, 0.88):
            d = np.hypot((u - sx) * step / 2, (v - sy) * step / 2)
            steel[d < 7] = rgb("#62718e")
            steel[d < 3.2] = rgb("#1a2133")
    row, col = index // 4, index % 4  # на одном листе из шестнадцати — полосатая кайма
    band = (row == 1) & (col == 2) & (np.maximum(np.abs(u), np.abs(v)) > 0.80) & (edge > 0)
    steel[band] = rgb("#8a7030")
    steel[band & (np.sin((u + v) * 22) > 0)] = rgb("#1c2130")
    seam = np.clip(edge / 2.0, 0, 1)[..., None]
    save(rgb("#0e121e") * (1 - seam) + steel * seam, out, "ground_b.png")
    litter = scraps(34, ["#8d99aeff", "#5d6a82ff", "#a8b2c2ff"], 7)
    litter.alpha_composite(leaves(12, ["#6f9438ff", "#55742cff"]))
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


def parking(out):
    """Парковка: стёртый крашеный бетон со следами шин и бетонные плиты с масляными пятнами."""
    index, edge, u, v = slabs(4, 2.2)
    grain = cloud(SIZE, 0.7, 30)
    worn = cloud(SIZE, 2.1, 3)
    tone = rng.uniform(-0.05, 0.05, 16)[index]
    shade = 0.48 + tone + (worn - 0.5) * 0.46 + (grain - 0.5) * 0.20
    floor = ramp(shade, [(0, "#1b212c"), (0.26, "#262e3a"), (0.42, "#313a46"), (0.58, "#3e4853"), (0.8, "#525c66")])
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    for shift, wave in ((60, 0.0), (104, 0.0), (300, 2.0), (346, 2.0)):  # следы шин парой
        mid = shift + 15 * np.sin(xx / SIZE * 2 * np.pi + wave)
        track = np.clip(1 - np.abs(((yy - mid + SIZE / 2) % SIZE) - SIZE / 2) / 9.0, 0, 1)
        tread = 0.55 + 0.45 * (np.sin((xx + yy) * 2 * np.pi * 64 / SIZE) > 0)
        k = (np.clip(track * 2.2, 0, 1) * tread * np.clip((cloud(SIZE, 1.9, 4) - 0.30) * 3, 0, 1) * 0.62)[..., None]
        floor = floor * (1 - k) + rgb("#12151f") * k
    oil = np.clip((cloud(SIZE, 2.4, 3) - 0.80) / 0.05, 0, 1)[..., None]
    sheen = ramp(cloud(SIZE, 2.0, 5), [(0, "#15202c"), (0.4, "#243848"), (0.56, "#3a3450"), (0.72, "#4a4438")])
    floor = floor * (1 - oil * 0.72) + sheen * oil * 0.72
    crack = np.abs(cloud(SIZE, 2.0, 4) - 0.5) < 0.004
    floor[crack] = rgb("#141923")
    seam = np.clip(edge / 1.5, 0, 1)[..., None]
    save(rgb("#12161f") * (1 - seam) + floor * seam, out, "ground_a.png")

    index, edge, u, v = slabs(8, 2.5)
    tone = rng.uniform(-0.12, 0.12, 64)[index]
    shade = 0.48 + tone * 0.7 + (cloud(SIZE, 1.7, 5) - 0.5) * 0.40 + slope_light(np.clip(edge / 5.0, 0, 1) * 3.0) * 0.26
    face = ramp(shade, [(0, "#222834"), (0.26, "#2f3742"), (0.42, "#3d4650"), (0.58, "#4d5660"), (0.78, "#656e76")])
    row, col = index // 8, index % 8
    paint = (col == 2) & (np.abs(u) < 0.34) & (cloud(SIZE, 1.3, 10) > 0.40)  # стёртая жёлтая полоса
    face[paint] = face[paint] * 0.45 + rgb("#a88632") * 0.55
    dirt = np.clip((cloud(SIZE, 2.2, 4) - 0.64) / 0.1, 0, 1)[..., None]
    face = face * (1 - dirt * 0.34)
    seam = np.clip(edge / 2.0, 0, 1)[..., None]
    save(rgb("#11151d") * (1 - seam) + face * seam, out, "ground_b.png")
    litter = scraps(26, ["#9aa0a8ff", "#6c737cff", "#a8884aff", "#4c5560ff"], 9)
    litter.save(os.path.join(out, "tufts.png"), optimize=True)


def port(out):
    """Порт: мокрые бетонные плиты с лужами, в которых отражаются огни, и дощатый настил причала."""
    index, edge, u, v = slabs(4, 2.4)
    edge = edge + (cloud(SIZE, 1.4, 12) - 0.5) * 3.0
    worn = cloud(SIZE, 2.0, 4)
    grain = cloud(SIZE, 0.7, 30)
    shade = 0.46 + rng.uniform(-0.07, 0.07, 16)[index] + (worn - 0.5) * 0.44 + (grain - 0.5) * 0.18
    face = ramp(shade, [(0, "#172236"), (0.26, "#212e44"), (0.42, "#2c3b52"), (0.58, "#394a61"), (0.8, "#4d6076")])
    crack = (np.abs(cloud(SIZE, 2.0, 5) - 0.5) < 0.005) & (edge > 2)
    face[crack] = rgb("#111a2a")
    wet = np.clip((cloud(SIZE, 2.7, 2) - 0.70) / 0.05, 0, 1)[..., None]
    lights = ramp(cloud(SIZE, 2.6, 2), [(0, "#14283e"), (0.45, "#1c3c54"), (0.75, "#2a566a"), (1, "#3c6c7c")])
    face = face * (1 - wet * 0.66) + lights * wet * 0.68
    seam = np.clip(edge / 2.0, 0, 1)[..., None]
    save(rgb("#0c1320") * (1 - seam) + face * seam, out, "ground_a.png")

    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    wide = SIZE / 12
    row = (yy // wide).astype(int) % 12
    shift = np.array([0.0, 0.42, 0.18, 0.66, 0.30, 0.80, 0.12, 0.54, 0.90, 0.24, 0.72, 0.48])[row]
    along = ((xx / SIZE * 2 + shift) % 2) % 1.0  # доски по две на ряд, стыки вразбежку
    board = row * 2 + (((xx / SIZE * 2 + shift) % 2) >= 1.0)
    gap = np.minimum(yy % wide, wide - yy % wide)
    butt = np.minimum(along, 1 - along) * SIZE / 2
    edge = np.minimum(gap, butt)
    fibre = np.sin(yy * 2 * np.pi * 48 / SIZE + cloud(SIZE, 2.0, 3) * 16 + board * 1.7) * 0.5 + 0.5
    shade = 0.44 + rng.uniform(-0.15, 0.15, 24)[board] + (cloud(SIZE, 1.9, 4) - 0.5) * 0.30 + (fibre - 0.5) * 0.06
    plank = ramp(shade, [(0, "#1f2231"), (0.26, "#2e2f3e"), (0.42, "#3f3c48"), (0.58, "#524b52"), (0.8, "#6d6262")])
    nail = (np.abs(butt - 9) < 2.4) & (np.abs(gap - wide * 0.28) < 2.4)
    plank[nail] = rgb("#151826")
    moss = np.clip((cloud(SIZE, 2.3, 4) - 0.72) / 0.06, 0, 1)[..., None]
    plank = plank * (1 - moss * 0.5) + rgb("#2c4a44") * moss * 0.5
    lit = np.clip(1 - np.abs((yy % wide) - 4) / 2.0, 0, 1)[..., None]
    plank = plank * (1 + lit * 0.22)
    seam = np.clip(edge / 2.0, 0, 1)[..., None]
    save(rgb("#0b1019") * (1 - seam) + plank * seam, out, "ground_b.png")
    litter = scraps(20, ["#7f8fa4ff", "#55677eff", "#a8b6c4ff"], 7)
    litter.alpha_composite(leaves(14, ["#3c6a58ff", "#2c5046ff"]))  # водоросли
    litter.save(os.path.join(out, "tufts.png"), optimize=True)


def helipad(out):
    """Крыша: полотна рубероида с заплатами и лужами, в которых занимается рассвет, и битый гравий."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    wide = SIZE / 4
    sway = (cloud(SIZE, 2.4, 2) - 0.5) * 14
    row = ((yy + sway) // wide).astype(int) % 4
    lap = (yy + sway) % wide
    shift = np.array([0.10, 0.62, 0.34, 0.86])[row] * SIZE
    butt = np.minimum((xx + shift) % SIZE, SIZE - (xx + shift) % SIZE)  # каждое полотно стыкуется один раз
    worn, grain = cloud(SIZE, 2.0, 4), cloud(SIZE, 0.35, 60)
    shade = 0.46 + np.array([0.03, -0.05, 0.05, -0.02])[row] + (worn - 0.5) * 0.46 + (grain - 0.5) * 0.24
    felt = ramp(shade, [(0, "#1e1a36"), (0.26, "#2a2546"), (0.42, "#383256"), (0.58, "#484066"), (0.8, "#62567e")])
    tar = np.clip((9 - np.minimum(lap, butt) - (cloud(SIZE, 1.2, 14) - 0.5) * 9) / 2.5, 0, 1)[..., None]  # подтёки смолы вдоль швов
    felt = felt * (1 - tar * 0.72) + rgb("#171329") * tar * 0.72
    lit = np.clip(1 - np.abs(lap - 13) / 2.2, 0, 1)[..., None]
    felt = felt * (1 + lit * 0.26)
    for cx, cy, w, h in ((118, 92, 74, 46), (372, 300, 58, 64), (224, 428, 86, 38)):  # заплаты с гвоздями по краю
        dx, dy = np.abs((xx - cx + SIZE / 2) % SIZE - SIZE / 2), np.abs((yy - cy + SIZE / 2) % SIZE - SIZE / 2)
        inside = (dx < w / 2) & (dy < h / 2)
        rim = inside & ((dx > w / 2 - 2.5) | (dy > h / 2 - 2.5))
        felt[inside] = felt[inside] * 0.80 + rgb("#4a3e62") * 0.24
        felt[rim] = rgb("#1a162d")
        nail = inside & (np.abs(dx - w / 2 + 7) < 1.8) & (np.abs((dy + 6) % 14 - 7) < 1.8)
        felt[nail] = rgb("#8f86a8")
    pool = cloud(SIZE, 2.5, 3) + (cloud(SIZE, 1.4, 16) - 0.5) * 0.10
    wet = np.clip((pool - 0.80) / 0.02, 0, 1)[..., None]
    shore = np.clip(1 - np.abs(pool - 0.795) / 0.014, 0, 1)[..., None]  # мокрый тёмный край
    felt = felt * (1 - shore * 0.45)
    glow = ramp(cloud(SIZE, 2.2, 3), [(0, "#26264e"), (0.50, "#363466"), (0.80, "#524676"), (1, "#7c5a7c")])
    save(felt * (1 - wet * 0.80) + glow * wet * 0.80, out, "ground_a.png")

    index, near, far = cells(38, 0.34)
    edge = far - near
    stone = rng.uniform(-0.20, 0.20, 38 * 38)[index]
    shade = 0.40 + stone + (cloud(SIZE, 2.0, 4) - 0.5) * 0.30 + np.clip(1 - (near / 9) ** 2, 0, 1) * 0.10
    gravel = ramp(shade, [(0, "#221d38"), (0.26, "#342d4c"), (0.42, "#483f5e"), (0.58, "#5f536f"), (0.8, "#80708a")])
    warm = rng.random(38 * 38)[index] > 0.88
    gravel[warm] = gravel[warm] * 0.7 + rgb("#8a5c5c") * 0.3
    seam = np.clip(edge / 2.6, 0, 1)[..., None]
    save(rgb("#1a1630") * (1 - seam) + gravel * seam, out, "ground_b.png")
    litter = scraps(16, ["#9a8fb0ff", "#6a5f86ff", "#b8a8a8ff"], 7)
    litter.alpha_composite(scraps(7, ["#8aa47cff", "#6f8c68ff"], 9))  # разлетевшиеся деньги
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


BIOMES = {"horror": horror, "castle": castle, "crypt": crypt, "lab": lab, "action": action, "parking": parking, "port": port, "helipad": helipad, "western": western, "cyber": cyber}

if __name__ == "__main__":
    for name in sys.argv[1:] or BIOMES:
        folder = os.path.join(ROOT, name)
        os.makedirs(folder, exist_ok=True)
        rng = np.random.default_rng(1331)
        BIOMES[name](folder)
        mist(folder)
