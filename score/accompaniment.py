"""Play one score over interchangeable backing patterns at 120 quarter notes/min."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .band import kit
from .reference.instruments import bass, glass, string
from .reference.lesson import RATE, STEP_SAMPLES
from .reference.music import CHORDS, tone

STYLES = ("warm", "half", "bare")
VOICES = ("glass", "guitar", "keys")


@dataclass(frozen=True, slots=True)
class Attack:
    step: int
    voice: str
    pitch: int
    gain: float = 1.0


@lru_cache(maxsize=64)
def voice(name, pitch):
    if name == "glass":
        return glass(pitch, False), 0.165, 0.28
    if name == "guitar":
        return string(pitch, False), 0.19, -0.35
    if name == "keys":
        return tone(pitch, 1.30, 0.009, 3.4, 0.48), 0.14, 0.0
    raise ValueError("Choose a glass, guitar or keys voice.")


def mix(events: list[Attack], bars: tuple[str, ...]):
    """Play one bass line per backed bar, leaving the melody independent."""
    if not 1 <= len(bars) <= 64 or any(style not in STYLES for style in bars):
        raise ValueError("Use up to 64 bars of warm, half or bare accompaniment.")
    if len(events) > 2048 or any(
        type(e.step) is not int
        or not 0 <= e.step < len(bars) * 8
        or e.voice not in VOICES
        or type(e.pitch) is not int
        or not 48 <= e.pitch <= 88
        or not 0 < e.gain <= 1
        for e in events
    ):
        raise ValueError("Check the voices, onsets, levels and size of the phrase.")
    out = np.zeros((len(bars) * 8 * STEP_SAMPLES, 2), dtype=np.float32)
    drums = kit()

    def add(step, wave, level, pan=0):
        start = round(step * STEP_SAMPLES)
        block = out[start : start + len(wave)]
        block += wave[: len(block), None] * level * np.sqrt([1 - pan, 1 + pan])

    for index, style in enumerate(bars):
        if style == "bare":
            continue
        start = index * 8
        root, chord = CHORDS[index % len(CHORDS)]
        warm = style == "warm"
        for pitch in chord:
            add(start, tone(pitch, 2.22, 0.15, 1.1, 0.2), 0.064, -0.45)
            if warm:
                for step in (1.5, 4, 6.5):
                    add(start + step, string(pitch, False), 0.054, -0.38)
        for step in (0, 3, 5.5) if warm else (0, 5.5):
            add(start + step, drums["kick"], 0.32)
        for step in (2, 6) if warm else (4,):
            add(start + step, drums["snare"], 0.20, -0.14)
        for step in range(8):
            level = 0.056 if step % 2 else 0.025
            add(start + step, drums["brush" if warm else "hat"], level, 0.55)
        if not warm:
            for step in (6.25, 6.5, 6.75):
                add(start + step, drums["hat"], 0.02, 0.5)
        line = (
            ((0, 0, 0.64), (3, 7, 0.45), (5.5, 12, 0.47))
            if warm
            else ((0, 0, 1.2), (5.5, 7, 0.42))
        )
        for step, interval, length in line:
            add(start + step, bass(root + interval, length), 0.22)
    for event in events:
        wave, level, pan = voice(event.voice, event.pitch)
        add(event.step, wave, level * event.gain, pan)
    # Release the final beat inside the written length, including a last-step pickup.
    out[-RATE // 16 :] *= np.linspace(1, 0, RATE // 16)[:, None]
    return np.tanh(out * 1.15)
