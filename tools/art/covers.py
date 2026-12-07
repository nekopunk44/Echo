"""Киноафиши для коробок кассет: у каждого жанра свой фильм со своим сюжетом и своей вёрсткой.

    python tools/art/covers.py <папка с фигурами> [имя ...]
Фигуры снимает tools/blender/covers.py (маска, наёмник, ноги стрелка, робот), Лео — tools/blender/heroes.py. Всё остальное
рисуется здесь: небо растром, силуэты, свет, буквы. Готовое — assets/covers/<жанр>.webp.
"""

import math
import os
import sys

import numpy as np
from hero_print import printed
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
W, H = 960, 1660  # вдвое крупнее готового
INK = (18, 10, 38)
FONT = os.path.join(ROOT, "assets", "fonts", "Exo2.ttf")
SHOTS = {"mask": ("mask_idle_moon_00", 3000), "legs": ("legs_idle_behind_00", 1500), "mercenary": ("mercenary_idle_cover_00", 900), "robot": ("robot_idle_cover_00", 900)}
LEO = {"leo_back": "clerk_idle_v8_01", "leo_face": "clerk_idle_v0_00"}
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


# ---------------------------------------------------------------- краски


def rgb(color):
    return np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)], np.float32)


def gradient(field, stops):
    """Цвет по числу: stops — (значение, цвет) по возрастанию."""
    at = [s[0] for s in stops]
    return np.dstack([np.interp(field, at, [rgb(s[1])[i] for s in stops]) for i in range(3)])


def dots(amount, pitch=14, angle=0.6):
    """Растр: маска точек, которые растут вместе с amount (0..1)."""
    c, s = math.cos(angle), math.sin(angle)
    p, q = (xx * c + yy * s) / pitch, (yy * c - xx * s) / pitch
    d = np.hypot(p - np.round(p), q - np.round(q)) * 1.42
    return np.clip((np.clip(amount, 0, 1) * 1.15 - d) / 0.12 + 0.5, 0, 1) * (amount > 0.02)


def lay(art, color, mask):
    """Краска по маске поверх рисунка."""
    color = rgb(color) if isinstance(color, str) else color
    return art * (1 - mask[..., None]) + color * mask[..., None]


def shape(draw_it):
    """Маска силуэта: draw_it рисует белым на холсте."""
    image = Image.new("L", (W, H), 0)
    draw_it(ImageDraw.Draw(image))
    return np.asarray(image.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0


def soft(mask, radius):
    return np.asarray(Image.fromarray(np.uint8(np.clip(mask, 0, 1) * 255)).filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255.0


def put(art, picture, box_height, centre, turn=0.0, tint=None, flip=False, dim=None):
    """Фигура на афишу: box_height — рост вырезанной фигуры, centre — середина низа."""
    picture = picture.crop(picture.getbbox())
    if flip:
        picture = picture.transpose(Image.FLIP_LEFT_RIGHT)
    k = box_height / picture.height
    picture = picture.resize((round(picture.width * k), round(box_height)), Image.LANCZOS)
    if turn:
        picture = picture.rotate(turn, Image.BICUBIC, expand=True)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.paste(picture, (round(centre[0] - picture.width / 2), round(centre[1] - picture.height)))
    a = np.asarray(layer, np.float32)
    mask = a[..., 3] / 255.0
    color = a[..., :3]
    if tint is not None:  # общий свет сцены ложится на фигуру
        color = color * (1 - tint[1]) + color * rgb(tint[0]) / 255.0 * tint[1] * 1.25
    if dim is not None:
        color = color * dim[..., None]
    return art * (1 - mask[..., None]) + np.clip(color, 0, 255) * mask[..., None], mask


# ---------------------------------------------------------------- буквы


def word(text, size, weight=900, lean=0.0, stretch=1.0, tight=0):
    """Слово маской: lean — наклон, stretch — растяжка по высоте, tight — сдвинуть буквы."""
    font = ImageFont.truetype(FONT, size)
    font.set_variation_by_axes([weight])
    x, widths = 0, []
    for ch in text:
        widths.append(x)
        x += font.getlength(ch) - tight
    image = Image.new("L", (int(x + tight + size), int(size * 1.5)), 0)
    draw = ImageDraw.Draw(image)
    for ch, at in zip(text, widths):
        draw.text((at + size * 0.3, size * 0.15), ch, font=font, fill=255)
    image = image.crop(image.getbbox())
    image = image.resize((image.width, round(image.height * stretch)), Image.LANCZOS)
    if lean:
        extra = abs(int(image.height * lean))
        wide = Image.new("L", (image.width + extra, image.height), 0)
        wide.paste(image, (0 if lean > 0 else extra, 0))
        image = wide.transform(wide.size, Image.AFFINE, (1, lean, -extra if lean > 0 else 0, 0, 1, 0), Image.BICUBIC)
    return image


def fit(text, width, **kw):
    """Слово точно в ширину."""
    trial = word(text, 200, **kw)
    return word(text, max(20, round(200 * width / trial.width)), **kw)


def on_page(mask, x, y):
    page = Image.new("L", (W, H), 0)
    page.paste(mask, (round(x), round(y)))
    return np.asarray(page, np.float32) / 255.0


def grown(mask, radius):
    image = Image.fromarray(np.uint8(np.clip(mask, 0, 1) * 255))
    for _ in range(max(1, radius // 4)):
        image = image.filter(ImageFilter.MaxFilter(min(9, radius * 2 + 1)))
    return np.asarray(image.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255.0


def lettering(art, mask, fill, edge=INK, rim=12, slip=6, back="#ff2e88"):
    """Буквы с тушью вокруг и съехавшей второй краской."""
    line = grown(mask, rim)
    art = lay(art, back, np.roll(np.roll(line, slip, 1), slip, 0))
    art = lay(art, np.array(edge, np.float32), line)
    return lay(art, fill, mask)


# ---------------------------------------------------------------- печать и износ


def finish(art, seed, tag):
    rng = np.random.default_rng(seed)
    # Шапка проката: полоса сверху и значок кассеты — как у одной серии.
    art = lay(art, np.array(INK, np.float32), shape(lambda d: d.rectangle((0, 0, W, 62), fill=255)))
    art = lay(art, tag, shape(lambda d: d.rectangle((0, 62, W, 72), fill=255)))
    art = lay(art, "#f4f0ff", on_page(word("ECHO ВИДЕО", 38, 800), 34, 17))
    art = lay(art, tag, shape(lambda d: d.rounded_rectangle((W - 150, 12, W - 30, 52), 8, fill=255)))
    art = lay(art, np.array(INK, np.float32), on_page(word("VHS", 34, 900), W - 126, 20))
    art = art + rng.normal(size=(H, W, 1)) * 5.0
    # Потёртости: уголки и пара заломов, коробку много раз брали в руки.
    edge = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy))
    noise = np.asarray(Image.fromarray(np.uint8(rng.uniform(size=(H // 12, W // 12)) * 255)).resize((W, H), Image.BICUBIC), np.float32) / 255.0
    art = lay(art, "#efe6ff", np.clip((noise - 0.72 - edge / 40.0) * 6, 0, 1) * 0.7)
    corner = np.minimum(np.hypot(xx, yy - H), np.hypot(xx - W, yy - H))
    art = lay(art, "#efe6ff", np.clip((noise * 40 - corner + 8) / 10, 0, 1) * 0.7)
    image = Image.fromarray(np.uint8(np.clip(art, 0, 255)))
    return image.resize((W // 2, H // 2), Image.LANCZOS)


# ---------------------------------------------------------------- «Ночь, которую стёрли»


def horror(figures):
    art = gradient(yy, [(0, "#12041f"), (520, "#3a0d55"), (900, "#a3166f"), (1120, "#ff5a8a")])
    art = lay(art, "#ff2e88", dots((yy - 420) / 900, 15) * (yy < 1200) * 0.55)
    moon = (480, 520)
    away = np.hypot(xx - moon[0], (yy - moon[1]) * 0.86)
    for r, c, k in ((560, "#5a1470", 0.55), (455, "#8a1a80", 0.6), (372, "#d9327f", 0.55)):  # ореолы кругами
        art = lay(art, c, np.clip((r - away) / 3, 0, 1) * k)
    art = lay(art, "#ffd0e4", dots(np.clip((450 - away) / 260, 0, 0.75), 13, 0.3) * 0.7)
    art, _ = put(art, figures["mask"], 720, (480, 880), turn=4)
    # Облака перерезают маску: видно, что она висит в небе.
    for y, x0, x1, c, h in ((742, -80, 560, "#2a0a45", 30), (786, 250, 1040, "#3d1060", 40), (842, -40, 700, "#1e0736", 48), (330, 700, 1100, "#2a0a45", 26), (372, -120, 190, "#3d1060", 26)):
        art = lay(art, c, shape(lambda d, y=y, x0=x0, x1=x1, h=h: [d.rounded_rectangle((x0 + i * 60, y - i * h * 0.55, x1 - i * 90, y + h - i * h * 0.55), h // 2, fill=255) for i in range(3)]))

    def hill(d):
        d.polygon([(0, 1130), (150, 1085), (330, 1030), (560, 985), (700, 992), (830, 1060), (W, 1110), (W, H), (0, H)], fill=255)

    def house(d):  # кривой дом на холме
        d.polygon([(560, 1010), (572, 850), (560, 850), (612, 762), (640, 800), (640, 740), (664, 740), (664, 832), (700, 790), (770, 872), (752, 872), (742, 1030)], fill=255)

    def tree(d):
        def branch(x, y, a, long, thick):
            if thick < 2:
                return
            x2, y2 = x + math.cos(a) * long, y - math.sin(a) * long
            d.line((x, y, x2, y2), fill=255, width=int(thick))
            d.ellipse((x2 - thick / 2, y2 - thick / 2, x2 + thick / 2, y2 + thick / 2), fill=255)
            branch(x2, y2, a + 0.42, long * 0.74, thick * 0.66)
            branch(x2, y2, a - 0.50, long * 0.70, thick * 0.60)
        branch(110, 1150, 1.45, 170, 40)

    def graves(d):
        for x, y, h in ((300, 1070, 90), (408, 1040, 70), (850, 1100, 96), (930, 1120, 70)):
            d.rounded_rectangle((x - h * 0.33, y - h, x + h * 0.33, y + 60), h * 0.33, fill=255)
        for x, y, h in ((215, 1100, 120), (485, 1025, 84)):
            d.rectangle((x - h * 0.08, y - h, x + h * 0.08, y + 40), fill=255)
            d.rectangle((x - h * 0.3, y - h * 0.78, x + h * 0.3, y - h * 0.6), fill=255)

    dark = np.array((22, 6, 40), np.float32)
    for part in (tree, house, graves, hill):
        art = lay(art, dark, shape(part))
    art = lay(art, "#ffd23a", shape(lambda d: [d.polygon(p, fill=255) for p in (((598, 880), (626, 874), (628, 920), (600, 924)), ((676, 884), (706, 890), (704, 934), (676, 930)))]))
    # Луч фонарика идёт от Лео к дому и вырывает из темноты дорогу.
    beam = shape(lambda d: d.polygon([(476, 1218), (500, 1218), (800, 950), (520, 900)], fill=255)) * np.clip((yy - 860) / 330, 0.1, 1)
    art = lay(art, "#ffe9a0", dots(beam * 0.75, 11, 0.2) * 0.85)
    art = lay(art, "#7a2a86", dots(np.clip((yy - 1010) / 500, 0, 0.42), 15) * shape(hill) * 0.55)
    path = shape(lambda d: d.polygon([(360, H), (640, H), (548, 1290), (590, 1160), (640, 1035), (612, 1035), (548, 1160), (470, 1290)], fill=255))
    art = lay(art, "#5a1f70", path * 0.8)
    art, _ = put(art, figures["leo_back"], 200, (488, 1345), tint=("#ff9ad0", 0.45))
    # Название: последнее слово затёрто помехами трекинга, но прочесть его ещё можно.
    first, second, last = fit("НОЧЬ,", 330, stretch=1.05), fit("КОТОРУЮ", 440, stretch=1.05), fit("СТЁРЛИ", 860, stretch=0.92)
    base = H - 44 - last.height
    art = lettering(art, on_page(first, 44, base - 30 - first.height), "#f4f0ff", rim=8)
    art = lettering(art, on_page(second, W - 50 - second.width, base - 44 - second.height), "#f4f0ff", rim=8)
    mask = on_page(last, 50, base)
    rng = np.random.default_rng(6)
    y = base + 50
    while y < H:  # строки разъехались, часть стёрта: книзу сильнее
        h = int(rng.integers(8, 26))
        far = (y - base) / last.height
        push = int(rng.normal() * 20 * far) if rng.uniform() < 0.6 else 0
        mask[y : y + h] = np.roll(mask[y : y + h], push, 1)
        if rng.uniform() < 0.35:
            x = int(rng.integers(0, W - 200))
            mask[y : y + max(4, h // 2), x : x + int(rng.integers(90, 330))] = 0
        y += h
    art = lettering(art, mask, "#ff2e88", rim=8, back="#00f0ff")
    art = lay(art, "#f4f0ff", shape(lambda d: [d.rectangle((x, y, x + w, y + 3), fill=255) for x, y, w in zip(rng.integers(0, W, 26), rng.integers(base + 40, H, 26), rng.integers(20, 170, 26))]) * 0.8)
    return finish(art, 1, "#ff2e88")


# ---------------------------------------------------------------- «Патроны не кончаются»


def action(figures):
    boom = (520, 640)
    away = np.hypot(xx - boom[0], yy - boom[1])
    turn = np.arctan2(yy - boom[1], xx - boom[0])
    ragged = away * (1 + 0.10 * np.sin(turn * 9 + 0.7) + 0.06 * np.sin(turn * 17 + 2))
    art = gradient(ragged, [(0, "#fffbe0"), (190, "#ffe04a"), (380, "#ff8a00"), (620, "#e02a2a"), (900, "#5a1240"), (1200, "#1c0a30")])
    rays = np.clip(np.sin(turn * 15 + 0.4) * 8, 0, 1) * np.clip((away - 260) / 200, 0, 1)
    art = lay(art, "#ffb02e", dots(rays * np.clip(1.1 - away / 1100, 0, 0.8), 14) * 0.9)
    rng = np.random.default_rng(9)

    def puffs(count, spread, size, seed):
        r = np.random.default_rng(seed)
        return shape(lambda d: [d.ellipse((x - s, y - s, x + s, y + s), fill=255) for x, y, s in zip(r.normal(boom[0], spread * 1.15, count), r.normal(boom[1] + 250, spread * 0.8, count), r.uniform(size * 0.4, size, count))])

    for count, spread, size, c, seed in ((30, 420, 150, "#7a1a3a", 1), (30, 330, 120, "#c8341e", 2), (26, 250, 96, "#ff8a00", 3), (20, 170, 74, "#ffd23a", 4)):  # клубы огня
        cloud = puffs(count, spread, size, seed)
        art = lay(art, np.array(INK, np.float32), grown(cloud, 4) * 0.55)
        art = lay(art, c, cloud)
        art = lay(art, "#fff2b0", dots(cloud * np.clip(0.75 - away / 700, 0, 0.6), 12) * 0.7)

    def city(d):
        r = np.random.default_rng(5)
        x = -20
        while x < W:
            w, h = int(r.integers(60, 130)), int(r.integers(120, 360))
            d.rectangle((x, 1290 - h, x + w, H), fill=255)
            if r.uniform() < 0.5:
                d.rectangle((x + w // 2 - 3, 1290 - h - 60, x + w // 2 + 3, 1290 - h), fill=255)
            x += w + int(r.integers(-6, 16))

    town = shape(city)
    art = lay(art, "#2a0c34", town)
    windows = shape(lambda d: [d.rectangle((x, y, x + 9, y + 14), fill=255) for x in range(6, W, 26) for y in range(960, 1300, 32) if rng.uniform() < 0.32])
    art = lay(art, "#ffb02e", windows * town)

    def chopper(d, x, y, k, way):
        p = lambda a, b: (x + a * k * way, y + b * k)  # noqa: E731
        d.ellipse((*p(-46 if way > 0 else 46, -22), *p(46 if way > 0 else -46, 26)), fill=255)
        d.polygon([p(-34, -10), p(-150, -22), p(-156, -52), p(-170, -52), p(-166, -6), p(-34, 14)], fill=255)
        d.line((*p(-130, -40), *p(140, -34)), fill=255, width=max(2, int(6 * k)))
        d.line((*p(0, -22), *p(2, -40)), fill=255, width=max(2, int(9 * k)))
        d.line((*p(-36, 40), *p(48, 40)), fill=255, width=max(2, int(5 * k)))
        for a in (-20, 24):
            d.line((*p(a, 22), *p(a, 40)), fill=255, width=max(2, int(4 * k)))

    air = shape(lambda d: (chopper(d, 190, 235, 1.05, 1), chopper(d, 800, 170, 0.72, -1)))
    art = lay(art, np.array(INK, np.float32), air)

    def strip(points, wide, glow):
        """Кинолента с патронами вместо кадров."""
        nonlocal art
        t = np.linspace(0, len(points) - 1, 60)
        px, py = (np.interp(t, range(len(points)), [p[i] for p in points]) for i in (0, 1))
        px, py = (np.convolve(np.pad(v, 6, mode="edge"), np.ones(13) / 13, "valid") for v in (px, py))
        nx, ny = np.gradient(py), -np.gradient(px)
        size = np.hypot(nx, ny)
        nx, ny = nx / size, ny / size
        up, low = list(zip(px + nx * wide, py + ny * wide)), list(zip(px - nx * wide, py - ny * wide))
        art = lay(art, np.array(INK, np.float32), grown(shape(lambda d: d.polygon(up + low[::-1], fill=255)), 6))
        art = lay(art, "#3a1848", shape(lambda d: d.polygon(up + low[::-1], fill=255)))
        length = np.concatenate([[0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))])

        def at(s, side):
            i = [np.interp(s, length, v) for v in (px, py, nx, ny)]
            return i[0] + i[2] * wide * side, i[1] + i[3] * wide * side

        def quad(d, s, half, a, b):
            d.polygon([at(s - half, a), at(s + half, a), at(s + half, b), at(s - half, b)], fill=255)

        steps = np.arange(20, length[-1] - 20, 44)
        art = lay(art, "#f4f0ff", shape(lambda d: [quad(d, s, 9, a, a + 0.16) for s in np.arange(12, length[-1], 28) for a in (0.76, -0.92)]))
        art = lay(art, glow, shape(lambda d: [quad(d, s, 13, -0.55, 0.28) for s in steps]))
        art = lay(art, "#fff2b0", shape(lambda d: [quad(d, s - 5, 3, -0.50, 0.24) for s in steps]))
        art = lay(art, "#c2502e", shape(lambda d: [d.polygon([at(s - 11, 0.30), at(s + 11, 0.30), at(s + 3, 0.66), at(s - 3, 0.66)], fill=255) for s in steps]))

    strip([(-60, 1010), (180, 860), (420, 900), (700, 760), (1030, 430)], 52, "#ffb02e")
    art, body = put(art, figures["mercenary"], 1180, (455, 1480), turn=5)
    # Вспышка из ствола и летящие гильзы.
    tip = (900, 462)
    flash = shape(lambda d: d.polygon([(tip[0] + math.cos(a) * r, tip[1] - math.sin(a) * r) for a, r in ((0.45 + k * math.pi / 9, (210 if k % 2 == 0 else 62) * (1.5 if k in (0,) else 1)) for k in range(18))], fill=255))
    art = lay(art, np.array(INK, np.float32), grown(flash, 5))
    art = lay(art, "#ffd23a", flash)
    art = lay(art, "#fffbe8", shape(lambda d: d.polygon([(tip[0] + math.cos(a) * r, tip[1] - math.sin(a) * r) for a, r in ((0.45 + k * math.pi / 9, 118 if k % 2 == 0 else 38) for k in range(18))], fill=255)))
    for x, y, a in ((640, 640, 0.5), (700, 560, 1.2), (600, 540, -0.4), (560, 470, 0.9), (770, 480, 2.0), (690, 420, 0.1), (840, 560, 1.6)):
        c, s = math.cos(a), math.sin(a)
        shell = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-24, -8), (20, -8), (27, 0), (20, 8), (-24, 8))]
        one = shape(lambda d, shell=shell: d.polygon(shell, fill=255))
        art = lay(art, np.array(INK, np.float32), grown(one, 4))
        art = lay(art, "#ffd23a", one)
    # Название наискось, как на боевиках: огромное, с металлическим переходом.
    top, low = fit("ПАТРОНЫ", 880, lean=0.22, stretch=1.0), fit("НЕ КОНЧАЮТСЯ", 900, lean=0.22, stretch=1.25)
    page = np.maximum(on_page(top, 26, 1290), on_page(low, 40, 1290 + top.height + 26))
    page = np.asarray(Image.fromarray(np.uint8(page * 255)).rotate(5, Image.BICUBIC, center=(W / 2, 1460)), np.float32) / 255.0
    slope = yy + (xx - W / 2) * math.tan(math.radians(5))
    metal = gradient((slope - 1290) % 178, [(0, "#fffbe0"), (70, "#ffd23a"), (84, "#ff5a1e"), (178, "#ffb02e")])
    art = lay(art, np.array(INK, np.float32), np.clip((slope - 1330) / 260, 0, 0.9))
    line = grown(page, 14)
    art = lay(art, "#e02a2a", np.roll(np.roll(line, 9, 1), 9, 0))
    art = lay(art, np.array(INK, np.float32), line)
    art = art * (1 - page[..., None]) + metal * page[..., None]
    return finish(art, 2, "#ff8a00")


# ---------------------------------------------------------------- «Полдень без перемотки»


def western(figures):
    line = 1085  # горизонт
    art = gradient(yy, [(0, "#e8502e"), (430, "#ff9a3a"), (900, "#ffd76a"), (line, "#fff0b8")])
    art = lay(art, "#ffe9a0", dots(np.clip((yy - 200) / 1100, 0, 0.6), 16) * 0.7)
    sun = (480, 640)
    away = np.hypot(xx - sun[0], yy - sun[1])
    rays = np.clip(np.sin(np.arctan2(yy - sun[1], xx - sun[0]) * 24) * 9, 0, 1) * (away > 290) * (yy < line)
    art = lay(art, "#fff6cf", rays * 0.45)
    disc = lambda r: np.clip((r - away) / 1.5 + 0.5, 0, 1)  # noqa: E731
    # Солнце — бобина с плёнкой, и стрелки на ней сошлись на двенадцати.
    art = lay(art, np.array(INK, np.float32), disc(276))
    art = lay(art, "#fffbe8", disc(262))
    art = lay(art, "#ffb347", dots(np.clip((yy - 560) / 420, 0, 0.6), 12) * disc(262) * 0.8)
    for k in range(5):
        a = math.pi / 2 + (k + 0.5) * 2 * math.pi / 5
        hole = np.clip((68 - np.hypot(xx - sun[0] - math.cos(a) * 156, yy - sun[1] + math.sin(a) * 156)) / 1.5, 0, 1)
        art = lay(art, np.array(INK, np.float32), hole)
        art = lay(art, "#ff8a3a", np.clip((56 - np.hypot(xx - sun[0] - math.cos(a) * 156, yy - sun[1] + math.sin(a) * 156)) / 1.5, 0, 1))
    art = lay(art, np.array(INK, np.float32), shape(lambda d: [d.line((sun[0] + math.sin(a) * 240, sun[1] - math.cos(a) * 240, sun[0] + math.sin(a) * 258, sun[1] - math.cos(a) * 258), fill=255, width=8) for a in [k * math.pi / 6 for k in range(12)]]))
    art = lay(art, "#d3202e", shape(lambda d: (d.polygon([(466, 660), (494, 660), (486, 404), (480, 388), (474, 404)], fill=255), d.polygon([(462, 660), (498, 660), (490, 500), (480, 484), (470, 500)], fill=255))))
    art = lay(art, np.array(INK, np.float32), disc(30))
    art = lay(art, "#ffd23a", disc(15))
    # Горы-столбы и улица городка, уходящая к горизонту.
    art = lay(art, "#c8486a", shape(lambda d: [d.polygon(p, fill=255) for p in (((60, line), (90, 930), (210, 922), (236, line)), ((640, line), (668, 958), (742, 950), (770, line)), ((250, line), (268, 1000), (330, 996), (350, line)))]))
    ground = shape(lambda d: d.rectangle((0, line, W, H), fill=255))
    art = lay(art, "#e8913f", ground)
    art = lay(art, "#b8522e", dots(np.clip((yy - line) / 640, 0, 0.75), 16) * ground * 0.75)
    for flip in (1, -1):
        fx = lambda x: x if flip > 0 else W - x  # noqa: E731, B023
        for x0, x1, top0, top1, c in ((0, 150, 760, 880, "#7a2e4a"), (150, 252, 850, 930, "#93384a"), (252, 326, 900, 965, "#7a2e4a"), (326, 372, 960, 1000, "#93384a")):
            front = shape(lambda d, x0=x0, x1=x1, a=top0, b=top1: d.polygon([(fx(x0), a), (fx(x1), b), (fx(x1), line + 12), (fx(x0), line + 90 - x0 * 0.22)], fill=255))
            art = lay(art, np.array(INK, np.float32), grown(front, 4))
            art = lay(art, c, front)
            mid = (x0 + x1) / 2
            art = lay(art, "#ffd76a", shape(lambda d, m=mid, a=top0, w=(x1 - x0) * 0.16: d.rectangle(sorted((fx(m - w), fx(m + w))) [0:1] + [a + 95] + sorted((fx(m - w), fx(m + w)))[1:] + [a + 150], fill=255)) * front * (x0 < 250))
            art = lay(art, "#4a1a38", shape(lambda d, x0=x0, x1=x1, a=top0, b=top1: d.polygon([(fx(x0), a + 190), (fx(x1), b + 90), (fx(x1), b + 104), (fx(x0), a + 212)], fill=255)) * (x0 < 300))
    # Соперник вдалеке: Лео, и тень его тянется к зрителю.
    art = lay(art, "#6a2440", shape(lambda d: d.polygon([(462, 1172), (500, 1172), (560, 1480), (420, 1480)], fill=255)) * 0.55)
    art, _ = put(art, figures["leo_face"], 215, (482, 1182))
    dust = np.asarray(Image.fromarray(np.uint8(np.random.default_rng(3).uniform(size=(28, 16)) * 255)).resize((W, H), Image.BICUBIC), np.float32) / 255.0
    art = lay(art, "#ffe2a0", dots(np.clip((dust - 0.45) * 1.6, 0, 0.7) * np.clip(1 - np.abs(yy - 1190) / 120, 0, 1), 12) * 0.9)
    shadow = shape(lambda d: [d.polygon(p, fill=255) for p in (((90, 1640), (270, 1640), (200, H), (-60, H)), ((690, 1640), (880, 1640), (1020, H), (770, H)))])
    art = lay(art, "#4a1a38", shadow * 0.7)
    art, _ = put(art, figures["legs"], 1420, (478, 1690))
    # Название на щите сверху: ниже него всё — пояс, рука над кобурой, сапоги.
    shield = shape(lambda d: d.rectangle((0, 72, W, 372), fill=255))
    art = lay(art, np.array(INK, np.float32), np.roll(shield, 12, 0))
    art = lay(art, "#b8322e", shield)
    art = lay(art, "#ff9a3a", dots(np.clip((yy - 60) / 420, 0, 0.7), 14) * shield * 0.8)
    first = fit("ПОЛДЕНЬ", 860, stretch=1.0)
    second = fit("БЕЗ ПЕРЕМОТКИ", 620, stretch=1.0)
    page = on_page(first, 50, 104)
    for k in range(18, 0, -1):
        art = lay(art, "#5a1a2e", np.roll(np.roll(grown(page, 6), k, 1), k, 0) if k in (18, 12, 6) else np.zeros((H, W), np.float32))
    art = lettering(art, page, "#fff0d2", rim=8, slip=0)
    art = lay(art, "#e8502e", dots(np.clip((yy - 200) / 220, 0, 0.6), 11) * page)
    y = 104 + first.height + 30
    art = lay(art, np.array(INK, np.float32), shape(lambda d: d.polygon([(130, y), (830, y), (806, y + 42), (830, y + 84), (130, y + 84), (154, y + 42)], fill=255)))
    art = lay(art, "#ffd23a", on_page(second, 480 - second.width / 2, y + 42 - second.height / 2))
    return finish(art, 3, "#e8502e")


# ---------------------------------------------------------------- «Город на чужой плёнке»


def cyber(figures):
    art = gradient(yy, [(0, "#07031c"), (600, "#1c0f5a"), (1000, "#5a1c9a"), (1200, "#ff2e88")])
    eye = (560, 470)
    away = np.hypot(xx - eye[0], yy - eye[1])
    art = lay(art, "#8cff4a", dots(np.clip(0.55 - away / 1100, 0, 0.5), 15) * 0.45)
    head = figures["robot"]
    head = head.crop(head.getbbox())
    head = head.crop((0, 0, head.width, round(head.height * 0.66)))
    fade = np.clip(1.15 - np.clip((yy - 420) / 700, 0, 1), 0.18, 1)
    art, _ = put(art, head, 1010, (438, 1150), tint=("#7ac8ff", 0.45), dim=fade)
    art = lay(art, "#1c0f5a", dots(np.clip((yy - 620) / 480, 0, 0.9), 14) * 0.75)
    # Башни двумя рядами: дальние светлее; окна горят.
    rng = np.random.default_rng(12)
    for depth, (base, c, glow) in enumerate(((820, "#4a1c8a", "#ff7ac0"), (960, "#2a0f5e", "#00f0ff"), (1090, "#150836", "#8cff4a"))):
        towers = []
        x = -30
        while x < W + 20:
            w = int(rng.integers(70, 130) * (1 + depth * 0.25))
            side = min(1.0, abs(x + w / 2 - 490) / 490)  # посередине просвет: виден глаз и дорога
            towers.append((x, base + int(330 * (1 - side) ** 1.5) + int(rng.integers(-60, 60)), w))
            x += w + int(rng.integers(2, 14))
        block = shape(lambda d, t=towers: [(d.rectangle((x, y, x + w, H), fill=255), d.rectangle((x + w * 0.3, y - 34, x + w * 0.55, y), fill=255), d.rectangle((x + w * 0.42, y - 90, x + w * 0.45, y), fill=255)) for x, y, w in t])
        art = lay(art, np.array(INK, np.float32), grown(block, 4))
        art = lay(art, c, block)
        step = 22 + depth * 8
        lights = shape(lambda d, t=towers, s=step, b=base: [d.rectangle((wx, wy, wx + s * 0.42, wy + s * 0.34), fill=255) for x, y, w in t for wx in np.arange(x + s * 0.5, x + w - s * 0.5, s) for wy in np.arange(y + s * 0.6, 1500, s) if rng.uniform() < 0.42])
        art = lay(art, glow, lights * block * (0.75 + 0.1 * depth))
    # Дорога из плёнки вьётся из-под ног к зрачку.
    t = np.linspace(0, 1, 90)
    px = 480 + np.sin(t * 7.2 + 0.2) * 270 * (1 - t) ** 0.7 + (eye[0] - 480) * t
    py = 1370 - (1370 - eye[1]) * t**0.86
    wide = 150 * (1 - t) ** 1.7 + 5
    left, right = list(zip(px - wide, py)), list(zip(px + wide, py))
    road = shape(lambda d: [d.polygon([left[i], right[i], right[i + 1], left[i + 1]], fill=255) for i in range(len(t) - 1)])
    art = lay(art, "#00f0ff", grown(road, 6))
    art = lay(art, "#5a2414", road)
    art = lay(art, "#d9622e", dots(np.clip((yy - 500) / 1200, 0.1, 0.75), 12) * road)
    art = lay(art, "#ffd0a0", shape(lambda d: [d.polygon([(px[i] - wide[i] * a, py[i]), (px[i] - wide[i] * b, py[i]), (px[i + 1] - wide[i + 1] * b, py[i + 1]), (px[i + 1] - wide[i + 1] * a, py[i + 1])], fill=255) for i in range(len(t) - 1) for a, b in ((0.62, 0.50), (-0.20, -0.25))]) * 0.9)
    art = lay(art, "#ff2e88", soft(np.clip((110 - away) / 40, 0, 1), 26) * 0.7)
    art = lay(art, "#fff0fa", np.clip((30 - away) / 2, 0, 1))
    # Лео на краю крыши.
    roof = shape(lambda d: (d.polygon([(0, 1322), (W, 1300), (W, H), (0, H)], fill=255), d.rectangle((90, 1258, 150, 1350), fill=255), d.rectangle((80, 1246, 160, 1264), fill=255), d.line((850, 1330, 850, 1130), fill=255, width=9), d.line((816, 1160, 884, 1160), fill=255, width=7), d.line((826, 1190, 874, 1190), fill=255, width=6)))
    art = lay(art, "#ff2e88", np.roll(roof, -7, 0))
    art = lay(art, np.array((12, 5, 30), np.float32), roof)
    art, _ = put(art, figures["leo_back"], 235, (330, 1332), tint=("#7ae0ff", 0.4))
    # Название: крупное слово дрожит строками, краски разъехались.
    first, second = fit("ГОРОД", 870, stretch=0.62), fit("НА ЧУЖОЙ ПЛЁНКЕ", 866, stretch=1.1)
    low = H - 40 - second.height
    top = low - 28 - first.height
    cut = on_page(first, 44, top)
    for y, h, push in ((0.25, 14, 22), (0.52, 10, -30), (0.74, 16, 14)):
        y = round(top + first.height * y)
        cut[y : y + h] = np.roll(cut[y : y + h], push, 1)
    art = lay(art, "#ff2e88", np.roll(cut, 9, 1) * 0.9)
    art = lay(art, "#00f0ff", np.roll(cut, -9, 1) * 0.9)
    art = lay(art, "#f4f0ff", cut)
    art = lay(art, "#8cff4a", on_page(second, 47, low))
    art[::6] *= 0.90  # строки развёртки
    return finish(art, 4, "#8cff4a")


# ---------------------------------------------------------------- полка проката


def mystery(out):
    """Случайная кассета: все четыре афиши, нарезанные полосами, и вопрос."""
    pages = [Image.open(os.path.join(out, n + ".webp")).convert("RGB").resize((W, H), Image.LANCZOS) for n in ("horror", "action", "western", "cyber")]
    art = np.zeros((H, W, 3), np.float32)
    slope = (xx + (yy - H / 2) * 0.22) / 96
    for i, page in enumerate(pages):
        art = lay(art, np.asarray(page, np.float32), ((np.floor(slope) % 4) == i).astype(np.float32))
    art = lay(art, np.array(INK, np.float32), (np.abs(slope - np.round(slope)) < 0.05).astype(np.float32))
    art = lay(art, "#2a0d55", dots(np.clip(1.05 - np.hypot(xx - 480, yy - 830) / 620, 0, 0.92), 15))
    big = word("?", 1000)
    art = lettering(art, on_page(big, 480 - big.width / 2, 860 - big.height / 2), "#ffd23a", rim=20, slip=14)
    return finish(art, 5, "#ffd23a")


def wall():
    """Стена проката позади: ряды корешков в полутьме."""
    w, h = 720, 1600
    image = Image.new("RGB", (w, h), INK)
    draw = ImageDraw.Draw(image)
    rng = np.random.default_rng(21)
    tones = ("#ff2e88", "#00b8d8", "#ffd23a", "#8a4ae0", "#ff8a00", "#f4f0ff", "#3a2a9a", "#d81a6c", "#40c878")
    for y in range(-60, h, 214):
        x = -10
        while x < w:
            thick = int(rng.integers(22, 34))
            tall = int(rng.integers(150, 172))
            c = tones[int(rng.integers(0, len(tones)))]
            draw.rectangle((x, y + 190 - tall, x + thick - 3, y + 190), fill=c)
            draw.rectangle((x + 4, y + 190 - tall + 26, x + thick - 7, y + 190 - tall + 26 + int(rng.integers(30, 76))), fill="#1c1236" if rng.uniform() < 0.5 else "#f4f0ff")
            draw.rectangle((x + 4, y + 172, x + thick - 7, y + 180), fill="#1c1236")
            x += thick + (int(rng.integers(20, 60)) if rng.uniform() < 0.05 else 0)
        draw.rectangle((0, y + 190, w, y + 206), fill="#6a3a8a")
        draw.rectangle((0, y + 206, w, y + 214), fill="#150a2c")
    a = np.asarray(image.filter(ImageFilter.GaussianBlur(2.2)), np.float32)
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    light = np.clip(1.0 - np.hypot((u - 360) / 430, (v - 620) / 640), 0, 1)
    a = a * (0.10 + 0.34 * light[..., None]) + rgb("#2a0d55") * 0.35
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)))


def draw_big(w, h, painter):
    """Рисунок с двойным запасом на сглаживание."""
    image = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    painter(ImageDraw.Draw(image), lambda *v: tuple(round(n * 2) for n in v))
    return image.resize((w, h), Image.LANCZOS)


def board():
    """Доска полки: видна сверху и с торца, по торцу — пластиковая рейка для ценников."""
    w, h = 1440, 230
    rng = np.random.default_rng(8)

    def paint(d, s):
        d.rectangle(s(0, 0, w, h), fill=INK)
        d.rectangle(s(0, 8, w, 92), fill="#7a3f86")
        for _ in range(70):  # волокна дерева
            x, y, long = rng.uniform(-100, w), rng.uniform(12, 90), rng.uniform(60, 420)
            d.line(s(x, y, x + long, y + rng.uniform(-3, 3)), fill="#5a2a6c" if rng.uniform() < 0.7 else "#9a5aa4", width=round(rng.uniform(2, 6)))
        for x in (330, 1010):
            for k in range(3):
                d.ellipse(s(x - 40 + k * 10, 36 + k * 4, x + 40 - k * 10, 66 - k * 4), outline="#4a205c", width=5)
        d.rectangle(s(0, 8, w, 13), fill="#b47ac0")
        d.rectangle(s(0, 92, w, 100), fill=INK)
        d.rectangle(s(0, 100, w, 196), fill="#33194f")
        d.rectangle(s(0, 100, w, 106), fill="#8a55b0")
        d.rectangle(s(0, 188, w, 196), fill="#1c0d33")
        d.rectangle(s(0, 204, w, 212), fill="#ff2e88")

    return draw_big(w, h, paint)


def player():
    """Видеодвойка: телевизор с кассетной щелью. Экран пустой — его рисует игра; справа щель, место под карточку
    абонемента и под клавиши. Одна единица игры — две точки."""
    w, h = 1400, 652

    def paint(d, s):
        for x in (130, 1130):
            d.rounded_rectangle(s(x, 600, x + 140, 650), 20, fill=INK)
        d.rounded_rectangle(s(2, 2, w - 2, 632), 72, fill=INK)
        d.rounded_rectangle(s(14, 14, w - 14, 620), 60, fill="#3b2168")
        d.rounded_rectangle(s(14, 14, w - 14, 90), 56, fill="#6a45a8")
        d.rectangle(s(14, 50, w - 14, 92), fill="#3b2168")
        # рамка кинескопа: ступенькой внутрь
        d.rounded_rectangle(s(36, 34, 752, 530), 66, fill=INK)
        d.rounded_rectangle(s(46, 44, 742, 520), 58, fill="#24123f")
        d.rounded_rectangle(s(46, 44, 742, 300), 58, fill="#2f1a54")
        d.rounded_rectangle(s(62, 60, 726, 504), 46, fill=INK)
        # под экраном: динамик, лампочки, ручка
        for x in range(60, 420, 22):
            d.rounded_rectangle(s(x, 552, x + 11, 596), 8, fill="#1c0d33")
        for i, c in enumerate(("#ff2e88", "#ffd23a", "#00f0ff")):
            d.ellipse(s(610 + i * 46, 558, 642 + i * 46, 590), fill=INK)
            d.ellipse(s(615 + i * 46, 563, 637 + i * 46, 585), fill=c)
        # щель с крышкой
        d.rounded_rectangle(s(782, 44, 1364, 168), 26, fill=INK)
        d.rounded_rectangle(s(796, 58, 1350, 154), 16, fill="#170c2c")
        d.polygon(s(796, 58, 1350, 58, 1334, 88, 812, 88), fill="#4a2f7c")
        d.rounded_rectangle(s(990, 66, 1156, 76), 8, fill="#8a68c4")
        # углубление под клавиши
        d.rounded_rectangle(s(776, 424, 1370, 606), 34, fill=INK)
        d.rounded_rectangle(s(788, 436, 1358, 594), 26, fill="#1c0d33")

    image = draw_big(w, h, paint)
    a = np.asarray(image, np.float32).copy()
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)  # растр в тени снизу, как на афишах
    d = np.hypot(((u + v) / 13) % 1 - 0.5, ((v - u) / 13) % 1 - 0.5) * 1.42
    shade = (np.clip((v - 250) / 620, 0, 0.55) * 1.15 > d) & (np.abs(a[..., :3] - rgb("#3b2168")).sum(2) < 12)
    a[shade, :3] = rgb("#2a1550")
    image = Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGBA")
    logo = word("ECHO", 46, 900)
    image.paste(Image.new("RGBA", logo.size, (138, 104, 196, 255)), (470, 556), logo)
    return image


def shelf(out):
    mystery(out).save(os.path.join(out, "random.webp"), quality=93, method=6)
    wall().save(os.path.join(out, "wall.webp"), quality=86, method=6)
    board().convert("RGB").save(os.path.join(out, "board.webp"), quality=92, method=6)
    player().save(os.path.join(out, "player.webp"), quality=94, method=6)


COVERS = {"horror": horror, "action": action, "western": western, "cyber": cyber}


def main():
    folder = sys.argv[1]
    figures = {}
    for name, (base, px) in {**SHOTS, **{k: (v, 300) for k, v in LEO.items()}}.items():
        base = os.path.join(folder, base)
        if not os.path.exists(base + "_done.png"):
            printed(base + "_ink.png", base + "_lit.png", base + "_flow.png", px, 7, px > 300).save(base + "_done.png")
        figures[name] = Image.open(base + "_done.png").convert("RGBA")
    out = os.path.join(ROOT, "assets", "covers")
    os.makedirs(out, exist_ok=True)
    chosen = sys.argv[2:] or [*COVERS, "shelf"]
    for name in [n for n in chosen if n in COVERS]:
        COVERS[name](figures).save(os.path.join(out, name + ".webp"), quality=93, method=6)
        print(name)
    if "shelf" in chosen:  # полка собирается из готовых афиш
        shelf(out)


if __name__ == "__main__":
    main()
