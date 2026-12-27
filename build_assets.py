import math
import os
import sys
import wave

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import numpy as np
import pygame
import settings as S
from art_details import DETAIL_ASSETS
from art_monsters import MONSTER_ASSETS

SAMPLE_RATE = 22050

def _save_rgb(arr, path):
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    surf = pygame.surfarray.make_surface(np.ascontiguousarray(arr.swapaxes(0, 1)))
    pygame.image.save(surf, path)

def _save_rgba(arr, path):
    arr = np.ascontiguousarray(np.clip(arr, 0, 255).astype(np.uint8))
    h, w = arr.shape[:2]
    pygame.image.save(pygame.image.frombuffer(arr.tobytes(), (w, h), "RGBA"), path)

def _edge(n):
    y, x = np.mgrid[0:n, 0:n]
    return y, x, np.minimum(np.minimum(x, y), np.minimum(n - 1 - x, n - 1 - y))

def _wallpaper(seed):
    nrng = np.random.default_rng(seed)
    n = S.TEX_SIZE
    y, x = np.mgrid[0:n, 0:n]
    img = np.empty((n, n, 3), float)
    img[:] = (214, 188, 78)
    img[(x % 16) < 8] *= 0.95
    img[x % 6 == 0] *= 0.70
    img[y % 16 == 0] *= 0.80
    img[y % 32 == 0] *= 0.72
    for _ in range(3):
        cx, cy = nrng.uniform(0, n, 2)
        r = nrng.uniform(6, 12)
        dx = np.minimum(np.abs(x - cx), n - np.abs(x - cx))
        dy = np.minimum(np.abs(y - cy), n - np.abs(y - cy))
        img *= (1.0 - 0.16 * np.exp(-(dx ** 2 + dy ** 2) / (2.0 * r * r)))[..., None]
    img += nrng.normal(0, 5, (n, n, 1))
    return img

def make_wall(path):
    _save_rgb(_wallpaper(101), path)

def make_wall_torn(path):
    nrng = np.random.default_rng(111)
    n = S.TEX_SIZE
    y, x = np.mgrid[0:n, 0:n]
    img = _wallpaper(101)
    for _ in range(3):
        cx, cy = nrng.uniform(14, n - 14, 2)
        r = nrng.uniform(9, 14)
        blk = np.kron(nrng.normal(0, 1, (16, 16)), np.ones((4, 4)))
        d = np.hypot(x - cx, y - cy) + 3.0 * blk
        inside = d < r
        img[inside] = (132, 132, 138)
        img[inside] += nrng.normal(0, 7, (int(inside.sum()), 1))
        img[inside & (d >= r - 2.5)] = (226, 208, 120)
    _save_rgb(img, path)

def make_floor(path):
    nrng = np.random.default_rng(202)
    n = S.TEX_SIZE
    y, x = np.mgrid[0:n, 0:n]
    img = np.empty((n, n, 3), float)
    img[:] = (152, 138, 72)
    img[((x // 16) + (y // 16)) % 2 == 1] *= 0.93
    img[(x % 16 == 0) | (y % 16 == 0)] *= 0.70
    img += nrng.normal(0, 10, (n, n, 1))
    for _ in range(260):
        px = int(nrng.integers(0, n))
        py = int(nrng.integers(0, n))
        cols = (px + np.arange(int(nrng.integers(2, 6)))) % n
        img[py, cols] *= nrng.uniform(0.82, 1.15)
    for _ in range(3):
        cx, cy = nrng.uniform(0, n, 2)
        r = nrng.uniform(5, 10)
        dx = np.minimum(np.abs(x - cx), n - np.abs(x - cx))
        dy = np.minimum(np.abs(y - cy), n - np.abs(y - cy))
        img *= (1.0 - 0.16 * np.exp(-(dx ** 2 + dy ** 2) / (2.0 * r * r)))[..., None]
    _save_rgb(img, path)

def make_pillar(path):
    nrng = np.random.default_rng(121)
    n = S.TEX_SIZE
    y, x, e = _edge(n)
    img = np.empty((n, n, 3), float)
    img[:] = (120, 120, 126)
    img += nrng.normal(0, 7, (n, n, 1))
    img[e < 3] = (70, 70, 76)
    img[(e >= 3) & (e < 5)] = (160, 160, 166)
    hazard = (e >= 6) & (e < 13)
    stripes = ((x + y) // 7) % 2 == 0
    img[hazard & stripes] = (235, 205, 45)
    img[hazard & ~stripes] = (25, 25, 28)
    for bx, by in ((17, 17), (46, 17), (17, 46), (46, 46)):
        dist = np.hypot(x - bx, y - by)
        img[dist < 3.6] = (90, 90, 96)
        img[dist < 1.8] = (55, 55, 60)
    _save_rgb(img, path)

def make_crate(path):
    nrng = np.random.default_rng(131)
    n = S.TEX_SIZE
    y, x, e = _edge(n)
    img = np.empty((n, n, 3), float)
    img[:] = (140, 96, 50)
    plank = y // 14
    img += nrng.normal(0, 8, (6,))[plank][..., None]
    img += nrng.normal(0, 4, (n, 1, 1)) + nrng.normal(0, 3, (n, n, 1))
    img[(y % 14) == 13] *= 0.55
    img[e < 5] = (95, 64, 32)
    img[e == 5] = (60, 40, 22)
    inner = e >= 6
    brace = (np.abs(x - y) < 4) | (np.abs(x + y - (n - 1)) < 4)
    img[inner & brace] = (165, 120, 68)
    hz = inner & (np.abs(x + y - (n - 1)) < 6)
    img[hz] = (235, 205, 45)
    img[hz & (((x + y) // 6) % 2 == 0)] = (28, 28, 32)
    for nx, ny in ((8, 8), (54, 8), (8, 54), (54, 54)):
        img[ny:ny + 2, nx:nx + 2] = (206, 206, 210)
    _save_rgb(img, path)

def make_desk(path):
    nrng = np.random.default_rng(141)
    n = S.TEX_SIZE
    y, x, e = _edge(n)
    img = np.empty((n, n, 3), float)
    img[:] = (110, 78, 46)
    img += nrng.normal(0, 4, (n, 1, 1)) + nrng.normal(0, 3, (n, n, 1))
    img[e < 3] = (70, 48, 28)
    img[(e >= 3) & (e < 4)] = (140, 100, 62)
    img[8:24, 6:22] = (226, 224, 212)
    img[11:22:3, 8:20] = (150, 150, 150)
    img[26:30, 16:48] = (30, 32, 36)
    img[30:33, 28:36] = (60, 60, 66)
    img[40:50, 14:46] = (44, 44, 50)
    kx, ky = np.meshgrid(np.arange(15, 45, 3), np.arange(41, 49, 3))
    img[ky, kx] = (92, 92, 100)
    lamp = np.hypot(x - 52, y - 13)
    img[lamp < 6.5] = (88, 88, 96)
    img[lamp < 3.2] = (255, 236, 160)
    mug = np.hypot(x - 52, y - 54)
    img[mug < 5.5] = (238, 238, 232)
    img[mug < 3.2] = (58, 34, 20)
    _save_rgb(img, path)

def _rgba(n):
    return np.zeros((n, n, 4), float)

def make_decal_stain(path):
    nrng = np.random.default_rng(151)
    n = S.TEX_SIZE
    y, x = np.mgrid[0:n, 0:n]
    mask = np.zeros((n, n))
    for _ in range(4):
        cx, cy = nrng.uniform(18, n - 18, 2)
        r = nrng.uniform(6, 12)
        mask = np.maximum(mask, np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2.0 * r * r)))
    mask *= 0.8 + 0.2 * nrng.random((n, n))
    img = _rgba(n)
    img[..., :3] = (52, 38, 18)
    img[..., 3] = np.clip((mask - 0.25) * 255 * 0.9, 0, 200)
    _save_rgba(img, path)

def make_decal_puddle(path):
    nrng = np.random.default_rng(161)
    n = S.TEX_SIZE
    y, x = np.mgrid[0:n, 0:n]
    a, b = nrng.uniform(20, 26), nrng.uniform(14, 20)
    blk = np.kron(nrng.normal(0, 1, (16, 16)), np.ones((4, 4)))
    d = np.sqrt(((x - 32) / a) ** 2 + ((y - 32) / b) ** 2) + 0.07 * blk
    inside = d < 1.0
    img = _rgba(n)
    img[inside] = (36, 62, 82, 150)
    img[inside & (d > 0.85)] = (96, 130, 150, 175)
    gl = (((x - 24) / 6.0) ** 2 + ((y - 26) / 2.5) ** 2) < 1.0
    img[gl & inside] = (210, 235, 255, 190)
    _save_rgba(img, path)

def make_decal_debris(path):
    nrng = np.random.default_rng(171)
    n = S.TEX_SIZE
    palette = [(232, 228, 206), (210, 206, 184), (60, 56, 48), (150, 120, 80)]
    img = _rgba(n)
    for _ in range(16):
        w, h = int(nrng.integers(2, 7)), int(nrng.integers(1, 4))
        px, py = int(nrng.integers(6, n - 10)), int(nrng.integers(6, n - 10))
        col = palette[int(nrng.integers(0, len(palette)))]
        img[py:py + h, px:px + w] = (*col, 255)
    _save_rgba(img, path)

def make_decal_rug(path):
    nrng = np.random.default_rng(181)
    n = S.TEX_SIZE
    y, x = np.mgrid[0:n, 0:n]
    inside = (x >= 6) & (x < 58) & (y >= 10) & (y < 54)
    e2 = np.minimum(np.minimum(x - 6, 57 - x), np.minimum(y - 10, 53 - y))
    img = _rgba(n)
    img[inside] = (122, 34, 36, 255)
    gold = (206, 176, 112, 255)
    img[inside & (e2 < 2)] = gold
    img[inside & (e2 == 4)] = gold
    dm = np.abs(x - 32) + np.abs(y - 32)
    img[inside & (dm < 16) & (dm >= 12)] = gold
    img[inside & (dm < 8)] = (170, 70, 60, 255)
    img[..., :3] += nrng.normal(0, 5, (n, n, 1)) * inside[..., None]
    img[10:54:2, 3:6] = (214, 196, 150, 255)
    img[10:54:2, 58:61] = (214, 196, 150, 255)
    _save_rgba(img, path)

def make_exit_door(path):
    n = S.TEX_SIZE
    surf = pygame.Surface((n, n))
    surf.fill((58, 62, 60))
    pygame.draw.rect(surf, (84, 92, 86), (4, 4, n - 8, n - 4))
    pygame.draw.rect(surf, (36, 40, 38), (4, 4, n - 8, n - 4), 2)
    pygame.draw.rect(surf, (96, 106, 98), (9, 24, n - 18, 34), 1)
    pygame.draw.rect(surf, (10, 60, 24), (12, 6, 40, 15))
    pygame.draw.rect(surf, (30, 200, 90), (12, 6, 40, 15), 1)
    pygame.font.init()
    font = pygame.font.Font(None, 18)
    txt = font.render("EXIT", False, (130, 255, 170))
    surf.blit(txt, txt.get_rect(center=(32, 14)))
    pygame.draw.rect(surf, (192, 192, 186), (10, 38, 44, 4))
    pygame.draw.rect(surf, (90, 90, 88), (10, 42, 44, 1))
    for hy in (14, 34, 54):
        pygame.draw.rect(surf, (50, 52, 50), (4, hy, 3, 6))
    pygame.image.save(surf, path)

def _hanger_overlay(path, ang_deg=0, hit=False):
    size = 64
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    ang = math.radians(ang_deg)
    hx, hy = 32, 32
    ca, sa = math.cos(ang), math.sin(ang)
    def tr(px, py):
        dx, dy = px - 32, py - 32
        return (32 + dx * ca - dy * sa, 32 + dx * sa + dy * ca)
    for a_deg in (90, 210, 330):
        a = math.radians(a_deg)
        ex, ey = 32 + math.cos(a) * 18, 52 + math.sin(a) * 10
        p1, p2 = tr(32, 52), tr(ex, ey)
        pygame.draw.line(surf, (40, 40, 44), p1, p2, 3)
        pygame.draw.line(surf, (110, 110, 116), p1, p2, 1)
    p1, p2 = tr(32, 14), tr(32, 52)
    pygame.draw.line(surf, (45, 45, 50), p1, p2, 4)
    pygame.draw.line(surf, (130, 130, 138), p1, p2, 1)
    for a_deg in range(0, 360, 60):
        a = math.radians(a_deg)
        bx, by = 32 + math.cos(a) * 12, 14 + math.sin(a) * 5
        tx, ty = bx + math.cos(a) * 4, by + 4
        p0, p1, p2 = tr(32, 14), tr(bx, by), tr(tx, ty)
        pygame.draw.line(surf, (45, 45, 50), p0, p1, 2)
        pygame.draw.line(surf, (45, 45, 50), p1, p2, 2)
        pygame.draw.line(surf, (130, 130, 138), p0, p1, 1)
    sx, sy = tr(32, 10)
    pygame.draw.circle(surf, (60, 60, 66), (int(sx), int(sy)), 3)
    pygame.draw.circle(surf, (150, 150, 158), (int(sx), int(sy)), 1)
    if hit:
        for i in range(-3, 4):
            a = math.radians(i * 15)
            x1, y1 = 32 + math.cos(a) * 26, 32 + math.sin(a) * 26
            alpha = max(0, 150 - abs(i) * 20)
            pygame.draw.circle(surf, (220, 220, 230, alpha), (int(x1), int(y1)), 2)
    pygame.image.save(surf, path)

def make_hanger_idle(path):
    _hanger_overlay(path, ang_deg=0, hit=False)

def make_hanger_hit(path):
    _hanger_overlay(path, ang_deg=-18, hit=True)

def make_player(path):
    n, c = 40, 20
    surf = pygame.Surface((n, n), pygame.SRCALPHA)
    Y, YD, G = (232, 202, 32), (150, 124, 10), (44, 44, 48)
    pygame.draw.rect(surf, (205, 205, 195), (5, 13, 9, 14), border_radius=3)
    pygame.draw.rect(surf, (90, 90, 90), (5, 13, 9, 14), 1, border_radius=3)
    pygame.draw.ellipse(surf, Y, (11, 6, 16, 28))
    pygame.draw.ellipse(surf, YD, (11, 6, 16, 28), 2)
    for ay in (8, 26):
        pygame.draw.rect(surf, Y, (20, ay, 11, 6), border_radius=2)
        pygame.draw.rect(surf, YD, (20, ay, 11, 6), 1, border_radius=2)
        pygame.draw.rect(surf, G, (29, ay, 5, 6), border_radius=2)
    pygame.draw.circle(surf, Y, (c + 1, c), 8)
    pygame.draw.circle(surf, YD, (c + 1, c), 8, 1)
    pygame.draw.ellipse(surf, (18, 28, 32), (c + 4, c - 5, 6, 10))
    pygame.draw.rect(surf, (110, 170, 180), (c + 6, c - 3, 2, 2))
    pygame.image.save(surf, path)

def make_battery(path):
    surf = pygame.Surface((24, 24), pygame.SRCALPHA)
    for r, a in ((11, 24), (9, 38), (7, 54)):
        pygame.draw.circle(surf, (120, 255, 120, a), (12, 12), r)
    pygame.draw.rect(surf, (60, 170, 70), (4, 7, 14, 10), border_radius=2)
    pygame.draw.rect(surf, (20, 70, 30), (4, 7, 14, 10), 1, border_radius=2)
    pygame.draw.rect(surf, (205, 195, 120), (18, 9, 3, 6))
    pygame.draw.rect(surf, (232, 210, 60), (9, 7, 4, 10))
    pygame.draw.rect(surf, (140, 220, 150), (5, 8, 3, 2))
    pygame.image.save(surf, path)

def _write_wav(path, data, gain=0.8):
    data = np.asarray(data, float)
    peak = max(1e-9, float(np.max(np.abs(data))))
    pcm = (data / peak * gain * 32767).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())

def _phase(freq):
    return 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE

def make_hum(path):
    nrng = np.random.default_rng(505)
    n = SAMPLE_RATE * 2
    t = np.arange(n) / SAMPLE_RATE
    sig = (0.60 * np.sin(2 * np.pi * 60 * t)
           + 0.35 * np.sin(2 * np.pi * 120 * t + 0.5)
           + 0.18 * np.sin(2 * np.pi * 180 * t + 1.1)
           + 0.08 * np.sin(2 * np.pi * 240 * t))
    sig *= 1.0 + 0.08 * np.sin(2 * np.pi * 2 * t)
    f = np.fft.rfftfreq(n, 1.0 / SAMPLE_RATE)
    spec = np.zeros(len(f), complex)
    band = (f > 300) & (f < 1500)
    k = int(band.sum())
    spec[band] = nrng.normal(size=k) + 1j * nrng.normal(size=k)
    noise = np.fft.irfft(spec, n)
    noise /= np.max(np.abs(noise))
    sig += 0.05 * noise
    _write_wav(path, sig, 0.6)

def make_step(path):
    nrng = np.random.default_rng(404)
    n = int(SAMPLE_RATE * 0.30)
    t = np.arange(n) / SAMPLE_RATE
    noise = np.convolve(nrng.normal(size=n), np.ones(20) / 20, mode="same")
    env = np.exp(-t * 24) * (1 - np.exp(-t * 900))
    thump = np.sin(_phase(95 * np.exp(-t * 9))) * np.exp(-t * 26)
    _write_wav(path, noise * env * 3.0 + thump * 0.6, 0.55)

def make_hit(path):
    nrng = np.random.default_rng(606)
    n = int(SAMPLE_RATE * 1.0)
    t = np.arange(n) / SAMPLE_RATE
    partials = [(812, 1.00, 5.0), (1243, 0.75, 6.0), (1987, 0.55, 8.0),
                (2871, 0.40, 10.0), (4123, 0.25, 14.0)]
    sig = np.zeros(n)
    for f, a, d in partials:
        env = np.exp(-d * t)
        sig += a * np.sin(2 * np.pi * f * t) * env
        sig += 0.5 * a * np.sin(2 * np.pi * f * 1.006 * t) * env
    sig += nrng.normal(size=n) * np.exp(-t * 250) * 1.5
    _write_wav(path, sig, 0.85)

def make_scream(path):
    nrng = np.random.default_rng(707)
    n = int(SAMPLE_RATE * 1.8)
    t = np.arange(n) / SAMPLE_RATE
    env = np.minimum(1.0, t / 0.05) * np.clip((1.8 - t) / 0.6, 0.0, 1.0)
    f0 = (520 + 380 * np.sin(2 * np.pi * 0.9 * t) ** 2 + 160 * t
          + 40 * np.sin(2 * np.pi * 11 * t))
    ph = _phase(f0)
    sig = sum(np.sin(k * ph) / k for k in range(1, 7))
    sig *= 0.7 + 0.3 * np.sin(2 * np.pi * 37 * t)
    sig += 0.35 * np.convolve(nrng.normal(size=n), np.ones(3) / 3, mode="same")
    sig += 0.5 * np.sin(2 * np.pi * 70 * t) * np.sin(2 * np.pi * 5 * t)
    sig = np.tanh(2.5 * sig) * env
    _write_wav(path, sig, 0.85)

def _painter(fn):
    def make(path):
        arr = fn()
        (_save_rgba if arr.shape[2] == 4 else _save_rgb)(arr, path)
    return make

GENERATORS = [
    ("textures", "wall", make_wall),
    ("textures", "wall_torn", make_wall_torn),
    ("textures", "floor", make_floor),
    ("textures", "exit_door", make_exit_door),
    ("textures", "pillar", make_pillar),
    ("textures", "crate", make_crate),
    ("textures", "desk", make_desk),
    ("sprites", "decal_stain", make_decal_stain),
    ("sprites", "decal_puddle", make_decal_puddle),
    ("sprites", "decal_debris", make_decal_debris),
    ("sprites", "decal_rug", make_decal_rug),
    ("sprites", "hanger_idle", make_hanger_idle),
    ("sprites", "hanger_hit", make_hanger_hit),
    ("sprites", "player", make_player),
    ("sprites", "battery", make_battery),
    ("sounds", "hum", make_hum),
    ("sounds", "step", make_step),
    ("sounds", "hit", make_hit),
    ("sounds", "scream", make_scream),
]
GENERATORS += [(g, n, _painter(f)) for g, n, f in DETAIL_ASSETS + MONSTER_ASSETS]

def build_all(force=False, verbose=True):
    for d in (S.ASSETS_DIR, S.TEXTURES_DIR, S.SPRITES_DIR, S.SOUNDS_DIR):
        os.makedirs(d, exist_ok=True)
    pygame.font.init()
    created = []
    for group, name, fn in GENERATORS:
        directory, files = S.ASSET_GROUPS[group]
        path = os.path.join(directory, files[name])
        if os.path.isfile(path) and not force:
            continue
        fn(path)
        created.append(path)
        if verbose:
            print("  +", os.path.relpath(path, S.BASE_DIR))
    if verbose:
        print(f"Готово: создано файлов — {len(created)}.")
    return created

if __name__ == "__main__":
    build_all(force="--force" in sys.argv)