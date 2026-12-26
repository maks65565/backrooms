"""Дополнительные текстуры, материалы пола и декали (чистый numpy).

Каждая функция paint_* возвращает массив 64x64x3 (RGB) или 64x64x4 (RGBA).
Сохранением в .png занимается build_assets.py.
"""
import numpy as np

import settings as S


def _grid():
    n = S.TEX_SIZE
    y, x = np.mgrid[0:n, 0:n]
    e = np.minimum(np.minimum(x, y), np.minimum(n - 1 - x, n - 1 - y))
    return n, x, y, e


def _solid(n, color):
    img = np.empty((n, n, 3), float)
    img[:] = color
    return img


def _rgba(n):
    return np.zeros((n, n, 4), float)


def _wrap_gauss(x, y, cx, cy, r, n):
    dx = np.minimum(np.abs(x - cx), n - np.abs(x - cx))
    dy = np.minimum(np.abs(y - cy), n - np.abs(y - cy))
    return np.exp(-(dx ** 2 + dy ** 2) / (2.0 * r * r))


# ==========================================================================
# Предметы обстановки (вид сверху, непроходимые клетки)
# ==========================================================================
def paint_cabinet():
    r = np.random.default_rng(201)
    n, x, y, e = _grid()
    img = _solid(n, (118, 132, 126))
    img += r.normal(0, 4, (n, n, 1))
    img[e < 3] = (66, 76, 72)
    img[e == 3] = (170, 184, 178)
    img[10:30, 10:32] = (230, 228, 216)                 # стопка бумаг
    img[12:28:4, 13:29] = (160, 160, 160)
    img[10:12, 10:32] = (200, 200, 190)
    img[36:52, 18:50] = (60, 92, 150)                   # папка
    img[36:38, 18:50] = (90, 126, 190)
    return img


def paint_server():
    r = np.random.default_rng(211)
    n, x, y, e = _grid()
    img = _solid(n, (34, 36, 42))
    img += r.normal(0, 3, (n, n, 1))
    img[e < 3] = (14, 14, 16)
    img[e == 3] = (70, 72, 80)
    for yy in range(10, 54, 4):                         # вентиляционные щели
        img[yy:yy + 2, 10:44] = (12, 12, 14)
    img[8:56, 47:48] = (70, 72, 80)
    for k in range(8):                                  # светодиоды
        col = (60, 255, 90) if r.random() < 0.7 else (255, 70, 60)
        img[10 + k * 5:12 + k * 5, 50:53] = col
    return img


def paint_vending():
    r = np.random.default_rng(221)
    n, x, y, e = _grid()
    img = _solid(n, (186, 38, 40))
    img += r.normal(0, 4, (n, n, 1))
    img[e < 3] = (80, 14, 16)
    img[e == 3] = (230, 100, 100)
    d = np.hypot(x - 32, y - 32)
    img[(d < 20) & (d >= 15)] = (240, 240, 240)         # логотип
    img[d < 15] = (200, 50, 52)
    wave = np.abs(y - 32 - 4 * np.sin((x - 32) / 4.0)) < 2.2
    img[(d < 15) & wave] = (245, 245, 245)
    for xx in range(12, 52, 4):                         # решётки
        img[6:9, xx:xx + 2] = (60, 10, 12)
        img[55:58, xx:xx + 2] = (60, 10, 12)
    return img


def paint_locker():
    r = np.random.default_rng(231)
    n, x, y, e = _grid()
    img = _solid(n, (92, 112, 142))
    img += r.normal(0, 4, (n, n, 1))
    img[(x >= 31) & (x < 33) & (e >= 3)] = (40, 50, 66)      # шов дверей
    for yy in (16, 22, 28):                                  # прорези
        img[yy:yy + 2, 10:28] = (34, 42, 58)
        img[yy:yy + 2, 37:54] = (34, 42, 58)
    img[40:46, 27:29] = (200, 200, 210)                      # ручки
    img[40:46, 35:37] = (200, 200, 210)
    img[e < 3] = (46, 56, 74)
    img[e == 3] = (150, 170, 200)
    return img


def paint_plant():
    r = np.random.default_rng(241)
    n, x, y, e = _grid()
    img = _solid(n, (112, 100, 62))                     # пол вокруг горшка
    img += r.normal(0, 14, (n, n, 1))
    d = np.hypot(x - 32, y - 32)
    img[d < 19] = (110, 60, 40)
    img[d < 17] = (156, 84, 52)
    img[d < 15] = (66, 44, 28)
    px, py = x - 32.0, y - 32.0
    for k in range(11):                                 # листья
        a = 2 * np.pi * k / 11 + r.uniform(-0.2, 0.2)
        length, half = r.uniform(18, 26), r.uniform(3.5, 5.5)
        ux, uy = np.cos(a), np.sin(a)
        t = px * ux + py * uy
        s = -px * uy + py * ux
        prof = half * np.sin(np.pi * np.clip((t - 2) / (length - 2), 0, 1))
        m = (t > 2) & (t < length) & (np.abs(s) < prof)
        col = np.array([r.integers(40, 80), r.integers(120, 170),
                        r.integers(40, 70)], float)
        img[m] = col
        img[m & (np.abs(s) < 0.7)] = col * 0.7          # прожилка
    return img


def paint_shelf():
    r = np.random.default_rng(251)
    n, x, y, e = _grid()
    img = _solid(n, (96, 70, 44))
    palette = [(150, 40, 40), (40, 80, 140), (60, 120, 70), (190, 160, 60),
               (120, 80, 150), (200, 200, 190), (90, 90, 96), (176, 140, 90)]
    xp = 5
    while xp < 59:                                      # корешки сверху
        w = int(r.integers(2, 5))
        col = palette[int(r.integers(0, len(palette)))]
        top, bot = int(r.integers(6, 14)), int(r.integers(50, 58))
        img[top:bot, xp:xp + w] = col
        img[top:top + 1, xp:xp + w] = [min(255, c + 40) for c in col]
        xp += w + int(r.integers(0, 2))
    img[e < 3] = (60, 42, 26)
    return img


# ==========================================================================
# Варианты стен (вид сверху)
# ==========================================================================
def paint_wall_pipe():
    r = np.random.default_rng(261)
    n, x, y, e = _grid()
    img = _solid(n, (128, 128, 134))
    img += r.normal(0, 5, (n, n, 1))
    pipes = ((12, 26, (196, 122, 70)), (34, 46, (120, 128, 138)))
    for y0, y1, base in pipes:                          # цилиндры с объёмом
        for k, yv in enumerate(range(y0, y1)):
            t = k / (y1 - y0 - 1)
            img[yv, :] = np.array(base) * (0.6 + 0.55 * np.sin(np.pi * t))
    for bx in (10, 31, 52):                             # кронштейны
        for y0, y1, _ in pipes:
            img[y0 - 2:y1 + 2, bx - 1:bx + 2] = (44, 44, 50)
    d = np.hypot(x - 44, y - 19)                        # вентиль
    valve = ((d < 7) & (d > 4.5)) | (((np.abs(x - 44) < 1) | (np.abs(y - 19) < 1)) & (d < 7))
    img[valve] = (190, 40, 40)
    img[d < 1.8] = (60, 60, 64)
    return img


def paint_wall_vent():
    r = np.random.default_rng(271)
    n, x, y, e = _grid()
    img = _solid(n, (150, 150, 156))
    img += r.normal(0, 5, (n, n, 1))
    d = np.hypot(x - 32, y - 32)
    img[d < 27] = (96, 96, 104)
    img[d < 24] = (170, 170, 176)
    img[(d < 22) & (y % 4 < 2)] = (60, 60, 66)          # жалюзи
    img[(d < 22) & (y % 4 >= 2)] = (190, 190, 196)
    img[(d < 24) & (np.abs(x - 32) < 2)] = (96, 96, 104)
    img[(d < 24) & (np.abs(y - 32) < 2)] = (96, 96, 104)
    img[d < 4] = (70, 70, 76)
    for bx, by in ((10, 10), (53, 10), (10, 53), (53, 53)):
        img[np.hypot(x - bx, y - by) < 2.5] = (70, 70, 76)
    return img


# ==========================================================================
# Материалы пола (бесшовные)
# ==========================================================================
def paint_floor_tile():
    r = np.random.default_rng(281)
    n, x, y, e = _grid()
    img = _solid(n, (214, 224, 222))
    img[((x // 16) + (y // 16)) % 2 == 1] = (168, 192, 192)
    img[(x % 16 == 0) | (y % 16 == 0)] = (110, 124, 124)       # шов
    img += r.normal(0, 5, (n, n, 1))
    for _ in range(60):                                         # потёртости
        img[int(r.integers(0, n)), int(r.integers(0, n))] *= 0.78
    for _ in range(2):                                          # разводы
        cx, cy = r.uniform(0, n, 2)
        img *= (1 - 0.12 * _wrap_gauss(x, y, cx, cy, r.uniform(6, 10), n))[..., None]
    return img


def paint_floor_concrete():
    r = np.random.default_rng(291)
    n, x, y, e = _grid()
    img = _solid(n, (132, 132, 130))
    img += r.normal(0, 8, (n, n, 1))
    img[(x % 32 < 2) | (y % 32 < 2)] *= 0.62                    # швы плит
    for _ in range(120):                                        # раковины
        img[int(r.integers(0, n)), int(r.integers(0, n))] *= 0.7
    for _ in range(3):                                          # трещины
        px, py = r.uniform(0, n, 2)
        ang = r.uniform(0, 6.28)
        for _ in range(22):
            img[int(py) % n, int(px) % n] *= 0.5
            ang += r.normal(0, 0.5)
            px += np.cos(ang)
            py += np.sin(ang)
    for _ in range(2):                                          # масло
        cx, cy = r.uniform(0, n, 2)
        img *= (1 - 0.18 * _wrap_gauss(x, y, cx, cy, r.uniform(6, 10), n))[..., None]
    return img


def paint_floor_parquet():
    r = np.random.default_rng(301)
    n, x, y, e = _grid()
    shade = r.normal(0, 9, (8, 2))
    row = y // 8
    off = (row % 2) * 16
    col = ((x + off) % 64) // 32
    img = _solid(n, (152, 108, 64))
    img += shade[row, col][..., None]
    img += r.normal(0, 3, (n, n, 1)) + r.normal(0, 4, (n, 1, 1))
    seam = (((x + off) % 32) == 0) | (y % 8 == 0)
    img[seam] *= 0.58
    return img


# ==========================================================================
# Декали (RGBA, рисуются поверх пола)
# ==========================================================================
def paint_decal_crack():
    r = np.random.default_rng(311)
    n = S.TEX_SIZE
    img = _rgba(n)
    for _ in range(3):
        px, py = 32.0, 32.0
        ang = r.uniform(0, 6.28)
        for _ in range(30):
            ix, iy = int(px), int(py)
            if 0 <= ix < n - 1 and 0 <= iy < n - 1:
                img[iy, ix] = (24, 22, 16, 230)
                for dx, dy in ((1, 0), (0, 1)):
                    if img[iy + dy, ix + dx, 3] < 100:
                        img[iy + dy, ix + dx] = (24, 22, 16, 100)
            ang += r.normal(0, 0.45)
            px += np.cos(ang) * 1.4
            py += np.sin(ang) * 1.4
    return img


def paint_decal_cable():
    n, x, y, e = _grid()
    img = _rgba(n)
    fy = 32 + 14 * np.sin(x / n * 2 * np.pi + 0.8)
    body = np.abs(y - fy) < 1.8
    img[body] = (22, 22, 26, 255)
    img[body & (np.abs(y - fy + 1.0) < 0.7)] = (80, 80, 92, 255)   # блик
    cy = int(fy[0, 0])
    img[cy - 5:cy + 6, 0:6] = (150, 150, 156, 255)                   # вилка
    img[cy - 2:cy + 3, 0:2] = (60, 60, 64, 255)
    return img


def paint_decal_blood():
    r = np.random.default_rng(321)
    n, x, y, e = _grid()
    mask = np.exp(-((x - 32) ** 2 + (y - 32) ** 2) / (2 * 8.0 ** 2))
    mask = np.maximum(mask, np.exp(-(((x - 44) / 14.0) ** 2 + ((y - 34) / 3.5) ** 2)))
    for _ in range(12):                                         # брызги
        a, d = r.uniform(0, 6.28), r.uniform(12, 26)
        cx, cy = 32 + np.cos(a) * d, 32 + np.sin(a) * d
        mask = np.maximum(mask, (np.hypot(x - cx, y - cy) < r.uniform(1.0, 2.5)) * 1.0)
    img = _rgba(n)
    img[..., :3] = (98, 10, 14)
    img[..., 3] = np.clip(mask * 230, 0, 215)
    return img


def paint_decal_grate():
    n, x, y, e = _grid()
    img = _rgba(n)
    inside = (x >= 18) & (x < 46) & (y >= 18) & (y < 46)
    e2 = np.minimum(np.minimum(x - 18, 45 - x), np.minimum(y - 18, 45 - y))
    img[inside] = (28, 28, 30, 255)
    img[inside & ((x - 18) % 5 < 2)] = (96, 98, 102, 255)       # прутья
    img[inside & (e2 < 2)] = (120, 122, 128, 255)               # рамка
    return img


def paint_decal_glass():
    r = np.random.default_rng(331)
    n = S.TEX_SIZE
    img = _rgba(n)
    dirs = ((1, 0), (0, 1), (1, 1), (1, -1))
    for _ in range(18):
        px, py = int(r.integers(8, 56)), int(r.integers(8, 56))
        dx, dy = dirs[int(r.integers(0, 4))]
        for s in range(int(r.integers(2, 6))):
            img[py + dy * s, px + dx * s] = (190, 226, 236, 200)
        img[py, px] = (255, 255, 255, 255)
    return img


def paint_decal_footprints():
    n, x, y, e = _grid()
    img = _rgba(n)
    for cx, cy in ((24, 22), (40, 44)):
        foot = (((x - cx) / 4.5) ** 2 + ((y - cy) / 9.0) ** 2) < 1.0
        img[foot] = (36, 28, 18, 150)
        for k in (-3, -1, 1, 3):                                # пальцы
            toe = np.hypot(x - (cx + k), y - (cy - 12)) < 1.5
            img[toe] = (36, 28, 18, 150)
    return img


# (папка, имя, функция) — build_assets.py добавит это к GENERATORS
DETAIL_ASSETS = [
    ("textures", "cabinet", paint_cabinet),
    ("textures", "server", paint_server),
    ("textures", "vending", paint_vending),
    ("textures", "locker", paint_locker),
    ("textures", "plant", paint_plant),
    ("textures", "shelf", paint_shelf),
    ("textures", "wall_pipe", paint_wall_pipe),
    ("textures", "wall_vent", paint_wall_vent),
    ("textures", "floor_tile", paint_floor_tile),
    ("textures", "floor_concrete", paint_floor_concrete),
    ("textures", "floor_parquet", paint_floor_parquet),
    ("sprites", "decal_crack", paint_decal_crack),
    ("sprites", "decal_cable", paint_decal_cable),
    ("sprites", "decal_blood", paint_decal_blood),
    ("sprites", "decal_grate", paint_decal_grate),
    ("sprites", "decal_glass", paint_decal_glass),
    ("sprites", "decal_footprints", paint_decal_footprints),
]

if __name__ == "__main__":
    for group, name, fn in DETAIL_ASSETS:
        a = fn()
        assert a.shape in ((64, 64, 3), (64, 64, 4)), (name, a.shape)
        assert np.isfinite(a).all(), name
        print(f"ok {group}/{name} {a.shape}")
