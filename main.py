import math, random, sys, numpy as np, pygame, settings as S
from asset_loader import load_assets
from map_gen import (generate_map, FLOOR, EXIT_DOOR, TILE_TEXTURES,
                     FLOOR_TEXTURES, DECAL_SPRITES, DECAL_NONE)
from monsters import MONSTERS
from savegame import read as save_read, write as save_write, build_state
from net import Host, Client
from menu import menu

pygame.init()
screen = pygame.display.set_mode((S.WINDOW_W, S.WINDOW_H))
pygame.display.set_caption(S.TITLE)
clock = pygame.time.Clock()
assets = load_assets(auto_build=True)
font = pygame.font.Font(None, 22)
big_font = pygame.font.Font(None, 54)
IW, IH, SC = S.INTERNAL_W, S.INTERNAL_H, S.SCALE
canvas = pygame.Surface((IW, IH))
_GYY, _GXX = np.mgrid[0:IH, 0:IW]

def can_move(m, x, y, r=S.PLAYER_RADIUS):
    return all(not m.is_solid(x + dx * r, y + dy * r)
               for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))

def find_floor_cell(m, rng, exclude):
    cells = [(x, y) for y in range(m.height) for x in range(m.width)
             if m.tile(x, y) == FLOOR and (x, y) not in exclude]
    return rng.choice(cells) if cells else (m.width // 2, m.height // 2)

class Player:
    def __init__(self, x, y, name="игрок"):
        self.x, self.y, self.angle = x, y, 0.0
        self.name = name
        self.stamina, self.flashlight = S.STAMINA_MAX, S.FLASHLIGHT_MAX
        self.flash_on, self.hanger_cd, self.hanger_swing = True, 0.0, 0.0
        self.running, self.dead, self.grab, self.has_hanger = False, False, 0.0, False
        self.moving, self.want_hit, self.step_acc = False, False, 0.0
    def update(self, keys, dt, m, drain, hazard):
        self.moving = False
        if self.grab > 0:
            if keys[pygame.K_a] or keys[pygame.K_d] or keys[pygame.K_w] or keys[pygame.K_s]:
                self.grab = max(0.0, self.grab - dt * 1.5)
            else:
                self.grab = min(S.ENTITY_GRAB_TIME, self.grab + dt * 0.4)
            return
        dx = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
        dy = int(keys[pygame.K_s]) - int(keys[pygame.K_w])
        self.running = bool(dx or dy) and keys[pygame.K_LSHIFT] and self.stamina > S.STAMINA_MIN_TO_RUN
        if dx or dy:
            ln = math.hypot(dx, dy)
            dx, dy = dx / ln, dy / ln
            sp = (S.RUN_SPEED if self.running else S.WALK_SPEED) * (0.85 if hazard == "flood" else 1.0)
            nx, ny = self.x + dx * sp * dt, self.y + dy * sp * dt
            if can_move(m, nx, self.y):
                self.x = nx
            if can_move(m, self.x, ny):
                self.y = ny
            self.moving = True
            self.step_acc += sp * dt
            if self.step_acc >= S.STEP_DISTANCE:
                self.step_acc = 0.0
                assets.play("step", 0.7 if self.running else 0.35)
        self.stamina = (max(0, self.stamina - S.STAMINA_RUN_DRAIN * dt) if self.running
                        else min(S.STAMINA_MAX, self.stamina + S.STAMINA_REGEN * dt))
        if self.flash_on:
            self.flashlight = max(0, self.flashlight - S.FLASHLIGHT_DRAIN * drain * dt)
            if self.flashlight <= 0:
                self.flash_on = False
        self.hanger_cd = max(0, self.hanger_cd - dt)
        self.hanger_swing = max(0, self.hanger_swing - dt)
    def snapshot(self):
        d = {"x": self.x, "y": self.y, "angle": self.angle, "running": self.running,
             "dead": self.dead, "has_hanger": self.has_hanger}
        if self.want_hit:
            d["hit"] = True
            self.want_hit = False
        return d

class Monster:
    def __init__(self, x, y, kind, hostile=False):
        self.x, self.y, self.kind = x, y, kind
        self.type = MONSTERS[kind]
        self.hostile = hostile or self.type.hostile
        self.health, self.stun = self.type.health, 0.0
        self.angle = random.uniform(0, 6.28)
        self.tx, self.ty, self.wt = x, y, 0.0
    def update(self, dt, p, ms, m, sm):
        if self.stun > 0:
            self.stun -= dt
            return
        d = math.hypot(p.x - self.x, p.y - self.y)
        b = self.type.behavior
        chased = False
        if b == "companion":
            self.tx, self.ty = p.x, p.y
            chased = d > 1.5
        elif b == "light_shy":
            lit = p.flash_on and p.flashlight > 0 and d < S.FLASHLIGHT_RANGE
            if lit:
                da = abs(math.atan2(self.y - p.y, self.x - p.x) - p.angle)
                lit = min(da, 2 * math.pi - da) < S.FLASHLIGHT_CONE
            if lit:
                self.tx, self.ty = self.x + (self.x - p.x) * 3, self.y + (self.y - p.y) * 3
                chased = True
            elif d < self.type.sight_range and p.running:
                self.tx, self.ty = p.x, p.y
                chased = True
        elif b == "noise_flyer":
            if d < (self.type.hearing_range if p.running else self.type.hearing_range * 0.5):
                self.tx, self.ty = p.x, p.y
                chased = True
        elif b == "faceling":
            if self.hostile and d < self.type.hearing_range and p.moving:
                self.tx, self.ty = p.x, p.y
                chased = True
        elif b == "lure":
            pals = [x for x in ms if x.kind == "partypooper" and math.hypot(x.x - self.x, x.y - self.y) < 6]
            if pals:
                self.tx, self.ty = self.x + (self.x - pals[0].x) * 3, self.y + (self.y - pals[0].y) * 3
                chased = True
            elif d < self.type.sight_range:
                self.tx, self.ty = p.x, p.y
                chased = True
        else:
            if d < self.type.sight_range or (d < self.type.hearing_range and p.running):
                self.tx, self.ty = p.x, p.y
                chased = True
        if not chased:
            self.wt -= dt
            if self.wt <= 0 or math.hypot(self.tx - self.x, self.ty - self.y) < 0.5:
                self.wt = random.uniform(2, 5)
                a = random.uniform(0, 6.28)
                self.tx = self.x + math.cos(a) * random.uniform(2, 6)
                self.ty = self.y + math.sin(a) * random.uniform(2, 6)
        sp = (S.ENTITY_CHASE_SPEED if chased else S.ENTITY_PATROL_SPEED) * \
             (self.type.chase_mult if chased else self.type.patrol_mult) * sm
        dd = math.hypot(self.tx - self.x, self.ty - self.y)
        if dd > 0.1:
            ux, uy = (self.tx - self.x) / dd, (self.ty - self.y) / dd
            nx, ny = self.x + ux * sp * dt, self.y + uy * sp * dt
            if not m.is_solid(nx, self.y):
                self.x = nx
            if not m.is_solid(self.x, ny):
                self.y = ny
            self.angle = math.atan2(uy, ux)

def swing(p, ms, m):
    if not p.has_hanger:
        return
    p.hanger_cd = S.HANGER_COOLDOWN
    p.hanger_swing = S.HANGER_SWING_TIME
    p.stamina = max(0, p.stamina - S.HANGER_STAMINA_COST)
    assets.play("hit", 0.7)
    for mo in ms:
        if mo.health <= 0 or mo.kind == "partypooper":
            continue
        d = math.hypot(mo.x - p.x, mo.y - p.y)
        if d > S.HANGER_RANGE:
            continue
        da = abs(math.atan2(mo.y - p.y, mo.x - p.x) - p.angle)
        if min(da, 2 * math.pi - da) < S.HANGER_ARC:
            mo.health -= S.HANGER_DAMAGE
            mo.stun = S.HANGER_STUN_TIME * mo.type.stun_mult
            if mo.kind == "faceling":
                mo.hostile = True
            if d > 0.01:
                kx, ky = (mo.x - p.x) / d, (mo.y - p.y) / d
                nx, ny = mo.x + kx * S.HANGER_KNOCKBACK, mo.y + ky * S.HANGER_KNOCKBACK
                if not m.is_solid(nx, ny):
                    mo.x, mo.y = nx, ny

class _Proxy:
    pass

def _visible(m, px, py, rad, a0, a1, rays):
    vis = set()
    for i in range(rays):
        a = a0 + (a1 - a0) * (i / max(1, rays - 1))
        dx, dy = math.cos(a), math.sin(a)
        x, y = px, py
        for _ in range(int(rad * 4)):
            x += dx * 0.25
            y += dy * 0.25
            ix, iy = int(x), int(y)
            if not (0 <= ix < m.width and 0 <= iy < m.height):
                break
            if m.grid[iy, ix] != FLOOR:
                break
            vis.add((ix, iy))
    return vis

def _paint_cells(light, vis, sx, sy, ox, oy, mx, my, rad, strg):
    T = S.TILE_PX
    for ix, iy in vis:
        if ix < ox or ix >= mx or iy < oy or iy >= my:
            continue
        cx = ix + 0.5
        cy = iy + 0.5
        dist = math.hypot(cx - sx, cy - sy)
        if dist > rad:
            continue
        v = (1.0 - dist / rad) ** 1.5 * strg
        ppx = int(ix * T - ox)
        ppy = int(iy * T - oy)
        light[ppy:ppy + T, ppx:ppx + T] = np.maximum(light[ppy:ppy + T, ppx:ppx + T], v)

def _blur(light):
    k = np.array([[1, 1, 1], [1, 1, 1], [1, 1, 1]], float) / 9
    out = np.zeros_like(light)
    for _ in range(2):
        out[1:-1, 1:-1] = (light[1:-1, 1:-1] + light[:-2, 1:-1] + light[2:, 1:-1]
                           + light[1:-1, :-2] + light[1:-1, 2:] + light[:-2, :-2]
                           + light[2:, 2:] + light[:-2, 2:] + light[2:, :-2]) * k
        light = out
    return light

def render_light(p, m, ox, oy, t, hz):
    light = np.zeros((IH, IW), np.float32)
    mx = ox + IW
    my = oy + IH
    px = p.x * S.TILE_PX - ox
    py = p.y * S.TILE_PX - oy
    amb = m.level.ambient_radius * S.TILE_PX * (0.7 if hz == "blackout" else 1.0)
    _paint_cells(light, _visible(m, p.x, p.y, m.level.ambient_radius, 0, 2 * math.pi, 48),
                 p.x, p.y, ox, oy, mx, my, m.level.ambient_radius, 0.7)
    if p.flash_on and p.flashlight > 0:
        fl = 1.0 if p.flashlight > S.FLASHLIGHT_FLICKER_BELOW else 0.4 + 0.6 * abs(math.sin(t * 17))
        rad = S.FLASHLIGHT_RANGE * fl
        vis = _visible(m, p.x, p.y, rad, p.angle - S.FLASHLIGHT_CONE, p.angle + S.FLASHLIGHT_CONE, S.LIGHT_RAYS)
        _paint_cells(light, vis, p.x, p.y, ox, oy, mx, my, rad, 1.0)
    for l in m.lamps:
        if l.mode == "dead":
            continue
        if abs(l.x - p.x) > 16 or abs(l.y - p.y) > 12:
            continue
        if l.mode == "flicker" and math.sin(t * 23 + l.x * 7) < -0.6:
            continue
        r = l.radius * (0.7 + 0.3 * abs(math.sin(t * 9 + l.y))) if l.mode == "flicker" else l.radius
        vis = _visible(m, l.x, l.y, r, 0, 2 * math.pi, 64)
        _paint_cells(light, vis, l.x, l.y, ox, oy, mx, my, r, 0.95)
    light = _blur(light)
    T = S.TILE_PX
    for iy in range(max(0, int(oy / T)), min(m.height, int(my / T) + 1)):
        for ix in range(max(0, int(ox / T)), min(m.width, int(mx / T) + 1)):
            if m.grid[iy, ix] != FLOOR:
                ppy = int(iy * T - oy)
                ppx = int(ix * T - ox)
                light[ppy:ppy + T, ppx:ppx + T] = 0
    base = 250 if hz == "blackout" else 200
    alpha = (base * (1.0 - np.clip(light, 0, 1))).astype(np.uint8)
    mask = np.zeros((IH, IW, 4), np.uint8)
    mask[..., 3] = alpha
    return pygame.image.frombuffer(mask.tobytes(), (IW, IH), "RGBA")

def apply_hz(hz, p, ox, oy, t):
    if hz == "fog":
        px = p.x * S.TILE_PX - ox
        py = p.y * S.TILE_PX - oy
        a = np.clip((np.hypot(_GXX - px, _GYY - py) - 60) / 160, 0, 1) ** 1.5 * 170
        s = np.zeros((IH, IW, 4), np.uint8)
        s[..., 0:3] = (165, 170, 180)
        s[..., 3] = a.astype(np.uint8)
        canvas.blit(pygame.image.frombuffer(s.tobytes(), (IW, IH), "RGBA"), (0, 0))
    elif hz == "steam":
        yy = (_GYY + int(t * 14)) % IH
        a = np.clip((np.sin(_GXX * 0.05 + t) * np.cos(yy * 0.06) + 0.3) * 90, 0, 90).astype(np.uint8)
        s = np.zeros((IH, IW, 4), np.uint8)
        s[..., 0:3] = (210, 215, 220)
        s[..., 3] = a
        canvas.blit(pygame.image.frombuffer(s.tobytes(), (IW, IH), "RGBA"), (0, 0))
    elif hz == "cold":
        e = np.minimum(np.minimum(_GXX, _GYY), np.minimum(IW - 1 - _GXX, IH - 1 - _GYY))
        a = np.clip((12 - e) * 14, 0, 150).astype(np.uint8)
        s = np.zeros((IH, IW, 4), np.uint8)
        s[..., 0:3] = (150, 190, 220)
        s[..., 3] = a
        canvas.blit(pygame.image.frombuffer(s.tobytes(), (IW, IH), "RGBA"), (0, 0))

def camera(m, p):
    mw, mh = m.width * S.TILE_PX, m.height * S.TILE_PX
    cx = p.x * S.TILE_PX - IW / 2
    cy = p.y * S.TILE_PX - IH / 2
    cx = max(0, min(cx, mw - IW)) if mw > IW else -(IW - mw) / 2
    cy = max(0, min(cy, mh - IH)) if mh > IH else -(IH - mh) / 2
    return cx, cy

def draw_map(m, p, ms, taken, hp, picked, remotes, ox, oy, t, hz):
    canvas.fill((10, 10, 10))
    x0 = max(0, int(ox / S.TILE_PX) - 1)
    x1 = min(m.width, int((ox + IW) / S.TILE_PX) + 2)
    y0 = max(0, int(oy / S.TILE_PX) - 1)
    y1 = min(m.height, int((oy + IH) / S.TILE_PX) + 2)
    for ty in range(y0, y1):
        for tx in range(x0, x1):
            tile = m.tile(tx, ty)
            ppx = int(tx * S.TILE_PX - ox)
            ppy = int(ty * S.TILE_PX - oy)
            if tile == FLOOR:
                canvas.blit(assets.tiles[FLOOR_TEXTURES[int(m.floors[ty, tx])]], (ppx, ppy))
                dec = int(m.decals[ty, tx])
                if dec != DECAL_NONE:
                    dn = DECAL_SPRITES[dec]
                    if dn in assets.tiles:
                        canvas.blit(assets.tiles[dn], (ppx, ppy))
            else:
                tn = TILE_TEXTURES.get(tile)
                if tn:
                    canvas.blit(assets.tiles[tn], (ppx, ppy))
    for i, (bx, by) in enumerate(m.batteries):
        if i in taken:
            continue
        spr = assets.sprites["battery"]
        canvas.blit(spr, (int(bx * S.TILE_PX - ox) - spr.get_width() // 2,
                          int(by * S.TILE_PX - oy) - spr.get_height() // 2))
    if not picked and hp:
        spr = assets.sprites["hanger_idle"]
        canvas.blit(spr, spr.get_rect(center=(int(hp[0] * S.TILE_PX - ox), int(hp[1] * S.TILE_PX - oy))))
    for mo in ms:
        spr = assets.sprites[mo.type.sprite]
        rot = pygame.transform.rotozoom(spr, -math.degrees(mo.angle), mo.type.size_px / S.MONSTER_CANVAS)
        if mo.stun > 0:
            rot = rot.copy()
            rot.set_alpha(140)
        canvas.blit(rot, rot.get_rect(center=(int(mo.x * S.TILE_PX - ox), int(mo.y * S.TILE_PX - oy))))
    for rp in remotes:
        rot = pygame.transform.rotozoom(assets.sprites["player"], -math.degrees(rp["angle"]), 0.6)
        if rp.get("dead"):
            rot = rot.copy()
            rot.set_alpha(90)
        canvas.blit(rot, rot.get_rect(center=(int(rp["x"] * S.TILE_PX - ox), int(rp["y"] * S.TILE_PX - oy))))
        nm = font.render(rp["name"], True, (200, 200, 160))
        canvas.blit(nm, nm.get_rect(center=(int(rp["x"] * S.TILE_PX - ox), int(rp["y"] * S.TILE_PX - oy) - 18)))
    ppx = int(p.x * S.TILE_PX - ox)
    ppy = int(p.y * S.TILE_PX - oy)
    rot = pygame.transform.rotozoom(assets.sprites["player"], -math.degrees(p.angle), 0.6)
    canvas.blit(rot, rot.get_rect(center=(ppx, ppy)))
    if p.has_hanger:
        hspr = assets.sprites["hanger_hit" if p.hanger_swing > 0 else "hanger_idle"]
        hrot = pygame.transform.rotozoom(hspr, -math.degrees(p.angle), 0.5)
        canvas.blit(hrot, hrot.get_rect(center=(ppx, ppy)))
    tint = np.array(m.level.tint, float)
    shade = pygame.Surface((IW, IH))
    shade.fill((int(tint[0] * 255), int(tint[1] * 255), int(tint[2] * 255)))
    canvas.blit(shade, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    canvas.blit(render_light(p, m, ox, oy, t, hz), (0, 0))
    apply_hz(hz, p, ox, oy, t)
    for mo in ms:
        if mo.type.glow:
            g = pygame.transform.rotozoom(assets.sprites[mo.type.glow], -math.degrees(mo.angle), mo.type.size_px / S.MONSTER_CANVAS)
            canvas.blit(g, g.get_rect(center=(int(mo.x * S.TILE_PX - ox), int(mo.y * S.TILE_PX - oy))),
                        special_flags=pygame.BLEND_RGB_ADD)

def draw_hud(p, m, elapsed, danger, remotes):
    pygame.draw.rect(screen, (40, 40, 40), (10, 10, 154, 10))
    pygame.draw.rect(screen, S.HUD_STAMINA, (12, 12, 150 * p.stamina / S.STAMINA_MAX, 6))
    pygame.draw.rect(screen, (40, 40, 40), (10, 24, 154, 10))
    col = S.HUD_WARN if p.flashlight < 15 else S.HUD_BATTERY
    pygame.draw.rect(screen, col, (12, 26, 150 * p.flashlight / S.FLASHLIGHT_MAX, 6))
    screen.blit(font.render(m.level.title, True, S.HUD_COLOR), (10, 40))
    screen.blit(font.render(f"{int(elapsed // 60):02d}:{int(elapsed % 60):02d}", True, S.HUD_COLOR), (10, 58))
    if not p.has_hanger:
        screen.blit(font.render("НАЙДИ ВЕШАЛКУ!", True, S.HUD_WARN), (10, 74))
    for i, rp in enumerate(remotes):
        st = "жив" if not rp.get("dead") else "МЁРТВ"
        screen.blit(font.render(f"{rp['name']}: {st}", True, S.HUD_COLOR if not rp.get("dead") else S.HUD_WARN),
                    (180, 10 + i * 18))
    if danger > 0.3:
        pulse = (math.sin(pygame.time.get_ticks() * 0.012) + 1) / 2
        red = pygame.Surface((S.WINDOW_W, S.WINDOW_H), pygame.SRCALPHA)
        red.fill((120, 0, 0, int(danger * pulse * 60)))
        screen.blit(red, (0, 0))
    if p.grab > 0:
        txt = font.render("ЖМИ WASD ЧТОБЫ ВЫРВАТЬСЯ!", True, S.HUD_WARN)
        screen.blit(txt, txt.get_rect(center=(S.WINDOW_W // 2, S.WINDOW_H - 60)))

def render_minimap(p, m, visited):
    mm = pygame.Surface((S.MINIMAP_TILES * S.MINIMAP_PX, S.MINIMAP_TILES * S.MINIMAP_PX), pygame.SRCALPHA)
    mm.fill((0, 0, 0, 150))
    cx, cy = int(p.x), int(p.y)
    half = S.MINIMAP_TILES // 2
    for dy in range(-half, half + 1):
        for dx in range(-half, half + 1):
            if not visited.get((cx + dx, cy + dy), False):
                continue
            tile = m.tile(cx + dx, cy + dy)
            col = (90, 84, 40, 200) if tile == FLOOR else (60, 220, 90, 255) if tile == EXIT_DOOR else (40, 38, 26, 220)
            pygame.draw.rect(mm, col, ((dx + half) * S.MINIMAP_PX, (dy + half) * S.MINIMAP_PX, S.MINIMAP_PX, S.MINIMAP_PX))
    pygame.draw.circle(mm, (255, 230, 90, 255), (half * S.MINIMAP_PX + 1, half * S.MINIMAP_PX + 1), 2)
    screen.blit(mm, (S.WINDOW_W - mm.get_width() - 10, 10))

def reveal(visited, p):
    cx, cy = int(p.x), int(p.y)
    for dy in range(-S.MINIMAP_REVEAL, S.MINIMAP_REVEAL + 1):
        for dx in range(-S.MINIMAP_REVEAL, S.MINIMAP_REVEAL + 1):
            if dx * dx + dy * dy <= S.MINIMAP_REVEAL ** 2:
                visited[(cx + dx, cy + dy)] = True

def vhs_glitch(danger):
    if danger <= 0.05 or random.random() >= danger * 0.6:
        return
    for _ in range(int(2 + danger * 6)):
        y = random.randrange(IH)
        h = random.randint(1, 4)
        canvas.blit(canvas, (random.randint(-int(6 * danger), int(6 * danger)), y), (0, y, IW, h))

def game_loop(m, p, ms, taken, elapsed, hp, net=None):
    visited, picked = {}, False
    bt = m.level.bacteria_delay
    at = 0.0
    hum = assets.play("hum", 0.4, loops=-1)
    remotes = []
    while True:
        dt = min(clock.tick(S.FPS) / 1000.0, 0.05)
        elapsed += dt
        t = pygame.time.get_ticks() / 1000.0
        hz = m.level.hazard
        keys = pygame.key.get_pressed()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return ("quit", m, p, ms, taken, elapsed, hp)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return ("pause", m, p, ms, taken, elapsed, hp)
                if event.key == pygame.K_f and p.flashlight > 0:
                    p.flash_on = not p.flash_on
                if event.key == pygame.K_F5 and net is None:
                    save_game(m, p, ms, taken, elapsed)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if p.hanger_cd <= 0 and p.stamina >= S.HANGER_STAMINA_COST and p.grab <= 0:
                    if isinstance(net, Client):
                        p.want_hit = True
                    else:
                        swing(p, ms, m)
        mx, my = pygame.mouse.get_pos()
        ox, oy = camera(m, p)
        p.angle = math.atan2(my / SC - IH / 2, mx / SC - IW / 2)
        p.update(keys, dt, m, m.level.flashlight_drain_mult, hz)

        if isinstance(net, Client):
            st = net.get_state()
            if st:
                if st.get("level") != m.level.number or st.get("seed") != m.seed:
                    m = generate_map(st["seed"], st["level"])
                    p.x, p.y = m.spawn_points[net.slot]
                players = {int(k): v for k, v in st.get("players", {}).items()}
                ms = [Monster(e["x"], e["y"], e["kind"]) for e in st.get("entities", [])]
                for mm, e in zip(ms, st.get("entities", [])):
                    mm.stun, mm.angle = e.get("stun", 0), e.get("angle", 0)
                taken = set(st.get("batteries", []))
                picked = st.get("hanger_picked", picked)
                if picked:
                    p.has_hanger = True
                h = st.get("hanger_pos")
                hp = (h[0], h[1]) if h else hp
                elapsed = st.get("elapsed", elapsed)
                remotes = [dict(v, slot=k) for k, v in players.items() if k != net.slot]
                if players.get(net.slot, {}).get("dead"):
                    p.dead = True
            net.send_input(p.snapshot())
        elif isinstance(net, Host):
            net.players[0].update(p.snapshot())
            for slot in net.pop_hits():
                pl = net.players.get(slot)
                if not pl or not pl.get("has_hanger"):
                    continue
                pr = _Proxy()
                pr.x, pr.y, pr.angle = pl["x"], pl["y"], pl["angle"]
                pr.has_hanger = True
                pr.hanger_cd = 0
                pr.hanger_swing = 0
                pr.stamina = S.HANGER_STAMINA_COST
                swing(pr, ms, m)
            if not picked and hp and math.hypot(hp[0] - p.x, hp[1] - p.y) < S.HANGER_PICKUP_RADIUS:
                p.has_hanger = True
                picked = True
            if bt is not None:
                bt -= dt
                if bt <= 0:
                    ms.append(Monster(*m.bacteria_spawn, "bacteria"))
                    assets.play("scream", 0.6)
                    bt = None
            for i, (bx, by) in enumerate(m.batteries):
                if i in taken:
                    continue
                if math.hypot(bx - p.x, by - p.y) < S.BATTERY_PICKUP_RADIUS:
                    taken.add(i)
                    p.flashlight = min(S.FLASHLIGHT_MAX, p.flashlight + S.BATTERY_RESTORE)
            players = net.get_players()
            remotes = [dict(v, slot=k) for k, v in players.items() if k != 0]
            for rp in remotes:
                if not rp.get("has_hanger") and not picked and hp and math.hypot(hp[0] - rp["x"], hp[1] - rp["y"]) < S.HANGER_PICKUP_RADIUS:
                    rp["has_hanger"] = True
                    picked = True
                for i, (bx, by) in enumerate(m.batteries):
                    if i in taken:
                        continue
                    if math.hypot(bx - rp["x"], by - rp["y"]) < S.BATTERY_PICKUP_RADIUS:
                        taken.add(i)
            allp = [p] + [type("RP", (), {"x": r["x"], "y": r["y"], "angle": r["angle"],
                "running": r["running"], "moving": r["running"], "flash_on": False,
                "flashlight": 0, "dead": r.get("dead", False)})() for r in remotes]
            for mo in ms:
                mo.update(dt, allp, ms, m, m.level.entity_speed_mult)
            ms = [mo for mo in ms if mo.health > 0]
            for rp in remotes:
                if rp.get("dead"):
                    continue
                for mo in ms:
                    if mo.hostile and math.hypot(mo.x - rp["x"], mo.y - rp["y"]) < mo.type.grab_range:
                        rp["dead"] = True
                        assets.play("scream", 0.8)
            for mo in ms:
                if mo.hostile and math.hypot(mo.x - p.x, mo.y - p.y) < mo.type.grab_range and p.grab <= 0:
                    p.grab = S.ENTITY_GRAB_TIME
                    assets.play("scream", 0.8)
            net.set_state({"entities": [{"kind": mo.kind, "x": mo.x, "y": mo.y, "stun": mo.stun, "angle": mo.angle} for mo in ms],
                           "batteries": sorted(taken), "elapsed": elapsed,
                           "hanger_pos": list(hp) if hp else None, "hanger_picked": picked})
        else:
            if bt is not None:
                bt -= dt
                if bt <= 0:
                    ms.append(Monster(*m.bacteria_spawn, "bacteria"))
                    assets.play("scream", 0.6)
                    bt = None
            for mo in ms:
                mo.update(dt, p, ms, m, m.level.entity_speed_mult)
            ms = [mo for mo in ms if mo.health > 0]
            for mo in ms:
                if mo.hostile and math.hypot(mo.x - p.x, mo.y - p.y) < mo.type.grab_range and p.grab <= 0:
                    p.grab = S.ENTITY_GRAB_TIME
                    assets.play("scream", 0.8)
            for i, (bx, by) in enumerate(m.batteries):
                if i in taken:
                    continue
                if math.hypot(bx - p.x, by - p.y) < S.BATTERY_PICKUP_RADIUS:
                    taken.add(i)
                    p.flashlight = min(S.FLASHLIGHT_MAX, p.flashlight + S.BATTERY_RESTORE)
            if not picked and hp and math.hypot(hp[0] - p.x, hp[1] - p.y) < S.HANGER_PICKUP_RADIUS:
                p.has_hanger = True
                picked = True

        at += dt
        if at >= S.AUTOSAVE_SEC and net is None:
            at = 0.0
            save_game(m, p, ms, taken, elapsed)
        reveal(visited, p)
        danger = max((max(0, 1 - math.hypot(mo.x - p.x, mo.y - p.y) / 8)
                      for mo in ms if mo.hostile), default=0)
        if m.tile(int(p.x), int(p.y)) == EXIT_DOOR:
            if isinstance(net, Host):
                nl = m.level.number + 1
                ns = random.randint(1, 2 ** 31 - 1)
                net.seed, net.level = ns, nl
                m = generate_map(ns, nl)
                p = Player(*m.spawn_points[0], p.name)
                ms = [Monster(ex, ey, k) for ex, ey, k in m.entity_spawns]
                ex = set(m.entity_spawns[:3]) | {m.exit_approach} | {(int(p.x), int(p.y))}
                c = find_floor_cell(m, random.Random(ns + 777), ex)
                hp = (c[0] + 0.5, c[1] + 0.5)
                taken = set()
                picked = False
                bt = m.level.bacteria_delay
                elapsed = 0.0
            elif net is None:
                return ("next", m, p, ms, taken, elapsed, hp)
        if p.dead:
            return ("dead", m, p, ms, taken, elapsed, hp)

        draw_map(m, p, ms, taken, hp, picked, remotes, ox, oy, t, hz)
        vhs_glitch(danger)
        screen.fill((0, 0, 0))
        screen.blit(pygame.transform.scale(canvas, (S.WINDOW_W, S.WINDOW_H)), (0, 0))
        draw_hud(p, m, elapsed, danger, remotes)
        render_minimap(p, m, visited)
        pygame.display.flip()

def save_game(m, p, ms, taken, elapsed):
    ents = [{"kind": mo.kind, "x": mo.x, "y": mo.y, "health": mo.health, "stun": mo.stun} for mo in ms]
    state = build_state("solo", m.level.number, m.seed, [{"name": "player", "x": p.x, "y": p.y, "angle": p.angle,
        "stamina": p.stamina, "flashlight": p.flashlight, "flash_on": p.flash_on, "has_hanger": p.has_hanger}],
        ents, taken, elapsed)
    try:
        save_write(state)
    except Exception:
        pass

def load_game():
    state = save_read()
    m = generate_map(state["seed"], state["level"])
    d = state["players"][0]
    p = Player(d["x"], d["y"])
    p.angle, p.stamina = d["angle"], d["stamina"]
    p.flashlight, p.flash_on, p.has_hanger = d["flashlight"], d["flash_on"], d.get("has_hanger", False)
    ms = []
    for e in state["entities"]:
        mo = Monster(e["x"], e["y"], e["kind"])
        mo.health, mo.stun = e["health"], e["stun"]
        ms.append(mo)
    hp = (m.width // 2, m.height // 2) if not p.has_hanger else None
    return m, p, ms, set(state["batteries_taken"]), state.get("elapsed", 0.0), hp

def new_game(level=0, name="игрок"):
    seed = random.randint(1, 2 ** 31 - 1)
    m = generate_map(seed, level)
    p = Player(*m.spawn_points[0], name)
    ms = [Monster(ex, ey, k, not (k == "faceling" and not m.level.theme.faceling_hostile))
          for ex, ey, k in m.entity_spawns]
    ex = set(m.entity_spawns[:3]) | {m.exit_approach} | {(int(p.x), int(p.y))}
    c = find_floor_cell(m, random.Random(seed + 777), ex)
    return m, p, ms, set(), 0.0, (c[0] + 0.5, c[1] + 0.5), seed

def overlay(text, sub=""):
    s = pygame.Surface((S.WINDOW_W, S.WINDOW_H), pygame.SRCALPHA)
    s.fill((0, 0, 0, 180))
    screen.blit(s, (0, 0))
    t = big_font.render(text, True, S.HUD_COLOR)
    screen.blit(t, t.get_rect(center=(S.WINDOW_W // 2, S.WINDOW_H // 2 - 20)))
    if sub:
        u = font.render(sub, True, S.HUD_COLOR)
        screen.blit(u, u.get_rect(center=(S.WINDOW_W // 2, S.WINDOW_H // 2 + 20)))
    pygame.display.flip()

def wait_enter():
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN):
                return
        pygame.display.flip()
        clock.tick(30)

def pause_menu():
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "resume"
                if event.key == pygame.K_q:
                    return "quit"
        overlay("ПАУЗА", "ESC продолжить · Q выйти")
        clock.tick(30)

if __name__ == "__main__":
    res = menu()
    if res and res[0] in ("new", "host"):
        m, p, ms, taken, elapsed, hp, seed = new_game(res[1], "хост")
        net = Host(S.DEFAULT_PORT, seed, res[1]) if res[0] == "host" else None
        try:
            while True:
                kind, m, p, ms, taken, elapsed, hp = game_loop(m, p, ms, taken, elapsed, hp, net)
                if kind == "quit":
                    break
                if kind == "dead":
                    overlay("ВЫ ПОГИБЛИ", "Enter — меню")
                    wait_enter()
                    break
                if kind == "pause":
                    if net:
                        net.close()
                        net = None
                    if pause_menu() == "quit":
                        break
                    continue
                if kind == "next":
                    break
        finally:
            if net:
                net.close()
    elif res and res[0] == "join":
        try:
            net = Client(res[1], S.DEFAULT_PORT)
            m = generate_map(net.seed, net.level)
            p = Player(*m.spawn_points[net.slot])
            while True:
                kind, m, p, ms, taken, elapsed, hp = game_loop(m, p, [], set(), 0.0, None, net)
                if kind in ("quit", "dead"):
                    if kind == "dead":
                        overlay("ВЫ ПОГИБЛИ", "Enter — меню")
                        wait_enter()
                    break
                if kind == "pause":
                    if pause_menu() == "quit":
                        break
        except Exception as e:
            print("Не удалось подключиться:", e)
    elif res and res[0] == "load":
        m, p, ms, taken, elapsed, hp = load_game()
        while True:
            kind, m, p, ms, taken, elapsed, hp = game_loop(m, p, ms, taken, elapsed, hp)
            if kind in ("quit", "dead", "next"):
                if kind == "dead":
                    overlay("ВЫ ПОГИБЛИ", "Enter — меню")
                    wait_enter()
                break
            if kind == "pause":
                if pause_menu() == "quit":
                    break
    pygame.quit()
    sys.exit()