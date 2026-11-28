"""Procedural arcade sound effects using Python stdlib + pygame.mixer."""

import io
import math
import random
import struct
from typing import Dict, Optional

import pygame


def _build_wav_bytes(samples: list[float], sample_rate: int = 22050) -> bytes:
    """Encode normalized [-1.0, 1.0] float samples as an in-memory 16-bit WAV."""
    frames = bytearray()
    for sample in samples:
        clamped = max(-1.0, min(1.0, sample))
        frames += struct.pack("<h", int(clamped * 32767))

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + len(frames),
        b"WAVE",
        b"fmt ",
        16,
        1,
        1,
        sample_rate,
        sample_rate * 2,
        2,
        16,
        b"data",
        len(frames),
    )
    return header + frames


def _tone_segment(
    freq_start: float,
    freq_end: float,
    duration: float,
    volume: float = 0.35,
    waveform: str = "sine",
    sample_rate: int = 22050,
) -> list[float]:
    """Generate a frequency-swept tone segment with fade-out envelope."""
    total = max(1, int(sample_rate * duration))
    out: list[float] = []
    phase = 0.0
    for i in range(total):
        t = i / total
        freq = freq_start + (freq_end - freq_start) * t
        phase += 2.0 * math.pi * freq / sample_rate
        if waveform == "square":
            raw = 1.0 if math.sin(phase) >= 0 else -1.0
        elif waveform == "noise":
            raw = random.uniform(-1.0, 1.0) * 0.65 + math.sin(phase) * 0.35
        else:
            raw = math.sin(phase)
        attack = min(1.0, i / max(1, int(sample_rate * 0.008)))
        decay = 1.0 - t
        out.append(raw * volume * attack * decay)
    return out


class SoundManager:
    """Synthesizes and plays lightweight game sound effects."""

    def __init__(self) -> None:
        self.muted = False
        self.available = False
        self._sounds: Dict[str, pygame.mixer.Sound] = {}
        self._init_mixer()

    def _init_mixer(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._sounds = {
                "coin": self._make_sound(
                    _tone_segment(880, 920, 0.06, 0.28)
                    + _tone_segment(1318, 1360, 0.11, 0.30)
                ),
                "horn": self._make_sound(
                    _tone_segment(560, 580, 0.08, 0.26, "square")
                    + [0.0] * 1100
                    + _tone_segment(680, 700, 0.12, 0.28, "square")
                ),
                "crash": self._make_sound(
                    _tone_segment(190, 52, 0.28, 0.42, "noise")
                ),
                "nitro": self._make_sound(
                    _tone_segment(280, 960, 0.26, 0.32, "sine")
                ),
                "level_up": self._make_sound(
                    _tone_segment(523, 523, 0.07, 0.25)
                    + _tone_segment(659, 659, 0.07, 0.25)
                    + _tone_segment(784, 810, 0.14, 0.30)
                ),
                "click": self._make_sound(
                    _tone_segment(640, 480, 0.035, 0.16)
                ),
            }
            self.available = True
        except (pygame.error, RuntimeError):
            self.available = False

    @staticmethod
    def _make_sound(samples: list[float]) -> pygame.mixer.Sound:
        wav_bytes = _build_wav_bytes(samples)
        return pygame.mixer.Sound(file=io.BytesIO(wav_bytes))

    def toggle_mute(self) -> bool:
        """Toggle mute state and return the new muted boolean."""
        self.muted = not self.muted
        return self.muted

    def play(self, name: str) -> None:
        """Play a named sound effect if mixer is initialized and unmuted."""
        if self.muted or not self.available:
            return
        sound: Optional[pygame.mixer.Sound] = self._sounds.get(name)
        if sound is not None:
            sound.play()
