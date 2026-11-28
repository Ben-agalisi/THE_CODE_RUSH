"""Entry point for CODE Rush — Accra Traffic Telemetry Arcade.

🎓 TEACHING NOTE — Why async?
─────────────────────────────
When this game runs in a browser (via pygbag / WebAssembly), the browser's
JavaScript engine controls the main thread. It cannot be blocked by a
Python while-loop running forever. If we block, the tab freezes.

The fix: we make the game loop an `async` coroutine and call
    await asyncio.sleep(0)
at the end of every frame. This line says "I'm done drawing this frame —
browser, go handle your events, then come back to me for the next frame."

On the desktop (Windows/Mac/Linux) asyncio.run() works exactly the same
as a normal while-loop, so the game behaves identically in both places.

🎓 TEACHING NOTE — Touch / Mobile Input
────────────────────────────────────────
Phones and tablets fire FINGERDOWN / FINGERUP events instead of KEYDOWN.
pygame-ce (and pygbag on the web) passes these touch events through the
normal pygame.event queue, so we can handle them right here alongside
keyboard events.

FINGERDOWN gives us normalised coordinates:
   event.x, event.y  →  range 0.0 to 1.0  (fraction of screen)

We multiply by WINDOW_WIDTH / WINDOW_HEIGHT to get real pixel positions,
then route those pixels to the same handler we use for mouse clicks
(handle_click) and to a new handler for in-game touch buttons.
"""

import asyncio

import pygame

from audio import SoundManager
from config import FPS, GAME_SUBTITLE, GAME_TITLE, WINDOW_HEIGHT, WINDOW_WIDTH
from game import OkadaGame
from ui.renderer import WorldRenderer
from ui.screens import ScreenUI
from ui.theme import FontBook


async def run_app() -> None:
    pygame.init()
    pygame.display.set_caption(f"{GAME_TITLE} — {GAME_SUBTITLE}")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    fonts = FontBook()
    sound = SoundManager()
    game = OkadaGame(sound)
    renderer = WorldRenderer(fonts)
    screen_ui = ScreenUI(fonts)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break

            # ── Mouse (desktop) ──────────────────────────────────────────
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                screen_ui.handle_click(event.pos, game)

            # ── Touch / Mobile (browser + phone) ────────────────────────
            # 🎓 FINGERDOWN fires when any finger touches the screen.
            # event.x and event.y are fractions (0.0 – 1.0), so we scale
            # them up to real pixel coords with WINDOW_WIDTH / WINDOW_HEIGHT.
            elif event.type == pygame.FINGERDOWN:
                tx = int(event.x * WINDOW_WIDTH)
                ty = int(event.y * WINDOW_HEIGHT)
                # Reuse the existing click handler → works for all menus,
                # overlays, and buttons without any extra code.
                screen_ui.handle_click((tx, ty), game)
                # Also check the special in-game touch buttons (steer,
                # nitro, horn) that only appear while actually playing.
                screen_ui.handle_touch_play((tx, ty), game)

            # ── Keyboard ─────────────────────────────────────────────────
            elif event.type == pygame.KEYDOWN:
                # Name input on Game Over screen
                if game.state == "game_over" and not game.score_saved:
                    if event.key == pygame.K_RETURN:
                        game.submit_leaderboard_name()
                        continue
                    if event.key == pygame.K_BACKSPACE:
                        game.player_name = game.player_name[:-1]
                        continue
                    if event.unicode and event.unicode.isprintable():
                        if event.key == pygame.K_SPACE and not game.player_name:
                            game.start_run()
                            continue
                        if len(game.player_name) < 16:
                            game.player_name += event.unicode
                        continue

                if event.key in (pygame.K_LEFT, pygame.K_a):
                    game.move_player(-1)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    game.move_player(1)
                elif event.key == pygame.K_n:
                    game.activate_nitro()
                elif event.key == pygame.K_h:
                    game.honk_horn()
                elif event.key in (pygame.K_r, pygame.K_F2):
                    game.toggle_rain()
                elif event.key == pygame.K_p:
                    game.toggle_pause()
                elif event.key == pygame.K_m:
                    sound.toggle_mute()
                elif event.key == pygame.K_SPACE:
                    if game.state in ("menu", "game_over"):
                        game.start_run()
                elif event.key == pygame.K_ESCAPE:
                    if game.state == "playing":
                        game.toggle_pause()
                    elif game.state in ("paused", "leaderboard", "game_over"):
                        game.open_menu()

        # Continuous held-key throttle / brake while playing (keyboard only)
        if game.state == "playing":
            pressed = pygame.key.get_pressed()
            up = pressed[pygame.K_w] or pressed[pygame.K_UP]
            down = pressed[pygame.K_s] or pressed[pygame.K_DOWN]
            if up and not down:
                game.set_throttle(1)
            elif down and not up:
                game.set_throttle(-1)
            else:
                game.set_throttle(0)

        game.update(dt)

        renderer.draw(screen, game)
        screen_ui.draw(screen, game)
        pygame.display.flip()

        # 🎓 Yield control to the browser for one tick — keeps the tab alive
        await asyncio.sleep(0)

    pygame.quit()


asyncio.run(run_app())
