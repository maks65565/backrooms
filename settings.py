import math
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
TEXTURES_DIR = os.path.join(ASSETS_DIR, "textures")
SPRITES_DIR = os.path.join(ASSETS_DIR, "sprites")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")

TEXTURE_FILES = {
    "wall": "wall.png", "wall_torn": "wall_torn.png", "wall_pipe": "wall_pipe.png",
    "wall_vent": "wall_vent.png", "exit_door": "exit_door.png",
    "pillar": "pillar.png", "crate": "crate.png", "desk": "desk.png",
    "cabinet": "cabinet.png", "server": "server.png", "vending": "vending.png",
    "locker": "locker.png", "plant": "plant.png", "shelf": "shelf.png",
    "floor": "floor.png", "floor_tile": "floor_tile.png",
    "floor_concrete": "floor_concrete.png", "floor_parquet": "floor_parquet.png",
}

SPRITE_FILES = {
    "hanger_idle": "hanger_idle.png", "hanger_hit": "hanger_hit.png",
    "player": "player.png", "battery": "battery.png",
    "decal_stain": "decal_stain.png", "decal_puddle": "decal_puddle.png",
    "decal_debris": "decal_debris.png", "decal_rug": "decal_rug.png",
    "decal_crack": "decal_crack.png", "decal_cable": "decal_cable.png",
    "decal_blood": "decal_blood.png", "decal_grate": "decal_grate.png",
    "decal_glass": "decal_glass.png", "decal_footprints": "decal_footprints.png",
    "entity_bacteria": "entity_bacteria.png",
    "entity_smiler": "entity_smiler.png", "entity_smiler_glow": "entity_smiler_glow.png",
    "entity_deathmoth": "entity_deathmoth.png",
    "entity_split_face": "entity_split_face.png",
    "entity_faceling": "entity_faceling.png",
    "entity_partygoer": "entity_partygoer.png",
    "entity_partypooper": "entity_partypooper.png",
}

SOUND_FILES = {
    "hum": "hum.wav", "step": "step.wav", "hit": "hit.wav", "scream": "scream.wav",
}

ASSET_GROUPS = {
    "textures": (TEXTURES_DIR, TEXTURE_FILES),
    "sprites": (SPRITES_DIR, SPRITE_FILES),
    "sounds": (SOUNDS_DIR, SOUND_FILES),
}

INTERNAL_W = 320
INTERNAL_H = 240
SCALE = 3
WINDOW_W = INTERNAL_W * SCALE
WINDOW_H = INTERNAL_H * SCALE
FPS = 60
TITLE = "BACKROOMS"
TEX_SIZE = 64
TILE_PX = 20
SPRITE_SCALE = 0.5
MONSTER_CANVAS = 128

AMBIENT_RADIUS = 3.0
FLASHLIGHT_RANGE = 9.0
FLASHLIGHT_CONE = 0.62
LIGHT_RAYS = 96

MINIMAP_TILES = 41
MINIMAP_PX = 2
MINIMAP_REVEAL = 6

DEFAULT_PORT = 5555
MAX_PLAYERS = 4
NET_SEND_HZ = 20
NET_TIMEOUT = 5.0
NET_BUFFER = 4096
PROTOCOL_VERSION = 1

PLAYER_RADIUS = 0.22
WALK_SPEED = 2.2
RUN_SPEED = 3.8
STAMINA_MAX = 100.0
STAMINA_RUN_DRAIN = 22.0
STAMINA_REGEN = 14.0
STAMINA_REGEN_DELAY = 0.8
STAMINA_MIN_TO_RUN = 8.0
STEP_DISTANCE = 1.15

HANGER_STAMINA_COST = 18.0
HANGER_RANGE = 1.15
HANGER_ARC = math.radians(55)
HANGER_COOLDOWN = 0.55
HANGER_SWING_TIME = 0.22
HANGER_DAMAGE = 1
HANGER_STUN_TIME = 2.5
HANGER_KNOCKBACK = 1.6

FLASHLIGHT_MAX = 100.0
FLASHLIGHT_DRAIN = 2.5
FLASHLIGHT_FLICKER_BELOW = 15.0
BATTERY_RESTORE = 40.0
BATTERY_PICKUP_RADIUS = 0.55
HANGER_PICKUP_RADIUS = 0.6

ENTITY_PATROL_SPEED = 1.6
ENTITY_CHASE_SPEED = 2.9
ENTITY_GRAB_TIME = 3.0
ENTITY_RETREAT_TIME = 12.0
ENTITY_VHS_RANGE = 7.0

MAP_W = 81
MAP_H = 81
MAP_MAX = 161
ROOM_ATTEMPTS = 90
ROOM_MIN = 6
ROOM_MAX = 14
GREAT_HALL_CHANCE = 0.08
LOOP_ATTEMPTS = 560
WIDE_HALLS = 6
HALL_WIDTH = 3
BATTERY_COUNT = 32
CRATE_DENSITY = 0.10
DECAL_DENSITY = 0.05
RUG_CHANCE = 0.04
LAMP_SPACING = 5
LAMP_CORRIDOR_CHANCE = 0.03

SAVE_DIR = os.path.join(BASE_DIR, "saves")
SAVE_FILE = os.path.join(SAVE_DIR, "savegame.json")
AUTOSAVE_SEC = 30.0
HUD_COLOR = (225, 225, 205)
HUD_WARN = (230, 70, 55)
HUD_STAMINA = (120, 200, 120)
HUD_BATTERY = (230, 200, 70)