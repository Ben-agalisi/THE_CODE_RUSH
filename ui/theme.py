"""Shared fonts, custom gauges, keycaps, vector shapes, and interactive buttons."""

import math
from dataclasses import dataclass
from typing import Optional, Tuple

import pygame

from config import UI_COLORS

ColorRGB = Tuple[int, int, int]


class FontBook:
    """Cached font collection for crisp UI typography."""

    def __init__(self) -> None:
        self.title = pygame.font.SysFont("segoeui", 26, bold=True)
        self.heading = pygame.font.SysFont("segoeui", 20, bold=True)
        self.subheading = pygame.font.SysFont("segoeui", 15, bold=True)
        self.body = pygame.font.SysFont("segoeui", 13)
        self.body_bold = pygame.font.SysFont("segoeui", 13, bold=True)
        self.small = pygame.font.SysFont("segoeui", 11)
        self.small_bold = pygame.font.SysFont("segoeui", 11, bold=True)
        self.tiny = pygame.font.SysFont("segoeui", 10, bold=True)
        self.mono_lg = pygame.font.SysFont("consolas", 24, bold=True)
        self.mono = pygame.font.SysFont("consolas", 17, bold=True)
        self.mono_small = pygame.font.SysFont("consolas", 12, bold=True)


@dataclass
class Button:
    """Clickable rounded button with hover feedback."""

    rect: pygame.Rect
    label: str
    action: str
    bg: ColorRGB = UI_COLORS["surface_alt"]
    hover_bg: ColorRGB = (45, 62, 94)
    fg: ColorRGB = UI_COLORS["text"]
    border: Optional[ColorRGB] = UI_COLORS["border"]
    radius: int = 10

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        mouse_pos: Tuple[int, int],
        selected: bool = False,
    ) -> None:
        hovered = self.rect.collidepoint(mouse_pos)
        fill = self.hover_bg if hovered else self.bg
        border_col = UI_COLORS["gold"] if selected else self.border

        pygame.draw.rect(surface, fill, self.rect, border_radius=self.radius)
        if border_col is not None:
            pygame.draw.rect(
                surface,
                border_col,
                self.rect,
                width=2 if selected else 1,
                border_radius=self.radius,
            )

        text_surf = font.render(self.label, True, self.fg)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    bg: ColorRGB = UI_COLORS["surface"],
    border: Optional[ColorRGB] = UI_COLORS["border"],
    alpha: int = 238,
    radius: int = 14,
) -> None:
    """Draw a sleek translucent rounded card."""
    card = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(card, (*bg, alpha), card.get_rect(), border_radius=radius)
    if border is not None:
        pygame.draw.rect(card, (*border, 255), card.get_rect(), width=1, border_radius=radius)
    surface.blit(card, rect.topleft)


def draw_kente_strip(surface: pygame.Surface, y: int, width: int) -> None:
    """Draw a subtle 2px Ghanaian gold/emerald/red accent strip."""
    colors = [UI_COLORS["gold"], UI_COLORS["green"], UI_COLORS["red"], UI_COLORS["cyan"]]
    seg_w = 48
    x = 0
    idx = 0
    while x < width:
        col = colors[idx % len(colors)]
        pygame.draw.rect(surface, col, pygame.Rect(x, y, min(seg_w, width - x), 2))
        x += seg_w
        idx += 1


def draw_keycap(
    surface: pygame.Surface,
    fonts: FontBook,
    x: int,
    y: int,
    key_label: str,
    desc_label: str,
) -> int:
    """Render a compact keycap badge + description and return total width used."""
    k_surf = fonts.tiny.render(key_label, True, UI_COLORS["gold"])
    k_w = max(24, k_surf.get_width() + 12)
    k_rect = pygame.Rect(x, y, k_w, 20)
    pygame.draw.rect(surface, UI_COLORS["surface_alt"], k_rect, border_radius=5)
    pygame.draw.rect(surface, UI_COLORS["border"], k_rect, width=1, border_radius=5)
    surface.blit(k_surf, k_surf.get_rect(center=k_rect.center))

    d_surf = fonts.tiny.render(desc_label, True, UI_COLORS["muted"])
    surface.blit(d_surf, (k_rect.right + 5, y + 4))
    return k_w + 5 + d_surf.get_width()


def draw_speedometer_gauge(
    surface: pygame.Surface,
    fonts: FontBook,
    center: Tuple[int, int],
    radius: int,
    speed_kmh: float,
    max_kmh: float = 220.0,
    nitro_active: bool = False,
) -> None:
    """Render a sleek 220-degree arc speedometer with tick marks and digital readout."""
    cx, cy = center
    start_deg = 200.0
    sweep_deg = 220.0
    ratio = max(0.0, min(1.0, speed_kmh / max_kmh))

    # Background track segments
    steps = 26
    for i in range(steps):
        t0 = i / steps
        t1 = (i + 0.72) / steps
        a0 = math.radians(start_deg - t0 * sweep_deg)
        a1 = math.radians(start_deg - t1 * sweep_deg)
        p0 = (cx + math.cos(a0) * radius, cy - math.sin(a0) * radius)
        p1 = (cx + math.cos(a1) * radius, cy - math.sin(a1) * radius)
        is_lit = t0 <= ratio
        if is_lit:
            if nitro_active:
                col = UI_COLORS["cyan"]
            elif t0 > 0.72:
                col = UI_COLORS["orange"]
            elif t0 > 0.42:
                col = UI_COLORS["gold"]
            else:
                col = UI_COLORS["green"]
        else:
            col = (38, 49, 74)
        pygame.draw.line(surface, col, p0, p1, 7)

    # Inner subtle ring
    pygame.draw.circle(surface, (28, 39, 61), (cx, cy), radius - 12, 1)

    # Digital readout
    val_col = UI_COLORS["cyan"] if nitro_active else UI_COLORS["text"]
    spd_surf = fonts.mono_lg.render(f"{int(round(speed_kmh))}", True, val_col)
    unit_surf = fonts.tiny.render("KM/H", True, UI_COLORS["muted"])
    surface.blit(spd_surf, spd_surf.get_rect(center=(cx, cy - 4)))
    surface.blit(unit_surf, unit_surf.get_rect(center=(cx, cy + 16)))


def draw_speaker_icon(
    surface: pygame.Surface,
    rect: pygame.Rect,
    muted: bool,
    hovered: bool,
) -> None:
    """Draw a clean audio/mute toggle button."""
    bg = (45, 62, 94) if hovered else UI_COLORS["surface_alt"]
    pygame.draw.rect(surface, bg, rect, border_radius=8)
    pygame.draw.rect(surface, UI_COLORS["border"], rect, width=1, border_radius=8)

    cx, cy = rect.centerx - 2, rect.centery
    col = UI_COLORS["muted"] if muted else UI_COLORS["gold"]
    pygame.draw.rect(surface, col, pygame.Rect(cx - 7, cy - 3, 4, 6))
    pygame.draw.polygon(
        surface,
        col,
        [(cx - 3, cy - 3), (cx + 2, cy - 7), (cx + 2, cy + 7), (cx - 3, cy + 3)],
    )
    if muted:
        pygame.draw.line(surface, UI_COLORS["red"], (cx + 5, cy - 4), (cx + 10, cy + 4), 2)
        pygame.draw.line(surface, UI_COLORS["red"], (cx + 10, cy - 4), (cx + 5, cy + 4), 2)
    else:
        pygame.draw.arc(
            surface, col, pygame.Rect(cx + 2, cy - 5, 6, 10), -0.9, 0.9, 2
        )
        pygame.draw.arc(
            surface, col, pygame.Rect(cx + 4, cy - 8, 9, 16), -0.9, 0.9, 2
        )
