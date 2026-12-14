"""A sliding sequencer voice and a pair of detuned, bowed guitar swells."""

from functools import lru_cache

import numpy as np

from lesson import RATE
from music import TAU, clock, hz


@lru_cache(maxsize=96)
def squelch(note, brightness, glide=0):
    """Sweep a resonant peak over a band of saw harmonics."""
    t = clock(0.17)
    phase = TAU * np.cumsum(hz(note) * 2 ** (glide * np.exp(-45 * t) / 12)) / RATE
    center = 1.8 + brightness * np.exp(-22 * t)
    signal = np.sin(phase)
    for n in range(2, 19):
        peak = np.exp(-0.55 * (n - center) ** 2)
        signal += (1 / (1 + (n / center) ** 4) + 2 * peak) * np.sin(n * phase) / n
    env = np.minimum(t / 0.003, 1) * np.exp(-10 * t)
    return np.tanh(signal * 1.35) * env * np.minimum(1, (t[-1] - t) / 0.036)


@lru_cache(maxsize=48)
def bloom(note, side):
    t = clock(2.7)
    p = TAU * hz(note) * (t * (1 + side * 0.003) + 0.00042 * np.sin(t * 5 + side))
    pick = np.sin(p) + 0.45 * np.sin(2.005 * p) + 0.26 * np.sin(3 * p)
    env = np.sin(np.minimum(t / 0.55, 1) * np.pi / 2) ** 2
    return np.tanh(1.85 * pick) * env * np.minimum(1, (t[-1] - t) / 1.25)
