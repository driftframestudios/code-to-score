"""A plucked melody above a sliding bass line and wide guitar swells."""

from functools import lru_cache

import numpy as np

from duet_music import bass, glass, string
from hit_music import snare
from lesson import RATE
from loop_music import keys
from music import TAU, clock, tone
from space_music import BAR, layer
from textures import bloom, squelch

PITCH = {"G": 67, "A": 69, "B": 71, "D": 74, "E": 76}
# E minor ninth, C major ninth, G sixth and A minor eleventh.
CHANGES = (
    (40, (50, 55, 59, 66)),
    (36, (52, 55, 59, 62)),
    (31, (50, 55, 59, 64)),
    (33, (48, 55, 59, 62)),
)


@lru_cache
def pick(note):
    """A soft, centered pick with electric piano an octave below."""
    return (
        0.64 * keys(note)
        + 0.52 * string(note, False)[: len(keys(note))]
        + 0.36 * keys(note - 12)
    )


def melody(passages):
    clips = [clip for p in passages for clip in p.bars]
    lead = np.zeros((len(clips) * BAR, 2))
    for i, clip in enumerate(clips):
        bar = lead[i * BAR : (i + 1) * BAR]
        for j, name in enumerate(clip):
            pitch = PITCH[name]
            step = j * 2
            layer(bar, step, pick(pitch), 0.29 if j < 2 else 0.32)
            layer(bar, step, glass(pitch - 12, False), 0.054, (-1) ** j * 0.47)
        bar[-2400:] *= np.linspace(1, 0, 2400)[:, None]
    return lead


def backing(label, length):
    """Print each comparison from the same seed and chord sequence."""
    rng = np.random.default_rng(1105)
    body = np.zeros((BAR * length, 2))
    pads = np.zeros_like(body)
    t = clock(0.46)
    kick = np.sin(TAU * (51 * t + 3.5 * (1 - np.exp(-46 * t)))) * np.exp(-9 * t)
    kick += 0.08 * rng.standard_normal(len(t)) * np.exp(-250 * t)
    snap = snare()
    airy = label in ("query", "missing", "sets", "positions")
    climax = label in ("compare", "resolve")
    for i in range(length):
        last = label == "resolve" and i == length - 1
        root, chord = CHANGES[0 if last else i % 4]
        start = 8 * i
        for j, n in enumerate(chord):
            for side in (-1, 1):
                layer(
                    pads,
                    start + j * 0.037,
                    bloom(n, side),
                    0.038 if climax else 0.024,
                    side * 0.84,
                )
            layer(body, start + j * 0.05, string(n, True), 0.068, 0.42 * j - 0.61)
            if climax and not last:
                layer(
                    body, start + 2 * j + 0.5, glass(n, False), 0.057, 0.59 * (-1) ** j
                )
                layer(body, start + 2 * j + 1.25, keys(n), 0.038, -0.68 * (-1) ** j)
        if label in ("slide", "resolve") and i == length - 2:
            # A rising stereo pickup leads into the last bar.
            for j in range(8):
                n = chord[j % 4] + 12 * (j >= 4)
                layer(
                    body,
                    start + 4 + j * 0.5,
                    keys(n),
                    0.026 + j * 0.006,
                    (-1) ** j * 0.8,
                )
        if airy or last:
            layer(body, start, bass(root, 1.98), 0.16)
            if not last:
                layer(body, start, kick, 0.23)
                layer(body, start + 4, snap, 0.12)
            continue
        for j in (
            (0, 3, 4.5, 7) if label in ("split", "slide", "source") else (0, 2, 4, 6)
        ):
            layer(body, start + j, kick, 0.347)
        for j in (2, 6):
            layer(body, start + j, snap, 0.19)
            layer(body, start + j + 0.1, snap, 0.042, -0.68)
        for j in range(16):
            off = j % 4 == 2
            hat = np.diff(rng.standard_normal(len(t) + 1)) * np.exp(
                (-22 if off else -71) * t
            )
            layer(
                body,
                start + j * 0.5 + 0.038 * (j % 2),
                hat,
                0.012 if off else 0.004,
                (-1) ** j * 0.57,
            )
            if j % 4:
                jump = 12 if j in (3, 10, 15) else 7 if j == 7 else 0
                voice = squelch(
                    root + jump, 4 + 2 * (i % 4) + 4 * off, -7 if jump else 0
                )
                layer(body, start + j * 0.5, voice, 0.156 if off else 0.084)
        if i == length - 1:
            layer(body, start + 4, tone(chord[1], 1, 0.003, 4, 0.35)[::-1], 0.081, 0.5)
            for j in range(4):
                layer(
                    body, start + 6 + j * 0.5, snap, 0.032 + j * 0.017, j * 0.35 - 0.52
                )
    duck = 1 - 0.55 * np.exp(-(np.arange(len(body)) % (RATE // 2)) / 4500)
    out = body + pads * duck[:, None]
    out[-2400:] *= np.linspace(1, 0, 2400)[:, None]
    return out


def mix(passages):
    backing_track = np.concatenate([backing(p.label, len(p.bars)) for p in passages])
    out = backing_track + melody(passages)
    out[-12000:] *= np.linspace(1, 0, 12000)[:, None]
    compressed = np.tanh(out * 1.41)
    return (compressed * 0.84 / np.max(np.abs(compressed))).astype("f")
