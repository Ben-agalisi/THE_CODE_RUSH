"""Core game controller (OkadaGame) managing state, telemetry, spawns, and challenges."""

import random
from typing import Dict, List

from audio import SoundManager
from config import (
    CAR_COLOURS,
    CELL,
    CRASH_FLASH_DURATION,
    DIFFICULTIES,
    INVINCIBLE_DURATION,
    LANES,
    NIGHT_LEVEL,
    NITRO_DURATION,
    PLAYER_ROW,
    POINTS_PER_CAR,
    POINTS_PER_COIN,
    POTHOLE_DURATION,
    ROAD_BOTTOM,
    ROAD_LEFT,
    ROAD_RIGHT,
    ROAD_TOP,
    ROWS,
    SPAWN_EVERY,
    TROTRO_PALETTES,
    UI_COLORS,
)
from entities import Coin, FloatingText, Particle, Pothole, Raindrop, Vehicle
from logic import (
    cars_per_spawn,
    clamp_lane,
    compute_speed_kmh,
    level_for,
    pick_free_lane,
    pick_trotro_pair,
    tick_interval_seconds,
    zone_for_level,
)
from storage import (
    load_high_score,
    load_leaderboard,
    qualifies_for_leaderboard,
    record_score,
    save_high_score,
)


class OkadaGame:
    """Object-oriented state machine and simulation engine for CODE Rush."""

    def __init__(self, sound: SoundManager) -> None:
        self.sound = sound

        # Persistent / menu settings
        self.state = "menu"  # menu | playing | paused | game_over | leaderboard
        self.difficulty = "normal"
        self.skin = "emerald"
        self.player_name = ""
        self.high_score = load_high_score()
        self.leaderboard = load_leaderboard()

        # Run state
        self.player_lane = LANES // 2
        self.player_visual_x = self._lane_center_x(self.player_lane)
        self.vehicles: List[Vehicle] = []
        self.coins: List[Coin] = []
        self.potholes: List[Pothole] = []
        self.particles: List[Particle] = []
        self.floating_texts: List[FloatingText] = []
        self.raindrops: List[Raindrop] = []

        self.score = 0
        self.level = 1
        self.lives = 3
        self.max_lives = 3
        self.tick = 0
        self.tick_timer = 0.0
        self.tick_interval = tick_interval_seconds(1)
        self.road_scroll_y = 0.0

        # Live telemetry & weather
        self.cedis_collected = 0
        self.distance_km = 0.0
        self.speed_kmh = 58.0
        self.near_miss_streak = 0
        self.best_streak = 0
        self.throttle_mode = 0  # -1 brake, 0 cruise, 1 throttle
        self.rain_enabled = False

        # Challenge timers & flags
        self.invincible_timer = 0.0
        self.crash_flash_timer = 0.0
        self.nitro_timer = 0.0
        self.nitro_available = True
        self.new_high_score = False
        self.score_saved = False
        self.qualifies_top5 = False

    @property
    def difficulty_cfg(self) -> Dict:
        return DIFFICULTIES[self.difficulty]

    @property
    def is_night(self) -> bool:
        return self.level >= NIGHT_LEVEL

    @property
    def zone_name(self) -> str:
        return zone_for_level(self.level)

    @property
    def is_nitro_active(self) -> bool:
        return self.nitro_timer > 0.0

    @property
    def is_invincible(self) -> bool:
        return self.invincible_timer > 0.0

    @property
    def tick_progress(self) -> float:
        """Normalized [0, 1] interpolation progress between logical ticks."""
        if self.tick_interval <= 0:
            return 1.0
        return max(0.0, min(1.0, self.tick_timer / self.tick_interval))

    @staticmethod
    def _lane_center_x(lane: int) -> float:
        return ROAD_LEFT + lane * CELL + CELL * 0.5

    @staticmethod
    def _row_center_y(row: float) -> float:
        return ROAD_TOP + row * CELL + CELL * 0.5

    def start_run(self) -> None:
        """Reset run state and begin playing."""
        cfg = self.difficulty_cfg
        self.player_lane = LANES // 2
        self.player_visual_x = self._lane_center_x(self.player_lane)
        self.vehicles.clear()
        self.coins.clear()
        self.potholes.clear()
        self.particles.clear()
        self.floating_texts.clear()

        self.score = 0
        self.level = 1
        self.max_lives = cfg["lives"]
        self.lives = self.max_lives
        self.tick = 0
        self.tick_timer = 0.0
        self.throttle_mode = 0
        self.tick_interval = tick_interval_seconds(1, cfg["speed_mult"], False, 0)

        self.cedis_collected = 0
        self.distance_km = 0.0
        self.speed_kmh = float(compute_speed_kmh(1, False, 0))
        self.near_miss_streak = 0
        self.best_streak = 0

        self.invincible_timer = 0.0
        self.crash_flash_timer = 0.0
        self.nitro_timer = 0.0
        self.nitro_available = True
        self.new_high_score = False
        self.score_saved = False
        self.qualifies_top5 = False

        self.state = "playing"
        self.sound.play("click")

    def toggle_pause(self) -> None:
        """Pause or resume the active run."""
        if self.state == "playing":
            self.state = "paused"
            self.throttle_mode = 0
            self.sound.play("click")
        elif self.state == "paused":
            self.state = "playing"
            self.sound.play("click")

    def toggle_rain(self) -> None:
        """Toggle Accra Rain weather overlay."""
        self.rain_enabled = not self.rain_enabled
        if self.rain_enabled and not self.raindrops:
            self._seed_rain()
        self.sound.play("click")

    def set_throttle(self, mode: int) -> None:
        """Set throttle (-1 brake, 0 cruise, 1 throttle) and refresh tick interval."""
        clamped = -1 if mode < 0 else (1 if mode > 0 else 0)
        if clamped != self.throttle_mode:
            self.throttle_mode = clamped
            self.tick_interval = tick_interval_seconds(
                self.level,
                self.difficulty_cfg["speed_mult"],
                self.is_nitro_active,
                self.throttle_mode,
            )

    def open_leaderboard(self) -> None:
        """Refresh and display the Top 5 leaderboard screen."""
        self.leaderboard = load_leaderboard()
        self.state = "leaderboard"
        self.sound.play("click")

    def open_menu(self) -> None:
        """Return to the main menu."""
        self.leaderboard = load_leaderboard()
        self.throttle_mode = 0
        self.state = "menu"
        self.sound.play("click")

    def move_player(self, step: int) -> None:
        """Move the okada left (-1) or right (+1), clamped to road edges."""
        if self.state != "playing":
            return
        new_lane = clamp_lane(self.player_lane + step)
        if new_lane != self.player_lane:
            self.player_lane = new_lane
            self._check_hits()

    def honk_horn(self) -> None:
        """Challenge: Horn and sounds — honk the okada horn."""
        if self.state == "playing":
            self.sound.play("horn")
            self._spawn_floating_text(
                self.player_visual_x,
                self._row_center_y(PLAYER_ROW) - 26,
                "BEEP!",
                UI_COLORS["gold"],
                duration=0.55,
            )

    def activate_nitro(self) -> None:
        """Challenge: Nitro — 3s speed burst with 2x points, once per level."""
        if self.state != "playing":
            return
        if not self.nitro_available or self.is_nitro_active:
            return
        self.nitro_available = False
        self.nitro_timer = NITRO_DURATION
        self.tick_interval = tick_interval_seconds(
            self.level,
            self.difficulty_cfg["speed_mult"],
            True,
            self.throttle_mode,
        )
        self.sound.play("nitro")
        self._spawn_floating_text(
            self.player_visual_x,
            self._row_center_y(PLAYER_ROW) - 30,
            "NITRO 2X!",
            UI_COLORS["cyan"],
            duration=1.1,
        )

    def submit_leaderboard_name(self) -> None:
        """Save the finished run score with the entered rider name."""
        if self.score_saved:
            return
        self.leaderboard = record_score(
            self.player_name, self.score, self.level, self.difficulty
        )
        self.high_score = load_high_score()
        self.score_saved = True
        self.sound.play("click")

    def update(self, dt: float) -> None:
        """Advance smooth animations, telemetry, weather, timers, and logical ticks."""
        dt = min(dt, 0.05)

        self._update_fx(dt)
        if self.rain_enabled:
            self._update_rain(dt)

        if self.state != "playing":
            return

        # Smooth horizontal glide for the okada
        target_x = self._lane_center_x(self.player_lane)
        self.player_visual_x += (target_x - self.player_visual_x) * min(1.0, dt * 20.0)

        # Smooth speedometer and odometer telemetry
        target_kmh = float(
            compute_speed_kmh(self.level, self.is_nitro_active, self.throttle_mode)
        )
        self.speed_kmh += (target_kmh - self.speed_kmh) * min(1.0, dt * 6.5)
        self.distance_km += (self.speed_kmh / 3600.0) * dt * 2.4

        # Road scrolling speed scales with current tick speed
        px_per_sec = CELL / max(0.045, self.tick_interval)
        self.road_scroll_y = (self.road_scroll_y + px_per_sec * dt) % 36.0

        # Active challenge timers
        if self.invincible_timer > 0.0:
            self.invincible_timer = max(0.0, self.invincible_timer - dt)
        if self.crash_flash_timer > 0.0:
            self.crash_flash_timer = max(0.0, self.crash_flash_timer - dt)
        if self.nitro_timer > 0.0:
            self.nitro_timer = max(0.0, self.nitro_timer - dt)
            self._emit_nitro_exhaust()
            if self.nitro_timer == 0.0:
                self.tick_interval = tick_interval_seconds(
                    self.level,
                    self.difficulty_cfg["speed_mult"],
                    False,
                    self.throttle_mode,
                )

        # Pothole lifetimes
        for pothole in self.potholes:
            pothole.ttl -= dt
        self.potholes = [p for p in self.potholes if p.ttl > 0.0]

        # Coin spin phase
        for coin in self.coins:
            coin.phase += dt * 7.0

        # Step logical row ticks
        self.tick_timer += dt
        while self.tick_timer >= self.tick_interval and self.state == "playing":
            self.tick_timer -= self.tick_interval
            self._step_tick()

    def _step_tick(self) -> None:
        """Execute one discrete row tick: move, score dodged, near-miss, spawn, check hits."""
        self.tick += 1

        # Move vehicles down 1 row and keep those still on the road
        for v in self.vehicles:
            v.prev_row = v.row
            v.row += 1
        before_count = len(self.vehicles)
        self.vehicles = [v for v in self.vehicles if v.row < ROWS]
        dodged = before_count - len(self.vehicles)

        if dodged > 0:
            mult = 2 if self.is_nitro_active else 1
            self._add_score(dodged * POINTS_PER_CAR * mult)

        # Move coins down 1 row
        for c in self.coins:
            c.prev_row = c.row
            c.row += 1
        self.coins = [c for c in self.coins if c.row < ROWS]

        # Spawn new traffic, coins, and potholes
        if self.tick % SPAWN_EVERY == 0:
            self._spawn_wave()

        alive = self._check_hits()
        if alive:
            self._check_near_misses()

    def _check_near_misses(self) -> None:
        """Reward weaving right beside a vehicle on the bottom row without crashing."""
        near_hit = any(
            v.row == PLAYER_ROW
            and min(abs(cell_lane - self.player_lane) for cell_lane, _ in v.occupied_cells()) == 1
            for v in self.vehicles
        )
        if near_hit:
            self.near_miss_streak += 1
            self.best_streak = max(self.best_streak, self.near_miss_streak)
            if self.near_miss_streak >= 2:
                bonus = 2 if self.is_nitro_active else 1
                self._add_score(bonus)
                self._spawn_floating_text(
                    self.player_visual_x,
                    self._row_center_y(PLAYER_ROW) - 34,
                    f"NEAR MISS x{self.near_miss_streak}!",
                    UI_COLORS["cyan"],
                    duration=0.75,
                )

    def _spawn_wave(self) -> None:
        """Spawn cars, occasional 2-lane trotros, cedi coins, and potholes."""
        cfg = self.difficulty_cfg
        target = cars_per_spawn(self.level)
        occupied: List[int] = []

        spawned = 0
        while spawned < target:
            if len(occupied) >= LANES - 2:
                break

            can_trotro = (
                (target - spawned) >= 1
                and len(occupied) <= LANES - 4
                and random.random() < cfg["trotro_chance"]
            )
            if can_trotro:
                pair = pick_trotro_pair(occupied)
                if pair is not None:
                    left_lane, right_lane = pair
                    body, stripe = random.choice(TROTRO_PALETTES)
                    self.vehicles.append(
                        Vehicle(
                            lane=left_lane,
                            row=0,
                            prev_row=-1,
                            width_lanes=2,
                            kind="trotro",
                            color=body,
                            accent=stripe,
                        )
                    )
                    occupied.extend([left_lane, right_lane])
                    spawned += 1
                    continue

            lane = pick_free_lane(occupied)
            if lane is None:
                break
            self.vehicles.append(
                Vehicle(
                    lane=lane,
                    row=0,
                    prev_row=-1,
                    width_lanes=1,
                    kind="car",
                    color=CAR_COLOURS[random.randrange(len(CAR_COLOURS))],
                )
            )
            occupied.append(lane)
            spawned += 1

        # Gold cedi coin (~28% chance on a free lane)
        if random.random() < 0.28:
            coin_lane = pick_free_lane(occupied)
            if coin_lane is not None:
                self.coins.append(Coin(lane=coin_lane, row=0, prev_row=-1))

        # Stationary pothole hazard
        if len(self.potholes) < 2 and random.random() < cfg["pothole_chance"]:
            p_lane = random.randrange(LANES)
            p_row = random.randint(2, ROWS - 4)
            already = any(p.lane == p_lane and p.row == p_row for p in self.potholes)
            if not already:
                self.potholes.append(
                    Pothole(
                        lane=p_lane,
                        row=p_row,
                        ttl=POTHOLE_DURATION,
                        max_ttl=POTHOLE_DURATION,
                    )
                )

    def _add_score(self, points: int) -> None:
        """Increase score and handle level transitions + nitro recharge."""
        self.score += points
        new_level = level_for(self.score)
        if new_level > self.level:
            was_night = self.is_night
            self.level = new_level
            self.nitro_available = True
            self.tick_interval = tick_interval_seconds(
                self.level,
                self.difficulty_cfg["speed_mult"],
                self.is_nitro_active,
                self.throttle_mode,
            )
            self.sound.play("level_up")
            banner = (
                "NIGHT DRIVE!"
                if (not was_night and self.is_night)
                else f"LEVEL {self.level}!"
            )
            self._spawn_floating_text(
                ROAD_LEFT + (LANES * CELL) * 0.5,
                ROAD_TOP + 90,
                banner,
                UI_COLORS["cyan"] if self.is_night else UI_COLORS["gold"],
                duration=1.3,
            )

    def _check_hits(self) -> bool:
        """Handle coin pickups, vehicle crashes, and potholes. Returns True if alive."""
        me = (self.player_lane, PLAYER_ROW)

        # Coin collection (still allowed while invincible)
        for idx, coin in enumerate(self.coins):
            if (coin.lane, coin.row) == me:
                self.coins.pop(idx)
                mult = 2 if self.is_nitro_active else 1
                pts = POINTS_PER_COIN * mult
                self.cedis_collected += pts
                self._add_score(pts)
                self.sound.play("coin")
                cx = self._lane_center_x(coin.lane)
                cy = self._row_center_y(PLAYER_ROW)
                self._spawn_burst(cx, cy, UI_COLORS["gold"], count=12)
                self._spawn_floating_text(cx, cy - 18, f"+{pts}₵", UI_COLORS["gold"])
                break

        # Challenge: Safe after a crash — skip hazards during invincibility
        if self.is_invincible:
            return True

        # Vehicle collision (cars & 2-lane trotros)
        for idx, vehicle in enumerate(self.vehicles):
            if me in vehicle.occupied_cells():
                self.vehicles.pop(idx)
                self._spawn_burst(
                    self.player_visual_x,
                    self._row_center_y(PLAYER_ROW),
                    UI_COLORS["red"],
                    count=18,
                )
                return self._lose_life("CRASH!")

        # Pothole collision
        for idx, pothole in enumerate(self.potholes):
            if (pothole.lane, pothole.row) == me:
                self.potholes.pop(idx)
                self._spawn_burst(
                    self.player_visual_x,
                    self._row_center_y(PLAYER_ROW),
                    (148, 163, 184),
                    count=14,
                )
                return self._lose_life("POTHOLE!")

        return True

    def _lose_life(self, reason: str) -> bool:
        """Deduct a life, reset streak, trigger flash + invincibility, or end run."""
        self.lives -= 1
        self.near_miss_streak = 0
        self.crash_flash_timer = CRASH_FLASH_DURATION
        self.sound.play("crash")
        self._spawn_floating_text(
            self.player_visual_x,
            self._row_center_y(PLAYER_ROW) - 24,
            reason,
            UI_COLORS["red"],
        )

        if self.lives <= 0:
            self.lives = 0
            self._trigger_game_over()
            return False

        self.invincible_timer = INVINCIBLE_DURATION
        return True

    def _trigger_game_over(self) -> None:
        """Freeze simulation, evaluate high score / Top 5, and switch to Game Over."""
        self.state = "game_over"
        self.nitro_timer = 0.0
        self.throttle_mode = 0
        if self.score > self.high_score:
            self.high_score = self.score
            save_high_score(self.high_score)
            self.new_high_score = True
        self.qualifies_top5 = qualifies_for_leaderboard(self.score)

    def _seed_rain(self) -> None:
        self.raindrops = [
            Raindrop(
                x=random.uniform(ROAD_LEFT, ROAD_RIGHT),
                y=random.uniform(ROAD_TOP, ROAD_BOTTOM),
                length=random.uniform(10, 18),
                speed=random.uniform(360, 520),
            )
            for _ in range(42)
        ]

    def _update_rain(self, dt: float) -> None:
        for drop in self.raindrops:
            drop.x -= drop.speed * 0.14 * dt
            drop.y += drop.speed * dt
            if drop.y > ROAD_BOTTOM:
                drop.y = ROAD_TOP - drop.length
                drop.x = random.uniform(ROAD_LEFT, ROAD_RIGHT)
            elif drop.x < ROAD_LEFT:
                drop.x = ROAD_RIGHT - 2

    def _spawn_burst(
        self, x: float, y: float, color: tuple[int, int, int], count: int = 12
    ) -> None:
        for _ in range(count):
            vx = random.uniform(-140.0, 140.0)
            vy = random.uniform(-160.0, 80.0)
            life = random.uniform(0.25, 0.55)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=vx,
                    vy=vy,
                    color=color,
                    radius=random.uniform(2.5, 5.0),
                    life=life,
                    max_life=life,
                )
            )

    def _emit_nitro_exhaust(self) -> None:
        if random.random() < 0.65:
            color = random.choice([UI_COLORS["cyan"], UI_COLORS["gold"], UI_COLORS["orange"]])
            self.particles.append(
                Particle(
                    x=self.player_visual_x + random.uniform(-5, 5),
                    y=self._row_center_y(PLAYER_ROW) + 16,
                    vx=random.uniform(-20, 20),
                    vy=random.uniform(70, 130),
                    color=color,
                    radius=random.uniform(2.5, 4.5),
                    life=0.22,
                    max_life=0.22,
                )
            )

    def _spawn_floating_text(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int],
        duration: float = 0.85,
    ) -> None:
        self.floating_texts.append(
            FloatingText(x=x, y=y, text=text, color=color, life=duration, max_life=duration)
        )

    def _update_fx(self, dt: float) -> None:
        for p in self.particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.life -= dt
        self.particles = [p for p in self.particles if p.life > 0.0]

        for ft in self.floating_texts:
            ft.y += ft.vy * dt
            ft.life -= dt
        self.floating_texts = [ft for ft in self.floating_texts if ft.life > 0.0]
