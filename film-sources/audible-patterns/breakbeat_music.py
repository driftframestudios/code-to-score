"""A recurring B minor hook on its own clock, with a separate breakbeat bus."""

from functools import lru_cache

import numpy as np

from breakbeat import BAR, SCORE, hits
from duet_music import bass, string
from hit_music import snare
from loop_music import keys
from music import TAU, clock
from order_music import MS, add, pad, reed

# Root, upper voices and a melodic answer for each bar.
B = (35, (50, 57, 61, 66), (78, 81, 83, 85, 81))
G = (31, (50, 54, 59, 69), (83, 81, 78, 76, 74))
D = (38, (49, 54, 57, 64), (76, 78, 81, 85, 83))
A = (33, (49, 55, 59, 64), (81, 76, 73, 76, 78))
E = (40, (50, 55, 59, 66), (79, 83, 86, 85, 81))
F = (30, (49, 52, 57, 61), (85, 81, 80, 78, 73))
FORM = {
    "intro": (B, G),
    "verse": (D, A),
    "lift": (E, F),
    "bridge": (G, D),
    "chorus": (B, A),
    "outro": (G, B),
}


@lru_cache
def music(section):
    """Only song form selects pitches, envelopes and positions."""
    phrase = np.zeros((2 * BAR * MS, 2))
    light = section == "intro"
    for j, (root, chord, hook) in enumerate(FORM[section]):
        at = j * BAR
        add(phrase, at, bass(root, 1.25), 0.213)
        add(phrase, at + 1250, bass(root + 7, 0.36), 0.135)
        add(phrase, at + 1625, bass(root + 12, 0.36), 0.125)
        for k, n in enumerate(chord):
            for side in (-1, 1):
                add(
                    phrase,
                    at,
                    pad(n, side, section in ("lift", "chorus")),
                    0.032,
                    side * 0.86,
                )
            add(phrase, at + 18 * k, keys(n), 0.079, (k - 1.5) * 0.46)
            if section in ("lift", "chorus"):
                add(phrase, at, string(n, True)[::-1], 0.03, (-1) ** k * 0.58)
        for i, (ms, n) in enumerate(zip((0, 375, 1125, 1375, 1625), hook, strict=True)):
            if light and i in (1, 3):
                continue
            add(phrase, at + ms, reed(n), 0.165)
            add(phrase, at + ms, string(n - 12, False), 0.096, -0.27)
            add(phrase, at + ms + 285, reed(n), 0.041, 0.63)
            if section in ("chorus", "outro"):
                add(phrase, at + ms, keys(n - 12), 0.11, 0.26)
    phrase[-3600:] *= np.linspace(1, 0, 3600)[:, None]
    return phrase


@lru_cache
def kit():
    t = clock(0.39)
    skin = np.sin(TAU * (49 * t + 3.4 * (1 - np.exp(-65 * t)))) * np.exp(-9 * t)
    wire = np.random.default_rng(1123).normal(size=len(t) + 1)
    kick = skin + 0.16 * wire[:-1] * np.exp(-190 * t)
    hat = np.diff(wire) * np.exp(-43 * t) * 0.52
    return {"Kick": kick, "Snare": snare(), "Hi-hat": hat}


def drums(scene):
    bus = np.zeros((BAR * 2 * MS, 2))
    for bar in (0, 1):
        for hit in hits(scene, bar):
            pan = 0.25 if hit.part == "Hi-hat" else 0
            add(bus, bar * BAR + hit.ms, kit()[hit.part], hit.gain, pan)
    bus[-480:] *= np.linspace(1, 0, 480)[:, None]
    return bus


def soundtrack(scenes):
    # Fixed bus gains let the piano and hook null across the comparison.
    y = np.concatenate([music(SCORE[s.name].section) + drums(s) for s in scenes])
    y[-9600:] *= np.linspace(1, 0, 9600)[:, None]
    return (0.86 * y).astype("f")
