"""Road, vehicle, okada, lighting, rain, and particle renderer for CODE Rush."""

import math

import pygame

from config import (
    CELL,
    DAY_THEME,
    LANES,
    NIGHT_THEME,
    OKADA_SKINS,
    PLAYER_ROW,
    ROAD_BOTTOM,
    ROAD_HEIGHT,
    ROAD_LEFT,
    ROAD_RIGHT,
    ROAD_TOP,
    ROAD_WIDTH,
    UI_COLORS,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from entities import Coin, Pothole, Vehicle
from game import OkadaGame
from ui.theme import FontBook


class WorldRenderer:
    """Renders the center 9-lane Accra road, curbs, lighting, weather, and FX."""

    def __init__(self, fonts: FontBook) -> None:
        self.fonts = fonts
        self._fx_layer = pygame.Surface((ROAD_WIDTH + 40, ROAD_HEIGHT), pygame.SRCALPHA)

    def draw(self, surface: pygame.Surface, game: OkadaGame) -> None:
        """Render the full backdrop and central 9-lane highway onto `surface`."""
        surface.fill(UI_COLORS["bg"])
        theme = NIGHT_THEME if game.is_night else DAY_THEME
        is_flashing = game.crash_flash_timer > 0.0

        self._draw_road_frame(surface, game, theme)
        self._draw_road_surface(surface, game, theme, is_flashing)

        # Potholes sit on the asphalt
        for pothole in game.potholes:
            self._draw_pothole(surface, pothole)

        # Night headlights projected onto the road
        if game.is_night:
            self._draw_night_headlights(surface, game)

        # Gold cedi coins
        for coin in game.coins:
            self._draw_coin(surface, coin, game)

        # Traffic (1-lane cars & 2-lane trotros)
        for vehicle in game.vehicles:
            self._draw_vehicle(surface, vehicle, game, theme["is_night"])

        # Player okada
        self._draw_okada(surface, game)

        # Rain weather overlay on the road
        if game.rain_enabled:
            self._draw_rain(surface, game)

        # Particles & floating popups
        self._draw_particles(surface, game)
        self._draw_floating_texts(surface, game)

    def _draw_road_frame(
        self, surface: pygame.Surface, game: OkadaGame, theme: dict
    ) -> None:
        """Draw crisp curb strips and roadside glow borders flanking the road."""
        curb_w = 8
        block_h = 24
        offset = int(game.road_scroll_y) % (block_h * 2)
        for y in range(ROAD_TOP - block_h * 2, ROAD_BOTTOM + block_h, block_h):
            yy = y + offset
            if yy + block_h < ROAD_TOP or yy > ROAD_BOTTOM:
                continue
            clipped_top = max(yy, ROAD_TOP)
            clipped_bot = min(yy + block_h, ROAD_BOTTOM)
            if clipped_bot <= clipped_top:
                continue
            is_alt = ((y // block_h) % 2) == 0
            curb_col = theme["curb_a"] if is_alt else theme["curb_b"]
            pygame.draw.rect(
                surface,
                curb_col,
                pygame.Rect(ROAD_LEFT - curb_w, clipped_top, curb_w, clipped_bot - clipped_top),
            )
            pygame.draw.rect(
                surface,
                curb_col,
                pygame.Rect(ROAD_RIGHT, clipped_top, curb_w, clipped_bot - clipped_top),
            )

        # Outer border glow when Nitro is active
        if game.is_nitro_active:
            pygame.draw.rect(
                surface,
                UI_COLORS["cyan"],
                pygame.Rect(ROAD_LEFT - curb_w - 2, ROAD_TOP, ROAD_WIDTH + curb_w * 2 + 4, ROAD_HEIGHT),
                width=2,
            )

    def _draw_road_surface(
        self,
        surface: pygame.Surface,
        game: OkadaGame,
        theme: dict,
        is_flashing: bool,
    ) -> None:
        road_rect = pygame.Rect(ROAD_LEFT, ROAD_TOP, ROAD_WIDTH, ROAD_HEIGHT)
        if is_flashing:
            road_col = theme["road_flash"]
        elif game.rain_enabled:
            # Slightly darker wet asphalt sheen in rain
            r, g, b = theme["road"]
            road_col = (max(6, r - 6), max(10, g - 4), min(255, b + 8))
        else:
            road_col = theme["road"]
        pygame.draw.rect(surface, road_col, road_rect)

        # Yellow road shoulders
        pygame.draw.line(
            surface, theme["edge_line"], (ROAD_LEFT + 1, ROAD_TOP), (ROAD_LEFT + 1, ROAD_BOTTOM), 2
        )
        pygame.draw.line(
            surface, theme["edge_line"], (ROAD_RIGHT - 2, ROAD_TOP), (ROAD_RIGHT - 2, ROAD_BOTTOM), 2
        )

        # Dashed lane dividers scrolling with speed
        dash_period = 36
        dash_len = 18
        scroll = int(game.road_scroll_y) % dash_period
        for lane in range(1, LANES):
            x = ROAD_LEFT + lane * CELL
            for y in range(ROAD_TOP - dash_period, ROAD_BOTTOM, dash_period):
                y0 = max(ROAD_TOP, y + scroll)
                y1 = min(ROAD_BOTTOM, y + scroll + dash_len)
                if y1 > y0:
                    pygame.draw.line(surface, theme["lane_line"], (x, y0), (x, y1), 2)

    def _interp_y(self, prev_row: int, row: int, game: OkadaGame) -> float:
        if game.state != "playing":
            return ROAD_TOP + row * CELL
        interp_row = prev_row + (row - prev_row) * game.tick_progress
        return ROAD_TOP + interp_row * CELL

    def _draw_pothole(self, surface: pygame.Surface, pothole: Pothole) -> None:
        cx = int(ROAD_LEFT + pothole.lane * CELL + CELL * 0.5)
        cy = int(ROAD_TOP + pothole.row * CELL + CELL * 0.5)
        fade = max(0.35, min(1.0, pothole.ttl / max(0.1, pothole.max_ttl)))

        rim_col = (int(120 * fade), int(113 * fade), int(108 * fade))
        hole_col = (15, 23, 42)
        pygame.draw.ellipse(surface, rim_col, pygame.Rect(cx - 14, cy - 10, 28, 20))
        pygame.draw.ellipse(surface, hole_col, pygame.Rect(cx - 10, cy - 7, 20, 14))
        pygame.draw.ellipse(surface, (249, 115, 22), pygame.Rect(cx - 14, cy - 10, 28, 20), 1)

    def _draw_coin(self, surface: pygame.Surface, coin: Coin, game: OkadaGame) -> None:
        cx = int(ROAD_LEFT + coin.lane * CELL + CELL * 0.5)
        cy = int(self._interp_y(coin.prev_row, coin.row, game) + CELL * 0.5)
        if cy < ROAD_TOP - 16 or cy > ROAD_BOTTOM + 16:
            return

        spin = max(0.28, abs(math.cos(coin.phase)))
        half_w = max(4, int(11 * spin))
        half_h = 11

        pygame.draw.ellipse(
            surface,
            (254, 240, 138),
            pygame.Rect(cx - half_w - 2, cy - half_h - 2, (half_w + 2) * 2, (half_h + 2) * 2),
            1,
        )
        pygame.draw.ellipse(
            surface, (250, 204, 21), pygame.Rect(cx - half_w, cy - half_h, half_w * 2, half_h * 2)
        )
        pygame.draw.ellipse(
            surface, (202, 138, 4), pygame.Rect(cx - half_w, cy - half_h, half_w * 2, half_h * 2), 2
        )
        if half_w >= 7:
            pygame.draw.line(
                surface, (254, 249, 195), (cx - 2, cy - 5), (cx - 2, cy + 5), 2
            )

    def _draw_night_headlights(self, surface: pygame.Surface, game: OkadaGame) -> None:
        """Render glowing headlight beams for traffic and the player's okada."""
        self._fx_layer.fill((0, 0, 0, 0))
        origin_x = ROAD_LEFT - 20

        for v in game.vehicles:
            vy = self._interp_y(v.prev_row, v.row, game) - ROAD_TOP
            vx = ROAD_LEFT + v.lane * CELL - origin_x
            vw = v.width_lanes * CELL
            bottom_y = vy + CELL - 3

            beam_centers = (
                [vx + 13, vx + vw - 13] if v.kind == "trotro" else [vx + 10, vx + vw - 10]
            )
            for bx in beam_centers:
                pts = [
                    (bx - 3, bottom_y),
                    (bx + 3, bottom_y),
                    (bx + 15, bottom_y + 52),
                    (bx - 15, bottom_y + 52),
                ]
                pygame.draw.polygon(self._fx_layer, (254, 240, 138, 48), pts)

        px = game.player_visual_x - origin_x
        py = PLAYER_ROW * CELL + 4
        player_cone = [
            (px - 4, py),
            (px + 4, py),
            (px + 30, py - 95),
            (px - 30, py - 95),
        ]
        pygame.draw.polygon(self._fx_layer, (224, 242, 254, 65), player_cone)

        surface.blit(self._fx_layer, (origin_x, ROAD_TOP))

    def _draw_vehicle(
        self, surface: pygame.Surface, v: Vehicle, game: OkadaGame, is_night: bool
    ) -> None:
        x = ROAD_LEFT + v.lane * CELL
        y = int(self._interp_y(v.prev_row, v.row, game))
        if y < ROAD_TOP - CELL or y > ROAD_BOTTOM:
            return

        if v.kind == "trotro":
            self._draw_trotro(surface, x, y, v, is_night)
        else:
            self._draw_car(surface, x, y, v, is_night)

    def _draw_car(
        self, surface: pygame.Surface, x: int, y: int, v: Vehicle, is_night: bool
    ) -> None:
        pad_x = 5
        pad_y = 3
        body = pygame.Rect(x + pad_x, y + pad_y, CELL - pad_x * 2, CELL - pad_y * 2)

        for wx in (body.left - 2, body.right - 1):
            pygame.draw.rect(surface, (15, 23, 42), pygame.Rect(wx, body.top + 5, 3, 7), border_radius=1)
            pygame.draw.rect(surface, (15, 23, 42), pygame.Rect(wx, body.bottom - 12, 3, 7), border_radius=1)

        pygame.draw.rect(surface, v.color, body, border_radius=7)
        pygame.draw.rect(surface, (15, 23, 42), body, width=1, border_radius=7)

        front_glass = pygame.Rect(body.left + 4, body.bottom - 13, body.width - 8, 7)
        rear_glass = pygame.Rect(body.left + 5, body.top + 4, body.width - 10, 5)
        pygame.draw.rect(surface, (30, 41, 59), front_glass, border_radius=2)
        pygame.draw.rect(surface, (30, 41, 59), rear_glass, border_radius=2)

        hl_col = (254, 240, 138) if is_night else (254, 249, 195)
        pygame.draw.circle(surface, hl_col, (body.left + 6, body.bottom - 2), 2)
        pygame.draw.circle(surface, hl_col, (body.right - 6, body.bottom - 2), 2)
        pygame.draw.rect(surface, (239, 68, 68), pygame.Rect(body.left + 5, body.top + 1, 5, 2))
        pygame.draw.rect(surface, (239, 68, 68), pygame.Rect(body.right - 10, body.top + 1, 5, 2))

    def _draw_trotro(
        self, surface: pygame.Surface, x: int, y: int, v: Vehicle, is_night: bool
    ) -> None:
        total_w = CELL * 2
        pad_x = 5
        pad_y = 2
        body = pygame.Rect(x + pad_x, y + pad_y, total_w - pad_x * 2, CELL - pad_y * 2)

        for wx in (body.left - 2, body.right - 1):
            pygame.draw.rect(surface, (15, 23, 42), pygame.Rect(wx, body.top + 4, 3, 8), border_radius=1)
            pygame.draw.rect(surface, (15, 23, 42), pygame.Rect(wx, body.bottom - 12, 3, 8), border_radius=1)

        pygame.draw.rect(surface, v.color, body, border_radius=6)
        stripe = pygame.Rect(body.left + 1, body.centery - 3, body.width - 2, 6)
        pygame.draw.rect(surface, v.accent, stripe)
        pygame.draw.rect(surface, (15, 23, 42), body, width=1, border_radius=6)

        pygame.draw.rect(
            surface,
            (30, 41, 59),
            pygame.Rect(body.left + 8, body.bottom - 10, body.width - 16, 6),
            border_radius=2,
        )
        for rx in range(body.left + 14, body.right - 12, 10):
            pygame.draw.line(surface, (71, 85, 105), (rx, body.top + 4), (rx, body.top + 11), 2)

        hl_col = (254, 240, 138) if is_night else (254, 249, 195)
        pygame.draw.circle(surface, hl_col, (body.left + 9, body.bottom - 2), 3)
        pygame.draw.circle(surface, hl_col, (body.right - 9, body.bottom - 2), 3)

    def _draw_okada(self, surface: pygame.Surface, game: OkadaGame) -> None:
        blink_alpha = 110 if (game.is_invincible and int(game.invincible_timer * 14) % 2 == 0) else 255
        skin = OKADA_SKINS[game.skin]
        cx = int(game.player_visual_x)
        cy = int(ROAD_TOP + PLAYER_ROW * CELL + CELL * 0.5)

        bike_surf = pygame.Surface((CELL + 14, CELL + 14), pygame.SRCALPHA)
        bc = bike_surf.get_rect().center

        if game.is_invincible:
            pygame.draw.circle(bike_surf, (34, 211, 238, 135), bc, 21, 2)
        if game.is_nitro_active:
            pygame.draw.circle(bike_surf, (250, 204, 21, 125), bc, 20, 2)

        pygame.draw.rect(bike_surf, (15, 23, 42, blink_alpha), pygame.Rect(bc[0] - 3, bc[1] - 17, 6, 9), border_radius=2)
        pygame.draw.rect(bike_surf, (15, 23, 42, blink_alpha), pygame.Rect(bc[0] - 3, bc[1] + 9, 6, 9), border_radius=2)

        pygame.draw.line(
            bike_surf, (203, 213, 225, blink_alpha), (bc[0] - 12, bc[1] - 8), (bc[0] + 12, bc[1] - 8), 3
        )
        pygame.draw.rect(
            bike_surf,
            (*skin["body"], blink_alpha),
            pygame.Rect(bc[0] - 6, bc[1] - 10, 12, 22),
            border_radius=5,
        )
        pygame.draw.ellipse(
            bike_surf,
            (30, 41, 59, blink_alpha),
            pygame.Rect(bc[0] - 10, bc[1] - 4, 20, 11),
        )
        pygame.draw.circle(bike_surf, (*skin["helmet"], blink_alpha), (bc[0], bc[1] - 2), 8)
        pygame.draw.circle(bike_surf, (*skin["visor"], blink_alpha), (bc[0], bc[1] - 2), 8, 2)
        pygame.draw.arc(
            bike_surf,
            (226, 232, 240, blink_alpha),
            pygame.Rect(bc[0] - 6, bc[1] - 8, 12, 8),
            0.3,
            2.8,
            2,
        )

        surface.blit(bike_surf, (cx - bc[0], cy - bc[1]))

    def _draw_rain(self, surface: pygame.Surface, game: OkadaGame) -> None:
        clip_prev = surface.get_clip()
        surface.set_clip(pygame.Rect(ROAD_LEFT, ROAD_TOP, ROAD_WIDTH, ROAD_HEIGHT))
        for drop in game.raindrops:
            pygame.draw.line(
                surface,
                (148, 197, 248),
                (int(drop.x), int(drop.y)),
                (int(drop.x - 2), int(drop.y + drop.length)),
                1,
            )
        surface.set_clip(clip_prev)

    def _draw_particles(self, surface: pygame.Surface, game: OkadaGame) -> None:
        for p in game.particles:
            ratio = max(0.0, min(1.0, p.life / max(0.01, p.max_life)))
            r = max(1, int(p.radius * ratio))
            pygame.draw.circle(surface, p.color, (int(p.x), int(p.y)), r)

    def _draw_floating_texts(self, surface: pygame.Surface, game: OkadaGame) -> None:
        for ft in game.floating_texts:
            txt = self.fonts.subheading.render(ft.text, True, ft.color)
            rect = txt.get_rect(center=(int(ft.x), int(ft.y)))
            shadow = self.fonts.subheading.render(ft.text, True, (15, 23, 42))
            surface.blit(shadow, (rect.x + 1, rect.y + 1))
            surface.blit(txt, rect)
