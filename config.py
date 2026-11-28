"""Configuration, constants, themes, and presets for CODE Rush."""

from pathlib import Path

# Project metadata (fill in your details before submission if needed)
GAME_TITLE = "CODE Rush"
GAME_SUBTITLE = "Accra Traffic Telemetry Arcade"
AUTHOR_NAME = ""
INDEX_NUMBER = ""

# Widescreen dual-telemetry layout: Left Panel | 9-Lane Road | Right Panel
CELL = 38
LANES = 9
ROWS = 15
ROAD_WIDTH = CELL * LANES        # 342 px
ROAD_HEIGHT = CELL * ROWS        # 570 px

SIDEBAR_WIDTH = 264
GAP_WIDTH = 16
HUD_HEIGHT = 56
FOOTER_HEIGHT = 40

WINDOW_WIDTH = SIDEBAR_WIDTH * 2 + ROAD_WIDTH + GAP_WIDTH * 4  # 934 px
WINDOW_HEIGHT = HUD_HEIGHT + ROAD_HEIGHT + FOOTER_HEIGHT       # 666 px

LEFT_PANEL_X = GAP_WIDTH
ROAD_LEFT = LEFT_PANEL_X + SIDEBAR_WIDTH + GAP_WIDTH
ROAD_RIGHT = ROAD_LEFT + ROAD_WIDTH
RIGHT_PANEL_X = ROAD_RIGHT + GAP_WIDTH

ROAD_TOP = HUD_HEIGHT
ROAD_BOTTOM = ROAD_TOP + ROAD_HEIGHT

PLAYER_ROW = ROWS - 1
FPS = 60

# Core gameplay tuning
START_SPEED = 220       # ms per logical tick at level 1
MIN_SPEED = 70          # ms fastest logical tick
SPEED_STEP = 20         # ms faster per level
SPAWN_EVERY = 3         # ticks between traffic spawns
START_LIVES = 3
POINTS_PER_CAR = 1
POINTS_PER_COIN = 3
POINTS_PER_LEVEL = 10

# Challenge durations (seconds)
INVINCIBLE_DURATION = 1.5
NITRO_DURATION = 3.0
POTHOLE_DURATION = 5.5
CRASH_FLASH_DURATION = 0.22
NIGHT_LEVEL = 4

# Accra Route Zones by level
ACCRA_ZONES = [
    (1, "CIRCLE INTERCHANGE"),
    (2, "RING ROAD CENTRAL"),
    (3, "OSU OXFORD STREET"),
    (4, "TEMA MOTORWAY • NIGHT"),
    (6, "SPINTEX EXPRESS • NIGHT"),
]

# Persistence paths
BASE_DIR = Path(__file__).resolve().parent
HIGH_SCORE_FILE = BASE_DIR / "okada_highscore.txt"
LEADERBOARD_FILE = BASE_DIR / "okada_leaderboard.json"
MAX_LEADERBOARD_ENTRIES = 5

# Difficulty presets
DIFFICULTIES = {
    "chill": {
        "label": "Chill Cruise",
        "description": "4 lives, relaxed traffic",
        "speed_mult": 1.18,
        "lives": 4,
        "trotro_chance": 0.15,
        "pothole_chance": 0.10,
    },
    "normal": {
        "label": "Accra Rush",
        "description": "Classic 3 lives & balanced speed",
        "speed_mult": 1.00,
        "lives": 3,
        "trotro_chance": 0.28,
        "pothole_chance": 0.18,
    },
    "rush": {
        "label": "Circle Chaos",
        "description": "High speed, heavy trotros",
        "speed_mult": 0.84,
        "lives": 3,
        "trotro_chance": 0.40,
        "pothole_chance": 0.28,
    },
}
DIFFICULTY_ORDER = ["chill", "normal", "rush"]

# Okada bike & helmet skins
OKADA_SKINS = {
    "emerald": {
        "label": "Accra Green",
        "body": (34, 197, 94),
        "helmet": (21, 128, 61),
        "visor": (187, 247, 208),
    },
    "gold": {
        "label": "Black Star",
        "body": (250, 204, 21),
        "helmet": (161, 98, 7),
        "visor": (254, 249, 195),
    },
    "crimson": {
        "label": "Red Bolt",
        "body": (239, 68, 68),
        "helmet": (153, 27, 27),
        "visor": (254, 202, 202),
    },
    "cobalt": {
        "label": "Ocean Dash",
        "body": (56, 189, 248),
        "helmet": (3, 105, 161),
        "visor": (224, 242, 254),
    },
}
SKIN_ORDER = ["emerald", "gold", "crimson", "cobalt"]

# Vehicle color palettes
CAR_COLOURS = [
    (251, 192, 45),   # taxi yellow
    (229, 57, 53),    # crimson
    (30, 136, 229),   # cobalt blue
    (142, 36, 170),   # purple
    (251, 140, 0),    # amber orange
    (0, 137, 123),    # teal
    (226, 232, 240),  # silver white
    (109, 76, 65),    # bronze
    (216, 27, 96),    # magenta
]

TROTRO_PALETTES = [
    ((234, 179, 8), (37, 99, 235)),    # Classic Accra yellow & blue trotro
    ((248, 250, 252), (220, 38, 38)),  # White & red stripe sprinter
    ((59, 130, 246), (250, 204, 21)),  # Blue & gold stripe
]

# UI and Day/Night color themes
UI_COLORS = {
    "bg": (9, 14, 26),
    "surface": (16, 24, 41),
    "surface_alt": (28, 39, 61),
    "border": (48, 64, 92),
    "text": (248, 250, 252),
    "muted": (148, 163, 184),
    "gold": (250, 204, 21),
    "gold_dark": (202, 138, 4),
    "green": (34, 197, 94),
    "red": (239, 68, 68),
    "cyan": (34, 211, 238),
    "orange": (249, 115, 22),
}

DAY_THEME = {
    "shoulder": (17, 25, 42),
    "curb_a": (226, 232, 240),
    "curb_b": (239, 68, 68),
    "road": (38, 45, 58),
    "road_flash": (153, 27, 27),
    "lane_line": (100, 116, 139),
    "edge_line": (250, 204, 21),
    "is_night": False,
}

NIGHT_THEME = {
    "shoulder": (7, 11, 23),
    "curb_a": (100, 116, 139),
    "curb_b": (153, 27, 27),
    "road": (15, 23, 42),
    "road_flash": (127, 29, 29),
    "lane_line": (51, 65, 85),
    "edge_line": (202, 138, 4),
    "is_night": True,
}
