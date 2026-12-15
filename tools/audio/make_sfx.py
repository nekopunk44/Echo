"""Эффекты ECHO: каждый звук собран из слоёв — удар, тело, настоящая запись, хвост.

    python tools/audio/make_sfx.py [имя ...]
Пишет assets/audio/sfx/<имя>.wav или <имя>_1.wav, _2.wav … (варианты, чтобы частые звуки не строчили одинаково), моно
44 100 Гц. Записи лежат в tools/audio/source, все под CC0 — откуда какая, написано в LICENSE.md рядом. Музыку,
заставку и гул проектора делает make_sounds.py. Нужен ffmpeg.

Правило выстрела: громкость на максимуме с первой миллисекунды, высота удара быстро падает, никаких плавных свистов.
"""

import os
import subprocess
import sys
import wave as wav_file

import numpy as np

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "assets", "audio", "sfx")
SOURCE = os.path.join(HERE, "source")
LOUD = -17.0  # дБ: к этой громкости (на слух) приводятся все эффекты, дальше баланс — в core/sound.gd
rng = np.random.default_rng(7)
_cache = {}


# ---------------------------------------------------------------- кирпичики


def n_of(seconds):
    return int(round(SR * seconds))


def biquad(x, kind, freq, q=0.707):
    w = 2 * np.pi * min(freq, SR * 0.45) / SR
    c, a = np.cos(w), np.sin(w) / (2 * q)
    if kind == "low":
        b = ((1 - c) / 2, 1 - c, (1 - c) / 2)
    elif kind == "high":
        b = ((1 + c) / 2, -(1 + c), (1 + c) / 2)
    else:
        b = (a, 0.0, -a)
    a0, a1, a2 = 1 + a, -2 * c, 1 - a
    b0, b1, b2, a1, a2 = b[0] / a0, b[1] / a0, b[2] / a0, a1 / a0, a2 / a0
    out, x1, x2, y1, y2 = [], 0.0, 0.0, 0.0, 0.0
    for v in x.tolist():
        y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, v, y1, y
        out.append(y)
    return np.array(out)


def low(x, f, q=0.707):
    return biquad(x, "low", f, q)


def high(x, f, q=0.707):
    return biquad(x, "high", f, q)


def band(x, f, q=1.0):
    return biquad(x, "band", f, q)


def swept(x, f0, f1, steps=24):
    """Фильтр снизу вверх или сверху вниз: кусками с перекрытием."""
    out = np.zeros(len(x))
    edges = np.linspace(0, len(x), steps + 1).astype(int)
    for i in range(steps):
        a, b = max(0, edges[i] - 200), min(len(x), edges[i + 1] + 200)
        part = low(x[a:b], f0 * (f1 / f0) ** (i / (steps - 1)))
        ramp = np.interp(np.arange(a, b), [edges[i] - 200, edges[i], edges[i + 1], edges[i + 1] + 200], [0, 1, 1, 0])
        out[a:b] += part * ramp
    return out


def fall(n, seconds):
    return np.exp(-5.0 * np.arange(n) / (SR * seconds))


def thump(f0, f1, seconds, bend=0.028, grit=0.0):
    """Тело удара: синус, высота которого сразу падает с f0 до f1."""
    n = n_of(seconds)
    t = np.arange(n) / SR
    phase = np.cumsum(f1 + (f0 - f1) * np.exp(-t / bend)) / SR
    x = np.sin(2 * np.pi * phase + 0.6)
    if grit:
        x = np.tanh(x * (1 + grit)) / np.tanh(1 + grit)
    return x * fall(n, seconds)


def crack(seconds, lo=600.0, hi=9000.0):
    """Хлопок воздуха: шум, который гаснет сразу."""
    n = n_of(seconds)
    return high(low(rng.uniform(-1, 1, n), hi), lo) * fall(n, seconds)


def whoosh(seconds, f, peak=0.35):
    n = n_of(seconds)
    k = np.linspace(0, 1, n)
    hump = np.where(k < peak, (k / peak) ** 2, ((1 - k) / (1 - peak)) ** 1.6)
    return band(rng.uniform(-1, 1, n), f, 0.6) * hump * 2.2


def tone(kind, freq, seconds, hold=None):
    n = n_of(seconds)
    p = (np.cumsum(np.broadcast_to(np.asarray(freq, float), (n,))) / SR) % 1.0
    x = {"sine": np.sin(2 * np.pi * p), "saw": 2 * p - 1, "square": np.where(p < 0.5, 1.0, -1.0), "tri": 4 * np.abs(p - 0.5) - 1}[kind]
    return x * (fall(n, seconds) if hold is None else np.interp(np.arange(n) / SR, *hold))


def glide(f0, f1, seconds):
    return f0 * (f1 / f0) ** np.linspace(0, 1, n_of(seconds))


def crush(x, bits, hold):
    y = np.round(x * 2**bits) / 2**bits
    return y[(np.arange(len(y)) // hold) * hold]


def smp(name, semis=0.0, length=None, skip=0.0, cut=None):
    """Запись из source: начало обрезано до удара, semis — высота, length — сколько секунд взять."""
    if name not in _cache:
        path = os.path.join(SOURCE, name + ".ogg")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
        x = np.frombuffer(raw.stdout, np.float32).astype(float)
        x = x / (np.abs(x).max() + 1e-9)
        start = int(np.argmax(np.abs(x) > 0.06))
        _cache[name] = x[max(0, start - 40) :]
    x = _cache[name][n_of(skip) :]
    if semis:
        rate = 2 ** (semis / 12)
        x = np.interp(np.arange(0, len(x) - 1, rate), np.arange(len(x)), x)
    if length:
        x = x[: n_of(length)].copy()
        k = min(len(x), n_of(length * 0.4))
        x[-k:] *= np.linspace(1, 0, k) ** 1.5
    if cut:
        x = low(x, cut)
    return x / (np.abs(x).max() + 1e-9)


def mix(seconds, *layers):
    """layers: (звук, громкость в дБ, начало в секундах)."""
    out = np.zeros(n_of(seconds))
    for x, gain, at in layers:
        a = n_of(at)
        b = min(len(out), a + len(x))
        if b > a:
            out[a:b] += x[: b - a] * 10 ** (gain / 20)
    return out


def room(x, seconds=0.5, wet=-16.0, tone_=3200.0):
    """Отклик помещения: свёртка с гаснущим шумом."""
    n = n_of(seconds)
    ir = low(rng.normal(0, 1, n), tone_) * fall(n, seconds)
    ir[: n_of(0.008)] = 0
    ir /= np.sqrt((ir**2).sum())
    size = len(x) + n
    tail = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)
    dry = np.concatenate([x, np.zeros(n)])
    return dry + tail * 10 ** (wet / 20)


def drive(x, amount):
    x = x / (np.abs(x).max() + 1e-9)
    return np.tanh(x * amount) / np.tanh(amount)


def loudness(x):
    """Громкость самых громких 50 мс с поправкой на слух (кривая A)."""
    spectrum = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    weight = 12194**2 * f**4 / ((f**2 + 20.6**2) * np.sqrt((f**2 + 107.7**2) * (f**2 + 737.9**2)) * (f**2 + 12194**2)) * 1.26
    y = np.fft.irfft(spectrum * weight, len(x)) ** 2
    n = min(len(y), n_of(0.05))
    return 10 * np.log10(np.convolve(y, np.ones(n) / n, "valid").max() + 1e-12)


def bright_share(x):
    """Доля энергии выше 700 Гц: ниже динамик телефона почти ничего не играет."""
    s = np.abs(np.fft.rfft(x)) ** 2
    return s[np.fft.rfftfreq(len(x), 1 / SR) > 700].sum() / s.sum()


def finish(x, bright):
    """Срез гула, верх для телефонного динамика, тишина в конце, общая громкость, мягкий потолок вместо перегрузки."""
    x = high(x, 45)
    top = high(x, 1100, 0.6)
    gain = 0.0
    while bright_share(x + gain * top) < bright and gain < 5.0:
        gain += 0.25
    x = x + gain * top
    loud = np.nonzero(np.abs(x) > np.abs(x).max() * 0.003)[0]
    x = x[: loud[-1] + 1]
    k = min(len(x), n_of(0.012))
    x[-k:] *= np.linspace(1, 0, k)
    x = x * 10 ** ((LOUD - loudness(x)) / 20)
    over = np.abs(x) > 0.7
    x[over] = np.sign(x[over]) * (0.7 + 0.27 * np.tanh((np.abs(x[over]) - 0.7) / 0.27))
    return x


NOTES = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}


def note(name):
    return 440.0 * 2 ** ((NOTES[name[0]] + 12 * (int(name[1]) - 4)) / 12)


def chime(names, step, seconds, shape="tri"):
    parts = [(low(tone(shape, note(x), seconds), 5200), -4.0, i * step) for i, x in enumerate(names)]
    return mix(seconds + step * len(names), *parts)


# ---------------------------------------------------------------- выстрелы


def shot_cassette(v):
    """Кассету выбивает из деки: защёлка, пластиковый хлопок, короткий удар, следом трепет ленты."""
    n = n_of(0.17)
    flutter = band(rng.uniform(-1, 1, n), 2100) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (44 + 4 * v) * np.arange(n) / SR))) * fall(n, 0.16)
    x = mix(0.30, (thump(230 + 18 * v, 62, 0.13, 0.018, 1.2), 0, 0), (crack(0.045, 500, 7500), -3, 0), (smp("cc1-hit_02", -2 + v), -3, 0.001), (smp("rpg-metalLatch", -4 + v), -8, 0), (smp("wood-wood_hit_05", 2 * v - 2), -5, 0.002), (flutter, -13, 0.035))
    return room(drive(x, 1.9), 0.22, -20)


def shot_bat(v):
    """Удар битой: короткий замах и сразу сухой деревянный треск."""
    x = mix(0.34, (whoosh(0.085, 420 + 60 * v, 0.7), -9, 0), (smp("wood-wood_hit_04", -3 + v), -1, 0.05), (smp("wood-wood_hit_08", -2 + v), 0, 0.05), (thump(190, 58, 0.15, 0.02, 1.0), 0, 0.05), (crack(0.03, 900, 8000), -6, 0.05))
    return room(drive(x, 1.8), 0.25, -19)


def shot_remote(v):
    """Разряд из пульта: щелчок реле, низкий удар и треск тока; высота падает так быстро, что не свистит."""
    n = n_of(0.17)
    arc = band(rng.uniform(-1, 1, n), 1500, 0.7) * np.where((np.arange(n) * (95 + 9 * v) / SR) % 1 < 0.42, 1, 0.08) * fall(n, 0.16)
    growl = crush(tone("saw", glide(420, 62, 0.16), 0.16), 4, 5)
    x = mix(0.34, (smp("cc1-switch_02", -3 + v), -4, 0), (thump(260, 48, 0.19, 0.016, 1.5), 0, 0), (arc, -2, 0.002), (low(growl, 1900), -9, 0), (crack(0.02, 1500, 9000), -5, 0))
    return room(drive(x, 1.9), 0.3, -19)


def shot_flash(v):
    """Затвор и вспышка: механизм, удар света, мелкий звон лампы."""
    x = mix(0.42, (smp("cc1-shot_02", -2 + v), -1, 0), (smp("rpg-metalClick", -3 + v, 0.12), -8, 0.004), (thump(300, 66, 0.16, 0.014, 1.0), 0, 0), (crack(0.07, 1200, 11000), -4, 0), (smp("cc2-glass_04", 3 - v), -17, 0.03), (smp("wood-metal_hit_01", -5), -10, 0.085))
    return room(drive(x, 1.8), 0.35, -17, 5200)


def shot_flashlight(v):
    """Тяжёлый тумблер и гул лампы, которая берёт ток."""
    n = n_of(0.32)
    hum = np.tanh(3 * (tone("saw", 100, 0.32, ([0, 0.32], [1, 1])) + 0.6 * tone("saw", 150.4, 0.32, ([0, 0.32], [1, 1]))))
    hum = band(hum, 620, 0.5) * np.interp(np.arange(n) / SR, [0, 0.01, 0.1, 0.32], [0, 1, 0.55, 0])
    x = mix(0.42, (smp("iface-switch_006", 2 + v), 0, 0), (smp("cc2-switch_01", -2 + v), -2, 0), (thump(150, 52, 0.16, 0.02, 1.0), -1, 0), (hum, -8, 0.012), (crack(0.03, 2500, 9000), -8, 0.014))
    return room(drive(x, 1.6), 0.25, -20)


def shot_popgun(v):
    """Пробка из ружья: чмок, толчок воздуха и сухие зёрна."""
    x = mix(0.36, (smp("cc1-plop_01", -6 + 2 * v), 0, 0), (thump(340 + 30 * v, 74, 0.13, 0.016, 0.8), 0, 0), (crack(0.04, 350, 4200), -2, 0), (smp("casino-dice-throw-1", 5 + v, 0.16), -13, 0.05), (smp("cc1-hit_01", -7), -9, 0))
    return room(drive(x, 1.7), 0.22, -20)


def shot_pricetags(v):
    """Этикет-пистолет: пружина, бойок, шелест бирки."""
    x = mix(0.30, (smp("rpg-metalLatch", -5 + v), -3, 0), (smp("wood-metal_hit_01", -4 + v), -3, 0), (thump(240, 96, 0.08, 0.014, 1.2), -1, 0), (crack(0.022, 1100, 9000), -4, 0), (smp("rpg80-lock_02", 1 + v), -8, 0.055), (smp("rpg-bookFlip1", 2, 0.09), -10, 0.05))
    return room(drive(x, 1.7), 0.18, -21)


# ---------------------------------------------------------------- бой


def hit(v):
    """Шлепок по реквизиту: картон, ткань, короткое тело."""
    knock = ("rpg-footstep05", "rpg-footstep06", "rpg-footstep07", "rpg-bookClose")[v]
    x = mix(0.13, (smp(knock, 1 + v), 0, 0), (smp("rpg-chop", -3 + v), -6, 0), (thump(210, 88, 0.07, 0.014), -1, 0), (crack(0.02, 700, 6000), -8, 0))
    return drive(x, 1.7)


def enemy_die(v):
    """Декорация ломается: удар, хруст, обрывок плёнки вниз."""
    crunch = ("fall-bfh1_wood_breaking_03", "fall-bfh1_wood_breaking_04", "wood-wood_breaking_01", "fall-bfh1_breaking_02")[v]
    tape = low(crush(tone("saw", glide(260 - 20 * v, 46, 0.22), 0.22), 4, 4), 1500)
    x = mix(0.40, (thump(200, 55, 0.16, 0.02, 1.0), 0, 0), (smp("fall-bfh1_hit_06", -2 + v), -2, 0), (smp(crunch, -3, 0.24), -4, 0.006), (tape, -11, 0.02))
    return room(drive(x, 1.6), 0.25, -20)


def boom(size, v):
    """Взрыв: треск, проседающий низ, раскат сверху вниз, обломки."""
    long = 0.55 + 0.55 * size
    roll = swept(rng.uniform(-1, 1, n_of(long)), 5200, 170) * fall(n_of(long), long)
    x = mix(long + 0.35, (crack(0.05, 300, 10000), 0, 0), (thump(150, 34, 0.35 + 0.3 * size, 0.035, 1.6), 3, 0), (roll * 2.2, 0, 0.004), (smp("cc1-explosion", -4 - v), -2, 0), (smp("rpg80-stones_02", -4 + 2 * v), -15, 0.16), (smp("wood-wood_falling_03", -5), -17, 0.24))
    return room(drive(x, 2.3), 0.5 + 0.4 * size, -15, 1800)


def explosion(v):
    return boom(1.0, v)


def grenade_boom(v):
    return boom(0.35, v)


def grenade_throw(v):
    """Чека и рывок рукава."""
    return drive(mix(0.32, (smp("rpg-metalLatch", 2), -2, 0), (smp("rpg-cloth4", 4, 0.2), -2, 0.03), (whoosh(0.16, 700), -7, 0.05), (thump(150, 80, 0.06), -8, 0.03)), 1.4)


def gun_aim(v):
    """Взвод курка: два щелчка стали."""
    return room(mix(0.40, (smp("rpg-metalClick", -5, 0.10), 0, 0), (smp("rpg80-lock_02", -4), -2, 0.10), (smp("wood-metal_hit_05", -7), -8, 0.10), (thump(170, 90, 0.05), -8, 0.10)), 0.3, -20)


def gun_shot(v):
    """Револьвер в павильоне: удар, треск на весь спектр и раскат от стен."""
    x = mix(0.34, (crack(0.030, 200, 14000), 3, 0), (smp("cc1-shot_02", -4 - v), 0, 0), (thump(260, 46, 0.22, 0.018, 1.8), 2, 0), (low(crack(0.20, 150, 5000), 2600), -3, 0.004))
    return room(drive(x, 2.6), 1.0, -11, 2400)


def scan_mark(v):
    """Прибор взял на прицел: реле и две короткие точки."""
    dot = low(tone("square", 940, 0.05), 3200)
    return room(mix(0.30, (smp("cc2-switch_02", 0), -3, 0), (dot, -8, 0.02), (dot, -8, 0.11)), 0.2, -20)


def scan_strike(v):
    """Удар луча: разряд с осколками стекла."""
    x = mix(0.45, (crack(0.05, 700, 9000), 0, 0), (thump(320, 52, 0.22, 0.016, 1.5), 1, 0), (smp("fall-bfh1_glass_hit_01", -4, 0.2), -9, 0.01), (low(crush(tone("saw", glide(700, 70, 0.14), 0.14), 4, 4), 2400), -8, 0))
    return room(drive(x, 1.9), 0.4, -17)


def drone_call(v):
    """Дрон зовёт своих: сервопривод и сиплый двойной гудок."""
    horn = low(np.tanh(2 * tone("saw", 233, 0.13, ([0, 0.01, 0.11, 0.13], [0, 1, 0.8, 0]))), 1700)
    return room(mix(0.55, (smp("cc1-machine_01", 5, 0.3), -9, 0), (horn, -4, 0.04), (horn, -4, 0.21)), 0.3, -18)


def dash(v):
    """Рывок: ткань и толчок воздуха, без свиста."""
    return drive(mix(0.30, (smp("rpg-cloth2", 2 + 2 * v), -2, 0), (whoosh(0.20, 380 + 80 * v, 0.2), -2, 0), (thump(120, 58, 0.09), -6, 0)), 1.3)


def armor(v):
    """Бронежилет принял удар: сталь под тканью."""
    x = mix(0.55, (smp("cc2-metal_hit_01", -2), 0, 0), (smp("fall-bfh1_metal_hit_05", -3), -2, 0), (thump(170, 56, 0.2, 0.02, 1.0), 1, 0), (smp("rpg-cloth4", 0, 0.15), -8, 0.02), (crack(0.03, 900, 9000), -6, 0))
    return room(drive(x, 1.8), 0.5, -16)


def wave(v):
    """Кольцо врагов: гонг за сценой и низкий рог."""
    horn = low(np.tanh(1.6 * (tone("saw", 87.3, 0.75, ([0, 0.05, 0.5, 0.75], [0, 1, 0.7, 0])) + tone("saw", 88.1, 0.75, ([0, 0.05, 0.5, 0.75], [0, 1, 0.7, 0])))), 900)
    return room(mix(1.1, (smp("cc1-gong_02", -5, 1.0), -1, 0), (horn, -5, 0), (thump(110, 42, 0.3), -1, 0)), 0.7, -15, 1800)


def boss(v):
    """Выход Цензора: лист железа, рёв на малой скорости, дрожащий низ."""
    n = 1.7
    drone = low(np.tanh(2.2 * sum(tone("saw", f, n, ([0, 0.15, 1.1, n], [0, 1, 0.8, 0])) for f in (41.2, 41.7, 61.8))), 620)
    x = mix(2.0, (thump(140, 32, 0.8, 0.05, 1.6), 3, 0), (smp("wood-metal_sheet_03", -14), -3, 0), (smp("rpg80-creature_roar_02", -7), 0, 0.18), (drone, -4, 0.05), (crack(0.06, 200, 6000), -4, 0))
    return room(drive(x, 1.9), 1.1, -13, 1600)


def death(v):
    """Плёнку зажевало: удар, разрыв, аккорд тянет вниз вместе с мотором."""
    n = 1.25
    slow = np.exp(-3.0 * np.linspace(0, 1, n_of(n)))
    tape = low(sum(tone("saw", f * slow, n, ([0, 0.01, 0.8, n], [0, 1, 0.7, 0])) for f in (220.0, 261.6, 329.6)), 1500)
    grind = smp("casino-card-shuffle", -10, 0.9)
    x = mix(1.45, (thump(180, 34, 0.5, 0.04, 1.8), 3, 0), (smp("fall-bfh1_wood_breaking_03", -5), -2, 0), (crack(0.08, 300, 9000), -1, 0), (tape, -10, 0.03), (grind, -9, 0.12))
    return room(drive(x, 1.8), 0.7, -16, 2200)


def burn(v):
    """Кадр прожигает лампа: пламя и треск плёнки."""
    n = n_of(0.9)
    pops = high((rng.uniform(0, 1, n) > 0.9985) * rng.uniform(-1, 1, n), 900) * np.linspace(1, 0.2, n)
    return mix(1.0, (smp("rpg80-spell_fire_04", -2, 0.95), 0, 0), (pops, 4, 0), (thump(120, 50, 0.14), -8, 0))


def thunder(v):
    x = mix(2.6, (smp("cc2-thunder_01", 0, 2.6), 0, 0.02), (crack(0.10, 200, 7000), -8, 0))
    return room(x, 0.8, -16, 1400)


# ---------------------------------------------------------------- плёнка, интерфейс, награды


def rewind(v):
    """Кассетная дека: клавиша, мотор набирает ход, лента стрекочет всё чаще, тормоз."""
    n = 0.95
    k = np.linspace(0, 1, n_of(n))
    motor = low(np.tanh(1.5 * tone("saw", 58 + 120 * k**0.5, n, ([0, 0.08, 0.85, n], [0, 1, 1, 0]))), 700)
    rate = np.cumsum(16 + 46 * k) / SR
    ticks = band(rng.uniform(-1, 1, len(k)), 2300, 0.8) * np.exp(-((rate % 1.0) * 6.0)) * np.interp(k, [0, 0.06, 0.9, 1], [0, 1, 1, 0])
    x = mix(1.1, (smp("iface-switch_006", 0), -1, 0), (smp("cc1-switch_02", -4), -4, 0), (motor, -9, 0.04), (ticks * 2, -4, 0.04), (smp("casino-card-shuffle", 7, 0.8), -8, 0.08), (smp("wood-wood_close_02", 0), -3, 0.94), (thump(130, 60, 0.08), -4, 0.94))
    return room(x, 0.2, -22)


def click(v):
    return mix(0.06, (smp("iface-click_005", 3 + 2 * v), 0, 0), (smp("iface-click_002", v), -4, 0))


def switch(v):
    """Тумблер на пульте."""
    return mix(0.16, (smp("cc2-switch_01", v), 0, 0), (smp("iface-switch_005", 5 + v, 0.09), -4, 0), (smp("cc1-switch_01", -2), -6, 0.028))


def start(v):
    """Проектор пошёл: рубильник, мотор, тёплый аккорд."""
    n = 0.75
    k = np.linspace(0, 1, n_of(n))
    motor = low(np.tanh(1.4 * tone("saw", 32 + 66 * k**0.6, n, ([0, 0.1, 0.5, n], [0, 1, 0.7, 0]))), 520)
    x = mix(1.0, (smp("iface-switch_006", -2), 0, 0), (smp("cc2-switch_01", -5), -3, 0), (thump(140, 46, 0.22, 0.03, 1.0), 0, 0), (motor, -8, 0.04), (chime(("C4", "G4", "E5"), 0.05, 0.55), -9, 0.09))
    return room(x, 0.6, -16)


def card(v):
    name = ("casino-card-slide-4", "casino-card-slide-7", "rpg-bookFlip3", "rpg-bookFlip1")[v]
    return mix(0.24, (smp(name, -1, 0.2), 0, 0), (smp("casino-card-place-1", v), -5, 0.01))


def pick(v):
    """Компостер пробил билет — и короткое «есть»."""
    x = mix(0.60, (smp("rpg-metalLatch", -6), -2, 0), (smp("wood-metal_hit_01", -6), -3, 0), (thump(200, 80, 0.09, 0.016, 1.0), 0, 0), (chime(("G4", "D5", "B5"), 0.035, 0.38), -8, 0.03))
    return room(x, 0.4, -17)


def stamp(v):
    """Штамп: рычаг, тяжёлый удар в бумагу."""
    x = mix(0.35, (smp("rpg-bookPlace1", -4), 0, 0), (smp("wood-wood_hammer_02", -3), -1, 0), (thump(150, 50, 0.17, 0.022, 1.2), 1, 0), (smp("rpg-bookFlip1", -4, 0.08), -11, 0.03))
    return room(drive(x, 1.6), 0.3, -19)


def snip(v):
    """Ножницы: лезвия сошлись, винт щёлкнул."""
    x = mix(0.30, (smp("rpg-knifeSlice2", 2, 0.10), -4, 0), (smp("rpg-drawKnife3", 5, 0.09), -5, 0), (smp("rpg-metalLatch", -2), 0, 0.075), (smp("wood-metal_hit_05", -3), -6, 0.075), (thump(230, 120, 0.05), -5, 0.075))
    return room(x, 0.25, -20, 5000)


def clap(v):
    """Хлопушка: дерево о дерево в пустом павильоне."""
    x = mix(0.30, (smp("wood-wood_slam_01", 1), 0, 0), (smp("wood-wood_hit_03", -2), -2, 0), (crack(0.02, 700, 9000), -2, 0), (thump(260, 95, 0.09, 0.014, 1.0), -1, 0))
    return room(drive(x, 1.8), 0.6, -14)


def token(v):
    """Жетон: монета и две чистые ноты."""
    return room(mix(0.9, (smp("rpg80-item_coins_02", 2, 0.35), -2, 0), (chime(("E5", "B5", "E6"), 0.06, 0.45), -6, 0.02)), 0.6, -15, 5200)


def pickup(v):
    """Осколок плёнки: мягкая капля, без писка — их подбирают сотнями."""
    return mix(0.08, (smp("iface-drop_003", -7), 0, 0), (smp("casino-chip-lay-3", 5 + v, 0.05), -12, 0))


def level_up(v):
    """Новый уровень: удар рубильника и поднимающийся аккорд с эхом зала."""
    x = mix(1.0, (thump(130, 52, 0.22, 0.03, 1.0), -2, 0), (smp("cc2-switch_01", -4), -6, 0), (chime(("C4", "E4", "G4", "C5", "E5"), 0.065, 0.55, "saw") * 0.6, -3, 0.02), (smp("rpg80-item_gem_03", 0), -14, 0.30))
    return room(x, 0.9, -13, 4200)


def focus_on(v):
    """Время вязнет: всё проседает вниз."""
    n = 0.65
    x = mix(0.9, (thump(170, 30, 0.6, 0.12, 0.8), 0, 0), (low(tone("saw", glide(240, 45, n), n, ([0, 0.02, 0.4, n], [0, 1, 0.6, 0])), 900), -8, 0), (smp("iface-switch_006", -5), -3, 0), (smp("casino-card-shuffle", -14, 0.5), -12, 0.02))
    return room(x, 0.8, -14, 1500)


def focus_off(v):
    """Мотор снова подхватил ленту."""
    n = 0.40
    x = mix(0.55, (low(tone("saw", glide(48, 210, n), n, ([0, 0.15, 0.36, n], [0, 0.6, 1, 0])), 1100), -5, 0), (smp("cc1-switch_02", 0), -1, 0.36), (thump(150, 62, 0.12), -1, 0.36))
    return room(x, 0.3, -18)


def glitch(v):
    """Срыв сигнала: рваные щелчки и дроблёный шум."""
    n = n_of(0.20)
    gate = np.repeat(rng.uniform(0, 1, 10) > 0.4, n // 10 + 1)[:n]
    noise = crush(band(rng.uniform(-1, 1, n), 1700 + 300 * v, 0.6) * 2, 3, 7) * gate * fall(n, 0.22)
    return drive(mix(0.26, (noise, 0, 0), (smp("iface-glitch_00%d" % (1 + v), -2), -2, 0), (smp("cc1-switch_01", -5), -4, 0.07), (thump(140, 60, 0.09), -3, 0)), 1.4)


def rotor(v):
    """Вертолёт из фанеры: лопасти хлопают по воздуху, внутри стрекочет моторчик. Играет встык с самим собой."""
    chop = mix(0.10, (thump(128, 58, 0.085, 0.02, 1.2), 0, 0), (whoosh(0.085, 620, 0.25), -3, 0), (crack(0.012, 500, 3000), -12, 0))
    beats = [(chop, 0 if k % 2 else -2, 0.006 + k * 0.1) for k in range(8)]
    return mix(0.82, *beats, (smp("cc1-machine_01", -3, 0.8), -13, 0))


def burst(v):
    """Очередь пробками: чмок, хлопок и сухой стук затвора."""
    pop = mix(0.09, (smp("cc1-plop_01", 3 + 2 * v), -3, 0), (crack(0.022, 700, 8000), -1, 0), (thump(210, 74, 0.06, 0.014, 1.4), 0, 0))
    return room(drive(mix(0.34, *[(pop, -1.5 * (k % 2), k * 0.072) for k in range(4)], (smp("rpg-metalClick", 2, 0.06), -10, 0.29)), 1.6), 0.25, -19)


def jet(v):
    """Огнетушитель вместо ракеты: рычаг, удар газа и долгое шипение, которое выдыхается."""
    n = n_of(0.80)
    hiss = swept(rng.uniform(-1, 1, n), 5200, 900) * np.interp(np.arange(n) / n, [0, 0.03, 0.5, 1], [0, 1, 0.55, 0])
    return drive(mix(0.90, (smp("rpg-metalLatch", 0, 0.12), -5, 0), (thump(150, 50, 0.16, 0.02, 1.0), 0, 0.03), (hiss, 2, 0.03)), 1.4)


# Звук: сколько у него вариантов.
SOUNDS = {
    shot_cassette: 3, shot_bat: 3, shot_remote: 3, shot_flash: 2, shot_flashlight: 2, shot_popgun: 3, shot_pricetags: 3, hit: 4, enemy_die: 4, explosion: 2, grenade_boom: 2, grenade_throw: 1,
    gun_aim: 1, gun_shot: 2, scan_mark: 1, scan_strike: 1, drone_call: 1, dash: 2, armor: 1, wave: 1, boss: 1, death: 1, burn: 1, thunder: 1, rewind: 1, click: 2, switch: 2, start: 1, card: 4, pick: 1,
    stamp: 1, snip: 1, clap: 1, token: 1, pickup: 2, level_up: 1, focus_on: 1, focus_off: 1, glitch: 3, rotor: 1, burst: 2, jet: 1,
}


DEEP = {"boss": 0.10, "wave": 0.12, "thunder": 0.06, "focus_on": 0.10, "death": 0.16, "start": 0.14}  # им положено гудеть
BRIGHT = 0.30


def main():
    os.makedirs(OUT, exist_ok=True)
    for make, count in SOUNDS.items():
        name = make.__name__
        if sys.argv[1:] and name not in sys.argv[1:]:
            continue
        for v in range(count):
            x = finish(make(v), DEEP.get(name, BRIGHT))
            path = os.path.join(OUT, name + ("_%d" % (v + 1) if count > 1 else "") + ".wav")
            with wav_file.open(path, "wb") as out:
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(SR)
                out.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        print("%-16s %d  %.2f s" % (name, count, len(x) / SR))


if __name__ == "__main__":
    main()
