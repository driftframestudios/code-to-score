"""Audible Patterns voices, Apache-2.0.

Excerpted for the local sample bank. Use relative imports and measure the saw
gate in seconds in place of sixteenths at a fixed tempo.
"""

from functools import lru_cache

import numpy as np

from .lesson import RATE
from .music import TAU, clock, hz

FINGER_ROLLOFF_HZ = 1550
FINGER_ATTACK_SECONDS = 0.007


@lru_cache(maxsize=64)
def string(note, ring):
    t = clock(2 if ring else 0.98)
    # A wider fingertip damps the upper partials most on the high strings.
    fundamental = hz(note)
    phase = TAU * fundamental * (t + 0.00015 * (1 - np.exp(-95 * t)))
    signal = sum(
        np.sin(phase * n * (1 + 0.000035 * n * n))
        * (np.sin(0.78 * n) / n)
        * np.exp(-(1.6 + 0.7 * n) * t)
        / (1 + (fundamental * n / FINGER_ROLLOFF_HZ) ** 2) ** 0.85
        for n in range(1, 13)
    )
    attack = np.sin(np.minimum(t / FINGER_ATTACK_SECONDS, 1) * np.pi / 2) ** 2
    # Ease the first transient and restore the body as the string rings.
    body = 1.10 * (1 - 0.12 * np.exp(-32 * t))
    return signal * attack * body * np.minimum((t[-1] - t) / 0.12, 1)


@lru_cache(maxsize=64)
def glass(note, ring):
    t = clock(2 if ring else 1.15)
    phase = TAU * hz(note) * t
    attack = np.sin(phase + 1.45 * np.sin(2.01 * phase) * np.exp(-34 * t))
    body = 0.42 * np.sin(phase * 1.004) + 0.21 * np.sin(0.5 * phase)
    envelope = np.minimum(1, t / 0.004) * np.exp(-(2 if ring else 5.5) * t)
    return (attack + body) * envelope * np.minimum(1, (t[-1] - t) / 0.09)


def bass(note, length, glide=0):
    t = clock(length)
    # Integrate the pitch slide to keep phase continuous.
    phase = TAU * np.cumsum(hz(note) * 2 ** (glide * np.exp(-16 * t) / 12)) / RATE
    env = np.minimum(t / 0.012, 1) * np.minimum(1, (length - t) / 0.068) * np.exp(-1.85 * t)
    return (
        np.tanh(1.5 * np.sin(phase) + 0.24 * np.sin(2 * phase) + 0.19 * np.sin(3 * phase))
        * env
    )


def saw_bass(note, seconds):
    """Hold pitch steady while the upper harmonics close down after the attack."""
    t = clock(seconds)
    phase = TAU * hz(note) * t
    cutoff = 3 + 10 * np.exp(-18 * t)
    saw = sum(np.sin(n * phase) / (n * (1 + (n / cutoff) ** 4)) for n in range(1, 21))
    envelope = np.minimum(t / 0.006, 1) * np.minimum((t[-1] - t) / 0.038, 1)
    return (0.74 * saw + 0.32 * np.sin(phase)) * envelope * np.exp(-1.35 * t)
