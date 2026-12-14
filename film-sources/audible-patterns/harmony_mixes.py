"""Alternate rhythm sections for the same recorded proposal and entry cues."""

from functools import partial

import numpy as np

from duet_music import bass, string
from harmony_music import CHANGES, mix, parts
from hit_music import snare
from music import TAU, clock, tone
from space_music import BAR, layer
from textures import bloom, squelch


def arrange(bars, *, acid):
    lead, answer = parts(bars)
    drums = np.zeros_like(lead)
    wall = np.zeros_like(lead)
    low = np.zeros_like(lead)
    rng = np.random.default_rng(61)
    t = clock(0.47)
    kick = np.sin(TAU * (50 * t + 3.9 * (1 - np.exp(-50 * t)))) * np.exp(-8 * t)
    kick += rng.normal(size=len(t)) * 0.1 * np.exp(-240 * t)
    snap = snare()
    for i, bar in enumerate(bars):
        shift = 2 * (bar.lead.key == "D")
        root, voicing = CHANGES[i % 4 if i != len(bars) - 1 else 0]
        root += shift
        at = i * 8
        thin = i in (0, 8, 14, 15, 16, 17, 18, 19, 27)
        for j, note in enumerate(voicing):
            n = note + shift
            for side in (-1, 1):
                layer(
                    wall,
                    at + j * 0.04,
                    bloom(n, side),
                    0.018 if acid else 0.057,
                    0.84 * side,
                )
                if not acid:
                    layer(
                        wall, at + j * 0.05, string(n, True)[::-1], 0.083, side * 0.71
                    )
            if acid and not thin:
                for k in (0, 4):
                    pos = at + j * 0.5 + k + 0.5
                    arp = tone(n + 12, 0.50, 0.005, 9, 0.4)
                    layer(wall, pos, arp, 0.063, (-1) ** j * 0.66)
                    layer(wall, pos + 1.5, arp, 0.022, -((-1) ** j) * 0.66)
        if not acid or thin:
            layer(low, at, bass(root, 1.92), 0.235)
            if not thin:
                layer(low, at + 5, bass(root + 12, 0.70, -5), 0.125)
        if i == len(bars) - 1:
            continue
        if not thin:
            for k in (0, 2, 4, 6) if acid else (0, 3, 5.5):
                layer(drums, at + k, kick, 0.415)
            for k in (2, 6) if acid else (4,):
                layer(drums, at + k, snap, 0.204 if acid else 0.29)
                layer(drums, at + k + 0.19, snap, 0.05, 0.75)
            for j in range(16):
                if acid and j % 4:
                    n = (0, 0, 0, 12, 0, 7, 0, 0, 0, 0, 12, 7, 0, 0, 12, 0)[j]
                    layer(
                        low,
                        at + j * 0.5,
                        squelch(
                            root + n,
                            3 + (i % 4) * 3 + 3 * (j % 4 == 2),
                            -7 if j in (5, 10) else 0,
                        ),
                        0.227 if j % 4 == 2 else 0.136,
                    )
                noise = np.diff(rng.normal(size=len(t) + 1))
                layer(
                    drums,
                    at + j * 0.5,
                    noise * np.exp((-18 if j % 4 == 2 else -55) * t),
                    0.015 if j % 4 == 2 else 0.005,
                    (-1) ** j * 0.65,
                )
        if i in (3, 7, 11, 15, 19, 23, 26):
            for j in range(8):
                layer(drums, at + 6 + j * 0.25, snap, 0.012 + j * 0.008, j * 0.20 - 0.7)
            if not acid:
                # Stutter the guitar bus before the next downbeat.
                size = 3000
                k = (i + 1) * BAR - size * 8
                grain = wall[k : k + size].copy() * np.hanning(size)[:, None]
                for m in range(8):
                    wall[k + m * size : k + (m + 1) * size] = grain[:: (-1) ** m] * (
                        0.3 + 0.18 * m
                    )
    duck = (1 - 0.64 * np.exp(-(np.arange(len(wall)) % 24000) / 4900))[:, None]
    # Clear the swells at the replay and the key change.
    for cut in (8 * BAR, 9 * BAR):
        wall[cut - 6000 : cut] *= np.linspace(1, 0, 6000)[:, None]
        wall[cut : cut + 9600] *= np.linspace(0, 1, 9600)[:, None]
    out = drums + low + wall * duck + lead * 1.02 + answer * 1.14
    out[-28000:] *= np.linspace(1, 0, 28000)[:, None]
    out = np.tanh(out * 1.32)
    out = (out * 0.83 / np.max(np.abs(out))).astype("f")
    return out


DEFAULT = "shoegaze-glitch"
MIXES = {
    DEFAULT: partial(arrange, acid=False),
    "acid-trance": partial(arrange, acid=True),
    "original": mix,
}
