"""A centered electric vibraphone over soft guitars, two-step drums and house bass."""

from functools import lru_cache

import numpy as np

from duet_music import bass, string
from hit_music import snare
from lesson import RATE, STEP_SAMPLES
from loop_music import keys
from music import TAU, clock, hz, tone
from space_music import BAR, layer
from textures import bloom, squelch

PITCH = {"F": 65, "A": 69, "C": 72, "D": 74, "G": 67}

# Fmaj9, Dm9, Bbmaj9, Gm9, C13, Bbm6 and Ebmaj9.
F = (41, (48, 52, 57, 67))
DM = (38, (48, 53, 57, 64))
BB = (34, (50, 53, 57, 60))
GM = (31, (50, 53, 57, 58))
C = (36, (46, 52, 57, 62))
MINOR = (34, (49, 53, 55, 58))
EB = (39, (50, 53, 55, 58))
LISTEN = (F, DM, "pocket")
SWAP = (BB, F, "house")
REPAIR = (GM, C, "break")
ARRANGEMENT = {
    "target": (F, BB, "air"),
    "grid": LISTEN,
    "late": LISTEN,
    "other": LISTEN,
    "notes": (BB, MINOR, "air"),
    "slots": (F, DM, "break"),
    "check": (GM, C, "break"),
    "rule": (MINOR, EB, "build"),
    "pitch": SWAP,
    "timing": SWAP,
    "best": (DM, C, "house"),
    "equal": (BB, MINOR, "air"),
    "both": (EB, F, "build"),
    "before": REPAIR,
    "edit": REPAIR,
    "after": (F, DM, "lift"),
    "winner": (BB, MINOR, "lift"),
    "end": (EB, F, "close"),
}


@lru_cache
def mallet(note):
    t = clock(0.45)
    p = TAU * hz(note) * t
    edge = np.sin(p + 0.67 * np.sin(3 * p) * np.exp(-34 * t))
    body = np.sin(p * 1.002) * 0.33 + np.sin(p * 2.01) * 0.17 * np.exp(-10 * t)
    body += np.sin(p * 4.03) * 0.12 * np.exp(-19 * t)
    gate = np.minimum(1, t / 0.005) * np.minimum(1, (0.45 - t) / 0.06)
    return (edge + body) * np.exp(-4.6 * t) * gate


def lead(phrase):
    """Keep the same sample for each letter, even on the short pickup."""
    notes, slots = phrase
    track = np.zeros((BAR, 2))
    for name, slot in zip(notes, slots, strict=True):
        layer(track, slot, mallet(PITCH[name]), 0.248)
    return np.tile(track, (2, 1))


def drums(style):
    out = np.zeros((BAR * 2, 2))
    rng = np.random.default_rng(1115)
    t = clock(0.45)
    kick = np.sin(TAU * (48 * t + 3.4 * (1 - np.exp(-54 * t)))) * np.exp(-8.9 * t)
    kick += rng.normal(size=len(t)) * 0.12 * np.exp(-200 * t)
    snap = snare()
    for bar in (0, 8):
        if style == "close" and bar:
            layer(out, bar, kick, 0.33)
            break
        steps = {"air": (0, 4), "break": (0, 3, 5.5), "pocket": (0, 3, 4, 7)}.get(
            style, (0, 2, 4, 6)
        )
        for step in steps:
            layer(out, bar + step, kick, 0.32)
        for step in (4,) if style == "air" else (2, 6):
            layer(out, bar + step, snap, 0.175)
            layer(out, bar + step + 0.09, snap, 0.061, -0.56)
        for k in range(16):
            off = k % 4 == 2
            hat = np.diff(rng.normal(size=len(t) + 1)) * np.exp(
                (-25 if off else -84) * t
            )
            layer(
                out,
                bar + k / 2 + 0.066 * (k % 2),
                hat,
                0.012 if off else 0.004,
                (-1) ** k * 0.56,
            )
    if style == "build":
        for k in range(12):
            layer(out, 12 + k / 4, snap, 0.018 + 0.009 * k, k * 0.12 - 0.7)
        out[-STEP_SAMPLES:] *= np.linspace(1, 0, STEP_SAMPLES)[:, None] ** 3
    return out


def chops(bus, at, chord):
    """A muted upstroke, then a delayed answer across the stereo field."""
    t = clock(0.17)
    for i, note in enumerate(chord):
        chop = string(note, False)[: len(t)] * np.minimum(1, (t[-1] - t) / 0.068)
        for offset in (1.04, 2.56, 4.56, 7.02):
            layer(bus, at + offset + i * 0.023, chop, 0.084, (i - 1.5) * 0.48)
            layer(bus, at + offset + 1.5 + i * 0.023, chop, 0.031, (1.5 - i) * 0.48)


@lru_cache
def backing(first, second, style):
    harmony = np.zeros((BAR * 2, 2))
    pulse = np.zeros_like(harmony)
    dance = style in ("house", "lift", "break")
    for at, (root, chord) in zip((0, 8), (first, second)):
        for j, note in enumerate(chord):
            for side in (-1, 1):
                layer(harmony, at + j * 0.043, bloom(note, side), 0.024, side * 0.86)
            layer(harmony, at + j * 0.026, string(note, True), 0.065, (j - 1.5) * 0.46)
            if style in ("build", "air", "lift"):
                layer(harmony, at, string(note, True)[::-1], 0.05, (-1) ** j * 0.68)
        if dance:
            chops(harmony, at, chord)
            for step, interval, length in (
                (0, 0, 0.34),
                (1.56, 12, 0.18),
                (3, 7, 0.21),
                (4, 0, 0.31),
                (5.5, 12, 0.22),
                (7, 0, 0.2),
            ):
                layer(
                    pulse,
                    at + step,
                    bass(root + interval, length, -4 if interval == 12 else 0),
                    0.152 if interval else 0.20,
                )
        else:
            layer(pulse, at, bass(root, 1.95), 0.19)
        if style in ("house", "lift", "build"):
            for j, k in enumerate((0, 2, 1, 3, 2, 0, 3, 1)):
                pos = at + j + 0.52
                layer(
                    pulse,
                    pos,
                    squelch(root + 12 * (j % 2), 4 + j, -5 if j % 2 else 0),
                    0.068,
                )
                if style == "lift":
                    flick = tone(chord[k] + 12, 0.31, 0.012, 10, 0.38)
                    layer(harmony, pos, flick, 0.092, (-1) ** j * 0.68)
                    layer(harmony, pos + 1.5, flick, 0.036, -((-1) ** j) * 0.8)
        if style in ("air", "pocket", "close"):
            for j, k in enumerate((2, 0, 3, 1)):
                layer(harmony, at + 1 + 2 * j, keys(chord[k]), 0.084, (-1) ** j * 0.63)
    if style == "build":
        n = STEP_SAMPLES // 2
        grain = harmony[-n * 8 : -n * 7].copy() * np.hanning(n)[:, None]
        for k in range(8):
            start = len(harmony) - (8 - k) * n
            harmony[start : start + n] = grain[:: (-1) ** k] * (1.5 - 0.18 * k)
        layer(harmony, 12, tone(60, 1, 0.008, 3.7, 0.47)[::-1], 0.13)
    pump = 1 - 0.58 * np.exp(-(np.arange(BAR * 2) % (RATE // 2)) / 4700)
    out = drums(style) + pulse + harmony * pump[:, None]
    out[-2100:] *= np.linspace(1, 0, 2100)[:, None]
    return out


def mix(scenes):
    track = np.concatenate(
        [lead(s.phrase) + backing(*ARRANGEMENT[s.name]) for s in scenes]
    )
    track[-12000:] *= np.linspace(1, 0, 12000)[:, None]
    wave = np.tanh(track * 1.32)
    return (wave * 0.84 / np.max(abs(wave))).astype("f")
