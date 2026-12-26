"""Уровни: 30 именных тем со своей планировкой, светом, опасностью и монстрами.

Дальше (с 30-го) темы повторяются с приставкой «Глубины», а сложность растёт.
"""
from dataclasses import dataclass, field

import settings as S

ALL_ROOMS = ("plain", "hall", "office", "storage", "server", "lockers",
             "break", "lobby", "archive")


@dataclass(frozen=True)
class Theme:
    name: str
    tint: tuple                # множитель цвета текстур (R, G, B)
    rooms: dict                # множители шансов типов комнат
    lamps: tuple               # (доля горящих, доля мигающих); остальные мертвы
    decals: float              # множитель плотности грязи/луж на полу
    walls: tuple               # шансы (рваные обои, трубы, вентиляция)
    monsters: dict             # {ключ монстра: вес}
    hazard: str = "none"       # none / flood / fog / blackout / steam / cold
    light: float = 1.0         # множитель радиуса света вокруг игрока
    bonus: int = 0             # лишние монстры на уровне
    friend: float = 0.0        # шанс встретить Зануду
    faceling_hostile: bool = False


def T(name, tint, rooms, lamps, decals, walls, monsters, hazard="none",
      light=1.0, bonus=0, friend=0.0, fh=False):
    return Theme(name, tint, rooms, lamps, decals, walls, monsters, hazard,
                 light, bonus, friend, fh)


THEMES = [
    T("Жёлтые комнаты", (1.00, 1.00, 1.00), {"plain": 2, "office": 1}, (.72, .20), 1.0, (.10, .04, .02),
      {"smiler": 3, "faceling": 2}, friend=.15),
    T("Бетонные коридоры", (0.78, 0.82, 0.88), {"hall": 2.5, "storage": 1.5, "plain": .6}, (.50, .25), 1.3,
      (.06, .10, .06), {"smiler": 2, "split_face": 2, "faceling": 1}),
    T("Зелёное крыло", (0.70, 1.00, 0.70), {"break": 2.5, "lockers": 2}, (.60, .22), 1.5, (.08, .08, .04),
      {"smiler": 2, "partygoer": 2, "faceling": 2}, "flood"),
    T("Красные офисы", (1.00, 0.60, 0.55), {"office": 3, "lobby": 1.5, "archive": 1.2}, (.65, .20), 1.0,
      (.12, .03, .02), {"faceling": 3, "split_face": 2, "smiler": 1}, fh=True),
    T("Подвал", (0.60, 0.65, 0.80), {"storage": 2.5, "server": 1.5, "hall": 1.5}, (.35, .30), 1.6,
      (.05, .14, .08), {"split_face": 3, "smiler": 2, "deathmoth": 1}, "blackout", light=.9),
    T("Бассейные комнаты", (0.60, 0.95, 1.00), {"lockers": 3, "break": 2}, (.70, .15), 2.0, (.04, .08, .05),
      {"partygoer": 2, "smiler": 1, "deathmoth": 2}, "flood"),
    T("Лимб", (0.85, 0.85, 0.85), {"plain": 3}, (.45, .20), .6, (.14, .02, .02),
      {"faceling": 3, "smiler": 2}, "fog", light=.8),
    T("Ржавый цех", (1.00, 0.75, 0.50), {"storage": 2, "server": 2, "hall": 2}, (.50, .30), 1.5,
      (.05, .16, .10), {"split_face": 3, "deathmoth": 2}, "steam"),
    T("Фиолетовый коридор", (0.90, 0.65, 1.00), {"hall": 1.5, "plain": 1.5}, (.55, .25), 1.0, (.08, .06, .04),
      {"smiler": 3, "partygoer": 2}),
    T("Бесконечный отель", (1.00, 0.90, 0.60), {"lobby": 3, "office": 1.5, "lockers": 1}, (.75, .15), 1.0,
      (.10, .03, .03), {"partygoer": 3, "faceling": 2, "split_face": 1}, friend=.25, fh=True),
    T("Парковка", (0.70, 0.70, 0.75), {"hall": 3, "storage": 1.5}, (.40, .30), 1.4, (.04, .12, .07),
      {"split_face": 2, "deathmoth": 2, "smiler": 2}, "blackout"),
    T("Заброшенный склад", (0.85, 0.78, 0.60), {"storage": 3.5, "hall": 1}, (.30, .30), 1.6, (.06, .10, .04),
      {"split_face": 3, "smiler": 2}, light=.9),
    T("Больничное крыло", (0.80, 1.00, 0.95), {"lockers": 2, "break": 1.5, "office": 1.5}, (.55, .30), 1.2,
      (.05, .05, .05), {"faceling": 3, "partygoer": 2, "smiler": 1}, "blackout", fh=True),
    T("Школьные коридоры", (0.95, 1.00, 0.70), {"lockers": 3, "office": 1.5}, (.65, .20), 1.0, (.08, .03, .02),
      {"faceling": 3, "partygoer": 2}),
    T("Торговый центр", (1.00, 0.80, 0.90), {"lobby": 3, "break": 2, "office": 1}, (.85, .10), 1.0,
      (.04, .02, .02), {"partygoer": 3, "faceling": 2, "split_face": 1}, friend=.30),
    T("Метро", (0.65, 0.80, 0.70), {"hall": 3, "plain": 1}, (.40, .30), 1.5, (.05, .10, .06),
      {"deathmoth": 3, "smiler": 2, "split_face": 1}, "fog"),
    T("Серверная", (0.55, 0.80, 1.00), {"server": 4, "hall": 1}, (.50, .30), .8, (.03, .12, .10),
      {"smiler": 3, "deathmoth": 2}, "blackout", bonus=1),
    T("Библиотека", (0.90, 0.70, 0.50), {"archive": 4, "lobby": 1}, (.60, .20), 1.0, (.08, .03, .02),
      {"faceling": 3, "split_face": 2}),
    T("Кухни", (1.00, 0.95, 0.85), {"break": 3, "storage": 1.5}, (.70, .20), 1.8, (.05, .10, .08),
      {"split_face": 3, "partygoer": 1, "deathmoth": 1}, "steam"),
    T("Театр", (0.80, 0.50, 0.55), {"lobby": 3, "archive": 1, "plain": 1}, (.35, .25), 1.0, (.12, .03, .02),
      {"partygoer": 3, "smiler": 2, "faceling": 1}, "fog"),
    T("Лаборатория", (0.75, 1.00, 0.85), {"server": 2, "lockers": 2, "break": 1.5}, (.70, .20), .9,
      (.03, .08, .08), {"faceling": 2, "smiler": 2, "split_face": 2}, "blackout", bonus=1),
    T("Заводские цеха", (0.90, 0.80, 0.65), {"storage": 2.5, "server": 2, "hall": 2}, (.45, .30), 1.6,
      (.04, .16, .12), {"split_face": 3, "deathmoth": 2}, "steam", bonus=1),
    T("Канализация", (0.55, 0.75, 0.55), {"hall": 2, "storage": 1.5, "plain": 1}, (.25, .30), 2.2,
      (.05, .16, .06), {"smiler": 3, "deathmoth": 2, "split_face": 1}, "flood", light=.85),
    T("Вечные сумерки", (0.70, 0.60, 0.85), {"plain": 3, "hall": 1}, (.15, .25), 1.0, (.12, .03, .03),
      {"smiler": 5, "faceling": 1}, "fog", light=.8),
    T("Ледяной сектор", (0.70, 0.90, 1.00), {"hall": 2, "storage": 2, "lockers": 1}, (.50, .25), 1.0,
      (.04, .12, .08), {"split_face": 3, "partygoer": 2}, "cold"),
    T("Теплицы", (0.60, 1.00, 0.55), {"plain": 2, "break": 1, "lobby": 1.5}, (.60, .20), 1.4, (.07, .08, .05),
      {"deathmoth": 4, "faceling": 1}, "flood", friend=.20),
    T("Бальный зал", (1.00, 0.85, 0.70), {"lobby": 4}, (.80, .10), .8, (.10, .02, .02),
      {"partygoer": 4, "smiler": 1}, bonus=1),
    T("Красная зона", (1.00, 0.45, 0.40), {"office": 2, "server": 2, "hall": 2}, (.30, .40), 1.2, (.10, .08, .06),
      {"split_face": 2, "smiler": 2, "partygoer": 2, "deathmoth": 2}, "blackout", bonus=2),
    T("Пустота", (0.50, 0.50, 0.55), {"hall": 3, "plain": 2}, (.08, .20), .5, (.03, .02, .02),
      {"smiler": 3, "deathmoth": 2, "split_face": 1}, "fog", light=.7, bonus=1),
    T("Изнанка", (0.65, 0.50, 0.70), {k: 1 for k in ALL_ROOMS}, (.30, .40), 1.5, (.15, .10, .08),
      {"smiler": 2, "split_face": 2, "deathmoth": 2, "faceling": 2, "partygoer": 2}, "blackout", bonus=2, fh=True),
]


@dataclass(frozen=True)
class LevelConfig:
    number: int
    name: str
    tint: tuple
    map_w: int
    map_h: int
    battery_count: int
    entity_count: int
    entity_speed_mult: float
    flashlight_drain_mult: float
    ambient_radius: float
    bacteria_delay: float       # через сколько секунд на карте появляется Бактерия
    theme: Theme = field(compare=False)

    @property
    def title(self):
        return f"LEVEL {self.number} — {self.name}"

    @property
    def hazard(self):
        return self.theme.hazard


def get_level(n):
    """Конфиг уровня n (0, 1, 2, ...)."""
    n = max(0, int(n))
    th = THEMES[n % len(THEMES)]
    name = th.name if n < len(THEMES) else "Глубины · " + th.name

    size = min(S.MAP_W + 8 * n, S.MAP_MAX) | 1
    area = size * size
    density = S.BATTERY_COUNT / (S.MAP_W * S.MAP_H) * max(0.5, 1.0 - 0.04 * n)
    batteries = max(12, min(64, round(area * density)))

    return LevelConfig(
        number=n, name=name, tint=th.tint, map_w=size, map_h=size,
        battery_count=batteries,
        entity_count=min(7, 1 + n // 3 + th.bonus),
        entity_speed_mult=min(1.6, 1.0 + 0.05 * n),
        flashlight_drain_mult=min(2.0, 1.0 + 0.06 * n),
        ambient_radius=max(1.8, (S.AMBIENT_RADIUS - 0.1 * n) * th.light),
        bacteria_delay=max(40.0, 180.0 - 5.0 * n),
        theme=th,
    )


if __name__ == "__main__":
    for i in (0, 4, 9, 16, 22, 27, 29, 30):
        c = get_level(i)
        print(f"{c.title:44} {c.map_w:>3}  ent={c.entity_count} bat={c.battery_count:2} "
              f"hazard={c.hazard:8} bacteria@{c.bacteria_delay:.0f}s light={c.ambient_radius:.1f}")
