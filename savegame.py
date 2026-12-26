"""Сохранение и загрузка партии (одиночная игра и хост кооператива).

Карта в файл не пишется: она восстанавливается по seed + номеру уровня.
Запись атомарная (временный файл + os.replace), поэтому сбой посреди записи
не портит существующее сохранение.
"""
import json
import math
import os
import time

import settings as S
from monsters import MONSTERS

SAVE_VERSION = 1
MODES = ("solo", "host")


class SaveError(Exception):
    """Сохранение отсутствует, повреждено или несовместимо."""


def exists():
    return os.path.isfile(S.SAVE_FILE)


def delete():
    try:
        os.remove(S.SAVE_FILE)
    except FileNotFoundError:
        pass


def build_state(mode, level, seed, players, entities, batteries_taken,
                elapsed=0.0):
    """Собирает словарь сохранения.

    players:  [{"name","x","y","angle","stamina","flashlight","flash_on"}]
    entities: [{"kind","x","y","health","stun"}]  (kind — ключ monsters.MONSTERS)
    batteries_taken: [id, ...] — индексы подобранных батареек (map.batteries)
    elapsed: секунд на уровне (по нему решается, появилась ли уже Бактерия)
    """
    return {
        "mode": mode,
        "level": int(level),
        "seed": int(seed),
        "elapsed": float(elapsed),
        "players": list(players),
        "entities": list(entities),
        "batteries_taken": sorted(int(i) for i in batteries_taken),
    }


def write(state):
    data = dict(state)
    data["version"] = SAVE_VERSION
    data["saved_at"] = time.time()
    _validate(data)
    os.makedirs(S.SAVE_DIR, exist_ok=True)
    tmp = S.SAVE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, S.SAVE_FILE)


def read():
    try:
        with open(S.SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise SaveError("Сохранение не найдено.")
    except (OSError, ValueError) as e:
        raise SaveError(f"Файл сохранения повреждён: {e}")
    _validate(data)
    return data


def describe(state):
    """Короткая строка для пункта меню «Продолжить»."""
    mode = "соло" if state["mode"] == "solo" else "кооператив (хост)"
    when = time.strftime("%d.%m %H:%M", time.localtime(state.get("saved_at", 0)))
    return f"Уровень {state['level']} · {mode} · {when}"


# --------------------------------------------------------------------------
def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


def _validate(d):
    def bad(msg):
        raise SaveError("Некорректное сохранение: " + msg)

    if not isinstance(d, dict):
        bad("ожидался объект")
    if d.get("version") != SAVE_VERSION:
        bad("неподдерживаемая версия")
    if d.get("mode") not in MODES:
        bad("режим")
    for key in ("level", "seed"):
        if not isinstance(d.get(key), int) or isinstance(d.get(key), bool) \
                or d[key] < 0:
            bad(key)
    if not _num(d.get("elapsed", 0.0)):
        bad("elapsed")

    players = d.get("players")
    if not isinstance(players, list) or not 1 <= len(players) <= S.MAX_PLAYERS:
        bad("игроки")
    for p in players:
        if not isinstance(p, dict) or not isinstance(p.get("name"), str):
            bad("игрок")
        for k in ("x", "y", "angle", "stamina", "flashlight"):
            if not _num(p.get(k)):
                bad(f"игрок.{k}")
        if not isinstance(p.get("flash_on"), bool):
            bad("игрок.flash_on")

    ents = d.get("entities")
    if not isinstance(ents, list) or len(ents) > 12:
        bad("сущности")
    for e in ents:
        if not isinstance(e, dict):
            bad("сущность")
        if e.get("kind") not in MONSTERS:
            bad("тип сущности")
        for k in ("x", "y", "health", "stun"):
            if not _num(e.get(k)):
                bad(f"сущность.{k}")

    taken = d.get("batteries_taken")
    if not isinstance(taken, list) or not all(
            isinstance(i, int) and not isinstance(i, bool) and i >= 0
            for i in taken):
        bad("батарейки")
