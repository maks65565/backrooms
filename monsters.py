"""Каноничные сущности Закулисий: параметры и выбор состава для уровня."""
from dataclasses import dataclass


@dataclass(frozen=True)
class MonsterType:
    key: str
    name: str                # русское название
    en: str                  # английское (как на вики)
    sprite: str              # ключ в assets.sprites (вид сверху, взгляд вправо)
    glow: str                # спрайт свечения (рисуется поверх темноты) или ""
    behavior: str            # ключ поведения для main.py (см. desc)
    desc: str
    patrol_mult: float       # множитель к S.ENTITY_PATROL_SPEED
    chase_mult: float        # множитель к S.ENTITY_CHASE_SPEED
    health: int
    sight_range: float       # клеток
    hearing_range: float
    grab_range: float
    stun_mult: float         # множитель времени оглушения (0 = не оглушается)
    size_px: int             # размер спрайта на экране (внутренние 320x240)
    hostile: bool = True
    spawn_delay: float = 0.0  # >0: не стоит на карте, появляется через столько секунд


MONSTERS = {m.key: m for m in (
    MonsterType(
        "bacteria", "Бактерия", "Bacteria", "entity_bacteria", "", "lifeform",
        "Тонкий проволочный силуэт. Трещит и кричит, заманивает стуком. Быстрая, "
        "видит и слышит всё. Появляется на любом уровне через несколько минут.",
        1.2, 1.8, 8, 16.0, 14.0, 0.90, 0.25, 46, True, 180.0),
    MonsterType(
        "smiler", "Улыбающийся", "Smiler", "entity_smiler", "entity_smiler_glow", "light_shy",
        "Облако тьмы с глазами и зубастой улыбкой. Живёт в темноте, боится яркого света.",
        0.9, 1.3, 3, 12.0, 6.0, 0.80, 1.0, 40),
    MonsterType(
        "deathmoth", "Смертомоль", "Deathmoth", "entity_deathmoth", "", "noise_flyer",
        "Огромный мотылёк. Реагирует на шум и движение: стой тихо, не беги.",
        1.0, 1.5, 2, 6.0, 12.0, 0.70, 0.7, 34),
    MonsterType(
        "split_face", "Рассечённый", "Split-Face", "entity_split_face", "", "brute",
        "Серый мускулистый великан с зубастой расщелиной от головы вдоль торса. Медленный и сильный.",
        0.8, 1.1, 6, 9.0, 7.0, 1.00, 0.5, 36),
    MonsterType(
        "faceling", "Безликий", "Faceling", "entity_faceling", "", "faceling",
        "Человек в сером пиджаке без лица. Не видит, слышит. Нейтрален, пока его не тронут "
        "(на некоторых уровнях враждебен сразу).",
        0.7, 1.0, 4, 0.0, 9.0, 0.75, 1.0, 26),
    MonsterType(
        "partygoer", "Тусовщик", "Partygoer", "entity_partygoer", "", "lure",
        "Тощий, с красным шариком. Улыбается, заманивает на «вечеринку» и превращает жертв в себе подобных.",
        0.9, 1.2, 3, 10.0, 5.0, 0.80, 0.9, 40),
    MonsterType(
        "partypooper", "Зануда", "Partypooper (Dull)", "entity_partypooper", "", "companion",
        "Дружелюбный: в чёрном худи и синей маске. Не нападает, держится рядом, отпугивает Тусовщиков.",
        1.0, 1.0, 99, 8.0, 8.0, 0.0, 0.0, 28, False),
)}


def pick_roster(rng, pool, count):
    """Список ключей враждебных монстров для уровня.

    pool — {ключ: вес} из темы уровня. rng — random.Random карты, поэтому состав
    одинаков у всех игроков. Повторы допустимы, но менее вероятны.
    """
    keys = []
    items = list(pool.items())
    for _ in range(count):
        weights = [w / (1 + 2 * keys.count(k)) for k, w in items]
        keys.append(rng.choices([k for k, _ in items], weights)[0])
    return keys
