"""Звуки и музыка ECHO: всё синтезируется здесь, без чужих сэмплов (лицензии чистые, правится числами).

Запуск: python tools/audio/make_sounds.py
Пишет assets/audio/sfx/*.wav (моно 22 050 Гц, 16 бит) и assets/audio/music/*.ogg (через ffmpeg, Vorbis).
Музыка — петли: хвосты эха заворачиваются в начало, поэтому стык не слышен.
Стиль — синтвейв с VHS-налётом: пилы и квадраты, фильтры, эхо, лёгкий шум плёнки.
"""

import os
import subprocess
import wave

import numpy as np

SR = 22050
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SFX_DIR = os.path.join(ROOT, "assets", "audio", "sfx")
MUSIC_DIR = os.path.join(ROOT, "assets", "audio", "music")
rng = np.random.default_rng(1985)


# ---------------------------------------------------------------- кирпичики


def n_of(seconds):
    return int(round(SR * seconds))


def t_of(seconds):
    return np.arange(n_of(seconds)) / SR


def phase(freq, n):
    """Фаза для частоты: число или массив (скольжение высоты)."""
    f = np.broadcast_to(np.asarray(freq, dtype=np.float64), (n,))
    return np.cumsum(f) / SR


def osc(kind, freq, n):
    p = phase(freq, n) % 1.0
    if kind == "sine":
        return np.sin(2 * np.pi * p)
    if kind == "saw":
        return 2.0 * p - 1.0
    if kind == "square":
        return np.where(p < 0.5, 1.0, -1.0)
    if kind == "tri":
        return 4.0 * np.abs(p - 0.5) - 1.0
    raise ValueError(kind)


def noise(n):
    return rng.uniform(-1.0, 1.0, n)


def sweep(f0, f1, n, curve="exp"):
    k = np.linspace(0.0, 1.0, n)
    if curve == "exp":
        return f0 * (f1 / f0) ** k
    return f0 + (f1 - f0) * k


def decay(n, seconds):
    """Экспоненциальное затухание: за seconds громкость падает в e^4 раз."""
    return np.exp(-4.0 * np.arange(n) / (SR * seconds))


def adsr(n, a=0.005, d=0.05, s=0.6, r=0.05):
    env = np.full(n, s)
    na, nd, nr = n_of(a), n_of(d), n_of(r)
    na = min(na, n)
    env[:na] = np.linspace(0.0, 1.0, na)
    end_d = min(na + nd, n)
    env[na:end_d] = np.linspace(1.0, s, end_d - na)
    if nr > 0 and nr < n:
        env[-nr:] *= np.linspace(1.0, 0.0, nr)
    return env


def lowpass(x, cutoff):
    """Однополюсный фильтр нижних частот; cutoff — число или массив (раскрытие фильтра)."""
    c = np.broadcast_to(np.asarray(cutoff, dtype=np.float64), x.shape)
    a = 1.0 - np.exp(-2.0 * np.pi * np.clip(c, 20.0, SR * 0.45) / SR)
    y = np.empty_like(x)
    acc = 0.0
    xs = x.tolist()
    al = a.tolist()
    for i in range(len(xs)):
        acc += al[i] * (xs[i] - acc)
        y[i] = acc
    return y


def lowpass2(x, cutoff):
    return lowpass(lowpass(x, cutoff), cutoff)


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


def crush(x, bits=6, hold=3):
    """Битовое дробление: грубые ступеньки, как у дешёвого сэмплера."""
    steps = 2 ** bits
    y = np.round(x * steps) / steps
    if hold > 1:
        idx = (np.arange(len(y)) // hold) * hold
        y = y[idx]
    return y


def echo(x, delay, feedback, taps=6, mix=0.5):
    out = x.copy()
    d = n_of(delay)
    g = mix
    for k in range(1, taps + 1):
        shift = d * k
        if shift >= len(x):
            break
        out[shift:] += x[: len(x) - shift] * g
        g *= feedback
    return out


def room(x, size=0.6, mix=0.25):
    """Короткая «комната»: россыпь ранних отражений с затуханием и мягкий хвост."""
    out = x.copy()
    for i in range(14):
        delay = 0.011 + 0.017 * i * size + rng.uniform(0, 0.006)
        shift = n_of(delay)
        if shift >= len(x):
            break
        out[shift:] += x[: len(x) - shift] * mix * (0.82 ** i) * (1 if i % 2 else -1)
    return out


def pad(x, seconds):
    return np.concatenate([x, np.zeros(n_of(seconds))])


def fit(x, n):
    return x[:n] if len(x) >= n else np.concatenate([x, np.zeros(n - len(x))])


def norm(x, peak=0.85):
    m = np.max(np.abs(x))
    return x if m < 1e-9 else x * (peak / m)


def soft(x, drive=1.5):
    return np.tanh(x * drive) / np.tanh(drive)


def fade(x, inn=0.002, out=0.01):
    x = x.copy()
    a, b = n_of(inn), n_of(out)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def write_wav(path, x):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = (np.clip(x, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def note(name):
    """'A3' → частота."""
    names = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}
    pitch, octave = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((names[pitch] + 12 * (octave - 4)) / 12)


# ---------------------------------------------------------------- эффекты


def rewind_sound():
    """Перемотка кассеты: щелчок клавиши, мотор набирает обороты, плёнка «тараторит» обрывками звука,
    в конце мягкий стоп. Всё ниже 3 кГц — без писка."""
    n = n_of(1.0)
    k = np.linspace(0.0, 1.0, n)
    clunk = np.zeros(n)
    m = n_of(0.09)
    clunk[:m] = osc("sine", sweep(140, 60, m), m) * decay(m, 0.07) + lowpass(noise(m), 1800) * decay(m, 0.015) * 0.8
    motor = lowpass(osc("saw", 160 + 320 * k**0.6, n) + osc("square", 80 + 160 * k**0.6, n) * 0.4, 900) * 0.22
    babble = np.zeros(n)
    pos = n_of(0.05)
    while pos < n - n_of(0.05):
        grain = n_of(rng.uniform(0.018, 0.035))
        f = rng.uniform(380, 1100) * (1.0 + 0.6 * pos / n)  # обрывки звука ускоряются вместе с плёнкой
        g = osc("tri", sweep(f, f * rng.uniform(0.7, 1.4), grain), grain) * np.hanning(grain)
        babble[pos : pos + grain] += g * rng.uniform(0.3, 0.6)
        pos += grain + n_of(rng.uniform(0.0, 0.01))
    babble = lowpass2(babble, 2600) * 0.9
    hiss = lowpass(highpass(noise(n), 600), 2800) * 0.08
    body = (motor + babble + hiss) * adsr(n, 0.06, 0.1, 0.9, 0.18)
    stop = np.zeros(n)
    m = n_of(0.05)
    stop[-m:] = lowpass(noise(m), 1500) * decay(m, 0.02) * 0.5
    return fade(soft(clunk + body + stop, 1.3))


def sfx():
    s = {}
    n = n_of(0.03)
    s["click"] = fade(osc("sine", 1800, n) * decay(n, 0.02) + noise(n) * decay(n, 0.004) * 0.3)

    n = n_of(0.2)
    gate = (np.floor(np.arange(n) / n_of(1 / 30)) % 2 == 0).astype(float)
    s["switch"] = fade(crush(noise(n) * gate * 0.7 + osc("square", 120, n) * 0.3, 4, 4) * decay(n, 0.2))

    n = n_of(0.6)
    clack = np.zeros(n)
    clack[: n_of(0.015)] = noise(n_of(0.015))
    rise = osc("sine", sweep(180, 620, n), n) * adsr(n, 0.05, 0.2, 0.5, 0.25) * 0.6
    s["start"] = fade(room(clack * 0.8 + rise + lowpass(noise(n), 1200) * decay(n, 0.3) * 0.2))

    n = n_of(0.2)
    whoosh = lowpass2(noise(n), sweep(3500, 700, n)) * np.sin(np.linspace(0, np.pi, n)) * 1.6
    blip = osc("square", 900, n) * decay(n, 0.03) * 0.25
    s["shot_cassette"] = fade(whoosh + blip)

    n = n_of(0.26)
    s["shot_bat"] = fade(lowpass2(noise(n), sweep(1600, 350, n)) * np.sin(np.linspace(0, np.pi, n)) ** 0.7 * 2.0)

    n = n_of(0.16)
    s["shot_remote"] = fade(crush(osc("square", sweep(1500, 260, n), n), 5, 2) * decay(n, 0.14) * 0.6)

    n = n_of(0.32)
    click = np.zeros(n)
    click[: n_of(0.008)] = noise(n_of(0.008))
    whine = osc("sine", sweep(2800, 6200, n), n) * adsr(n, 0.002, 0.06, 0.0, 0.01) * 0.25
    burst = highpass(noise(n), 2500) * decay(n, 0.25) * 0.8
    s["shot_flash"] = fade(click + whine + burst)

    n = n_of(0.35)
    hum = lowpass(osc("saw", 118, n) + osc("saw", 121, n), 500) * adsr(n, 0.04, 0.05, 0.8, 0.15) * 0.5
    sw = np.zeros(n)
    sw[: n_of(0.006)] = noise(n_of(0.006))
    s["shot_flashlight"] = fade(hum + sw * 0.6)

    n = n_of(0.14)
    thump = osc("sine", sweep(220, 55, n), n) * decay(n, 0.12)
    s["shot_popgun"] = fade(thump + noise(n) * decay(n, 0.01) * 0.5)

    n = n_of(0.12)
    tick = np.zeros(n)
    for start in (0.0, 0.045):
        a = n_of(start)
        tick[a : a + n_of(0.006)] += noise(n_of(0.006))
    paper = highpass(noise(n), 3000) * decay(n, 0.05) * 0.3
    s["shot_pricetags"] = fade(tick + paper)

    n = n_of(0.08)
    s["hit"] = fade(lowpass(noise(n), 2600) * decay(n, 0.04) + osc("sine", sweep(180, 90, n), n) * decay(n, 0.06) * 0.6)

    n = n_of(0.32)
    zap = crush(osc("square", sweep(620, 70, n), n), 4, 3) * decay(n, 0.25) * 0.5
    s["enemy_die"] = fade(zap + crush(noise(n), 4, 4) * decay(n, 0.12) * 0.5)

    n = n_of(0.8)
    body = lowpass2(noise(n), sweep(4500, 250, n)) * decay(n, 0.6) * 1.6
    sub = osc("sine", sweep(80, 32, n), n) * decay(n, 0.7)
    crackle = (rng.uniform(0, 1, n) > 0.995) * noise(n) * decay(n, 0.5)
    s["explosion"] = fade(soft(body + sub + crackle * 0.8, 1.8))

    n = n_of(0.07)
    s["pickup"] = fade(osc("tri", 1320, n) * decay(n, 0.05) + osc("sine", 2640, n) * decay(n, 0.02) * 0.3)

    n = n_of(0.7)
    sparkle = np.zeros(n)
    for i, f in enumerate(("E6", "B6", "E7")):
        a = n_of(0.06 * i)
        m = n - a
        sparkle[a:] += osc("tri", note(f), m) * decay(m, 0.25) * 0.5
    s["token"] = fade(echo(sparkle, 0.11, 0.45, 4, 0.5))

    n = n_of(0.9)
    arp = np.zeros(n)
    for i, f in enumerate(("C5", "E5", "G5", "C6")):
        a = n_of(0.07 * i)
        m = n - a
        arp[a:] += lowpass(osc("square", note(f), m), 3500) * decay(m, 0.3) * 0.35
    s["level_up"] = fade(echo(arp, 0.13, 0.4, 4, 0.4))

    n = n_of(0.09)
    s["card"] = fade(highpass(noise(n), 1800) * np.sin(np.linspace(0, np.pi, n)) * 0.7)

    n = n_of(0.35)
    chord = sum(osc("tri", note(f), n) for f in ("G5", "D6")) * decay(n, 0.25) * 0.4
    s["pick"] = fade(room(chord))

    n = n_of(0.7)
    s["focus_on"] = fade(lowpass(osc("saw", sweep(520, 90, n), n), sweep(3000, 400, n)) * adsr(n, 0.01, 0.1, 0.7, 0.2) * 0.6)
    n = n_of(0.5)
    s["focus_off"] = fade(lowpass(osc("saw", sweep(90, 520, n), n), sweep(400, 3000, n)) * adsr(n, 0.01, 0.1, 0.7, 0.15) * 0.5)

    n = n_of(1.3)
    speed = np.exp(-3.2 * np.linspace(0, 1, n))  # плёнку заело: всё тянется вниз
    tape = sum(osc("saw", note(f) * speed, n) for f in ("A3", "C4", "E4"))
    s["death"] = fade(soft(lowpass(tape, 900 * speed + 120) * adsr(n, 0.005, 0.1, 0.8, 0.3) * 0.5 + crush(noise(n), 3, 6) * decay(n, 0.4) * 0.15))

    n = n_of(0.9)
    clicks = (rng.uniform(0, 1, n) > 0.985) * noise(n) * 1.5
    hiss = lowpass(noise(n), 2200) * 0.35
    s["burn"] = fade((clicks + hiss) * np.sin(np.linspace(0, np.pi, n)) ** 0.6)

    s["rewind"] = rewind_sound()

    n = n_of(0.62)
    two = np.where((np.arange(n) // n_of(0.1)) % 2 == 0, 660.0, 880.0)
    s["wave"] = fade(lowpass(osc("square", two, n), 1800) * adsr(n, 0.005, 0.05, 0.6, 0.12) * 0.5)

    n = n_of(1.8)
    drone = osc("saw", 55, n) + osc("saw", 55.6, n) + osc("saw", 82.4, n) * 0.6
    s["boss"] = fade(soft(lowpass(drone, sweep(150, 1400, n)) * adsr(n, 0.25, 0.3, 0.8, 0.6), 2.2) * 0.8)

    n = n_of(0.45)
    ping = sum(osc("sine", 760 * r, n) * decay(n, 0.4 / r) / r for r in (1.0, 2.76, 5.4))
    s["armor"] = fade(ping * 0.6)

    n = n_of(0.35)
    snap = np.zeros(n)
    snap[: n_of(0.005)] = noise(n_of(0.005)) * 1.5
    s["clap"] = fade(room(snap + osc("sine", 1250, n) * decay(n, 0.03) * 0.6, 0.8, 0.35))

    n = n_of(0.6)
    s["stamp"] = fade(soft(osc("sine", sweep(110, 42, n), n) * decay(n, 0.45) + lowpass(noise(n), 600) * decay(n, 0.2), 1.6))

    # Заставка: шум нарастает и обрывается аккордом с эхом — логотип ECHO собрался.
    n = n_of(2.4)
    riser_n = n_of(0.45)
    riser = lowpass(noise(riser_n), sweep(300, 6000, riser_n)) * np.linspace(0, 1, riser_n) ** 2 * 0.6
    stab = np.zeros(n)
    m = n - riser_n
    for f in ("A3", "E4", "G4", "B4", "C5"):
        tone = osc("saw", note(f), m) + osc("saw", note(f) * 1.005, m)
        stab[riser_n:] += lowpass(tone, 600 + 3200 * decay(m, 0.6)) * decay(m, 1.4) * 0.16
    stab[riser_n:] += osc("sine", sweep(110, 40, m), m) * decay(m, 0.5) * 0.7
    s["intro"] = fade(soft(echo(np.concatenate([riser, np.zeros(m)]) + stab, 0.24, 0.4, 4, 0.45), 1.3))

    # Проектор для стартовой проекционной: гул мотора и щелчки плёнки 24 кадра в секунду, ровно 2 с — петля.
    n = n_of(2.0)
    motor = lowpass(osc("saw", 50, n) + osc("saw", 100, n) * 0.4, 380) * 0.35
    gate = np.zeros(n)
    for k in range(48):
        a = n_of(k / 24.0)
        gate[a : a + n_of(0.004)] = 1.0
    clacks = lowpass(noise(n) * gate, 3000) * 0.9
    s["projector"] = motor + clacks + lowpass(noise(n), 900) * 0.04

    # Ножницы режут плёнку: короткий скрежет лезвий, звонкий щелчок смыкания и глухой рывок ленты.
    # Свой генератор шума и эхо без случайности: общий rng не сдвигается, музыка остаётся прежней.
    cut_rng = np.random.default_rng(2207)
    n = n_of(0.45)
    slide_n = n_of(0.09)
    snip = np.zeros(n)
    snip[:slide_n] = highpass(cut_rng.uniform(-1, 1, slide_n), 2500) * np.linspace(0.2, 1.0, slide_n) * 0.5
    m = n - slide_n
    snip[slide_n : slide_n + n_of(0.004)] += cut_rng.uniform(-1, 1, n_of(0.004)) * 1.6
    ring = osc("sine", 3150, m) + osc("sine", 4870, m) * 0.6 + osc("sine", 2210, m) * 0.4
    snip[slide_n:] += ring * decay(m, 0.12) * 0.35 + osc("sine", sweep(160, 60, m), m) * decay(m, 0.1) * 0.5
    s["snip"] = fade(echo(snip, 0.045, 0.3, 3, 0.25))

    # Атаки новых врагов (kind 7–14): свой генератор, чтобы не сдвигать общий rng и сохранить прежнюю музыку.
    atk_rng = np.random.default_rng(2026)

    n = n_of(0.24)
    whoosh = lowpass(atk_rng.uniform(-1.0, 1.0, n), sweep(2400, 650, n)) * np.sin(np.linspace(0, np.pi, n)) * 0.7
    whistle = osc("sine", sweep(1650, 520, n), n) * adsr(n, 0.02, 0.06, 0.55, 0.1) * 0.45
    s["grenade_throw"] = fade(whoosh + whistle)

    n = n_of(0.38)
    boom_body = lowpass(lowpass(atk_rng.uniform(-1.0, 1.0, n), sweep(1600, 140, n)), 1100) * decay(n, 0.24) * 1.4
    boom_sub = osc("sine", sweep(105, 38, n), n) * decay(n, 0.28)
    s["grenade_boom"] = fade(soft(boom_body + boom_sub, 1.5))

    n = n_of(0.55)
    aim_tone = osc("sine", sweep(1400, 3200, n), n) + osc("tri", sweep(2800, 4800, n), n) * 0.25
    s["gun_aim"] = fade(highpass(aim_tone, 900) * np.linspace(0.08, 1.0, n) ** 1.4 * 0.55, 0.01, 0.03)

    n = n_of(0.22)
    snap = np.zeros(n)
    snap_n = n_of(0.012)
    snap[:snap_n] = highpass(atk_rng.uniform(-1.0, 1.0, snap_n), 1200) * 1.6
    punch = osc("sine", sweep(260, 65, n), n) * decay(n, 0.07) * 0.9
    tail = lowpass(highpass(atk_rng.uniform(-1.0, 1.0, n), 500), 3400) * decay(n, 0.09) * 0.8
    s["gun_shot"] = fade(soft(echo(snap + punch + tail, 0.035, 0.2, 2, 0.2), 1.6))

    n = n_of(0.24)
    beeps = np.zeros(n)
    b_len = n_of(0.065)
    for start, freq in ((0.0, 1320), (0.11, 1760)):
        a = n_of(start)
        beeps[a : a + b_len] += lowpass(osc("square", freq, b_len), 3400) * decay(b_len, 0.05) * 0.6
    s["scan_mark"] = fade(echo(beeps, 0.045, 0.25, 2, 0.2))

    n = n_of(0.32)
    zap = lowpass(osc("saw", sweep(2200, 180, n), n), sweep(5000, 600, n)) * decay(n, 0.18) * 0.7
    crack = highpass(atk_rng.uniform(-1.0, 1.0, n), 1600) * decay(n, 0.08) * 0.8
    thud = osc("sine", sweep(140, 45, n), n) * decay(n, 0.16) * 0.8
    s["scan_strike"] = fade(soft(zap + crack + thud, 1.5))

    n = n_of(0.18)
    rush = lowpass(atk_rng.uniform(-1.0, 1.0, n), sweep(700, 2600, n)) * np.sin(np.linspace(0, np.pi, n)) * 1.1
    growl = lowpass(osc("saw", sweep(110, 220, n), n), 900) * adsr(n, 0.01, 0.05, 0.5, 0.06) * 0.45
    s["dash"] = fade(soft(rush + growl, 1.3))

    n = n_of(0.20)
    glitch_buf = np.zeros(n)
    step_n = n_of(0.025)
    for pos in range(0, n, step_n):
        m_step = min(step_n, n - pos)
        f = atk_rng.uniform(280, 2600)
        glitch_buf[pos : pos + m_step] = osc("square", f, m_step) * 0.5 + atk_rng.uniform(-1.0, 1.0, m_step) * 0.35
    s["glitch"] = fade(crush(glitch_buf, 4, 4) * decay(n, 0.16))

    n = n_of(0.36)
    call = np.zeros(n)
    for i, freq in enumerate((520, 780, 1040)):
        a = n_of(0.075 * i)
        m_call = n - a
        call[a:] += osc("square", freq, m_call) * decay(m_call, 0.12) * 0.35
    s["drone_call"] = fade(lowpass(crush(echo(call, 0.06, 0.35, 3, 0.3), 5, 2), 3800))

    for name, x in s.items():
        peak = 0.6 if name == "projector" else 0.85
        write_wav(os.path.join(SFX_DIR, name + ".wav"), norm(x, peak))
    print("sfx:", len(s))


# ---------------------------------------------------------------- музыка


def kick(n):
    return osc("sine", sweep(150, 42, n_of(0.25)), n_of(0.25)) * decay(n_of(0.25), 0.22)


def snare():
    n = n_of(0.22)
    return highpass(noise(n), 900) * decay(n, 0.15) * 0.8 + osc("sine", 200, n) * decay(n, 0.06) * 0.5


def hat(open_hat=False):
    n = n_of(0.18 if open_hat else 0.045)
    return highpass(noise(n), 6000) * decay(n, 0.15 if open_hat else 0.03) * 0.5


def place(track, sound, at, gain=1.0):
    a = n_of(at)
    end = min(len(track), a + len(sound))
    if a < len(track):
        track[a:end] += sound[: end - a] * gain


def loop_fold(x, length):
    """Хвост после конца петли переносится в её начало: стык не слышен."""
    out = x[:length].copy()
    tail = x[length:]
    out[: len(tail)] += tail[: length]
    return out


def song(bpm, bars, chords, arp_pattern, style):
    beat = 60.0 / bpm
    bar = beat * 4
    length = n_of(bar * bars)
    total = length + n_of(bar * 2)  # место под хвосты
    drums = np.zeros(total)
    bass = np.zeros(total)
    arp = np.zeros(total)
    pads = np.zeros(total)
    k = kick(0)
    sn = snare()
    for b in range(bars):
        root, tones = chords[b % len(chords)]
        t0 = b * bar
        section = b / bars
        for q in range(4):
            if style == "menu":
                if q in (0, 2):
                    place(drums, k, t0 + q * beat, 0.55)
                if q in (1, 3) and section >= 0.25:
                    place(drums, sn, t0 + q * beat, 0.25)
            else:
                place(drums, k, t0 + q * beat, 0.9)
                if q in (1, 3):
                    place(drums, sn, t0 + q * beat, 0.7)
            for e in range(2 if style == "menu" else 4):
                step = beat / (2 if style == "menu" else 4)
                place(drums, hat(open_hat=(e == 2 and style != "menu")), t0 + q * beat + e * step, 0.35)
        # Бас: восьмые с «щипком» фильтра (бой) или длинные ноты (меню).
        if style == "menu":
            n = n_of(bar)
            tone = osc("saw", note(root), n) + osc("saw", note(root) * 1.004, n)
            place(bass, lowpass(tone, 420) * adsr(n, 0.02, 0.3, 0.7, 0.3) * 0.5, t0)
        else:
            for e in range(8):
                n = n_of(beat / 2)
                f = note(root) * (2 if e % 4 == 3 else 1)
                tone = osc("saw", f, n) + osc("square", f * 0.5, n) * 0.5
                place(bass, lowpass(tone, 300 + 1400 * decay(n, 0.12)) * adsr(n, 0.003, 0.08, 0.5, 0.03) * 0.55, t0 + e * beat / 2)
        # Арпеджио по тонам аккорда.
        if section >= (0.25 if style != "menu" else 0.0):
            steps = len(arp_pattern)
            step = bar / steps
            for i, idx in enumerate(arp_pattern):
                if idx is None:
                    continue
                f = note(tones[idx % len(tones)]) * (2 if idx >= len(tones) else 1)
                n = n_of(step * (1.6 if style == "menu" else 0.9))
                kind = "tri" if style == "menu" else "square"
                place(arp, lowpass(osc(kind, f, n), 2600) * decay(n, step * 2.5) * 0.3, t0 + i * step)
        # Пэд: аккорд из расстроенных пил, медленная атака.
        if style == "menu" or section >= 0.5:
            n = n_of(bar)
            chord = sum(osc("saw", note(f), n) + osc("saw", note(f) * 1.006, n) for f in tones)
            place(pads, lowpass(chord, 1100) * adsr(n, 0.4, 0.2, 0.8, 0.4) * 0.12, t0)
    arp = echo(arp, beat * 0.75, 0.45, 5, 0.55)
    pads = room(pads, 1.0, 0.3)
    mix = drums * (0.55 if style == "menu" else 0.75) + bass + arp + pads
    if style == "boss":
        mix = soft(mix, 1.6)
    hiss = lowpass(noise(total), 5000) * 0.006  # шум плёнки
    return norm(loop_fold(mix + hiss, length), 0.7)


def music():
    tracks = {
        "menu": song(
            88,
            16,
            [("A2", ["A3", "C4", "E4", "G4"]), ("F2", ["F3", "A3", "C4", "E4"]), ("C3", ["C4", "E4", "G4", "B4"]), ("G2", ["G3", "B3", "D4", "F#4"])],
            [0, 2, 1, 3, 2, 4, 3, 5],
            "menu",
        ),
        "battle": song(
            122,
            16,
            [("A1", ["A3", "C4", "E4"]), ("A1", ["A3", "C4", "E4"]), ("F1", ["F3", "A3", "C4"]), ("G1", ["G3", "B3", "D4"])],
            [0, 1, 2, 3, 2, 1, 0, 1, 2, 3, 4, 3, 2, 1, 2, 3],
            "battle",
        ),
        "boss": song(
            132,
            8,
            [("D1", ["D3", "F3", "A3"]), ("D#1", ["D#3", "G3", "A#3"]), ("D1", ["D3", "F3", "A3"]), ("C1", ["C3", "D#3", "G3"])],
            [0, None, 1, 2, 0, None, 3, 2, 0, 1, None, 2, 4, 3, 2, 1],
            "boss",
        ),
    }
    os.makedirs(MUSIC_DIR, exist_ok=True)
    for name, x in tracks.items():
        tmp = os.path.join(MUSIC_DIR, name + "_tmp.wav")
        write_wav(tmp, x)
        out = os.path.join(MUSIC_DIR, name + ".ogg")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "libvorbis", "-q:a", "3", out], check=True
        )
        os.remove(tmp)
        print("music:", name, round(len(x) / SR, 1), "s", os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    sfx()
    music()
