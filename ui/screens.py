"""Widescreen dual-telemetry HUD, 9-lane radar, speedometer, and overlays.

🎓 TEACHING NOTE — Touch Controls Architecture
───────────────────────────────────────────────
On mobile / web there is no keyboard, so we draw 4 large semi-transparent
touch buttons directly onto the game screen:

   [  ◀ STEER  ]  ←── Left sidebar bottom    Right sidebar bottom ──→  [  STEER ▶  ]
                       [ ⚡ NITRO ]  [ 📢 HORN ]   ←── above footer

These buttons are:
  • Drawn ONLY when state == "playing"  (no clutter on menus)
  • Semi-transparent so telemetry data underneath is still visible
  • Nitro and horn appear briefly at the start of a run, then clear the road
  • Also clickable with a mouse on desktop (useful for testing)
  • Handled via handle_touch_play() called from main.py on FINGERDOWN

The normalised finger coordinates from FINGERDOWN are converted to pixels
in main.py and passed here as a plain (x, y) tuple — exactly the same
shape as a mouse click — so no special casing is needed in handle_click.
"""

from typing import List, Tuple

import pygame

from config import (
    DIFFICULTIES,
    DIFFICULTY_ORDER,
    FOOTER_HEIGHT,
    GAME_TITLE,
    HUD_HEIGHT,
    INVINCIBLE_DURATION,
    LANES,
    LEFT_PANEL_X,
    NITRO_DURATION,
    OKADA_SKINS,
    RIGHT_PANEL_X,
    ROAD_BOTTOM,
    ROAD_TOP,
    ROWS,
    SIDEBAR_WIDTH,
    SKIN_ORDER,
    UI_COLORS,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)

# ── Touch button rectangles ───────────────────────────────────────────────────
# 🎓 These are defined once at module level (not inside __init__) so they are
# constants — same position every frame — which is important for hit-testing.
#
# Left / Right steer: occupy the bottom portion of each sidebar so they never
# cover the 9-lane road in the centre.
_TOUCH_BTN_H = 112
_TOUCH_BTN_Y = ROAD_BOTTOM - _TOUCH_BTN_H - 10

TOUCH_LEFT_RECT = pygame.Rect(
    LEFT_PANEL_X + 10, _TOUCH_BTN_Y, SIDEBAR_WIDTH - 20, _TOUCH_BTN_H
)
TOUCH_RIGHT_RECT = pygame.Rect(
    RIGHT_PANEL_X + 10, _TOUCH_BTN_Y, SIDEBAR_WIDTH - 20, _TOUCH_BTN_H
)

# Nitro & Horn briefly appear over the road at the start of each run.
_ACTION_Y = WINDOW_HEIGHT - FOOTER_HEIGHT - 62
_ACTION_W = 110
_ACTION_H = 50
_ACTION_BUTTON_DISPLAY_MS = 3000
TOUCH_NITRO_RECT = pygame.Rect(WINDOW_WIDTH // 2 - _ACTION_W - 6, _ACTION_Y, _ACTION_W, _ACTION_H)
TOUCH_HORN_RECT  = pygame.Rect(WINDOW_WIDTH // 2 + 6,              _ACTION_Y, _ACTION_W, _ACTION_H)
from game import OkadaGame
from ui.theme import (
    Button,
    FontBook,
    draw_kente_strip,
    draw_keycap,
    draw_panel,
    draw_speaker_icon,
    draw_speedometer_gauge,
)


class ScreenUI:
    """Draws header, dual telemetry sidebars, footer keycaps, and state overlays."""

    def __init__(self, fonts: FontBook) -> None:
        self.fonts = fonts
        self.buttons: List[Button] = []
        self.mute_rect = pygame.Rect(WINDOW_WIDTH - 46, 13, 30, 28)
        self.name_input_rect: pygame.Rect | None = None
        self.name_input_active = True
        self._action_buttons_shown_for_run = False
        self._action_buttons_hide_at = 0

    def draw(self, surface: pygame.Surface, game: OkadaGame) -> None:
        """Render top header, left/right telemetry panels, footer, and active modal."""
        self.buttons.clear()
        self.name_input_rect = None
        mouse_pos = pygame.mouse.get_pos()

        self._draw_header(surface, game, mouse_pos)
        self._draw_left_sidebar(surface, game)
        self._draw_right_sidebar(surface, game, mouse_pos)
        self._draw_footer(surface)

        if game.state == "menu":
            self._draw_menu(surface, game, mouse_pos)
        elif game.state == "paused":
            self._draw_pause(surface, mouse_pos)
        elif game.state == "game_over":
            self._draw_game_over(surface, game, mouse_pos)
        elif game.state == "leaderboard":
            self._draw_leaderboard(surface, game, mouse_pos)

        # Always draw touch controls last (on top) so they're tappable
        self._draw_touch_controls(surface, game, mouse_pos)

    # ── Touch / Mobile methods ────────────────────────────────────────────────

    def handle_touch_play(self, pos: Tuple[int, int], game: OkadaGame) -> None:
        """
        🎓 TEACHING NOTE
        Called from main.py on every FINGERDOWN event (and also works with
        mouse clicks for desktop testing).  We only act when the game is in
        the 'playing' state so the steer/nitro/horn buttons don't interfere
        with the menu overlays (those are handled by handle_click instead).
        """
        if game.state != "playing":
            return
        x, y = pos
        action_buttons_visible = self._touch_action_buttons_visible(game)
        if TOUCH_LEFT_RECT.collidepoint(x, y):
            game.move_player(-1)       # Steer left one lane
        elif TOUCH_RIGHT_RECT.collidepoint(x, y):
            game.move_player(1)        # Steer right one lane
        elif action_buttons_visible and TOUCH_NITRO_RECT.collidepoint(x, y):
            game.activate_nitro()
        elif action_buttons_visible and TOUCH_HORN_RECT.collidepoint(x, y):
            game.honk_horn()

    def _touch_action_buttons_visible(self, game: OkadaGame) -> bool:
        if game.state in ("menu", "game_over", "leaderboard"):
            self._action_buttons_shown_for_run = False
            return False

        if game.state not in ("playing", "paused"):
            return False

        now = pygame.time.get_ticks()
        if not self._action_buttons_shown_for_run:
            self._action_buttons_shown_for_run = True
            self._action_buttons_hide_at = now + _ACTION_BUTTON_DISPLAY_MS

        return now < self._action_buttons_hide_at

    def _draw_touch_controls(
        self, surface: pygame.Surface, game: OkadaGame, mouse_pos: Tuple[int, int]
    ) -> None:
        """
        🎓 TEACHING NOTE — Semi-transparent surface trick
        ──────────────────────────────────────────────────
        We want buttons that are see-through (alpha < 255) but pygame.draw
        functions only draw fully opaque shapes.

        The trick:
          1. Create a small temporary Surface with SRCALPHA flag
             (SRCALPHA means every pixel stores an alpha channel)
          2. Draw onto THAT surface with a colour that includes alpha < 255
          3. Blit (paste) the transparent surface onto the main screen

        This is a very common pygame pattern for HUD overlays!
        """
        # Only show touch buttons when actively playing or paused
        if game.state not in ("playing", "paused"):
            self._touch_action_buttons_visible(game)
            return

        controls = [
            (TOUCH_LEFT_RECT,  "STEER",  "<<", UI_COLORS["green"]),
            (TOUCH_RIGHT_RECT, "STEER",  ">>", UI_COLORS["green"]),
        ]
        if self._touch_action_buttons_visible(game):
            controls.extend([
                (TOUCH_NITRO_RECT, "NITRO", "N", UI_COLORS["cyan"]),
                (TOUCH_HORN_RECT, "HORN", "H", UI_COLORS["gold"]),
            ])

        for rect, label, icon, base_col in controls:
            hovered = rect.collidepoint(mouse_pos)
            alpha = 210 if hovered else 165

            # 🎓 Step 1: temporary transparent surface
            btn = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)

            # 🎓 Step 2: fill with colour + alpha (the 4th value in the tuple)
            r, g, b = base_col
            fill_alpha = min(255, alpha + 25) if hovered else alpha
            pygame.draw.rect(
                btn,
                (r, g, b, fill_alpha),
                btn.get_rect(),
                border_radius=14,
            )
            # Brighter border on hover
            border_alpha = 255 if hovered else 200
            pygame.draw.rect(
                btn,
                (r, g, b, border_alpha),
                btn.get_rect(),
                width=2,
                border_radius=14,
            )

            # Icon text (large)
            icon_surf = self.fonts.heading.render(icon, True, (255, 255, 255))
            icon_rect = icon_surf.get_rect(center=(rect.width // 2, rect.height // 2 - 8))
            btn.blit(icon_surf, icon_rect)

            # Label text (small, below icon)
            lbl_surf = self.fonts.tiny.render(label, True, (220, 220, 220))
            lbl_rect = lbl_surf.get_rect(centerx=rect.width // 2, y=rect.height - 22)
            btn.blit(lbl_surf, lbl_rect)

            # 🎓 Step 3: paste the transparent button onto the real screen
            surface.blit(btn, rect.topleft)

    def handle_click(self, pos: Tuple[int, int], game: OkadaGame) -> None:
        """Dispatch mouse clicks on HUD buttons, weather toggle, inputs, or modals."""
        if self.mute_rect.collidepoint(pos):
            game.sound.toggle_mute()
            return

        if self.name_input_rect is not None and self.name_input_rect.collidepoint(pos):
            self.name_input_active = True
            return

        for btn in self.buttons:
            if btn.rect.collidepoint(pos):
                self._trigger_action(btn.action, game)
                return

    def _trigger_action(self, action: str, game: OkadaGame) -> None:
        if action == "start":
            game.start_run()
        elif action == "resume":
            game.toggle_pause()
        elif action == "menu":
            game.open_menu()
        elif action == "leaderboard":
            game.open_leaderboard()
        elif action == "save_score":
            game.submit_leaderboard_name()
        elif action == "toggle_rain":
            game.toggle_rain()
        elif action.startswith("diff:"):
            diff = action.split(":", 1)[1]
            if diff in DIFFICULTIES:
                game.difficulty = diff
                game.sound.play("click")
        elif action.startswith("skin:"):
            skin = action.split(":", 1)[1]
            if skin in OKADA_SKINS:
                game.skin = skin
                game.sound.play("click")

    def _draw_header(
        self, surface: pygame.Surface, game: OkadaGame, mouse_pos: Tuple[int, int]
    ) -> None:
        pygame.draw.rect(surface, UI_COLORS["surface"], pygame.Rect(0, 0, WINDOW_WIDTH, HUD_HEIGHT))
        draw_kente_strip(surface, HUD_HEIGHT - 2, WINDOW_WIDTH)

        # CR Crest badge + Brand title
        crest = pygame.Rect(16, 11, 34, 32)
        pygame.draw.rect(surface, UI_COLORS["gold"], crest, border_radius=8)
        cr_txt = self.fonts.subheading.render("CR", True, (15, 23, 42))
        surface.blit(cr_txt, cr_txt.get_rect(center=crest.center))

        title = self.fonts.heading.render(GAME_TITLE, True, UI_COLORS["text"])
        surface.blit(title, (58, 13))

        # Center Accra Route Zone readout
        zone_lbl = self.fonts.small_bold.render(
            f"ACCRA EXPRESS  •  {game.zone_name}",
            True,
            UI_COLORS["cyan"] if game.is_night else UI_COLORS["gold"],
        )
        surface.blit(zone_lbl, zone_lbl.get_rect(center=(WINDOW_WIDTH // 2, 27)))

        # Clickable Weather / Atmosphere pill
        tod = "NIGHT" if game.is_night else "DAY"
        wx = "RAIN" if game.rain_enabled else "CLEAR"
        wx_btn = Button(
            rect=pygame.Rect(WINDOW_WIDTH - 178, 13, 122, 28),
            label=f"{tod} • {wx}",
            action="toggle_rain",
            bg=(24, 43, 77) if game.rain_enabled else UI_COLORS["surface_alt"],
            fg=UI_COLORS["cyan"] if game.rain_enabled else UI_COLORS["gold"],
            radius=14,
        )
        wx_btn.draw(surface, self.fonts.small_bold, mouse_pos, selected=game.rain_enabled)
        self.buttons.append(wx_btn)

        # Speaker mute button
        draw_speaker_icon(
            surface,
            self.mute_rect,
            muted=game.sound.muted,
            hovered=self.mute_rect.collidepoint(mouse_pos),
        )

    def _draw_left_sidebar(self, surface: pygame.Surface, game: OkadaGame) -> None:
        x = LEFT_PANEL_X
        w = SIDEBAR_WIDTH

        # Card 1: Race Telemetry (Score, Best, Cedis, Near-Miss Streak)
        c1 = pygame.Rect(x, ROAD_TOP + 12, w, 214)
        draw_panel(surface, c1, alpha=245, radius=14)

        hdr = self.fonts.tiny.render("RACE TELEMETRY", True, UI_COLORS["muted"])
        surface.blit(hdr, (c1.x + 16, c1.y + 12))

        lvl_pill = pygame.Rect(c1.right - 76, c1.y + 10, 62, 20)
        pygame.draw.rect(surface, UI_COLORS["surface_alt"], lvl_pill, border_radius=10)
        lvl_s = self.fonts.tiny.render(f"LVL {game.level}", True, UI_COLORS["gold"])
        surface.blit(lvl_s, lvl_s.get_rect(center=lvl_pill.center))

        sc_lbl = self.fonts.tiny.render("SCORE", True, UI_COLORS["muted"])
        sc_val = self.fonts.mono_lg.render(f"{game.score:06d}", True, UI_COLORS["text"])
        surface.blit(sc_lbl, (c1.x + 16, c1.y + 36))
        surface.blit(sc_val, (c1.x + 16, c1.y + 52))

        best_lbl = self.fonts.tiny.render("BEST", True, UI_COLORS["muted"])
        best_val = self.fonts.mono.render(f"{game.high_score:06d}", True, UI_COLORS["green"])
        surface.blit(best_lbl, (c1.right - best_lbl.get_width() - 16, c1.y + 36))
        surface.blit(best_val, (c1.right - best_val.get_width() - 16, c1.y + 56))

        pygame.draw.line(
            surface, UI_COLORS["border"], (c1.x + 16, c1.y + 92), (c1.right - 16, c1.y + 92), 1
        )

        # Cedis collected
        cedi_lbl = self.fonts.tiny.render("CEDIS COLLECTED", True, UI_COLORS["muted"])
        cedi_val = self.fonts.mono.render(f"₵ {game.cedis_collected:03d}", True, UI_COLORS["gold"])
        surface.blit(cedi_lbl, (c1.x + 16, c1.y + 104))
        surface.blit(cedi_val, (c1.x + 16, c1.y + 122))

        # Near-Miss Streak
        nm_lbl = self.fonts.tiny.render("NEAR-MISS STREAK", True, UI_COLORS["muted"])
        surface.blit(nm_lbl, (c1.x + 16, c1.y + 156))
        streak_col = UI_COLORS["cyan"] if game.near_miss_streak >= 2 else UI_COLORS["text"]
        nm_val = self.fonts.mono.render(f"x{game.near_miss_streak}", True, streak_col)
        surface.blit(nm_val, (c1.x + 16, c1.y + 174))

        best_st = self.fonts.small.render(f"Best: x{game.best_streak}", True, UI_COLORS["muted"])
        surface.blit(best_st, (c1.right - best_st.get_width() - 16, c1.y + 178))

        # Card 2: Bike Integrity & Invincibility Shield
        c2 = pygame.Rect(x, c1.bottom + 14, w, 134)
        draw_panel(surface, c2, alpha=245, radius=14)

        b_hdr = self.fonts.tiny.render("BIKE CONDITION", True, UI_COLORS["muted"])
        b_cnt = self.fonts.mono_small.render(
            f"{game.lives}/{game.max_lives}", True, UI_COLORS["text"]
        )
        surface.blit(b_hdr, (c2.x + 16, c2.y + 12))
        surface.blit(b_cnt, (c2.right - b_cnt.get_width() - 16, c2.y + 11))

        # Segmented armor capsules
        seg_gap = 8
        seg_w = (w - 32 - seg_gap * (game.max_lives - 1)) // max(1, game.max_lives)
        for i in range(game.max_lives):
            sx = c2.x + 16 + i * (seg_w + seg_gap)
            seg_rect = pygame.Rect(sx, c2.y + 38, seg_w, 16)
            alive = i < game.lives
            col = UI_COLORS["green"] if game.lives > 1 else UI_COLORS["red"]
            pygame.draw.rect(
                surface, col if alive else (30, 41, 59), seg_rect, border_radius=6
            )
            if not alive:
                pygame.draw.rect(surface, UI_COLORS["border"], seg_rect, width=1, border_radius=6)

        # Invincibility shield meter
        sh_lbl = self.fonts.tiny.render("CRASH SHIELD", True, UI_COLORS["muted"])
        surface.blit(sh_lbl, (c2.x + 16, c2.y + 72))
        sh_rect = pygame.Rect(c2.x + 16, c2.y + 92, w - 32, 20)
        pygame.draw.rect(surface, (15, 23, 42), sh_rect, border_radius=8)
        if game.is_invincible:
            ratio = max(0.0, min(1.0, game.invincible_timer / INVINCIBLE_DURATION))
            pygame.draw.rect(
                surface,
                UI_COLORS["cyan"],
                pygame.Rect(sh_rect.x + 2, sh_rect.y + 2, max(8, int((sh_rect.width - 4) * ratio)), 16),
                border_radius=6,
            )
            st_txt = self.fonts.tiny.render("SHIELD ACTIVE", True, (11, 17, 32))
        else:
            pygame.draw.rect(surface, UI_COLORS["border"], sh_rect, width=1, border_radius=8)
            st_txt = self.fonts.tiny.render("STANDBY", True, UI_COLORS["muted"])
        surface.blit(st_txt, st_txt.get_rect(center=sh_rect.center))

        # Card 3: Nitro Capacitor & Throttle
        c3 = pygame.Rect(x, c2.bottom + 14, w, 174)
        draw_panel(surface, c3, alpha=245, radius=14)

        n_hdr = self.fonts.tiny.render("NITRO CAPACITOR  [N]", True, UI_COLORS["muted"])
        surface.blit(n_hdr, (c3.x + 16, c3.y + 12))

        n_rect = pygame.Rect(c3.x + 16, c3.y + 36, w - 32, 28)
        pygame.draw.rect(surface, (15, 23, 42), n_rect, border_radius=10)
        if game.is_nitro_active:
            ratio = max(0.0, min(1.0, game.nitro_timer / NITRO_DURATION))
            pygame.draw.rect(
                surface,
                UI_COLORS["cyan"],
                pygame.Rect(n_rect.x + 2, n_rect.y + 2, max(10, int((n_rect.width - 4) * ratio)), 24),
                border_radius=8,
            )
            n_txt = self.fonts.small_bold.render("2X BOOST ENGAGED!", True, (11, 17, 32))
        elif game.nitro_available:
            pygame.draw.rect(surface, UI_COLORS["gold"], n_rect, width=1, border_radius=10)
            n_txt = self.fonts.small_bold.render("CHARGED • READY [N]", True, UI_COLORS["gold"])
        else:
            pygame.draw.rect(surface, UI_COLORS["border"], n_rect, width=1, border_radius=10)
            n_txt = self.fonts.small_bold.render("RECHARGES NEXT LEVEL", True, UI_COLORS["muted"])
        surface.blit(n_txt, n_txt.get_rect(center=n_rect.center))

        # Throttle indicator
        th_hdr = self.fonts.tiny.render("THROTTLE / BRAKE  [W / S]", True, UI_COLORS["muted"])
        surface.blit(th_hdr, (c3.x + 16, c3.y + 82))

        modes = [(-1, "BRAKE"), (0, "CRUISE"), (1, "BOOST")]
        pill_w = (w - 32 - 12) // 3
        for idx, (m_val, m_lbl) in enumerate(modes):
            pr = pygame.Rect(c3.x + 16 + idx * (pill_w + 6), c3.y + 104, pill_w, 26)
            active = game.throttle_mode == m_val
            fill = UI_COLORS["surface_alt"] if not active else (
                UI_COLORS["red"] if m_val < 0 else (UI_COLORS["cyan"] if m_val > 0 else UI_COLORS["gold"])
            )
            pygame.draw.rect(surface, fill, pr, border_radius=7)
            t_col = (11, 17, 32) if active else UI_COLORS["muted"]
            ms = self.fonts.tiny.render(m_lbl, True, t_col)
            surface.blit(ms, ms.get_rect(center=pr.center))

        diff_tag = self.fonts.tiny.render(
            f"MODE: {game.difficulty_cfg['label'].upper()}", True, UI_COLORS["muted"]
        )
        surface.blit(diff_tag, (c3.x + 16, c3.y + 144))

    def _draw_right_sidebar(
        self, surface: pygame.Surface, game: OkadaGame, mouse_pos: Tuple[int, int]
    ) -> None:
        x = RIGHT_PANEL_X
        w = SIDEBAR_WIDTH

        # Card 1: Live Arc Speedometer + Distance Odometer
        c1 = pygame.Rect(x, ROAD_TOP + 12, w, 214)
        draw_panel(surface, c1, alpha=245, radius=14)

        s_hdr = self.fonts.tiny.render("LIVE TELEMETRY", True, UI_COLORS["muted"])
        surface.blit(s_hdr, (c1.x + 16, c1.y + 12))

        draw_speedometer_gauge(
            surface,
            self.fonts,
            center=(c1.centerx, c1.y + 104),
            radius=58,
            speed_kmh=game.speed_kmh,
            nitro_active=game.is_nitro_active,
        )

        pygame.draw.line(
            surface, UI_COLORS["border"], (c1.x + 16, c1.y + 166), (c1.right - 16, c1.y + 166), 1
        )
        d_lbl = self.fonts.tiny.render("DISTANCE", True, UI_COLORS["muted"])
        d_val = self.fonts.mono.render(f"{game.distance_km:.2f} KM", True, UI_COLORS["cyan"])
        surface.blit(d_lbl, (c1.x + 16, c1.y + 180))
        surface.blit(d_val, (c1.right - d_val.get_width() - 16, c1.y + 176))

        # Card 2: 9-Lane Live Threat Radar
        c2 = pygame.Rect(x, c1.bottom + 14, w, 198)
        draw_panel(surface, c2, alpha=245, radius=14)

        r_hdr = self.fonts.tiny.render("9-LANE TRAFFIC RADAR", True, UI_COLORS["muted"])
        surface.blit(r_hdr, (c2.x + 16, c2.y + 12))

        radar_rect = pygame.Rect(c2.x + 16, c2.y + 34, w - 32, 148)
        pygame.draw.rect(surface, (11, 17, 32), radar_rect, border_radius=8)
        pygame.draw.rect(surface, UI_COLORS["border"], radar_rect, width=1, border_radius=8)

        lane_w = radar_rect.width / LANES
        row_h = radar_rect.height / ROWS
        for lane in range(1, LANES):
            lx = int(radar_rect.x + lane * lane_w)
            pygame.draw.line(
                surface, (28, 39, 61), (lx, radar_rect.top + 2), (lx, radar_rect.bottom - 2), 1
            )

        # Plot potholes, coins, and vehicles on radar
        for p in game.potholes:
            px = int(radar_rect.x + (p.lane + 0.5) * lane_w)
            py = int(radar_rect.y + (p.row + 0.5) * row_h)
            pygame.draw.circle(surface, UI_COLORS["orange"], (px, py), 3, 1)

        for c in game.coins:
            cx = int(radar_rect.x + (c.lane + 0.5) * lane_w)
            cy = int(radar_rect.y + (c.row + 0.5) * row_h)
            pygame.draw.circle(surface, UI_COLORS["gold"], (cx, cy), 3)

        for v in game.vehicles:
            vx = int(radar_rect.x + v.lane * lane_w + 3)
            vy = int(radar_rect.y + v.row * row_h + 2)
            vw = max(6, int(v.width_lanes * lane_w - 6))
            vh = max(5, int(row_h - 3))
            v_col = UI_COLORS["orange"] if v.kind == "trotro" else UI_COLORS["red"]
            pygame.draw.rect(surface, v_col, pygame.Rect(vx, vy, vw, vh), border_radius=2)

        # Player triangle at bottom of radar
        pl_x = int(radar_rect.x + (game.player_lane + 0.5) * lane_w)
        pl_y = radar_rect.bottom - 7
        pygame.draw.polygon(
            surface,
            UI_COLORS["green"],
            [(pl_x, pl_y - 6), (pl_x - 5, pl_y + 3), (pl_x + 5, pl_y + 3)],
        )

        # Card 3: Weather & Quick Actions
        c3 = pygame.Rect(x, c2.bottom + 14, w, 110)
        draw_panel(surface, c3, alpha=245, radius=14)

        w_hdr = self.fonts.tiny.render("ENVIRONMENT & QUICK ACTIONS", True, UI_COLORS["muted"])
        surface.blit(w_hdr, (c3.x + 16, c3.y + 12))

        rain_btn = Button(
            rect=pygame.Rect(c3.x + 16, c3.y + 34, w - 32, 30),
            label="ACCRA RAIN: ON [R]" if game.rain_enabled else "ACCRA RAIN: OFF [R]",
            action="toggle_rain",
            bg=(24, 43, 77) if game.rain_enabled else UI_COLORS["surface_alt"],
            fg=UI_COLORS["cyan"] if game.rain_enabled else UI_COLORS["text"],
        )
        rain_btn.draw(surface, self.fonts.small_bold, mouse_pos, selected=game.rain_enabled)
        self.buttons.append(rain_btn)

        lb_btn = Button(
            rect=pygame.Rect(c3.x + 16, c3.y + 72, w - 32, 28),
            label="VIEW TOP 5 LEADERBOARD",
            action="leaderboard",
        )
        lb_btn.draw(surface, self.fonts.tiny, mouse_pos)
        self.buttons.append(lb_btn)

    def _draw_footer(self, surface: pygame.Surface) -> None:
        top = WINDOW_HEIGHT - FOOTER_HEIGHT
        pygame.draw.rect(surface, UI_COLORS["surface"], pygame.Rect(0, top, WINDOW_WIDTH, FOOTER_HEIGHT))
        pygame.draw.line(surface, UI_COLORS["border"], (0, top), (WINDOW_WIDTH, top), 1)

        items = [
            ("A / D", "Steer"),
            ("W / S", "Throttle / Brake"),
            ("N", "Nitro"),
            ("H", "Horn"),
            ("R / F2", "Rain"),
            ("P", "Pause"),
            ("M", "Mute"),
        ]
        # Measure roughly to center cleanly
        x = 56
        y = top + 10
        for key_lbl, desc_lbl in items:
            used = draw_keycap(surface, self.fonts, x, y, key_lbl, desc_lbl)
            x += used + 22

    def _dim_center(self, surface: pygame.Surface, alpha: int = 170) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, ROAD_BOTTOM - ROAD_TOP), pygame.SRCALPHA)
        overlay.fill((6, 10, 20, alpha))
        surface.blit(overlay, (0, ROAD_TOP))

    def _draw_menu(
        self, surface: pygame.Surface, game: OkadaGame, mouse_pos: Tuple[int, int]
    ) -> None:
        self._dim_center(surface, 175)
        card_w = 436
        card_h = 486
        card = pygame.Rect(WINDOW_WIDTH // 2 - card_w // 2, ROAD_TOP + 42, card_w, card_h)
        draw_panel(surface, card, alpha=246, radius=16)

        title = self.fonts.title.render(GAME_TITLE, True, UI_COLORS["gold"])
        sub = self.fonts.body.render(
            "Weave through Accra traffic, chain near-misses & collect cedis",
            True,
            UI_COLORS["muted"],
        )
        surface.blit(title, title.get_rect(centerx=card.centerx, y=card.y + 22))
        surface.blit(sub, sub.get_rect(centerx=card.centerx, y=card.y + 56))

        # Difficulty selector
        diff_lbl = self.fonts.small_bold.render("DIFFICULTY", True, UI_COLORS["muted"])
        surface.blit(diff_lbl, (card.x + 24, card.y + 96))

        btn_w = 122
        gap = 11
        start_x = card.x + 24
        for idx, key in enumerate(DIFFICULTY_ORDER):
            cfg = DIFFICULTIES[key]
            b = Button(
                rect=pygame.Rect(start_x + idx * (btn_w + gap), card.y + 118, btn_w, 38),
                label=cfg["label"],
                action=f"diff:{key}",
                bg=UI_COLORS["surface_alt"],
                hover_bg=(45, 62, 94),
                fg=UI_COLORS["gold"] if game.difficulty == key else UI_COLORS["text"],
            )
            b.draw(surface, self.fonts.small_bold, mouse_pos, selected=(game.difficulty == key))
            self.buttons.append(b)

        desc = self.fonts.small.render(
            game.difficulty_cfg["description"], True, UI_COLORS["cyan"]
        )
        surface.blit(desc, desc.get_rect(centerx=card.centerx, y=card.y + 166))

        # Bike skin selector
        skin_lbl = self.fonts.small_bold.render("OKADA BIKE COLOR", True, UI_COLORS["muted"])
        surface.blit(skin_lbl, (card.x + 24, card.y + 198))

        swatch_w = 89
        for idx, skin_key in enumerate(SKIN_ORDER):
            skin = OKADA_SKINS[skin_key]
            sx = card.x + 24 + idx * (swatch_w + 10)
            sy = card.y + 222
            s_rect = pygame.Rect(sx, sy, swatch_w, 46)
            selected = game.skin == skin_key
            b = Button(
                rect=s_rect,
                label="",
                action=f"skin:{skin_key}",
                bg=(24, 33, 50),
                hover_bg=(41, 53, 72),
            )
            b.draw(surface, self.fonts.small, mouse_pos, selected=selected)
            self.buttons.append(b)
            pygame.draw.circle(surface, skin["body"], (s_rect.centerx, s_rect.y + 16), 9)
            pygame.draw.circle(surface, skin["helmet"], (s_rect.centerx, s_rect.y + 16), 4)
            s_name = self.fonts.small.render(
                skin["label"].split()[0],
                True,
                UI_COLORS["text"] if selected else UI_COLORS["muted"],
            )
            surface.blit(s_name, s_name.get_rect(centerx=s_rect.centerx, y=s_rect.y + 28))

        play_btn = Button(
            rect=pygame.Rect(card.x + 24, card.y + 296, card.width - 48, 46),
            label="START RIDE   [Space]",
            action="start",
            bg=UI_COLORS["gold"],
            hover_bg=(253, 224, 71),
            fg=(15, 23, 42),
            border=None,
            radius=12,
        )
        play_btn.draw(surface, self.fonts.subheading, mouse_pos)
        self.buttons.append(play_btn)

        lb_btn = Button(
            rect=pygame.Rect(card.x + 24, card.y + 354, card.width - 48, 40),
            label="TOP 5 LEADERBOARD",
            action="leaderboard",
        )
        lb_btn.draw(surface, self.fonts.body_bold, mouse_pos)
        self.buttons.append(lb_btn)

        feats = self.fonts.small.render(
            "9-Lane Radar • Near-Miss Combos • Trotros • Night Drive • Rain",
            True,
            UI_COLORS["muted"],
        )
        surface.blit(feats, feats.get_rect(centerx=card.centerx, y=card.y + 418))

        keys_tip = self.fonts.small.render(
            "A/D Steer  •  W/S Speed  •  N Nitro  •  H Horn  •  R Rain",
            True,
            UI_COLORS["muted"],
        )
        surface.blit(keys_tip, keys_tip.get_rect(centerx=card.centerx, y=card.y + 436))

        # 🎓 Mobile hint — appears below keyboard tip so phone users know to tap
        touch_tip = self.fonts.small.render(
            "On mobile: Nitro & Horn buttons appear briefly at ride start",
            True,
            UI_COLORS["cyan"],
        )
        surface.blit(touch_tip, touch_tip.get_rect(centerx=card.centerx, y=card.y + 456))

    def _draw_pause(self, surface: pygame.Surface, mouse_pos: Tuple[int, int]) -> None:
        self._dim_center(surface, 160)
        card = pygame.Rect(WINDOW_WIDTH // 2 - 170, ROAD_TOP + 140, 340, 260)
        draw_panel(surface, card, alpha=246, radius=16)

        title = self.fonts.title.render("PAUSED", True, UI_COLORS["gold"])
        surface.blit(title, title.get_rect(centerx=card.centerx, y=card.y + 24))

        buttons = [
            ("RESUME   [P]", "resume", UI_COLORS["gold"], (253, 224, 71), (15, 23, 42)),
            ("RESTART", "start", UI_COLORS["surface_alt"], (45, 62, 94), UI_COLORS["text"]),
            ("MAIN MENU", "menu", UI_COLORS["surface_alt"], (45, 62, 94), UI_COLORS["text"]),
        ]
        for idx, (lbl, act, bg, hbg, fg) in enumerate(buttons):
            b = Button(
                rect=pygame.Rect(card.x + 28, card.y + 80 + idx * 54, card.width - 56, 42),
                label=lbl,
                action=act,
                bg=bg,
                hover_bg=hbg,
                fg=fg,
                border=None if idx == 0 else UI_COLORS["border"],
            )
            b.draw(surface, self.fonts.body_bold, mouse_pos)
            self.buttons.append(b)

    def _draw_game_over(
        self, surface: pygame.Surface, game: OkadaGame, mouse_pos: Tuple[int, int]
    ) -> None:
        self._dim_center(surface, 180)
        card_w = 430
        card = pygame.Rect(WINDOW_WIDTH // 2 - card_w // 2, ROAD_TOP + 68, card_w, 434)
        draw_panel(surface, card, alpha=248, radius=16)

        headline = "NEW HIGH SCORE!" if game.new_high_score else "GAME OVER"
        head_col = UI_COLORS["gold"] if game.new_high_score else UI_COLORS["red"]

        title = self.fonts.title.render(headline, True, head_col)
        surface.blit(title, title.get_rect(centerx=card.centerx, y=card.y + 22))

        stats = [
            ("SCORE", str(game.score), UI_COLORS["text"]),
            ("CEDIS", f"₵{game.cedis_collected}", UI_COLORS["gold"]),
            ("DIST", f"{game.distance_km:.2f}km", UI_COLORS["cyan"]),
            ("STREAK", f"x{game.best_streak}", UI_COLORS["green"]),
        ]
        box_w = 88
        for idx, (lbl, val, col) in enumerate(stats):
            bx = card.x + 24 + idx * (box_w + 10)
            rect = pygame.Rect(bx, card.y + 72, box_w, 64)
            pygame.draw.rect(surface, (24, 33, 50), rect, border_radius=10)
            pygame.draw.rect(surface, UI_COLORS["border"], rect, width=1, border_radius=10)
            l_s = self.fonts.tiny.render(lbl, True, UI_COLORS["muted"])
            v_s = self.fonts.subheading.render(val, True, col)
            surface.blit(l_s, l_s.get_rect(centerx=rect.centerx, y=rect.y + 11))
            surface.blit(v_s, v_s.get_rect(centerx=rect.centerx, y=rect.y + 32))

        prompt_text = (
            "Top 5 qualifier! Enter rider name:"
            if game.qualifies_top5
            else "Save your ride to the scoreboard:"
        )
        p_surf = self.fonts.small_bold.render(
            prompt_text,
            True,
            UI_COLORS["gold"] if game.qualifies_top5 else UI_COLORS["muted"],
        )
        surface.blit(p_surf, (card.x + 24, card.y + 156))

        input_rect = pygame.Rect(card.x + 24, card.y + 180, card.width - 134, 38)
        self.name_input_rect = input_rect
        pygame.draw.rect(surface, (15, 23, 42), input_rect, border_radius=8)
        pygame.draw.rect(
            surface,
            UI_COLORS["gold"] if not game.score_saved else UI_COLORS["green"],
            input_rect,
            width=1,
            border_radius=8,
        )

        caret = "|" if (not game.score_saved and (pygame.time.get_ticks() // 500) % 2 == 0) else ""
        if game.player_name:
            name_surf = self.fonts.body_bold.render(
                f"{game.player_name}{caret}", True, UI_COLORS["text"]
            )
        else:
            placeholder = f"Rider name{caret}" if not game.score_saved else "Accra Rider"
            name_surf = self.fonts.body.render(placeholder, True, UI_COLORS["muted"])
        surface.blit(name_surf, (input_rect.x + 12, input_rect.y + 9))

        save_btn = Button(
            rect=pygame.Rect(input_rect.right + 8, card.y + 180, 78, 38),
            label="SAVED" if game.score_saved else "SAVE",
            action="save_score",
            bg=UI_COLORS["green"] if game.score_saved else UI_COLORS["surface_alt"],
            hover_bg=UI_COLORS["green"] if game.score_saved else (45, 62, 94),
            fg=(15, 23, 42) if game.score_saved else UI_COLORS["gold"],
        )
        save_btn.draw(surface, self.fonts.small_bold, mouse_pos)
        self.buttons.append(save_btn)

        play_btn = Button(
            rect=pygame.Rect(card.x + 24, card.y + 246, card.width - 48, 44),
            label="PLAY AGAIN   [Space]",
            action="start",
            bg=UI_COLORS["gold"],
            hover_bg=(253, 224, 71),
            fg=(15, 23, 42),
            border=None,
            radius=12,
        )
        play_btn.draw(surface, self.fonts.subheading, mouse_pos)
        self.buttons.append(play_btn)

        lb_btn = Button(
            rect=pygame.Rect(card.x + 24, card.y + 304, (card.width - 58) // 2, 40),
            label="LEADERBOARD",
            action="leaderboard",
        )
        menu_btn = Button(
            rect=pygame.Rect(lb_btn.rect.right + 10, card.y + 304, (card.width - 58) // 2, 40),
            label="MAIN MENU",
            action="menu",
        )
        lb_btn.draw(surface, self.fonts.small_bold, mouse_pos)
        menu_btn.draw(surface, self.fonts.small_bold, mouse_pos)
        self.buttons.extend([lb_btn, menu_btn])

        tip = self.fonts.small.render(
            "Press Enter to save name • Space to ride again", True, UI_COLORS["muted"]
        )
        surface.blit(tip, tip.get_rect(centerx=card.centerx, y=card.y + 372))

    def _draw_leaderboard(
        self, surface: pygame.Surface, game: OkadaGame, mouse_pos: Tuple[int, int]
    ) -> None:
        self._dim_center(surface, 180)
        card_w = 440
        card = pygame.Rect(WINDOW_WIDTH // 2 - card_w // 2, ROAD_TOP + 62, card_w, 440)
        draw_panel(surface, card, alpha=248, radius=16)

        title = self.fonts.heading.render("TOP 5 ACCRA RIDERS", True, UI_COLORS["gold"])
        surface.blit(title, title.get_rect(centerx=card.centerx, y=card.y + 22))

        rank_colors = [
            UI_COLORS["gold"],
            (226, 232, 240),
            (251, 146, 60),
            UI_COLORS["muted"],
            UI_COLORS["muted"],
        ]

        if not game.leaderboard:
            empty = self.fonts.body.render(
                "No rides saved yet. Start a ride and set a record!",
                True,
                UI_COLORS["muted"],
            )
            surface.blit(empty, empty.get_rect(center=(card.centerx, card.y + 185)))
        else:
            for idx, entry in enumerate(game.leaderboard[:5]):
                row_rect = pygame.Rect(card.x + 22, card.y + 70 + idx * 54, card.width - 44, 44)
                pygame.draw.rect(surface, (24, 33, 50), row_rect, border_radius=10)
                pygame.draw.rect(surface, UI_COLORS["border"], row_rect, width=1, border_radius=10)

                r_col = rank_colors[idx]
                rank_s = self.fonts.subheading.render(f"#{idx + 1}", True, r_col)
                surface.blit(rank_s, (row_rect.x + 14, row_rect.y + 11))

                name_s = self.fonts.body_bold.render(entry["name"], True, UI_COLORS["text"])
                surface.blit(name_s, (row_rect.x + 54, row_rect.y + 6))

                diff_lbl = DIFFICULTIES.get(entry["difficulty"], {}).get("label", entry["difficulty"])
                meta_s = self.fonts.small.render(
                    f"Lvl {entry['level']} • {diff_lbl}", True, UI_COLORS["muted"]
                )
                surface.blit(meta_s, (row_rect.x + 54, row_rect.y + 24))

                score_s = self.fonts.mono.render(str(entry["score"]), True, r_col)
                surface.blit(
                    score_s, (row_rect.right - score_s.get_width() - 14, row_rect.y + 12)
                )

        back_btn = Button(
            rect=pygame.Rect(card.x + 24, card.bottom - 62, card.width - 48, 42),
            label="BACK TO MENU",
            action="menu",
            bg=UI_COLORS["gold"],
            hover_bg=(253, 224, 71),
            fg=(15, 23, 42),
            border=None,
            radius=12,
        )
        back_btn.draw(surface, self.fonts.subheading, mouse_pos)
        self.buttons.append(back_btn)
