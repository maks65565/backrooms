"""Процедурная генерация карты.

Карта определяется парой (seed, level): по сети и в сохранении достаточно
передать эти два числа. Этапы: лабиринт (DFS) -> широкие коридоры -> комнаты
девяти типов с материалами пола -> петли -> старт, дверь EXIT, батарейки,
сущности -> мебель, варианты стен, декали на полу, потолочные лампы.
"""
import math
import random
from collections import deque
from dataclasses import dataclass

import numpy as np

import settings as S
from levels import LevelConfig, get_level
from monsters import pick_roster

# --- типы клеток (grid[y, x]); всё, кроме FLOOR, непроходимо
(FLOOR, WALL, EXIT_DOOR, PILLAR, CRATE, DESK, WALL_TORN, CABINET, SERVER,
 VENDING, LOCKER, PLANT, SHELF, WALL_PIPE, WALL_VENT) = range(15)

# --- материал пола (floors[y, x]), важен только для клеток FLOOR
F_CARPET, F_TILE, F_CONCRETE, F_PARQUET = range(4)

# --- декали на полу (проходимы, только рисуются)
(DECAL_NONE, DECAL_STAIN, DECAL_PUDDLE, DECAL_DEBRIS, DECAL_RUG, DECAL_CRACK,
 DECAL_CABLE, DECAL_BLOOD, DECAL_GRATE, DECAL_GLASS,
 DECAL_FOOTPRINTS) = range(11)

# клетка -> ключ в assets.textures / материал -> текстура / декаль -> спрайт
TILE_TEXTURES = {
    WALL: "wall", EXIT_DOOR: "exit_door", PILLAR: "pillar", CRATE: "crate",
    DESK: "desk", WALL_TORN: "wall_torn", CABINET: "cabinet",
    SERVER: "server", VENDING: "vending", LOCKER: "locker", PLANT: "plant",
    SHELF: "shelf", WALL_PIPE: "wall_pipe", WALL_VENT: "wall_vent",
}
FLOOR_TEXTURES = {
    F_CARPET: "floor", F_TILE: "floor_tile",
    F_CONCRETE: "floor_concrete", F_PARQUET: "floor_parquet",
}
DECAL_SPRITES = {
    DECAL_STAIN: "decal_stain", DECAL_PUDDLE: "decal_puddle",
    DECAL_DEBRIS: "decal_debris", DECAL_RUG: "decal_rug",
    DECAL_CRACK: "decal_crack", DECAL_CABLE: "decal_cable",
    DECAL_BLOOD: "decal_blood", DECAL_GRATE: "decal_grate",
    DECAL_GLASS: "decal_glass", DECAL_FOOTPRINTS: "decal_footprints",
}

# тип комнаты -> материал пола
KIND_FLOOR = {
    "plain": F_CARPET, "office": F_CARPET, "hall": F_CONCRETE,
    "storage": F_CONCRETE, "server": F_CONCRETE, "lockers": F_TILE,
    "break": F_TILE, "lobby": F_PARQUET, "archive": F_PARQUET,
}
# материал -> (множитель плотности декалей, [(декаль, вес), ...])
DECAL_TABLE = {
    F_CARPET: (1.0, [(DECAL_STAIN, 5), (DECAL_DEBRIS, 3), (DECAL_PUDDLE, 1),
                     (DECAL_FOOTPRINTS, 1)]),
    F_CONCRETE: (1.4, [(DECAL_CRACK, 4), (DECAL_STAIN, 3), (DECAL_DEBRIS, 2),
                       (DECAL_PUDDLE, 2), (DECAL_GRATE, 1)]),
    F_TILE: (1.4, [(DECAL_PUDDLE, 4), (DECAL_GRATE, 3), (DECAL_STAIN, 2),
                   (DECAL_GLASS, 1)]),
    F_PARQUET: (1.0, [(DECAL_STAIN, 4), (DECAL_DEBRIS, 3), (DECAL_CRACK, 1),
                      (DECAL_GLASS, 1)]),
}

_DIRS4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
# 8 соседей по кругу: каждый следующий — 4-соседний с предыдущим
_RING = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))


@dataclass
class Room:
    x: int
    y: int
    w: int
    h: int
    kind: str

    @property
    def center(self):
        return (self.x + self.w // 2, self.y + self.h // 2)


@dataclass
class Lamp:
    x: float
    y: float
    radius: float
    mode: str                   # on / flicker / dead


@dataclass
class MapData:
    seed: int
    level: LevelConfig
    grid: np.ndarray            # grid[y, x]: тип клетки
    floors: np.ndarray          # floors[y, x]: F_* (материал пола)
    decals: np.ndarray          # decals[y, x]: DECAL_*
    width: int
    height: int
    rooms: list                 # [Room]
    lamps: list                 # [Lamp]
    spawn_points: list          # [(x, y)] центры клеток, по числу игроков
    exit_cell: tuple            # (x, y) клетка двери
    exit_approach: tuple        # (x, y) клетка пола перед дверью
    entity_spawns: list         # [(x, y, kind)] float; kind — ключ monsters.MONSTERS
    batteries: list             # [(x, y)] float; индекс = id батарейки
    bacteria_spawn: tuple       # (x, y) float: где появится Бактерия по таймеру

    def tile(self, x, y):
        if 0 <= x < self.width and 0 <= y < self.height:
            return int(self.grid[y, x])
        return WALL

    def is_solid(self, fx, fy):
        return self.tile(int(math.floor(fx)), int(math.floor(fy))) != FLOOR

    def distance_map(self, goal_cell):
        """BFS-расстояния от клетки (для ИИ сущности)."""
        return bfs_distances(self.grid, goal_cell)[0]


def new_seed():
    return random.randrange(1, 2 ** 31 - 1)


def level_seed(seed, level):
    """Seed конкретного уровня: разные уровни при одном общем seed."""
    return (seed * 7919 + level * 104729) % (2 ** 31 - 1) or 1


def bfs_distances(grid, start):
    """Возвращает (массив расстояний, список клеток в порядке обхода)."""
    h, w = grid.shape
    dist = np.full((h, w), -1, np.int32)
    sx, sy = start
    dist[sy, sx] = 0
    queue = deque([(sx, sy)])
    order = [(sx, sy)]
    while queue:
        x, y = queue.popleft()
        for dx, dy in _DIRS4:
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and grid[ny, nx] == FLOOR \
                    and dist[ny, nx] < 0:
                dist[ny, nx] = dist[y, x] + 1
                queue.append((nx, ny))
                order.append((nx, ny))
    return dist, order


# --------------------------------------------------------------------------
# Каркас
# --------------------------------------------------------------------------
def _carve_maze(grid, rng):
    h, w = grid.shape
    grid[1, 1] = FLOOR
    stack = [(1, 1)]
    while stack:
        x, y = stack[-1]
        dirs = [(2, 0), (-2, 0), (0, 2), (0, -2)]
        rng.shuffle(dirs)
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if 0 < nx < w - 1 and 0 < ny < h - 1 and grid[ny, nx] == WALL:
                grid[y + dy // 2, x + dx // 2] = FLOOR
                grid[ny, nx] = FLOOR
                stack.append((nx, ny))
                break
        else:
            stack.pop()


def _carve_halls(grid, rng, count):
    """Длинные широкие коридоры. Всегда пересекают лабиринт, связность цела."""
    h, w = grid.shape
    width = S.HALL_WIDTH
    for _ in range(count):
        length = int(rng.uniform(0.25, 0.60) * max(w, h))
        if rng.random() < 0.5:                      # горизонтальный
            length = min(length, w - 2)
            x0 = rng.randint(1, w - 1 - length)
            y0 = rng.randint(1, h - 1 - width)
            grid[y0:y0 + width, x0:x0 + length] = FLOOR
        else:                                       # вертикальный
            length = min(length, h - 2)
            x0 = rng.randint(1, w - 1 - width)
            y0 = rng.randint(1, h - 1 - length)
            grid[y0:y0 + length, x0:x0 + width] = FLOOR


def _room_kind(rng, rw, rh, big, mult):
    if big:
        return "hall"
    options, weights = ["plain", "storage", "break"], [4, 3, 2]
    if rw >= 9 and rh >= 9:
        options.append("hall")
        weights.append(2)
    if rw >= 8 and rh >= 7:
        options += ["office", "archive"]
        weights += [3, 2]
    if rw >= 8 and rh >= 6:
        options += ["server", "lockers"]
        weights += [2, 2]
    if rw >= 8 and rh >= 7:
        options.append("lobby")
        weights.append(2)
    weights = [w * mult.get(k, 0.15) for k, w in zip(options, weights)]   # не указанные в теме — редки
    return rng.choices(options, weights)[0]


def _overlaps(x0, y0, rw, rh, rooms, pad=1):
    for o in rooms:
        if not (x0 + rw + pad <= o.x or o.x + o.w + pad <= x0
                or y0 + rh + pad <= o.y or o.y + o.h + pad <= y0):
            return True
    return False


def _carve_rooms(grid, floors, rng, attempts, mult):
    """Комнаты не пересекаются, поэтому каждая сохраняет свой тип и пол."""
    h, w = grid.shape
    rooms = []
    for _ in range(attempts * 4):
        if len(rooms) >= attempts:
            break
        big = rng.random() < S.GREAT_HALL_CHANCE
        lo = S.ROOM_MAX if big else S.ROOM_MIN
        hi = int(S.ROOM_MAX * 1.6) if big else S.ROOM_MAX
        rw = min(rng.randint(lo, hi), w - 2)
        rh = min(rng.randint(lo, hi), h - 2)
        x0 = rng.randint(1, w - 1 - rw)
        y0 = rng.randint(1, h - 1 - rh)
        if _overlaps(x0, y0, rw, rh, rooms):
            continue
        kind = _room_kind(rng, rw, rh, big, mult)
        grid[y0:y0 + rh, x0:x0 + rw] = FLOOR
        floors[y0:y0 + rh, x0:x0 + rw] = KIND_FLOOR[kind]
        rooms.append(Room(x0, y0, rw, rh, kind))
    return rooms


def _add_loops(grid, rng, attempts):
    h, w = grid.shape
    for _ in range(attempts):
        x = rng.randint(2, w - 3)
        y = rng.randint(2, h - 3)
        if grid[y, x] != WALL:
            continue
        horiz = (grid[y, x - 1] == FLOOR and grid[y, x + 1] == FLOOR
                 and grid[y - 1, x] == WALL and grid[y + 1, x] == WALL)
        vert = (grid[y - 1, x] == FLOOR and grid[y + 1, x] == FLOOR
                and grid[y, x - 1] == WALL and grid[y, x + 1] == WALL)
        if horiz or vert:
            grid[y, x] = FLOOR


# --------------------------------------------------------------------------
# Детали
# --------------------------------------------------------------------------
def _safe_block(grid, x, y):
    """Можно ли закрыть клетку, не разорвав проход.

    Закрытие безопасно, если все свободные 4-соседи клетки остаются связаны
    друг с другом по кольцу из 8 соседей (достаточное условие связности).
    """
    if grid[y, x] != FLOOR:
        return False
    f = [grid[y + dy, x + dx] == FLOOR for dx, dy in _RING]
    four = [i for i in (0, 2, 4, 6) if f[i]]
    if len(four) <= 1 or all(f):
        return True
    start = f.index(False)
    runs, cur = [], []
    for k in range(1, 9):
        i = (start + k) % 8
        if f[i]:
            cur.append(i)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return any(all(i in run for i in four) for run in runs)


def _reserved_cells(spots):
    """spots: [((x, y), radius)] -> множество клеток, где ничего не ставим."""
    cells = set()
    for (cx, cy), r in spots:
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                cells.add((cx + dx, cy + dy))
    return cells


def _perimeter(r):
    cells = []
    for x in range(r.x, r.x + r.w):
        cells += [(x, r.y), (x, r.y + r.h - 1)]
    for y in range(r.y + 1, r.y + r.h - 1):
        cells += [(r.x, y), (r.x + r.w - 1, y)]
    return cells


def _place_props(grid, rooms, rng, reserved):
    def put(cell, tile):
        x, y = cell
        if cell not in reserved and _safe_block(grid, x, y):
            grid[y, x] = tile

    for r in rooms:
        k, per = r.kind, _perimeter(r)
        if k == "hall":                              # колонны через 4 клетки
            for px in range(r.x + 2, r.x + r.w - 2, 4):
                for py in range(r.y + 2, r.y + r.h - 2, 4):
                    put((px, py), PILLAR)
        elif k == "office":                          # столы рядами + шкафы
            for px in range(r.x + 2, r.x + r.w - 2, 3):
                if (px - r.x) % 9 == 5:
                    continue
                for py in range(r.y + 2, r.y + r.h - 2, 2):
                    put((px, py), DESK)
            for c in per:
                if rng.random() < 0.30:
                    put(c, CABINET)
        elif k == "storage":                         # ящики и стеллажи
            for px in range(r.x + 1, r.x + r.w - 1):
                for py in range(r.y + 1, r.y + r.h - 1):
                    if rng.random() < S.CRATE_DENSITY:
                        put((px, py), CRATE)
            for c in per:
                if rng.random() < 0.35:
                    put(c, SHELF)
        elif k == "server":                          # стойки сдвоенными рядами
            for px in range(r.x + 1, r.x + r.w - 2, 3):
                for dx in (0, 1):
                    for py in range(r.y + 1, r.y + r.h - 1):
                        if (py - r.y) % 6 != 3:
                            put((px + dx, py), SERVER)
        elif k == "lockers":                         # шкафчики вдоль стен
            for c in per:
                if c[1] in (r.y, r.y + r.h - 1) and rng.random() < 0.85:
                    put(c, LOCKER)
        elif k == "break":                           # автоматы, шкафы, цветы
            for c in rng.sample(per, min(len(per), rng.randint(2, 4))):
                put(c, VENDING if rng.random() < 0.5 else CABINET)
            for _ in range(2):
                put((rng.randint(r.x + 1, r.x + r.w - 2),
                     rng.randint(r.y + 1, r.y + r.h - 2)), PLANT)
        elif k == "lobby":                           # растения и стойка
            for c in ((r.x, r.y), (r.x + r.w - 1, r.y),
                      (r.x, r.y + r.h - 1), (r.x + r.w - 1, r.y + r.h - 1)):
                put(c, PLANT)
            cx, cy = r.center
            for px in range(cx - 2, cx + 3):
                put((px, cy), DESK)
            for c in per:
                if rng.random() < 0.10:
                    put(c, CABINET)
        elif k == "archive":                         # ряды стеллажей
            for py in range(r.y + 1, r.y + r.h - 1, 3):
                for px in range(r.x + 1, r.x + r.w - 1):
                    if (px - r.x) % 7 != 3:
                        put((px, py), SHELF)
        else:                                        # plain
            for c in per:
                v = rng.random()
                if v < 0.04:
                    put(c, PLANT)
                elif v < 0.07:
                    put(c, CABINET)


def _dress_walls(grid, rng, chances):
    """Варианты верха стен у проходов: рваные обои, трубы, вентиляция."""
    floor = grid == FLOOR
    near = np.zeros(grid.shape, bool)
    near[1:, :] |= floor[:-1, :]
    near[:-1, :] |= floor[1:, :]
    near[:, 1:] |= floor[:, :-1]
    near[:, :-1] |= floor[:, 1:]
    t1 = chances[0]
    t2 = t1 + chances[1]
    t3 = t2 + chances[2]
    for y, x in np.argwhere((grid == WALL) & near).tolist():
        v = rng.random()
        if v < t1:
            grid[y, x] = WALL_TORN
        elif v < t2:
            grid[y, x] = WALL_PIPE
        elif v < t3:
            grid[y, x] = WALL_VENT


def _scatter_decals(grid, floors, rooms, rng, entity_cells, mult, flood):
    decals = np.zeros(grid.shape, np.int8)
    for y, x in np.argwhere(grid == FLOOR).tolist():
        k, table = DECAL_TABLE[int(floors[y, x])]
        if rng.random() < S.DECAL_DENSITY * k * mult:
            kinds, weights = zip(*table)
            if flood:                              # затопленные уровни: больше луж
                weights = [w * 4 if kd == DECAL_PUDDLE else w for kd, w in zip(kinds, weights)]
            decals[y, x] = rng.choices(kinds, weights)[0]
    for r in rooms:
        if r.kind not in ("plain", "office", "lobby"):
            continue
        chance = S.RUG_CHANCE * (2.5 if r.kind == "lobby" else 1.0)
        for y in range(r.y, r.y + r.h):
            for x in range(r.x, r.x + r.w):
                if grid[y, x] == FLOOR and decals[y, x] == DECAL_NONE \
                        and rng.random() < chance:
                    decals[y, x] = DECAL_RUG
    for r in rooms:                                 # кабели в серверных
        if r.kind != "server":
            continue
        for y in range(r.y, r.y + r.h):
            for x in range(r.x, r.x + r.w):
                if grid[y, x] == FLOOR and rng.random() < 0.18:
                    decals[y, x] = DECAL_CABLE
    for ex, ey in entity_cells:                     # следы вокруг логова
        for _ in range(rng.randint(5, 9)):
            x, y = ex + rng.randint(-3, 3), ey + rng.randint(-3, 3)
            if 0 <= x < grid.shape[1] and 0 <= y < grid.shape[0] \
                    and grid[y, x] == FLOOR:
                decals[y, x] = DECAL_BLOOD
    return decals


def _place_lamps(grid, rooms, rng, probs):
    """Потолочные лампы: сетка в комнатах + редкие в коридорах."""
    lamps, used = [], set()

    def mode():
        v = rng.random()
        return "on" if v < probs[0] else ("flicker" if v < probs[0] + probs[1] else "dead")

    def add(x, y, radius):
        bucket = (x // S.LAMP_SPACING, y // S.LAMP_SPACING)
        if bucket in used:
            return
        used.add(bucket)
        lamps.append(Lamp(x + 0.5, y + 0.5, radius, mode()))

    in_room = np.zeros(grid.shape, bool)
    for r in rooms:
        in_room[r.y:r.y + r.h, r.x:r.x + r.w] = True
        radius = 4.5 if r.kind in ("hall", "lobby") else 3.4
        for py in range(r.y + 2, r.y + r.h - 1, S.LAMP_SPACING):
            for px in range(r.x + 2, r.x + r.w - 1, S.LAMP_SPACING):
                if grid[py, px] == FLOOR:
                    add(px, py, radius)
    for y, x in np.argwhere((grid == FLOOR) & ~in_room).tolist():
        if rng.random() < S.LAMP_CORRIDOR_CHANCE:
            add(x, y, 3.0)
    return lamps


def _spread_pick(rng, cells, count, min_gap):
    """Выбирает count клеток, стараясь держать их на расстоянии друг от друга."""
    chosen = []
    pool = list(cells)
    rng.shuffle(pool)
    for c in pool:
        if all(max(abs(c[0] - o[0]), abs(c[1] - o[1])) >= min_gap
               for o in chosen):
            chosen.append(c)
            if len(chosen) == count:
                return chosen
    for c in pool:                      # не хватило места — добираем любыми
        if c not in chosen:
            chosen.append(c)
            if len(chosen) == count:
                break
    return chosen


# --------------------------------------------------------------------------
def generate_map(seed, level=0):
    """level — номер уровня (int) или LevelConfig."""
    cfg = level if isinstance(level, LevelConfig) else get_level(level)
    width, height = cfg.map_w | 1, cfg.map_h | 1
    rng = random.Random(level_seed(seed, cfg.number))
    area_k = (width * height) / (S.MAP_W * S.MAP_H)

    grid = np.ones((height, width), np.int8)
    floors = np.zeros((height, width), np.int8)
    _carve_maze(grid, rng)
    _carve_halls(grid, rng, max(2, round(S.WIDE_HALLS * area_k)))
    th = cfg.theme
    rooms = _carve_rooms(grid, floors, rng, max(8, int(S.ROOM_ATTEMPTS * area_k)), th.rooms)
    _add_loops(grid, rng, int(S.LOOP_ATTEMPTS * area_k))

    start = rooms[0].center
    dist, order = bfs_distances(grid, start)

    # --- дверь EXIT: самая далёкая достижимая клетка, примыкающая к стене
    exit_cell = exit_approach = None
    ranked = sorted(order, key=lambda c: (dist[c[1], c[0]], c[1], c[0]),
                    reverse=True)
    for cx, cy in ranked:
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            wx, wy = cx + dx, cy + dy
            if grid[wy, wx] == WALL:
                exit_cell, exit_approach = (wx, wy), (cx, cy)
                break
        if exit_cell:
            break
    grid[exit_cell[1], exit_cell[0]] = EXIT_DOOR
    max_d = int(dist[exit_approach[1], exit_approach[0]])

    # --- сущности: далеко от старта и друг от друга
    far_enough = [c for c in order
                  if dist[c[1], c[0]] >= max(10, int(max_d * 0.5))]
    if not far_enough:
        far_enough = [exit_approach]
    ents = _spread_pick(rng, far_enough, cfg.entity_count, min_gap=14)
    kinds = pick_roster(rng, th.monsters, len(ents))
    entity_spawns = [(x + 0.5, y + 0.5, k) for (x, y), k in zip(ents, kinds)]
    bacteria_cell = rng.choice(far_enough)                  # появится позже, по таймеру
    friend_cell = None
    if th.friend and rng.random() < th.friend:              # дружелюбный Зануда
        near = [c for c in order if 8 <= dist[c[1], c[0]] <= 30 and c not in ents]
        if near:
            friend_cell = rng.choice(near)
            entity_spawns.append((friend_cell[0] + 0.5, friend_cell[1] + 0.5, "partypooper"))

    # --- батарейки: по всей карте, не кучей
    taken = set(ents) | {exit_approach}
    candidates = [c for c in order if dist[c[1], c[0]] >= 5 and c not in taken]
    picked = _spread_pick(rng, candidates, min(cfg.battery_count, len(candidates)),
                          min_gap=5)
    batteries = [(x + 0.5, y + 0.5) for x, y in picked]

    spawn_points = [(x + 0.5, y + 0.5) for x, y in order[:S.MAX_PLAYERS]]
    while len(spawn_points) < S.MAX_PLAYERS:
        spawn_points.append(spawn_points[0])

    # --- детали (после ключевых точек; не рвут связность)
    reserved = _reserved_cells(
        [(start, 3), (exit_approach, 2)]
        + [(c, 1) for c in ents] + [(c, 1) for c in picked]
        + [(bacteria_cell, 1)] + ([(friend_cell, 1)] if friend_cell else []))
    _place_props(grid, rooms, rng, reserved)
    _dress_walls(grid, rng, th.walls)
    decals = _scatter_decals(grid, floors, rooms, rng, ents, th.decals, th.hazard == "flood")
    lamps = _place_lamps(grid, rooms, rng, th.lamps)

    return MapData(
        seed=seed, level=cfg, grid=grid, floors=floors, decals=decals,
        width=width, height=height, rooms=rooms, lamps=lamps,
        spawn_points=spawn_points, exit_cell=exit_cell,
        exit_approach=exit_approach, entity_spawns=entity_spawns,
        batteries=batteries,
        bacteria_spawn=(bacteria_cell[0] + 0.5, bacteria_cell[1] + 0.5),
    )


if __name__ == "__main__":
    import sys
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else new_seed()
    lvl = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    m = generate_map(seed, lvl)
    sym = {FLOOR: " ", WALL: "#", WALL_TORN: "#", WALL_PIPE: "#",
           WALL_VENT: "#", EXIT_DOOR: "E", PILLAR: "O", CRATE: "c",
           DESK: "d", CABINET: "k", SERVER: "S", VENDING: "v", LOCKER: "l",
           PLANT: "p", SHELF: "h"}
    canvas = [[sym[int(v)] for v in row] for row in m.grid]
    for bx, by in m.batteries:
        canvas[int(by)][int(bx)] = "b"
    for ex, ey, kind in m.entity_spawns:
        canvas[int(ey)][int(ex)] = kind[0].upper()
    for i, (sx, sy) in enumerate(m.spawn_points):
        canvas[int(sy)][int(sx)] = str(i + 1)
    print(f"seed = {seed}   {m.level.title}   {m.width}x{m.height}")
    print("\n".join("".join(r) for r in canvas))
