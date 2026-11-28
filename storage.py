"""Persistence helpers for the high score and Top 5 Leaderboard.

🎓 TEACHING NOTE — Why web needs special handling
──────────────────────────────────────────────────
On desktop (Windows/Mac/Linux) Python can freely read/write files.
But in a browser, Python runs inside a WebAssembly sandbox. The
web browser does NOT allow arbitrary file system access for security.

So we detect which platform we're on:
  - Desktop → read/write files normally (okada_highscore.txt etc.)
  - Web (emscripten) → keep scores in memory only (they reset on refresh)

We use: sys.platform == "emscripten"
"emscripten" is the name of the compiler/runtime that turns C/Python
into WebAssembly. pygbag uses it internally.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from config import HIGH_SCORE_FILE, LEADERBOARD_FILE, MAX_LEADERBOARD_ENTRIES

# 🎓 Detect if we're running in a web browser (WebAssembly / emscripten)
# On desktop: sys.platform is "win32", "darwin", or "linux"
# On web via pygbag: sys.platform is "emscripten"
IS_WEB = sys.platform == "emscripten"


def load_high_score(path: Path = HIGH_SCORE_FILE) -> int:
    """Read the saved high score, or 0 if unavailable or on web."""
    # 🎓 On web we have no file system → always return 0 (fresh start)
    if IS_WEB:
        return 0
    try:
        return max(0, int(path.read_text(encoding="utf-8").strip()))
    except (FileNotFoundError, ValueError, OSError):
        return 0


def save_high_score(score: int, path: Path = HIGH_SCORE_FILE) -> None:
    """Write the high score to disk (skipped silently on web)."""
    # 🎓 On web: we simply do nothing — the score lives in RAM only
    if IS_WEB:
        return
    try:
        path.write_text(str(max(0, int(score))), encoding="utf-8")
    except OSError:
        pass


def load_leaderboard(path: Path = LEADERBOARD_FILE) -> List[Dict[str, Any]]:
    """Load the sorted Top 5 leaderboard entries from JSON (empty on web)."""
    # 🎓 On web: return empty list — leaderboard resets each browser session
    if IS_WEB:
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            return []
        cleaned: List[Dict[str, Any]] = []
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name", "Rider")).strip() or "Rider"
            score = int(entry.get("score", 0))
            level = int(entry.get("level", 1))
            difficulty = str(entry.get("difficulty", "normal"))
            date_str = str(entry.get("date", ""))
            cleaned.append(
                {
                    "name": name[:16],
                    "score": max(0, score),
                    "level": max(1, level),
                    "difficulty": difficulty,
                    "date": date_str,
                }
            )
        cleaned.sort(key=lambda item: (item["score"], item["level"]), reverse=True)
        return cleaned[:MAX_LEADERBOARD_ENTRIES]
    except (FileNotFoundError, ValueError, TypeError, OSError):
        return []


def save_leaderboard(entries: List[Dict[str, Any]], path: Path = LEADERBOARD_FILE) -> None:
    """Persist leaderboard entries to JSON (skipped on web)."""
    if IS_WEB:
        return
    try:
        path.write_text(json.dumps(entries[:MAX_LEADERBOARD_ENTRIES], indent=2), encoding="utf-8")
    except OSError:
        pass


def qualifies_for_leaderboard(score: int, path: Path = LEADERBOARD_FILE) -> bool:
    """Return True when a positive score makes it onto the Top 5 board."""
    if score <= 0:
        return False
    entries = load_leaderboard(path)
    if len(entries) < MAX_LEADERBOARD_ENTRIES:
        return True
    return score > entries[-1]["score"]


def record_score(
    name: str,
    score: int,
    level: int,
    difficulty: str,
    leaderboard_path: Path = LEADERBOARD_FILE,
    high_score_path: Path = HIGH_SCORE_FILE,
) -> List[Dict[str, Any]]:
    """Record a finished run in both the leaderboard and high score file."""
    clean_name = (name or "").strip()[:16] or "Accra Rider"
    entries = load_leaderboard(leaderboard_path)
    entries.append(
        {
            "name": clean_name,
            "score": max(0, int(score)),
            "level": max(1, int(level)),
            "difficulty": difficulty,
            "date": datetime.now().strftime("%b %d"),
        }
    )
    entries.sort(key=lambda item: (item["score"], item["level"]), reverse=True)
    top_entries = entries[:MAX_LEADERBOARD_ENTRIES]
    save_leaderboard(top_entries, leaderboard_path)

    best = max(load_high_score(high_score_path), int(score))
    save_high_score(best, high_score_path)
    return top_entries
