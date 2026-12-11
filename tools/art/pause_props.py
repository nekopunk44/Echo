"""Магнитофон экрана паузы: верхняя загрузка, табло и клавиши. Кассету, табло и надписи рисует игра (ui/pause_deck.gd).

    python tools/art/pause_props.py
Размеры — в единицах игры, готовое в полтора раза крупнее (как у пульта настроек).
"""

import os

import numpy as np
from covers import INK, rgb, word
from menu_props import worn
from PIL import Image
from settings_props import BODY, EDGE, LOW, PIT, PROPS, SAVE, STEEL, TOP, K, paint, pit, screw, scuffed, shaded, wide

W, H = 700, 566
LIP = 62  # верх корпуса: кассета торчит из-за него


def deck():
    def body(d, s):
        for x in (64, 566):
            d.rounded_rectangle(s(x, H - 26, x + 70, H), wide(10), fill=INK)
        d.rounded_rectangle(s(0, LIP, W, H - 10), wide(34), fill=INK)
        d.rounded_rectangle(s(6, LIP + 6, W - 6, H - 16), wide(29), fill=LOW)
        d.rounded_rectangle(s(6, LIP + 6, W - 6, H - 26), wide(29), fill=TOP)
        d.rounded_rectangle(s(6, LIP + 20, W - 6, H - 26), wide(29), fill=BODY)
        # горловина, из которой торчит кассета: перед ней только передняя губа
        d.rounded_rectangle(s(88, LIP - 14, W - 88, LIP + 24), wide(12), fill=INK)
        d.rounded_rectangle(s(94, LIP - 8, W - 94, LIP + 18), wide(8), fill="#5a4a8a")
        d.rounded_rectangle(s(94, LIP - 8, W - 94, LIP), wide(4), fill=STEEL)
        for x, turn in ((116, 0.6), (W - 116, 2.0)):
            screw(d, s, x, LIP + 8, 5, turn)
        # табло
        d.rounded_rectangle(s(26, 104, W - 26, 208), wide(22), fill=EDGE)
        d.rounded_rectangle(s(26, 100, W - 26, 204), wide(22), fill=INK)
        d.rounded_rectangle(s(34, 108, W - 34, 196), wide(16), fill="#071a2c")
        d.polygon(s(430, 108, 520, 108, 440, 196, 350, 196), fill="#0c2740")
        d.polygon(s(540, 108, 562, 108, 482, 196, 460, 196), fill="#0c2740")
        # гнёзда клавиш
        pit(d, s, 26, 222, W - 26, 354, 26, PIT)
        pit(d, s, 26, 368, 345, 488, 24, PIT)
        pit(d, s, 355, 368, W - 26, 488, 24, PIT)
        for k in range(15):
            d.rounded_rectangle(s(40 + k * 15, 502, 48 + k * 15, 528), wide(4), fill=INK)
        for i, c in enumerate(("#ff2e88", "#ffd23a", "#00d8e8")):
            d.ellipse(s(576 + i * 30, 504, 598 + i * 30, 526), fill=INK)
            d.ellipse(s(580 + i * 30, 508, 594 + i * 30, 522), fill=c)

    image = paint(W, H, body)
    solid = np.asarray(image, np.float32)
    base = np.abs(solid[..., :3] - rgb(BODY)).sum(2) < 10
    image = shaded(image, base, LOW, lambda u, v: 0.08 + 0.5 * np.clip(v * 1.2 - 0.25, 0, 1))
    logo = word("ECHO", 30 * K, 900)
    logo = logo.resize((round(logo.width * 24 * K / logo.height), 24 * K), Image.LANCZOS)
    image.paste(Image.new("RGBA", logo.size, (*(int(v) for v in rgb(EDGE)), 255)), (478 * K, 503 * K), logo)
    return worn(scuffed(image, base), 41)


def key(w, h, face, light, deep, seed):
    """Клавиша без надписи: светлая верхняя грань, толщина снизу, растр в тени."""

    def draw(d, s):
        d.rounded_rectangle(s(0, 0, w, h), wide(18), fill=INK)
        d.rounded_rectangle(s(5, 5, w - 5, h - 5), wide(13), fill=deep)
        d.rounded_rectangle(s(5, 5, w - 5, h - 15), wide(13), fill=light)
        d.rounded_rectangle(s(5, 13, w - 5, h - 15), wide(13), fill=face)

    image = paint(w, h, draw)
    solid = np.abs(np.asarray(image, np.float32)[..., :3] - rgb(face)).sum(2) < 10
    return worn(shaded(image, solid, deep, lambda u, v: np.clip((v - 0.35) * 0.9, 0, 0.42)), seed)


def main():
    made = {
        "deck": deck(),
        "key_play": key(632, 112, "#ff2e88", "#ff74ae", "#b8145f", 42),
        "key": key(303, 100, "#5a3aa8", "#9a78dc", "#35206a", 43),
        "key_hot": key(303, 100, "#e2204e", "#ff6a86", "#8e0f38", 43),
    }
    for name, image in made.items():
        size = (round(image.width * SAVE), round(image.height * SAVE))
        image.resize(size, Image.LANCZOS).save(os.path.join(PROPS, "pause_%s.webp" % name), quality=94, method=6)
        print(name, size)


if __name__ == "__main__":
    main()
