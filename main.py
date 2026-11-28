"""Entry point for CODE Rush — Accra Traffic Telemetry Arcade."""

import pygame

from audio import SoundManager
from config import FPS, GAME_SUBTITLE, GAME_TITLE, WINDOW_HEIGHT, WINDOW_WIDTH
from game import OkadaGame
from ui.renderer import WorldRenderer
from ui.screens import ScreenUI
from ui.theme import FontBook


def run_app() -> None:
    """Initialize Pygame, run the 60 FPS game loop, and clean up on exit."""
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

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                screen_ui.handle_click(event.pos, game)

            elif event.type == pygame.KEYDOWN:
                # Name input handling on Game Over screen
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

        # Continuous held-key throttle / brake while playing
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

    pygame.quit()


if __name__ == "__main__":
    run_app()
