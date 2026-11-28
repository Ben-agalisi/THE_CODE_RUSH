"""Persistence helpers for the high score and Top 5 Leaderboard."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from config import HIGH_SCORE_FILE, LEADERBOARD_FILE, MAX_LEADERBOARD_ENTRIES


def load_high_score(path: Path = HIGH_SCORE_FILE) -> int:
    """Read the saved high score, or 0 if unavailable or invalid."""
    try:
        return max(0, int(path.read_text(encoding="utf-8").strip()))
    except (FileNotFoundError, ValueError, OSError):
        return 0


def save_high_score(score: int, path: Path = HIGH_SCORE_FILE) -> None:
    """Write the high score to disk."""
    try:
        path.write_text(str(max(0, int(score))), encoding="utf-8")
    except OSError:
        pass


def load_leaderboard(path: Path = LEADERBOARD_FILE) -> List[Dict[str, Any]]:
    """Load the sorted Top 5 leaderboard entries from JSON."""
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
    """Persist leaderboard entries to JSON."""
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
