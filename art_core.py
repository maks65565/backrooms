"""Общее ядро для векторной отрисовки спрайтов (numpy): примитивы и холст.

Холст 128x128, вид строго сверху. Свет падает сверху-слева. Фигуры
описываются знаковыми расстояниями (< 0 — внутри) и красятся слоями
с объёмным затенением, подсветкой по краю и бликами.
"""
import numpy as np

N = 128
_Y, _X = np.mgrid[0:N, 0:N]
X = _X + 0.5
Y = _Y + 0.5
_L = np.array([-0.55, -0.70, 0.62])
LIGHT = _L / np.linalg.norm(_L)


def circle(cx, cy, r):
    return np.hypot(X - cx, Y - cy) - r


def ellipse(cx, cy, rx, ry, ang=0.0):
    c, s = np.cos(ang), np.sin(ang)
    dx, dy = X - cx, Y - cy
    u, v = dx * c + dy * s, -dx * s + dy * c
    return (np.hypot(u / rx, v / ry) - 1.0) * min(rx, ry)


def capsule(ax, ay, bx, by, ra, rb=None):
    rb = ra if rb is None else rb
    abx, aby = bx - ax, by - ay
    t = np.clip(((X - ax) * abx + (Y - ay) * aby) / (abx ** 2 + aby ** 2 + 1e-9), 0, 1)
    r = ra + (rb - ra) * t
    return np.hypot(X - (ax + t * abx), Y - (ay + t * aby)) - r


def union(*ds):
    return np.minimum.reduce(ds)


def smooth_union(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def limb(points, r0, r1):
    """Цепочка капсул с плавно меняющимся радиусом."""
    n = len(points) - 1
    parts = []
    for i in range(n):
        ra = r0 + (r1 - r0) * i / n
        rb = r0 + (r1 - r0) * (i + 1) / n
        (ax, ay), (bx, by) = points[i], points[i + 1]
        parts.append(capsule(ax, ay, bx, by, ra, rb))
    return union(*parts)


def my(points):
    """Зеркало точек по горизонтальной оси (вторая половина тела)."""
    return [(x, N - y) for x, y in points]


def noise(seed, cell=10, smooth=3):
    r = np.random.default_rng(seed)
    a = np.kron(r.normal(0, 1, (N // cell + 2, N // cell + 2)), np.ones((cell, cell)))[:N, :N]
    for _ in range(smooth):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5.0
    return a / (np.abs(a).max() + 1e-9)


class Canvas:
    def __init__(self):
        self.p = np.zeros((N, N, 3))      # цвет с предумноженной альфой
        self.a = np.zeros((N, N))

    def shadow(self, sdf, dx=4, dy=5, soft=6.0, strength=0.42):
        s = np.roll(sdf, (dy, dx), axis=(0, 1))
        al = strength * np.clip(0.5 - s / soft, 0, 1)
        self.p = self.p * (1 - al[..., None])
        self.a = al + self.a * (1 - al)

    def layer(self, sdf, color, depth=8.0, ambient=0.50, spec=0.0, rim=None,
              rim_k=0.0, clip=None, alpha=1.0, grain=0.0, seed=0):
        al = np.clip(0.5 - sdf, 0, 1) * alpha
        if clip is not None:
            al = al * np.clip(0.5 - clip, 0, 1)
        gy, gx = np.gradient(sdf)
        ln = np.hypot(gx, gy) + 1e-6
        gx, gy = gx / ln, gy / ln
        h = np.clip(-sdf / depth, 0, 1)
        dome = np.sqrt(np.clip(1 - (1 - h) ** 2, 0, 1))
        nxy = np.sqrt(np.clip(1 - dome ** 2, 0, 1))
        diff = np.clip(gx * nxy * LIGHT[0] + gy * nxy * LIGHT[1] + dome * LIGHT[2], 0, 1)
        shade = ambient + (1 - ambient) * diff
        col = np.array(color, float)[None, None, :] * shade[..., None]
        if spec:
            col = col + spec * 255 * (diff ** 16)[..., None]
        if rim is not None:
            col = col + rim_k * np.array(rim, float)[None, None, :] * ((1 - dome) ** 2.2)[..., None]
        if grain:
            r = np.random.default_rng(seed)
            col = col * (1 + grain * r.normal(0, 1, (N, N, 1)))
        self.p = col * al[..., None] + self.p * (1 - al[..., None])
        self.a = al + self.a * (1 - al)

    def flat(self, sdf, color, alpha=1.0, clip=None):
        self.layer(sdf, color, depth=1e9, ambient=1.0, clip=clip, alpha=alpha)

    def glow(self, sdf, color, strength=0.6, radius=6.0):
        g = np.clip(strength * np.exp(-(np.maximum(sdf, 0) / radius) ** 2), 0, 1)
        self.p = self.p + np.array(color, float)[None, None, :] * g[..., None]
        self.a = g + self.a * (1 - g)

    def result(self):
        rgb = np.clip(self.p / np.maximum(self.a, 1e-4)[..., None], 0, 255)
        out = np.zeros((N, N, 4))
        out[..., :3] = rgb
        out[..., 3] = np.clip(self.a, 0, 1) * 255
        return out
