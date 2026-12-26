"""Загрузка ассетов с диска (assets/textures, assets/sprites, assets/sounds)."""
import os

import pygame

import settings as S


class AssetsMissingError(FileNotFoundError):
    """Файлы ассетов не найдены — нужно запустить build_assets.py."""


class _NullSound:
    """Заглушка, если аудио недоступно (нет звуковой карты и т.п.)."""

    def play(self, *args, **kwargs):
        return None

    def stop(self):
        pass

    def set_volume(self, v):
        pass

    def get_length(self):
        return 0.0

    def fadeout(self, ms):
        pass


def missing_files():
    """Список недостающих файлов (пути относительно папки проекта)."""
    out = []
    for directory, files in S.ASSET_GROUPS.values():
        for fn in files.values():
            path = os.path.join(directory, fn)
            if not os.path.isfile(path):
                out.append(os.path.relpath(path, S.BASE_DIR))
    return out


class Assets:
    """Контейнер ресурсов.

    textures[name]         -> numpy uint8 [x, y, канал]
    texture_surfaces[name] -> pygame.Surface (64x64, как на диске)
    tiles[name]            -> текстуры/декали, уменьшенные до TILE_PX (для карты)
    sprites[name]          -> pygame.Surface с альфа-каналом (как на диске)
    sounds[name]           -> pygame.mixer.Sound (или заглушка)
    """

    def __init__(self):
        self.textures = {}
        self.texture_surfaces = {}
        self.tiles = {}
        self.sprites = {}
        self.sounds = {}
        self.loaded = False

    def load(self):
        missing = missing_files()
        if missing:
            listing = "\n  ".join(missing)
            raise AssetsMissingError(
                "Не найдены файлы ассетов:\n  " + listing +
                "\n\nСгенерируйте их командой:\n  python build_assets.py"
            )
        has_display = pygame.display.get_surface() is not None
        tile = (S.TILE_PX, S.TILE_PX)

        for name, fn in S.TEXTURE_FILES.items():
            surf = pygame.image.load(os.path.join(S.TEXTURES_DIR, fn))
            surf = surf.convert() if has_display else surf
            self.texture_surfaces[name] = surf
            self.textures[name] = pygame.surfarray.array3d(surf)
            self.tiles[name] = pygame.transform.smoothscale(surf, tile)

        for name, fn in S.SPRITE_FILES.items():
            surf = pygame.image.load(os.path.join(S.SPRITES_DIR, fn))
            surf = surf.convert_alpha() if has_display else surf
            self.sprites[name] = surf
            if name.startswith("decal_"):          # декали уже под размер клетки
                self.tiles[name] = pygame.transform.smoothscale(surf, tile)

        for name, fn in S.SOUND_FILES.items():
            path = os.path.join(S.SOUNDS_DIR, fn)
            try:
                if not pygame.mixer.get_init():
                    raise pygame.error("mixer не инициализирован")
                self.sounds[name] = pygame.mixer.Sound(path)
            except pygame.error:
                self.sounds[name] = _NullSound()

        self.loaded = True
        return self

    def play(self, name, volume=1.0, loops=0):
        """Проиграть звук с громкостью канала 0..1. Возвращает канал или None."""
        snd = self.sounds.get(name)
        if snd is None:
            return None
        channel = snd.play(loops=loops)
        if channel is not None:
            channel.set_volume(max(0.0, min(1.0, volume)))
        return channel


def load_assets(auto_build=False):
    """Загружает ассеты. При auto_build=True сначала генерирует недостающие."""
    assets = Assets()
    try:
        return assets.load()
    except AssetsMissingError:
        if not auto_build:
            raise
        import build_assets
        build_assets.build_all()
        return Assets().load()
