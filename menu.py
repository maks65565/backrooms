import time
import random
import numpy as np
import pygame
import settings as S
from levels import get_level
from map_gen import generate_map, FLOOR, EXIT_DOOR
from savegame import exists as save_exists, read as save_read, describe as save_describe

def _wall_surface():
    n, m = S.INTERNAL_W, S.INTERNAL_H
    y, x = np.mgrid[0:m, 0:n]
    img = np.full((m, n, 3), (198, 178, 74), float)
    img[(x // 8) % 2 == 0] *= 0.94
    d = np.abs((x % 16) - 8) + np.abs((y % 16) - 8)
    img[np.abs(d - 5) < 1.2] *= 0.80
    img += np.random.default_rng(7).normal(0, 5, (m, n, 1))
    arr = np.clip(img, 0, 255).astype(np.uint8)
    surf = pygame.surfarray.make_surface(np.ascontiguousarray(arr.swapaxes(0, 1)))
    return pygame.transform.scale(surf, (S.WINDOW_W, S.WINDOW_H))

WALL = _wall_surface()
_GY, _GX = np.mgrid[0:S.WINDOW_H, 0:S.WINDOW_W]
_V = np.clip((_GX - S.WINDOW_W / 2) ** 2 + (_GY - S.WINDOW_H / 2) ** 2, 0, 1e9)
_V = (np.clip((np.sqrt(_V) - S.WINDOW_W * 0.30) / (S.WINDOW_W * 0.40), 0, 1) ** 2 * 200).astype(np.uint8)

def _vignette():
    s = np.zeros((S.WINDOW_H, S.WINDOW_W, 4), np.uint8)
    s[..., 3] = _V
    return pygame.image.frombuffer(s.tobytes(), (S.WINDOW_W, S.WINDOW_H), "RGBA")

VIGN = _vignette()

def _bg(screen, t):
    ox = int(t * 6) % S.WINDOW_W
    screen.blit(WALL, (-ox, 0))
    screen.blit(WALL, (S.WINDOW_W - ox, 0))
    sh = pygame.Surface((S.WINDOW_W, S.WINDOW_H), pygame.SRCALPHA)
    sh.fill((0, 0, 0, 160))
    screen.blit(sh, (0, 0))
    for i in range(3):
        lx = S.WINDOW_W * (i + 0.5) / 3
        fl = 0.5 + 0.5 * abs(np.sin(t * (2.3 + i) + i))
        if np.sin(t * 11 + i * 3) < -0.7:
            fl = 0.1
        g = pygame.Surface((300, 300), pygame.SRCALPHA)
        pygame.draw.circle(g, (255, 240, 180, int(60 * fl)), (150, 150), 150)
        screen.blit(g, (lx - 150, 120 - 150), special_flags=pygame.BLEND_RGB_ADD)
    for y in range(0, S.WINDOW_H, 3):
        pygame.draw.line(screen, (0, 0, 0, 60), (0, y), (S.WINDOW_W, y))
    screen.blit(VIGN, (0, 0))

def _title(screen, t):
    f = pygame.font.Font(None, 84)
    j = int(2 * abs(np.sin(t * 7))) if np.sin(t * 23) > 0.9 else 0
    for col, off in (((255, 60, 60), (-j, 0)), ((60, 200, 255), (j, 0)), (S.HUD_COLOR, (0, 0))):
        r = f.render("BACKROOMS", True, col).get_rect(center=(S.WINDOW_W // 2 + off[0], 110 + off[1]))
        screen.blit(f.render("BACKROOMS", True, col), r)

def _render_level_bg(screen, m, t, glitch):
    ts = 8
    cam_x = (t * 10) % (m.width * ts) - S.WINDOW_W / 2
    cam_y = (t * 5) % (m.height * ts) - S.WINDOW_H / 2
    for ty in range(m.height):
        for tx in range(m.width):
            px = int(tx * ts - cam_x)
            py = int(ty * ts - cam_y)
            if px < -ts or px > S.WINDOW_W or py < -ts or py > S.WINDOW_H:
                continue
            tile = m.tile(tx, ty)
            if tile == FLOOR:
                col = (180, 160, 80)
            elif tile == EXIT_DOOR:
                col = (60, 180, 90)
            else:
                col = (80, 70, 50)
            pygame.draw.rect(screen, col, (px, py, ts, ts))
    if glitch:
        for _ in range(20):
            y = random.randint(0, S.WINDOW_H - 10)
            h = random.randint(2, 10)
            off = random.randint(-30, 30)
            try:
                surf = screen.subsurface((0, y, S.WINDOW_W, h)).copy()
                screen.blit(surf, (off, y))
            except Exception:
                pass
        noise = pygame.Surface((S.WINDOW_W, S.WINDOW_H), pygame.SRCALPHA)
        noise.fill((255, 255, 255, random.randint(20, 60)))
        screen.blit(noise, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

def _camera_overlay(screen, t, idx):
    for y in range(0, S.WINDOW_H, 2):
        pygame.draw.line(screen, (0, 0, 0, 80), (0, y), (S.WINDOW_W, y))
    pygame.draw.circle(screen, (255, 0, 0), (30, 30), 8)
    screen.blit(pygame.font.Font(None, 24).render("REC", True, (255, 0, 0)), (45, 22))
    ts = time.strftime("%Y.%m.%d %H:%M:%S", time.localtime(t))
    screen.blit(pygame.font.Font(None, 20).render(ts, True, (200, 200, 200)), (S.WINDOW_W - 200, 20))
    screen.blit(pygame.font.Font(None, 22).render(f"CAM {idx + 1:02d}", True, (200, 200, 200)), (20, S.WINDOW_H - 40))
    lv = get_level(idx)
    screen.blit(pygame.font.Font(None, 22).render(lv.name, True, (200, 200, 200)), (20, S.WINDOW_H - 60))

def _buttons(screen, items, sel, level_sel):
    bf = pygame.font.Font(None, 36)
    mf = pygame.font.Font(None, 20)
    sf = pygame.font.Font(None, 18)
    y0 = S.WINDOW_H // 2 - 80
    rects = []
    for i, text in enumerate(items):
        r = pygame.Rect(S.WINDOW_W // 2 - 100, y0 + i * 50, 200, 40)
        if i == sel:
            pygame.draw.rect(screen, (60, 50, 30, 220), r)
            pygame.draw.rect(screen, (200, 180, 100), r, 2)
            col = (255, 240, 150)
        else:
            pygame.draw.rect(screen, (30, 25, 15, 180), r)
            pygame.draw.rect(screen, (120, 110, 80), r, 1)
            col = (180, 170, 140)
        s = bf.render(text, True, col)
        screen.blit(s, s.get_rect(center=r.center))
        rects.append(r)
    lv = get_level(level_sel)
    info = f"Старт: Ур. {level_sel} · {lv.name} · {lv.hazard}   (←→)"
    is_ = mf.render(info, True, (180, 170, 140))
    ir = is_.get_rect(center=(S.WINDOW_W // 2, S.WINDOW_H - 80))
    pygame.draw.rect(screen, (0, 0, 0, 150), ir.inflate(20, 10))
    screen.blit(is_, ir)
    h = sf.render("↑↓ выбор · Enter OK", True, (150, 150, 130))
    screen.blit(h, h.get_rect(center=(S.WINDOW_W // 2, S.WINDOW_H - 20)))
    return rects

def menu():
    pygame.mouse.set_visible(True)
    screen = pygame.display.get_surface()
    clock = pygame.time.Clock()
    base = int(time.time())
    data = [(generate_map(base + i * 1000, i), i) for i in range(3)]
    cam = 0
    last = time.time()
    glitch = 0.0
    sel = 0
    level = 0
    while True:
        t = time.time()
        dt = clock.tick(S.FPS) / 1000.0
        g = glitch > 0
        if t - last > 10.0 and not g:
            glitch = 0.5
            cam = (cam + 1) % len(data)
            last = t
        m, idx = data[cam]
        _bg(screen, t)
        _render_level_bg(screen, m, t, g)
        _camera_overlay(screen, t, idx)
        _title(screen, t)
        items = ["Новая игра"]
        if save_exists():
            items.append("Продолжить")
        items += ["Создать кооп", "Подключиться", "Выход"]
        rects = _buttons(screen, items, sel, level)
        mx, my = pygame.mouse.get_pos()
        for i, r in enumerate(rects):
            if r.collidepoint(mx, my):
                sel = i
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return ("quit",)
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_UP:
                    sel = (sel - 1) % len(items)
                elif e.key == pygame.K_DOWN:
                    sel = (sel + 1) % len(items)
                elif e.key == pygame.K_LEFT:
                    level = max(0, level - 1)
                elif e.key == pygame.K_RIGHT:
                    level = min(29, level + 1)
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    return _act(items[sel], level)
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for i, r in enumerate(rects):
                    if r.collidepoint(mx, my):
                        return _act(items[i], level)
        if glitch > 0:
            glitch -= dt
        pygame.display.flip()

def _act(item, level):
    if item == "Выход":
        return ("quit",)
    if item == "Подключиться":
        ip = _ip_dialog()
        return ("join", ip, level) if ip else None
    return ({"Новая игра": "new", "Продолжить": "load", "Создать кооп": "host"}[item], level)

def _ip_dialog():
    screen = pygame.display.get_surface()
    clock = pygame.time.Clock()
    buf = ""
    f = pygame.font.Font(None, 32)
    sf = pygame.font.Font(None, 20)
    while True:
        t = time.time()
        _bg(screen, t)
        p = f.render("Введи IP хоста:", True, (200, 200, 200))
        screen.blit(p, p.get_rect(center=(S.WINDOW_W // 2, S.WINDOW_H // 2 - 60)))
        cur = "|" if int(t * 3) % 2 else " "
        b = f.render(buf + cur, True, (255, 255, 200))
        r = b.get_rect(center=(S.WINDOW_W // 2, S.WINDOW_H // 2))
        pygame.draw.rect(screen, (40, 40, 40), r.inflate(20, 10))
        screen.blit(b, r)
        h = sf.render("Enter — OK · Esc — назад", True, (150, 150, 130))
        screen.blit(h, h.get_rect(center=(S.WINDOW_W // 2, S.WINDOW_H // 2 + 60)))
        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return None
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    return None
                if e.key == pygame.K_BACKSPACE:
                    buf = buf[:-1]
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if buf.count(".") == 3 and buf.replace(".", "").isdigit():
                        return buf
                elif e.unicode and (e.unicode.isdigit() or e.unicode == ".") and len(buf) < 15:
                    buf += e.unicode
        clock.tick(S.FPS)