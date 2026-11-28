# CODE Rush — Accra Traffic Telemetry Arcade

A modular Python & `pygame-ce` arcade racing game with dual live telemetry sidebars, a 9-lane traffic radar, dynamic weather, and Accra route zones.

## Project Structure

| File | Responsibility |
| --- | --- |
| `main.py` | Application entry point, 60 FPS loop, keyboard/throttle/mouse input |
| `config.py` | Widescreen layout constants, Accra zones, difficulty presets, bike skins, themes |
| `logic.py` | Pure game rules (`move_down`, `on_road`, `clamp_lane`, `level_for`, `speed_for`, `cars_per_spawn`, telemetry speed/zone helpers) |
| `entities.py` | Dataclasses for `Vehicle`, `Coin`, `Pothole`, `Raindrop`, `Particle`, and `FloatingText` |
| `storage.py` | Persistent high score (`okada_highscore.txt`) and Top 5 leaderboard (`okada_leaderboard.json`) |
| `audio.py` | Procedural arcade WAV sound synthesizer (`SoundManager`) with mute toggle |
| `game.py` | `OkadaGame` OOP state machine, near-miss streaks, telemetry, weather, and challenge timers |
| `ui/theme.py` | Cached fonts, arc speedometer gauge, keycap badges, Kente accent strip, buttons |
| `ui/renderer.py` | Center 9-lane highway, curbs, cars, 2-lane trotros, okada, night headlights, rain, FX |
| `ui/screens.py` | Dual telemetry sidebars, 9-lane radar, header/footer, Start Menu, Pause, Game Over, Leaderboard |
| `tests/test_logic.py` | Unit tests for Part A logic, telemetry helpers, spawning, and Top 5 storage |

## Features

- **Dual-Sidebar Telemetry Cockpit**: Left panel tracks Score, Best, Cedis Collected (`₵`), Near-Miss Streak, Bike Condition bars, Crash Shield, and Nitro Capacitor; Right panel renders a live Arc Speedometer (`KM/H`), Distance Odometer (`KM`), and 9-Lane Threat Radar.
- **Throttle & Brake (`W` / `S` or `↑` / `↓`)**: Surge forward for speed or tap the brakes to weave through tight gaps.
- **Near-Miss Streaks**: Passing directly beside traffic builds a combo streak and awards bonus points.
- **Accra Rain & Night Drive**: Toggle rain anytime (`R` / `F2` or header pill), plus automatic Night Drive lighting from Level 4+.
- **2-Lane Trotros, Potholes & Nitro (`N`)**: Classic Accra minibuses, road hazards, 1.5s post-crash shield, horn (`H`), and Top 5 Leaderboard.

## Controls

- **Steer**: `←` / `→` or `A` / `D`
- **Throttle / Brake**: `W` / `S` or `↑` / `↓`
- **Nitro**: `N`
- **Horn**: `H`
- **Toggle Rain**: `R` or `F2`
- **Pause**: `P`
- **Mute Audio**: `M` or click the speaker icon
- **Start / Play Again**: `Space`

## Run & Test

```bash
pip install -r requirements.txt
python main.py
python -m unittest discover -s tests -v
```

### Play in a browser on your local machine

```bash
python run_web.py
```

Then open `http://localhost:8000` and click the page if prompted to enable audio.
Keep the terminal running while you play. Use `localhost` (not `127.0.0.1`) so
the browser treats Pygbag's local runtime requests as same-origin. For a
static web build without starting the local server, run `python run_web.py --build`.

On mobile, the Nitro and Horn touch buttons appear for the first 3 seconds of a
ride, then disappear so they no longer cover the rider. Steering touch buttons
remain visible.
