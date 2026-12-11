"""Бандит («Вестерн»): маленький злодей в большой одежде. Пончо — ковёр со стены, сзади волочится по песку; сомбреро съезжает на
глаза, лицо закрыто клетчатой салфеткой, на ней фломастером нарисованы усы. Скачет на лошадке из носка на палочке с колёсиком,
а револьвер стреляет пробкой на верёвочке.

build(f, p): H, C, D — таз, грудь, шея; feet — как у героев; S — палочка лошадки (z — вдоль неё к голове, x — вперёд), nod — кивок
лошадиной головы; gun — система револьвера (x — ствол, z — вверх), None — улетел; cork — на сколько вылетела пробка, м от дула;
sag — где провисла верёвка, dangle — пробка повисла (0–1); hat — куда съехала шляпа (вперёд, вбок, вверх); trail — куда отнесло подол (вперёд, вбок);
brow — насуплен (0–1), scared — испуг (0–1), look — взгляд, roll — поворот колёсика; hat_at — система шляпы,
когда она сама по себе; flare — насколько раздуло подол, sunk — ткань опала (0–1).
"""

import math

import bmesh
import mathutils
from foe_kit import FIST, blot, common, grime, limb_rows, oval, paw, rental_tag, shell
from guard import loop, on, rays, seat, shape
from hero_kit import CANVAS, COTTON, HAIR, PLAIN, RIB, RUBBER, SKIN, STEEL, V, bent, flat, place

THIGH, SHIN, UPPER, FORE = 0.270, 0.250, 0.245, 0.235
SHOULDER = V((0.020, 0.125, 0.060))
PAW = 1.18
STICK = 0.98  # длина палочки
SOLE = 0.120


def paints():
    return {
        **common(),
        "rug": flat("BaRug", "#86453c", COTTON), "rug_low": flat("BaRugLow", "#55283a", COTTON), "brick": flat("BaBrick", "#5a2a3e", COTTON), "bone": flat("BaBone", "#dfc494", COTTON), "ochre": flat("BaOchre", "#cf9140", COTTON),
        "straw": flat("BaStraw", "#d3ab68", CANVAS), "straw_low": flat("BaStrawLow", "#8f7450", CANVAS), "skin": flat("BaSkin", "#c97f58", SKIN), "napkin": flat("BaNapkin", "#e8d2ac", PLAIN), "check": flat("BaCheck", "#a8432f", PLAIN), "cross": flat("BaCross", "#7c2c2c", PLAIN), "ink": flat("ButThread", "#2a1030", PLAIN), "hair": flat("BaHair", "#3c2230", PLAIN),
        "sleeve": flat("BaSleeve", "#8d8a62", COTTON), "sleeve_low": flat("BaSleeveLow", "#626045", COTTON), "pants": flat("BaPants", "#5c3d48", CANVAS), "glove": flat("BaGlove", "#d8b88a", RUBBER), "cuff": flat("BaCuff", "#7a4632", RUBBER), "boot": flat("BaBoot", "#5a3336", RUBBER), "boot_low": flat("BaBootLow", "#3a2230", RUBBER), "sole": flat("BaSole", "#2a1c30", RUBBER), "steel": flat("BaSteel", "#b39a82", STEEL),
        "sock": flat("BaSock", "#c9ad8a", RIB), "sock_low": flat("BaSockLow", "#8c6a54", RIB), "mane": flat("BaMane", "#5c2c30", HAIR), "wood": flat("BaWood", "#b5803f", RUBBER), "wheel": flat("BaWheel", "#93403a", RUBBER), "gun": flat("BaGun", "#94785e", RUBBER), "gun_low": flat("BaGunLow", "#5e4648", RUBBER), "grip": flat("BaGrip", "#7a4630", RUBBER), "cork": flat("BaCork", "#dcaa62", CANVAS), "string": flat("BaString", "#ecd8b2", PLAIN), "dirt": flat("BaDirt", "#a5714e", COTTON),
    }


def poncho_rows(H, C, trail=(0.0, 0.0), flare=0.0, sunk=0.0):
    """Ковёр: 0 — подол, 5 — ворот. Спереди подол приподнят лошадкой, сзади тянется по песку."""
    fore, aside = trail
    rows = (
        (H @ place((-0.075 + fore, aside, -0.370), pitch=-0.36), 0.0, 0.0, 0.420 + flare, 0.440 + flare), (H @ place((-0.040 + fore * 0.6, aside * 0.6, -0.200), pitch=-0.24), 0.0, 0.0, 0.372 + flare * 0.7, 0.412 + flare * 0.7), (H @ place((-0.005 + fore * 0.2, aside * 0.2, 0.000), pitch=-0.10), 0.0, 0.0, 0.306, 0.362),
        (C, 0.010, -0.040, 0.248, 0.318), (C, 0.004, 0.090, 0.196, 0.270), (C, 0.000, 0.185, 0.118, 0.158), (C, 0.004, 0.225, 0.092, 0.104),
    )
    # sunk — лежит ничком: ткань опала на спину, а не стоит колоколом.
    return tuple((fr, x + 0.185 * sunk * k, z, rx * (1 - 0.46 * sunk * k), ry * (1 + 0.06 * sunk * k)) for (fr, x, z, rx, ry), k in zip(rows, (1.0, 0.9, 0.6, 0.3, 0.0, 0.0, 0.0)))


def folds(t, a):
    k = max(0.0, 1.0 - t / 3.2)
    return k * (0.020 * math.sin(a * 7 + 0.6) + 0.010 * math.sin(a * 13 + 1.1))


def poncho(f, m, rows):
    """Настенный ковёр: кайма, медальоны спереди и сзади, бахрома."""
    lay = lambda t, a, grow: on(rows, t, a, grow + folds(t, a))  # noqa: E731
    shell(f, rows, 0.0, 5.7, 0.0, m["rug"], steps=48, sides=120, ripple=folds, line=0.017)
    shell(f, rows, 0.10, 0.62, 0.005, m["brick"], steps=5, sides=120, ripple=folds, line=0, caps=False)
    for t0, t1 in ((0.06, 0.14), (0.60, 0.68), (0.98, 1.05)):
        shell(f, rows, t0, t1, 0.008, m["bone"], steps=2, sides=120, ripple=folds, line=0, caps=False)
    for k in range(22):  # зубчики каймы
        a = math.tau * (k + 0.5) / 22
        flat_on(f, lay, [(0.20, a - 0.095), (0.20, a + 0.095), (0.52, a)], m["ochre"], 0.010)
        flat_on(f, lay, [(0.72, a + 0.143 - 0.055), (0.83, a + 0.143), (0.94, a + 0.143 + 0.0), (0.83, a + 0.143 + 0.075), (0.72, a + 0.143 + 0.055)], m["ochre"], 0.009)
    for middle, high in ((0.0, 2.35), (math.pi, 2.35)):
        for tall, wide, tint, grow in ((1.12, 0.78, "bone", 0.009), (1.00, 0.70, "brick", 0.012), (0.72, 0.50, "ochre", 0.015), (0.58, 0.40, "rug_low", 0.018), (0.26, 0.17, "bone", 0.021)):
            steps = []
            for q in range(4):  # ступенчатый ромб, как на коврах
                for s in range(3):
                    u, v = 1 - s / 3, s / 3
                    t, a = ((u, v), (-v, u), (-u, -v), (v, -u))[q]
                    steps.append((high + tall * t, middle + wide * a))
                    t, a = ((u, v + 1 / 3), (-v - 1 / 3, u), (-u, -v - 1 / 3), (v + 1 / 3, -u))[q]
                    steps.append((high + tall * t, middle + wide * a))
            flat_on(f, lay, steps, m[tint], grow)
        for s in (1, -1):
            for t, k in ((3.75, 0.8), (1.62, 1.0)):
                flat_on(f, lay, [(t + 0.26 * k, middle + s * 0.98), (t, middle + s * (0.98 + 0.20 * k)), (t - 0.26 * k, middle + s * 0.98), (t, middle + s * (0.98 - 0.20 * k))], m["ochre"], 0.010)
                flat_on(f, lay, [(t + 0.12 * k, middle + s * 0.98), (t, middle + s * (0.98 + 0.09 * k)), (t - 0.12 * k, middle + s * 0.98), (t, middle + s * (0.98 - 0.09 * k))], m["brick"], 0.013)
    for k in range(46):  # бахрома
        a = math.tau * k / 46
        root, away = lay(0.03, a, 0.002), seat(rows, 0.3, a).to_3x3() @ V((0.25, 0, -1))
        f.tube([root, root + away * 0.030, root + away * 0.066 + V((0.006 * math.sin(k * 2.3), 0.006 * math.cos(k * 1.9), 0))], (0.0115, 0.0130, 0.0060), m["bone"], line=0.007, sides=8, per=3)
    grime(f, lambda a, u: lay(u, a, 0.024) if math.cos(a) < 0.5 else lay(u * 0.1, a, 0.0), 0.50, m["dirt"], seed=2.2)
    shell(f, rows, 5.45, 5.95, 0.014, m["bone"], steps=3, line=0.012)


def flat_on(f, lay, points, material, grow):
    """Плоская фигура на ковре: идёт по его складкам."""
    bm = bmesh.new()
    t, a = (sum(q[n] for q in points) / len(points) for n in (0, 1))
    middle = bm.verts.new(lay(t, a, grow + 0.001))
    fine = []
    for (t0, a0), (t1, a1) in zip(points, points[1:] + points[:1]):
        fine += [(t0 + (t1 - t0) * k / 4, a0 + (a1 - a0) * k / 4) for k in range(4)]
    rings = [[bm.verts.new(lay(t + (x - t) * k, a + (y - a) * k, grow)) for x, y in fine] for k in (0.33, 0.66, 1.0)]
    for k in range(len(fine)):
        n = (k + 1) % len(fine)
        bm.faces.new((middle, rings[0][k], rings[0][n]))
        for near, far in zip(rings, rings[1:]):
            bm.faces.new((near[k], far[k], far[n], near[n]))
    f.mesh(bm, material, 0)


def boot(f, m, ankle, pitch, yaw, leg):
    """Сапог на три размера больше, на пятке шпора."""
    a = place(ankle, pitch=pitch, yaw=yaw)
    f.tube([ankle + leg * 0.170, ankle + leg * 0.08, ankle - leg * 0.01], (0.096, 0.080, 0.076), m["boot"], caps=False)
    f.tube([ankle + leg * 0.150, ankle + leg * 0.180], (0.104, 0.106), m["boot_low"], line=0.012)
    f.tube([a @ V((-0.036, 0, -0.036)), a @ V((0.070, 0, -0.034)), a @ V((0.190, 0, -0.040)), a @ V((0.235, 0, -0.020))], (0.070, 0.078, 0.066, 0.026), m["boot"], squash=0.86)
    f.outsole(a @ place((0.090, 0, 0)), [(-0.118, 0.0), (-0.114, 0.006), (-0.086, 0.006), (-0.082, 0.0)], m["sole"], length=0.190, width=0.080, line=0.012)
    f.tube([a @ V((0.030, -0.076, -0.010)), a @ V((-0.030, -0.062, -0.012)), a @ V((-0.075, 0, -0.012)), a @ V((-0.030, 0.062, -0.012)), a @ V((0.030, 0.076, -0.010))], (0.012,) * 5, m["steel"], line=0.008, sides=10)
    f.tube([a @ V((-0.070, 0, -0.012)), a @ V((-0.130, 0, -0.002))], (0.011, 0.010), m["steel"], line=0.008, sides=10)
    shape(f, a @ place((-0.146, 0, 0.000), yaw=math.pi / 2), rays(7, 0.046, 0.022), 0.012, m["steel"], line=0.008)


def legs(f, m, H, p):
    for side, foot, pitch, yaw in p["feet"]:
        hip = H @ V((0.0, side * 0.090, -0.040))
        knee, ankle = bent(hip, foot, THIGH, SHIN, H.to_3x3() @ V((1, side * 0.5, 0.0)))
        leg = (knee - ankle).normalized()
        f.tube([hip, hip.lerp(knee, 0.5), knee, knee.lerp(ankle, 0.5), ankle + leg * 0.09], (0.096, 0.088, 0.078, 0.076, 0.066), m["pants"], per=6, up=H.to_3x3() @ V((0, 1, 0)))
        boot(f, m, ankle, pitch, yaw, leg)


def horse(f, m, S, p):
    """Лошадка: набитый носок с глазами-пуговицами, грива из ниток, внизу палочки колёсико."""
    turn = S.to_3x3()
    f.tube([S @ V((0, 0, 0.0)), S @ V((0, 0, STICK))], (0.0225, 0.0225), m["wood"], line=0.012, sides=16)
    W = S @ place((0, 0, -0.012), yaw=math.pi / 2)
    f.disc(W, (0, 0, 0), 0.062, 0.034, m["wheel"], line=0.012, sides=30)
    for s in (1, -1):
        f.disc(W, (s * 0.018, 0, 0), 0.022, 0.012, m["bone"], line=0.006, sides=18)
        for k in range(4):
            a = math.tau * k / 4 + p.get("roll", 0.0)
            f.ball(W, (s * 0.018, math.cos(a) * 0.041, math.sin(a) * 0.041), (0.004, 0.009, 0.009), m["bone"], line=0, detail=10)
    N = S @ place((0, 0, STICK - 0.10), pitch=p.get("nod", 0.0) - 0.78)
    up = N.to_3x3() @ V((0, 1, 0))
    f.tube([N @ V(q) for q in ((-0.010, 0, -0.075), (-0.012, 0, 0.040), (0.004, 0, 0.150), (0.060, 0, 0.225))], (0.066, 0.078, 0.078, 0.084), m["sock"], line=0.015, sides=28, up=up)
    f.tube([N @ V(q) for q in ((0.020, 0, 0.215), (0.110, 0, 0.210), (0.190, 0, 0.165), (0.235, 0, 0.138))], (0.080, 0.078, 0.066, 0.056), m["sock"], line=0.015, sides=28, up=up)
    f.tube([N @ V(q) for q in ((0.190, 0, 0.165), (0.238, 0, 0.136), (0.258, 0, 0.124))], (0.0675, 0.0610, 0.046), m["sock_low"], line=0.012, sides=28, up=up)  # пятка носка
    for z in (-0.055, -0.020):
        f.tube([N @ V((-0.011, 0, z)), N @ V((-0.011, 0, z + 0.017))], (0.0745, 0.0755), m["brick"], line=0, sides=28, caps=False)
    f.tube([N @ V((-0.011, 0, -0.082)), N @ V((-0.011, 0, -0.066))], (0.078, 0.078), m["wood"], line=0.010, sides=24)  # верёвка
    for s in (1, -1):
        eye = N @ V((0.092, s * 0.070, 0.243))
        f.disc(place(eye, yaw=math.atan2((turn @ V((0, s, 0))).y, (turn @ V((0, s, 0))).x)), (0, 0, 0), 0.027 if s < 0 else 0.022, 0.012, m["bone" if s < 0 else "ochre"], line=0.009, sides=22)  # пуговицы разные
        f.ball(place(eye), (turn @ V((0.0, s * 0.010, 0.0))), (0.009, 0.009, 0.009), m["ink"], line=0, detail=12)
        f.tube([N @ V((0.020, s * 0.045, 0.275)), N @ V((0.000, s * 0.070, 0.335)), N @ V((-0.006, s * 0.066, 0.385))], (0.026, 0.030, 0.004), m["sock_low"], squash=0.5, up=N.to_3x3() @ V((1, 0, 0)), line=0.011, sides=14)
        f.ball(N, (0.250, s * 0.026, 0.150), (0.008, 0.008, 0.010), m["ink"], line=0, detail=10)
        f.tube([N @ V((0.165, s * 0.078, 0.165)), N @ V((0.060, s * 0.094, 0.180)), N @ V((-0.080, s * 0.090, 0.060))], (0.008, 0.008, 0.008), m["cuff"], line=0.006, sides=8)  # уздечка
    f.tube([N @ V((0.166 + 0.030 * math.cos(q) * 0.3, 0.080 * math.cos(q), 0.172 + 0.076 * math.sin(q))) for q in [math.tau * k / 20 for k in range(21)]], (0.0085, 0.0085), m["cuff"], line=0.006, per=1, sides=8, caps=False)
    f.crease([N @ V((0.262, -0.040, 0.112)), N @ V((0.226, -0.062, 0.110)), N @ V((0.185, -0.068, 0.128))], 0.008)
    for k in range(9):  # грива
        t = k / 8
        root = N @ (V((0.070, 0, 0.285)).lerp(V((-0.085, 0, 0.000)), t) + V((-0.022 * math.sin(math.pi * t), 0, 0.020 * math.sin(math.pi * t))))
        for s in (1, -1):
            f.tube([root, root + N.to_3x3() @ V((-0.045, s * 0.026, 0.030)), root + N.to_3x3() @ V((-0.085, s * 0.040, -0.016 + 0.01 * (k % 2)))], (0.019, 0.021, 0.004), m["mane"], line=0.009, sides=10)


def revolver(f, m, L, cork, sag, dangle=0.0):
    """Игрушечный револьвер: из дула торчит пробка, она на верёвочке."""
    up = L.to_3x3() @ V((0, 0, 1))
    f.tube([L @ V((0.030, 0, 0.0)), L @ V((0.250, 0, 0.0))], (0.030, 0.027), m["gun"], line=0.013, sides=22)
    f.tube([L @ V((0.225, 0, 0.0)), L @ V((0.268, 0, 0.0))], (0.040, 0.043), m["gun_low"], line=0.012, sides=24, caps=False)  # раструб
    f.disc(L, (0.262, 0, 0), 0.038, 0.006, m["pit"], line=0, sides=24)
    f.tube([L @ V((-0.030, 0, -0.004)), L @ V((0.070, 0, -0.004))], (0.052, 0.052), m["gun_low"], line=0.013, sides=26)  # барабан
    for k in range(6):
        a = math.tau * k / 6
        f.tube([L @ V((-0.012, math.cos(a) * 0.050, math.sin(a) * 0.050 - 0.004)), L @ V((0.050, math.cos(a) * 0.050, math.sin(a) * 0.050 - 0.004))], (0.010, 0.010), m["gun"], line=0, sides=10)
    f.box(L, (0.010, 0, 0.046), (0.150, 0.026, 0.024), m["gun"], line=0.010, bevel=0.006)
    f.tube([L @ V((-0.055, 0, 0.040)), L @ V((-0.088, 0, 0.072))], (0.014, 0.010), m["gun"], line=0.009, sides=10)  # курок
    f.tube([L @ V((-0.045, 0, -0.005)), L @ V((-0.066, 0, -0.060)), L @ V((-0.092, 0, -0.130))], (0.034, 0.030, 0.037), m["grip"], squash=0.72, up=L.to_3x3() @ V((0, 1, 0)), line=0.012)
    f.tube([L @ V((0.045, 0, -0.050)), L @ V((0.030, 0, -0.088)), L @ V((-0.030, 0, -0.080))], (0.008,) * 3, m["gun"], line=0.007, sides=10)
    tip = L @ V((0.272 + cork, 0, 0.0)) - V((0, 0, 0.25 * cork * cork))
    way = (L.to_3x3() @ V((1, 0, 0)) - V((0, 0, 0.5 * cork))).normalized()
    if dangle:  # вылетела вся и повисла на верёвке
        tip = tip.lerp(L @ V((0.262, 0, 0)) + V(sag) * 1.6 - V((0, 0, 0.300)), dangle)
        way = way.lerp((V(sag) * 1.6 - V((0, 0, 0.300))).normalized(), dangle).normalized()
    f.tube([tip - way * 0.022, tip + way * 0.032], (0.027, 0.036), m["cork"], line=0.011, sides=20)
    root = L @ V((0.215, 0, -0.028))
    loose = max(0.02, 0.34 - cork) * (1 - 0.9 * dangle)
    f.tube([root, root.lerp(tip, 0.35) - up * loose * 0.42 + V(sag) * 0.5, root.lerp(tip, 0.7) - up * loose * 0.50 + V(sag), tip - way * 0.018], (0.0062,) * 4, m["string"], line=0.005, sides=8)
    rental_tag(f, m, L @ place((0.090, -0.050, -0.040), yaw=-1.4), 0.12, 0.95)


def arms(f, m, C, p):
    turn = C.to_3x3()
    natural = {}
    if p.get("gun"):
        L = p["gun"]
        spin = L.to_3x3()
        natural[-1] = {"spot": L @ V((-0.074, 0, -0.080)), "facing": spin @ V((0.80, 0.55, 0.10)), "up": spin @ V((0.25, 0, 1.0))}
    S = p["S"]
    pole = S.to_3x3()
    natural[1] = {"spot": S @ V((0, 0, STICK - 0.215)), "facing": pole @ V((0.55, -0.85, 0.0)), "up": pole @ V((0, 0, 1))}
    for side in (1, -1):
        doing = {**natural.get(side, {}), **(p.get("hands") or {}).get(side, {})}
        if "back" not in doing:
            doing["back"] = V(doing["facing"]).cross(V(doing["up"])) * (-1 if side > 0 else 1)
        facing, back = V(doing["facing"]).normalized(), V(doing["back"]).normalized()
        wrist_at = doing.get("at") or doing["spot"] - facing * 0.050 * PAW + back * 0.045 * PAW
        shoulder = C @ V((SHOULDER.x, side * SHOULDER.y, SHOULDER.z))
        elbow, wrist = bent(shoulder, wrist_at, UPPER, FORE, doing.get("pole") or turn @ V((-0.2, side * 0.9, -0.55)))
        way = (wrist - elbow).normalized()
        f.tube([shoulder, shoulder.lerp(elbow, 0.5), elbow, elbow.lerp(wrist, 0.5), wrist - way * 0.03], (0.074, 0.070, 0.064, 0.066, 0.058), m["sleeve"], per=7)
        rows = limb_rows([elbow, elbow.lerp(wrist, 0.5), wrist - way * 0.03], (0.064, 0.066, 0.058))
        for t in (1.0, 2.6, 4.2):
            shell(f, rows, t, t + 0.7, 0.003, m["sleeve_low"], steps=2, sides=36, line=0, caps=False)
        f.tube([wrist - way * 0.075, wrist - way * 0.010], (0.070, 0.056), m["cuff"], line=0.012)
        paw(f, wrist + way * 0.008, facing, back, m["glove"], PAW, side > 0, doing.get("fingers", FIST), doing.get("thumb", "wrap"), doing.get("spread", 0.0))


def head_rows(D):
    return tuple((D, x, z, rx, ry) for x, z, rx, ry in (
        (0.000, -0.050, 0.080, 0.088), (0.014, 0.010, 0.106, 0.112), (0.024, 0.080, 0.142, 0.144), (0.020, 0.160, 0.152, 0.152), (0.008, 0.235, 0.140, 0.142), (0.000, 0.295, 0.090, 0.094), (0.000, 0.316, 0.030, 0.032),
    ))


def head(f, m, D, p):
    rows = head_rows(D)
    turn = D.to_3x3()
    brow, scared, look = p.get("brow", 1.0), p.get("scared", 0.0), p.get("look", (0.0, 0.0))
    shell(f, rows, 0.0, 6.0, 0.0, m["skin"], steps=30, sides=72)
    shell(f, rows, 2.2, 5.4, 0.006, m["hair"], steps=12, sides=72, ripple=lambda t, a: -0.02 if abs((a + math.pi) % math.tau - math.pi) < 1.15 else 0.004 * math.sin(a * 21), line=0.010, caps=False)
    for s, big in ((1, 1.0), (-1, 1.14)):
        blot(f, rows, oval(3.02, s * 0.38, 0.42 * big, 0.235 * big), m["white"], 0.008, line=0.008)
        blot(f, rows, oval(2.98 + look[1] * 0.18, s * 0.33 + look[0] * 0.10, 0.19 - 0.07 * scared, 0.100 - 0.036 * scared), m["ink"], 0.013)
        blot(f, rows, oval(3.06 + look[1] * 0.18, s * 0.33 + look[0] * 0.10 - 0.03, 0.055, 0.030, count=12), m["white"], 0.016)
        inner, outer = 3.36 - 0.10 * brow + 0.24 * scared, 3.42 + 0.20 * brow - 0.16 * scared
        f.tube([on(rows, inner, s * 0.09, 0.018), on(rows, (inner + outer) / 2 + 0.05, s * 0.36, 0.026), on(rows, outer, s * 0.66, 0.018)], (0.015, 0.022, 0.008), m["hair"], line=0.009, sides=12)
    # Салфетка в клетку: завязана сзади, угол свисает на грудь.
    edge = lambda a: 2.60 + 0.10 * math.cos(a) ** 2  # noqa: E731
    bm = bmesh.new()
    rings = []
    for i in range(13):
        k = i / 12
        ring = []
        for n in range(72):
            a = math.tau * n / 72
            front = max(0.0, math.cos(a)) ** 1.6
            top = on(rows, edge(a) - 0.25 * (1 - max(0.0, math.cos(a))), a, 0.016)
            low = on(rows, 1.10, a, 0.030) + turn @ V((0.035 * front, 0, -0.150 * front))
            ring.append(bm.verts.new(top.lerp(low, k) + turn @ V((math.cos(a), math.sin(a), 0)) * 0.020 * math.sin(math.pi * k)))
        rings.append(ring)
    f.skin(bm, rings, False)
    f.mesh(bm, m["napkin"], 0.014)

    def spot(k, a, grow):
        front = max(0.0, math.cos(a)) ** 1.6
        top = on(rows, edge(a) - 0.25 * (1 - max(0.0, math.cos(a))), a, 0.016)
        low = on(rows, 1.10, a, 0.030) + turn @ V((0.035 * front, 0, -0.150 * front))
        return top.lerp(low, k) + turn @ V((math.cos(a), math.sin(a), 0)) * (0.020 * math.sin(math.pi * k) + grow)

    def cell(k0, k1, a0, a1, tint, grow):
        bm = bmesh.new()
        grid = [[bm.verts.new(spot(k0 + (k1 - k0) * i / 3, a0 + (a1 - a0) * n / 4, grow)) for n in range(5)] for i in range(4)]
        for near, far in zip(grid, grid[1:]):
            for n in range(4):
                bm.faces.new((near[n], far[n], far[n + 1], near[n + 1]))
        f.mesh(bm, m[tint], 0)

    for i in range(3):
        cell(0.06 + 0.33 * i, 0.21 + 0.33 * i, -math.pi, 0.0, "check", 0.0035)
        cell(0.06 + 0.33 * i, 0.21 + 0.33 * i, 0.0, math.pi, "check", 0.0035)
    for n in range(16):
        a = math.tau * n / 16
        for i in range(3):
            cell(0.21 + 0.33 * i - (0.21 if i == 0 else 0.0), min(1.0, 0.39 + 0.33 * i) if i else 0.06, a, a + math.tau / 32, "check", 0.0035)
            cell(0.06 + 0.33 * i, 0.21 + 0.33 * i, a, a + math.tau / 32, "cross", 0.0050)
        cell(0.21, 0.39, a, a + math.tau / 32, "check", 0.0035)
        cell(0.87, 1.0, a, a + math.tau / 32, "check", 0.0035)
    for s in (1, -1):  # усы фломастером
        f.tube([spot(0.36, s * 0.03, 0.012), spot(0.33, s * 0.26, 0.014), spot(0.42, s * 0.50, 0.014), spot(0.30, s * 0.72, 0.012), spot(0.20, s * 0.66, 0.012)], (0.016, 0.026, 0.019, 0.012, 0.004), m["ink"], line=0, squash=0.45, up=turn @ V((1, 0, 0)), sides=12)
        knot = on(rows, 2.0, math.pi, 0.040)
        f.tube([knot, knot + turn @ V((-0.050, s * 0.050, 0.010)), knot + turn @ V((-0.080, s * 0.095, -0.050))], (0.014, 0.024, 0.016), m["check"], squash=0.4, up=turn @ V((1, 0, 0.3)), line=0.010)
    f.ball(place(on(rows, 2.0, math.pi, 0.044)), (0, 0, 0), (0.024, 0.024, 0.022), m["check"], line=0.010, detail=18)
    sombrero(f, m, D, p)


def sombrero(f, m, D, p):
    """Сомбреро с чужой головы: тулья выше самого бандита, по полям бубенчики."""
    fore, aside, high = p.get("hat", (0.0, 0.0, 0.0))
    B = p.get("hat_at") or D @ place((-0.034, 0, 0.250 + high), pitch=fore - 0.36, roll=aside)

    def brim(u, a, grow=0.0):
        r = 0.150 + 0.315 * u
        z = 0.105 * u * u + 0.030 * u * math.cos(2 * a + math.pi) + grow
        return B @ V((math.cos(a) * r, math.sin(a) * r * 1.04, z))

    bm = bmesh.new()
    rings = [[bm.verts.new(brim(u, math.tau * k / 80, g)) for k in range(80)] for u, g in ((0.0, 0.010), (0.25, 0.010), (0.5, 0.010), (0.75, 0.010), (0.96, 0.010), (1.0, 0.0), (0.96, -0.012), (0.75, -0.012), (0.5, -0.012), (0.25, -0.012), (0.0, -0.012))]
    f.skin(bm, rings, False, flow=[(k * 0.05, 1.6) for k in range(len(rings))])
    f.mesh(bm, m["straw"], 0.017)
    for u, thick, tint in ((0.985, 0.0165, "brick"), (0.80, 0.009, "ochre"), (0.62, 0.009, "brick")):
        f.tube([brim(u, math.tau * k / 60, 0.012 if u < 0.9 else 0.0) for k in range(61)], (thick, thick), m[tint], line=0.009 if u > 0.9 else 0, per=1, sides=10, caps=False)
    crown = tuple((B, x, z, r, r * 1.02) for x, z, r in ((0.0, -0.010, 0.170), (0.0, 0.050, 0.166), (-0.004, 0.140, 0.140), (-0.010, 0.230, 0.106), (-0.014, 0.285, 0.074), (-0.014, 0.305, 0.030)))
    shell(f, crown, 0.0, 5.0, 0.0, m["straw"], steps=26, sides=60)
    shell(f, crown, 0.62, 1.55, 0.008, m["brick"], steps=4, sides=60, line=0.012)
    for k in range(10):
        a = math.tau * k / 10
        blot(f, crown, [(1.42, a), (1.08, a + 0.20), (0.74, a), (1.08, a - 0.20)], m["ochre"], 0.012)
    for k in range(18):
        a = math.tau * (k + 0.5) / 18
        q = brim(0.99, a)
        f.tube([q, q - V((0, 0, 0.026))], (0.005, 0.005), m["bone"], line=0.004, sides=6)
        f.ball(place(q - V((0, 0, 0.042))), (0, 0, 0), (0.0195, 0.0195, 0.0195), m["ochre" if k % 2 else "bone"], line=0.009, detail=14)
    f.tube([B @ V((0.166, -0.030, 0.150)), B @ V((0.172, 0.020, 0.108))], (0.012, 0.012), m["ink"], line=0, sides=8)  # прострелена и заштопана
    f.tube([B @ V((0.158, 0.026, 0.152)), B @ V((0.176, -0.034, 0.106))], (0.012, 0.012), m["ink"], line=0, sides=8)
    loop(f, B @ place((0, 0, 0.066), pitch=math.pi / 2), 0.0, 0.176, 0.006, m["bone"], line=0.005, turns=40)


def build(f, p):
    m = paints()
    H, C, D = p["H"], p["C"], p["D"]
    legs(f, m, H, p)
    horse(f, m, p["S"], p)
    poncho(f, m, poncho_rows(H, C, p.get("trail", (0.0, 0.0)), p.get("flare", 0.0), p.get("sunk", 0.0)))
    arms(f, m, C, p)
    if p.get("gun"):
        revolver(f, m, p["gun"], p.get("cork", 0.0), p.get("sag", (0.0, 0.0, 0.0)), p.get("dangle", 0.0))
    head(f, m, D, p)


def stick(tail, top):
    """Палочка от колёсика к голове лошадки."""
    z = (V(top) - V(tail)).normalized()
    y = z.cross(V((1, 0, 0))).normalized()
    return mathutils.Matrix((*zip(y.cross(z), y, z, V(tail)), (0, 0, 0, 1)))


def portrait():
    """Прискакал и целится пробкой."""
    H = place((-0.02, 0.0, 0.560), pitch=0.04, yaw=0.10)
    C = H @ place((0.000, 0, 0.270), pitch=0.08, yaw=-0.10)
    D = C @ place((0.020, 0, 0.245), pitch=-0.02, roll=0.08, yaw=-0.16)
    return {
        "H": H, "C": C, "D": D, "feet": [(1, V((0.13, 0.16, SOLE)), 0.0, 0.35), (-1, V((-0.14, -0.15, SOLE)), 0.0, -0.40)], "S": stick((-0.400, 0.040, 0.070), (0.500, 0.130, 0.560)),
        "gun": place((0.330, -0.300, 0.840), pitch=-0.06, yaw=0.10), "cork": 0.0, "look": (-0.1, 0.0),
    }


CAST = {"bandit": (build, portrait)}
