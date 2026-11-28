"""Pure game logic functions for CODE Rush (no GUI dependencies).

All core functions from Part A of the lab specification are kept clean
and compatible so they can be verified independently.
"""

import random
from typing import Iterable, List, Optional, Sequence, Tuple

from config import (
    ACCRA_ZONES,
    LANES,
    MIN_SPEED,
    POINTS_PER_LEVEL,
    ROWS,
    SPEED_STEP,
    START_SPEED,
)

GridPos = Tuple[int, int]


def move_down(items: Iterable[GridPos]) -> List[GridPos]:
    """Return a new list with every (lane, row) moved one row down."""
    return [(lane, row + 1) for lane, row in items]


def on_road(items: Iterable[GridPos]) -> List[GridPos]:
    """Keep only the items whose row is still on the road."""
    return [(lane, row) for lane, row in items if 0 <= row < ROWS]


def clamp_lane(lane: int) -> int:
    """Keep a lane number between 0 and LANES - 1."""
    return max(0, min(LANES - 1, lane))


def spawn_cars(count: int) -> List[GridPos]:
    """Return `count` new cars in different random lanes on row 0."""
    safe_count = max(0, min(count, LANES))
    lanes = random.sample(range(LANES), safe_count)
    return [(lane, 0) for lane in lanes]


def cars_per_spawn(level: int) -> int:
    """1 car per spawn at levels 1-2, 2 cars from level 3, 3 cars from level 6."""
    if level >= 6:
        return 3
    if level >= 3:
        return 2
    return 1


def level_for(score: int) -> int:
    """Level goes up every 10 points (minimum level 1)."""
    return max(1, (score // POINTS_PER_LEVEL) + 1)


def speed_for(level: int) -> int:
    """Each level is 20 ms faster, but never faster than 70 ms."""
    return max(MIN_SPEED, START_SPEED - (max(1, level) - 1) * SPEED_STEP)


def tick_interval_seconds(
    level: int,
    difficulty_mult: float = 1.0,
    nitro_active: bool = False,
    throttle_mode: int = 0,
) -> float:
    """Compute the logical tick interval in seconds with difficulty, throttle & nitro."""
    base_ms = speed_for(level) * difficulty_mult
    if throttle_mode > 0:
        base_ms *= 0.78
    elif throttle_mode < 0:
        base_ms *= 1.28
    if nitro_active:
        base_ms *= 0.5
    return max(0.045, base_ms / 1000.0)


def zone_for_level(level: int) -> str:
    """Return the Accra route zone label for the given level."""
    label = ACCRA_ZONES[0][1]
    for min_lvl, name in ACCRA_ZONES:
        if level >= min_lvl:
            label = name
    return label


def compute_speed_kmh(
    level: int,
    nitro_active: bool = False,
    throttle_mode: int = 0,
) -> int:
    """Map current level, throttle, and nitro to an arcade speedometer reading (KM/H)."""
    base = 58 + (max(1, level) - 1) * 14
    if throttle_mode > 0:
        base += 26
    elif throttle_mode < 0:
        base -= 18
    if nitro_active:
        base += 52
    return max(32, min(220, base))


def pick_trotro_pair(occupied_lanes: Sequence[int]) -> Optional[Tuple[int, int]]:
    """Find a random adjacent lane pair (lane, lane + 1) not overlapping occupied lanes."""
    occupied = set(occupied_lanes)
    candidates = [
        lane
        for lane in range(LANES - 1)
        if lane not in occupied and (lane + 1) not in occupied
    ]
    if not candidates:
        return None
    left_lane = random.choice(candidates)
    return (left_lane, clamp_lane(left_lane + 1))


def pick_free_lane(occupied_lanes: Sequence[int]) -> Optional[int]:
    """Pick a random lane that is not currently in `occupied_lanes`."""
    occupied = set(occupied_lanes)
    free = [lane for lane in range(LANES) if lane not in occupied]
    if not free:
        return None
    return random.choice(free)
