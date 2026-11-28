"""Game entity dataclasses for vehicles, coins, potholes, weather, and visual FX."""

from dataclasses import dataclass
from typing import Tuple

ColorRGB = Tuple[int, int, int]


@dataclass
class Vehicle:
    """Represents a falling car (1 lane) or Accra trotro (2 lanes)."""

    lane: int
    row: int
    prev_row: int
    width_lanes: int = 1
    kind: str = "car"
    color: ColorRGB = (251, 192, 45)
    accent: ColorRGB = (30, 41, 59)

    def occupied_cells(self) -> Tuple[Tuple[int, int], ...]:
        """Return all (lane, row) cells occupied by this vehicle."""
        return tuple((self.lane + offset, self.row) for offset in range(self.width_lanes))


@dataclass
class Coin:
    """Represents a falling gold cedi coin."""

    lane: int
    row: int
    prev_row: int
    phase: float = 0.0


@dataclass
class Pothole:
    """Temporary stationary road hazard that costs a life on impact."""

    lane: int
    row: int
    ttl: float
    max_ttl: float


@dataclass
class Particle:
    """Short-lived visual spark for coins, crashes, and nitro flames."""

    x: float
    y: float
    vx: float
    vy: float
    color: ColorRGB
    radius: float
    life: float
    max_life: float


@dataclass
class FloatingText:
    """Rising score or status popup rendered over the road."""

    x: float
    y: float
    text: str
    color: ColorRGB
    life: float = 0.9
    max_life: float = 0.9
    vy: float = -42.0


@dataclass
class Raindrop:
    """Animated raindrop streak over the road during Accra Rain weather."""

    x: float
    y: float
    length: float
    speed: float
