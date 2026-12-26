"""Спрайты канонических сущностей Закулисий — вид строго сверху, взгляд вправо (+X).

Холст 128x128 (RGBA). Движок вращает спрайт по направлению движения и
масштабирует до MonsterType.size_px. Спрайты *_glow — светящиеся детали
(глаза, ухмылка), они рисуются поверх темноты с аддитивным смешиванием.
Лицо у монстров повёрнуто в сторону движения: на виде сверху оно «лежит» на
передней половине головы.
"""
import numpy as np

from art_core import (N, X, Y, Canvas, capsule, circle, ellipse, limb, my,
                      noise, smooth_union, union)


def _both(points):
    """Точки и их зеркальное отражение (левая/правая сторона)."""
    return points, my(points)


# ==========================================================================
# БАКТЕРИЯ («Форма жизни») — тонкий силуэт на проволочных ломаных конечностях,
# круглая голова с полями, как у шляпы
# ==========================================================================
def paint_bacteria():
    c = Canvas()
    body, rim, wire = (11, 11, 13), (176, 168, 110), (214, 206, 150)
    torso = capsule(36, 66, 72, 62, 2.8, 2.0)
    neck = capsule(72, 62, 82, 58, 1.6, 1.4)
    loop = np.abs(ellipse(92, 55, 14, 9.5, 0.55)) - 1.5            # асимметричная голова-петля
    loop2 = np.abs(ellipse(97, 63, 6.5, 4.5, -0.45)) - 1.1
    bulb = circle(84, 53, 2.6)
    limbs = [
        limb([(70, 60), (76, 42), (70, 24), (86, 12), (76, 2)], 1.7, 0.6),        # рука вверх-в сторону
        limb([(66, 64), (60, 82), (74, 96), (66, 114), (86, 126)], 1.7, 0.6),     # рука вниз-в сторону
        limb([(44, 62), (30, 46), (12, 40), (8, 20), (22, 6)], 2.0, 0.6),         # нога вверх
        limb([(40, 66), (34, 84), (18, 92), (14, 110), (2, 118)], 1.9, 0.6),      # нога вниз
        limb([(70, 62), (92, 74), (106, 70), (122, 86)], 1.3, 0.5),               # лишняя рука вперёд
    ]
    c.shadow(union(torso, neck, loop, loop2, bulb, *limbs), strength=0.32)
    for l in limbs:
        c.layer(l, body, depth=2, ambient=0.45, spec=0.6, rim=rim, rim_k=1.0)
        c.flat(l + 0.9, wire, alpha=0.16, clip=l - 0.1)
    c.layer(torso, body, depth=2.8, ambient=0.42, spec=0.6, rim=rim, rim_k=0.9)
    for x in range(42, 70, 6):                                  # перекладины рёбер
        c.flat(capsule(x, 62, x, 69, 0.6), wire, alpha=0.4, clip=torso)
    c.layer(neck, body, depth=1.6, ambient=0.5)
    c.layer(bulb, body, depth=2.6, ambient=0.45, spec=0.8)
    for l in (loop, loop2):
        c.layer(l, body, depth=1.5, ambient=0.45, spec=0.7, rim=rim, rim_k=0.9)
    return c.result()


# ==========================================================================
# СМАЙЛЕР — огромное чёрное «облако»: белые глаза, красно-оранжевая ухмылка
# ==========================================================================
def _smiler_face():
    eyes = union(circle(70, 53, 5.2), circle(70, 75, 5.2))
    outer = ellipse(88, 64, 13, 21)
    grin = np.maximum(outer, -ellipse(83, 64, 13, 21))     # улыбка выпуклая вперёд
    return eyes, grin


def paint_smiler():
    c = Canvas()
    body, rim = (7, 7, 10), (70, 66, 80)
    cloud = circle(62, 64, 34) + 5.5 * noise(11, 11)
    wisp = circle(62, 64, 41) + 9.0 * noise(12, 14, smooth=4)
    puffs = union(circle(34, 40, 14), circle(32, 88, 15), circle(52, 24, 12), circle(52, 104, 12)) + 3 * noise(13, 8)
    c.layer(wisp, (6, 6, 9), depth=30, ambient=0.9, alpha=0.5)                      # дымные края
    c.layer(smooth_union(cloud, puffs, 8), body, depth=26, ambient=0.55, rim=rim, rim_k=0.35, grain=0.05, seed=1)
    c.layer(circle(66, 64, 22) + 2 * noise(14, 7), (14, 14, 18), depth=18, ambient=0.6, alpha=0.7)
    eyes, grin = _smiler_face()
    c.glow(eyes, (225, 232, 255), 0.5, 5.0)
    c.layer(eyes, (255, 255, 255), depth=4.4, ambient=0.9)
    c.glow(grin, (255, 110, 50), 0.4, 6.0)
    c.flat(grin, (226, 70, 38))
    for yy in np.arange(50, 79, 3.4):                        # зубы
        c.flat(capsule(80, yy, 99, yy, 1.4), (255, 226, 182), clip=grin)
    c.flat(np.abs(grin) - 1.0, (170, 40, 26), alpha=0.7)
    return c.result()


def paint_smiler_glow():
    c = Canvas()
    eyes, grin = _smiler_face()
    c.glow(union(eyes, grin), (255, 150, 90), 0.45, 8.0)
    c.flat(eyes, (255, 255, 255))
    c.flat(grin, (232, 84, 44))
    for yy in np.arange(50, 79, 3.6):
        c.flat(capsule(80, yy, 99, yy, 1.5), (255, 226, 182), clip=grin)
    return c.result()


# ==========================================================================
# СМЕРТОМОТЫЛЁК — кремовые крылья в тёмных пятнах, рыжий низ
# ==========================================================================
def paint_deathmoth():
    c = Canvas()
    cream, orange, spot, fur = (236, 230, 210), (196, 124, 72), (36, 32, 28), (150, 112, 84)
    rimc = (255, 248, 230)
    rng = np.random.default_rng(31)
    fz = 1.0 * noise(31, 6)
    wings = []
    for s in (1, -1):
        up = ellipse(60, 64 + s * 31, 34, 15, s * -0.5)
        lo = ellipse(42, 64 + s * 28, 22, 11, s * 0.5)
        wings.append((up, lo))
    allw = union(*[u for u, _ in wings], *[l for _, l in wings])
    thorax = ellipse(64, 64, 11, 9) + fz
    abdomen = ellipse(42, 64, 18, 7.5) + fz
    head = circle(80, 64, 7.5) + fz
    c.shadow(union(allw, thorax, abdomen, head), strength=0.35)
    for (up, lo), s in zip(wings, (1, -1)):
        c.layer(lo, orange, depth=9, ambient=0.55, rim=rimc, rim_k=0.35, grain=0.03, seed=40 + s)
        c.layer(up, cream, depth=11, ambient=0.55, rim=rimc, rim_k=0.4, grain=0.03, seed=42 + s)
        for _ in range(30):                                  # тёмные пятна
            sx, sy = rng.uniform(26, 90), 64 + s * rng.uniform(10, 50)
            c.flat(circle(sx, sy, rng.uniform(1.2, 3.0)), spot, alpha=0.9, clip=union(up, lo))
    c.layer(abdomen, fur, depth=6, ambient=0.5, rim=rimc, rim_k=0.5, grain=0.05, seed=44)
    c.layer(thorax, (214, 200, 176), depth=9, ambient=0.5, rim=rimc, rim_k=0.55, grain=0.05, seed=45)
    c.layer(head, (120, 92, 72), depth=7, ambient=0.5, rim=rimc, rim_k=0.5, grain=0.04, seed=46)
    for s in (1, -1):
        ant = limb([(84, 64 + s * 3), (98, 64 + s * 12), (114, 64 + s * 24)], 1.2, 0.5)
        c.layer(ant, (70, 56, 44), depth=1.2, ambient=0.6)
    return c.result()


# ==========================================================================
# РАССЕЧЁННЫЙ (Split-Face) — серый, мускулистый, тело и голова рассечены кровавой щелью
# ==========================================================================
def paint_split_face():
    c = Canvas()
    skin, vein, blood, rimc = (152, 152, 154), (126, 96, 98), (128, 22, 28), (230, 235, 245)
    shoulders = ellipse(52, 64, 15, 38)
    torso = ellipse(38, 64, 15, 18)
    head = ellipse(82, 64, 17, 11.5)
    body_all = smooth_union(shoulders, torso, 8)
    arms, hands, fingers = [], [], []
    for pts in _both([(50, 28), (72, 22), (94, 36)]):
        arms.append(limb(pts, 10.5, 5.5))
        hx, hy = pts[-1]
        s = 1 if hy > 64 else -1
        hands.append(ellipse(hx + 3, hy, 7, 5))
        for ang in (-0.5, -0.15, 0.2, 0.55):
            fingers.append(capsule(hx + 6, hy, hx + 6 + 13 * np.cos(ang), hy + s * 12 * np.sin(ang), 1.8, 0.7))
    cut = union(capsule(24, 64, 80, 64, 3.6, 3.0), capsule(80, 64, 100, 64, 3.0, 1.6))   # расщелина от головы по телу
    allb = union(shoulders, torso, head, *arms, *hands, *fingers)
    c.shadow(allb, strength=0.45)
    c.layer(body_all, skin, depth=18, ambient=0.5, rim=rimc, rim_k=0.3, grain=0.04, seed=4)
    c.flat(noise(41, 6) - 0.2, vein, alpha=0.4, clip=body_all)
    for a in arms:
        c.layer(a, skin, depth=8, ambient=0.5, rim=rimc, rim_k=0.3, grain=0.035, seed=5)
        c.flat(noise(43, 6) - 0.2, vein, alpha=0.3, clip=a)
    for h in hands:
        c.layer(h, (170, 150, 150), depth=6, ambient=0.5)
    for f in fingers:
        c.layer(f, (176, 120, 120), depth=1.8, ambient=0.55)
    c.layer(head, skin, depth=13, ambient=0.5, rim=rimc, rim_k=0.3, grain=0.03, seed=6)
    shape = union(body_all, head)
    c.flat(cut + 4.5, blood, alpha=0.3, clip=shape)                                  # кровь вокруг
    c.layer(cut, blood, depth=3.4, ambient=0.5, clip=shape)
    for x in np.arange(26, 99, 3.6):                                                  # зубы по краям расщелины
        for sgn in (1, -1):
            w = 2.7 if x < 80 else 1.9
            c.flat(capsule(x, 64 + sgn * (w + 0.6), x + 0.8, 64 + sgn * 0.3, 1.2, 0.2), (240, 232, 218), clip=cut + 1.2)
    for ey in (54.5, 73.5):                                                           # глаза-точки
        c.flat(circle(90, ey, 2.3), (248, 248, 248))
    return c.result()


# ==========================================================================
# БЕЗЛИКИЙ — человек в сером костюме; на месте лица гладкая розовая кожа
# ==========================================================================
def paint_faceling():
    c = Canvas()
    suit, skin, hairc, collar = (140, 144, 152), (238, 172, 152), (22, 20, 22), (232, 224, 196)
    shoulders = ellipse(54, 64, 13, 30)
    arms, hands = [], []
    for pts in _both([(54, 36), (64, 30), (80, 40)]):
        arms.append(limb(pts, 8, 5.8))
        hands.append(ellipse(pts[-1][0] + 3, pts[-1][1], 5.6, 4.4))
    head = ellipse(64, 64, 13, 14.5)
    face = ellipse(71, 64, 7.4, 11.4)
    tie = capsule(76, 64, 92, 64, 2.4, 3.4)
    c.shadow(union(shoulders, head, tie, *arms, *hands), strength=0.42)
    c.layer(shoulders, suit, depth=15, ambient=0.5, rim=(255, 255, 255), rim_k=0.2, grain=0.025, seed=8)
    c.flat(capsule(30, 64, 56, 64, 0.5), (84, 86, 94), alpha=0.7, clip=shoulders)            # шов на спине
    for s in (1, -1):
        c.flat(capsule(60, 64 + s * 8, 48, 64 + s * 18, 0.6), (96, 98, 106), alpha=0.6, clip=shoulders)
    for a in arms:
        c.layer(a, suit, depth=6, ambient=0.5, rim=(255, 255, 255), rim_k=0.2)
    for h in hands:
        c.layer(h, skin, depth=5, ambient=0.5)
    c.layer(ellipse(58, 64, 6, 9), collar, depth=5, ambient=0.6)                              # воротник
    c.layer(head, hairc, depth=12, ambient=0.5, spec=0.25)
    c.layer(face, skin, depth=8, ambient=0.55, rim=(255, 220, 200), rim_k=0.25, clip=head + 1.0)
    c.layer(tie, (112, 112, 120), depth=3, ambient=0.6)                                       # полосатый галстук
    for x in np.arange(77, 93, 3.2):
        c.flat(np.abs(X - x) - 0.8, (40, 40, 52), alpha=0.85, clip=tie)
    return c.result()


# ==========================================================================
# ТУСОВЩИК — тощий, жёлто-оливковый, руки в стороны, красный шарик-сердце
# ==========================================================================
def _heart(cx, cy, size, phi):
    """Сердце (неявная кривая), остриём повёрнутое на угол phi от направления «вниз»."""
    cs, sn = np.cos(phi), np.sin(phi)
    dx, dy = X - cx, Y - cy
    px, py = dx * cs + dy * sn, -dx * sn + dy * cs
    u, v = px / size, -py / size
    f = (u ** 2 + v ** 2 - 1) ** 3 - u ** 2 * v ** 3
    gy, gx = np.gradient(f)
    return f / (np.hypot(gx, gy) + 1e-6)


def paint_partygoer():
    c = Canvas()
    olive, rimc = (176, 164, 44), (255, 245, 150)
    torso = ellipse(56, 64, 15, 9)
    hips = ellipse(36, 64, 12, 8)
    head = ellipse(76, 64, 12, 8.5)
    arms, fingers = [], []
    for pts in _both([(58, 56), (62, 34), (72, 14), (80, 6)]):
        arms.append(limb(pts, 4.6, 2.4))
        hx, hy = pts[-1]
        s = 1 if hy > 64 else -1
        for ang in (-0.4, 0.0, 0.4):
            fingers.append(capsule(hx, hy, hx + 8 * np.cos(ang), hy - s * 4 * np.cos(ang) + s * 3 * np.sin(ang), 1.2, 0.5))
    legs = [limb([(34, 60), (22, 58), (10, 50)], 4.2, 3.0), limb([(34, 68), (22, 70), (10, 78)], 4.2, 3.0)]
    heart = _heart(102, 98, 11.5, np.radians(45)) * 11.5
    string = capsule(82, 121, 95, 107, 0.5, 0.5)
    c.shadow(union(torso, hips, head, *arms, *legs), strength=0.4)
    for l in legs:
        c.layer(l, olive, depth=3.4, ambient=0.5, rim=rimc, rim_k=0.4, grain=0.03, seed=51)
    c.layer(smooth_union(hips, torso, 7), olive, depth=10, ambient=0.5, rim=rimc, rim_k=0.4, grain=0.03, seed=52)
    for a in arms:
        c.layer(a, olive, depth=4, ambient=0.5, rim=rimc, rim_k=0.4, grain=0.03, seed=53)
    for f in fingers:
        c.layer(f, olive, depth=1.2, ambient=0.55)
    c.layer(head, olive, depth=9, ambient=0.5, rim=rimc, rim_k=0.45, grain=0.03, seed=54)
    c.layer(ellipse(82, 64, 5, 5.6), (22, 20, 8), depth=5, ambient=0.5)                      # тёмный провал вместо лица
    c.flat(string, (236, 232, 220), alpha=0.9)
    c.shadow(heart, dx=5, dy=6, strength=0.3)
    c.layer(heart, (214, 30, 48), depth=12, ambient=0.5, spec=0.9, rim=(255, 140, 140), rim_k=0.5)
    c.flat(ellipse(96, 90, 4.2, 2.2, -0.8), (255, 224, 224), alpha=0.8, clip=heart)
    return c.result()


# ==========================================================================
# ЗАНУДА (Partypooper, Entity 68) — дружелюбный, в чёрном худи и синей маске
# ==========================================================================
def paint_partypooper():
    c = Canvas()
    hood, mask, rimc = (30, 30, 34), (62, 168, 190), (150, 150, 170)
    shoulders = ellipse(52, 64, 14, 29)
    body = ellipse(36, 64, 15, 17)
    arms, hands = [], []
    for pts in _both([(52, 36), (66, 32), (84, 42)]):
        arms.append(limb(pts, 8.5, 6.5))
        hands.append(ellipse(pts[-1][0] + 3, pts[-1][1], 6, 5))
    head = ellipse(72, 64, 15.5, 16)
    face = ellipse(82.5, 64, 7.6, 10.6)
    c.shadow(union(shoulders, body, head, *arms, *hands), strength=0.42)
    c.layer(smooth_union(shoulders, body, 8), hood, depth=16, ambient=0.5, rim=rimc, rim_k=0.35, grain=0.03, seed=61)
    for s in (1, -1):                                         # складки на худи
        c.flat(capsule(30, 64 + s * 10, 52, 64 + s * 20, 0.7), (60, 60, 68), alpha=0.7, clip=shoulders)
    for a in arms:
        c.layer(a, hood, depth=7, ambient=0.5, rim=rimc, rim_k=0.35, grain=0.03, seed=62)
    for h in hands:
        c.layer(h, (20, 20, 24), depth=5, ambient=0.5, spec=0.4)
    c.layer(head, hood, depth=14, ambient=0.5, rim=rimc, rim_k=0.4, grain=0.03, seed=63)
    for s in (1, -1):                                         # шнурки капюшона
        c.flat(capsule(86, 64 + s * 5, 66, 64 + s * 7, 0.7), (214, 214, 220), alpha=0.8, clip=head)
    c.layer(face, mask, depth=7, ambient=0.6, spec=0.4, rim=(190, 240, 250), rim_k=0.3, clip=head + 2.0)
    for ey in (59.5, 68.5):                                   # глазницы и грустный рот
        c.flat(circle(86, ey, 1.7), (10, 40, 50))
    c.flat(np.abs(ellipse(78.5, 64, 2.4, 4.2)) - 0.45, (176, 60, 70), alpha=0.9, clip=face)
    for px_, py_ in ((81, 58), (85, 66), (80, 70), (84, 61)):                                   # розоватые пятна
        c.flat(circle(px_, py_, 1.3), (232, 150, 172), alpha=0.85, clip=face)
    return c.result()


MONSTER_ASSETS = [
    ("sprites", "entity_bacteria", paint_bacteria),
    ("sprites", "entity_smiler", paint_smiler),
    ("sprites", "entity_smiler_glow", paint_smiler_glow),
    ("sprites", "entity_deathmoth", paint_deathmoth),
    ("sprites", "entity_split_face", paint_split_face),
    ("sprites", "entity_faceling", paint_faceling),
    ("sprites", "entity_partygoer", paint_partygoer),
    ("sprites", "entity_partypooper", paint_partypooper),
]

if __name__ == "__main__":
    for group, name, fn in MONSTER_ASSETS:
        a = fn()
        assert a.shape == (N, N, 4) and np.isfinite(a).all(), name
        print(f"ok {name} {a.shape} opaque px: {int((a[..., 3] > 128).sum())}")
