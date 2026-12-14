"""A four-note mallet loop above swung breaks and a rising acid bass line."""

from functools import lru_cache

import numpy as np

from duet_music import bass, string
from hit_music import snare
from lesson import RATE
from music import TAU, clock, hz, tone
from space_music import BAR, layer
from textures import bloom, squelch

MIDI = {"D": 74, "F": 77, "A": 81, "E": 76}
# Bass and upper voices. Leave the high register open for the four letters.
DM = (38, (48, 53, 57, 64))
BB = (34, (50, 53, 57, 60))
F = (41, (48, 55, 57, 64))
G = (31, (50, 55, 58, 65))
C = (36, (50, 55, 59, 64))
A = (33, (49, 55, 58, 64))
TURN = (DM, BB, "break")
FIRST = (BB, F, "drive")
NEXT = (G, DM, "drive")
BEDS = {
    "opening": (DM, F, "haze"),
    "goal": (G, A, "rise"),
    "slice": TURN,
    "half": TURN,
    "back": TURN,
    "seen": (F, C, "haze"),
    "stop": (G, A, "rise"),
    "single": FIRST,
    "second": NEXT,
    "limit": (C, A, "cut"),
    "reset": FIRST,
    "move": NEXT,
    "last": (C, A, "rise"),
    "land": (DM, BB, "lift"),
    "replay": (F, C, "lift"),
    "finale": (G, DM, "resolve"),
}


@lru_cache
def mallet(note):
    t = clock(0.5)
    p = TAU * hz(note) * t
    tine = np.sin(p + 0.68 * np.exp(-28 * t) * np.sin(2.002 * p))
    wood = np.sin(p / 2) + 0.45 * np.sin(p * 2.78) * np.exp(-32 * t)
    y = (tine + 0.28 * wood) * np.exp(-4.8 * t)
    y += 0.31 * string(note - 12, False)[: len(t)]
    return y * np.minimum(t / 0.006, 1) * np.minimum((0.5 - t) / 0.055, 1)


def melody(notes):
    part = np.zeros((2 * BAR, 2))
    for j, name in enumerate(notes * 2):
        layer(part, j * 2, mallet(MIDI[name]), 0.32)
    return part


@lru_cache
def backing(first, second, feel):
    rng = np.random.default_rng(1113)
    kit = np.zeros((2 * BAR, 2))
    pad = np.zeros_like(kit)
    t = clock(0.43)
    kick = np.sin(TAU * (49 * t + 3.1 * (1 - np.exp(-63 * t)))) * np.exp(-9 * t)
    kick += 0.16 * rng.normal(size=len(t)) * np.exp(-320 * t)
    snap = snare()
    rush = feel in ("drive", "lift")
    for i, (root, notes) in enumerate((first, second)):
        at = i * 8
        tail = i and feel in ("cut", "resolve")
        for n, pitch in enumerate(notes):
            for side in (-1, 1):
                layer(pad, at + 0.03 * n, bloom(pitch, side), 0.024, 0.84 * side)
            layer(pad, at + 0.038 * n, string(pitch, True), 0.078, 0.48 * (n - 1.5))
            if feel in ("haze", "rise", "lift"):
                layer(pad, at, string(pitch, True)[::-1], 0.055, (-1) ** n * 0.65)
        if tail or feel in ("haze", "rise"):
            layer(pad, at, bass(root, 1.95), 0.19)
        else:
            for step, interval in (
                (0, 0),
                (1.6, 12),
                (3, 7),
                (4.56, 0),
                (6, 12),
                (7, 0),
            ):
                layer(
                    pad,
                    at + step,
                    bass(root + interval, 0.225 if interval else 0.37),
                    0.145 if interval else 0.205,
                )
        if tail:
            if feel == "resolve":
                layer(kit, at, kick, 0.32)
            continue
        if rush or feel == "rise":
            for j, k in enumerate((0, 1, 2, 1, 3, 0, 2, 1)):
                off = at + j + 0.52
                layer(
                    pad,
                    off,
                    squelch(root + (j % 2) * 12, 4 + j, -7 if j % 2 else 0),
                    0.081,
                    (-1) ** j * 0.3,
                )
                if feel == "lift":
                    pluck = tone(notes[k], 0.31, 0.006, 9, 0.6)
                    layer(pad, off, pluck, 0.118, (-1) ** j * 0.62)
                    layer(pad, off + 1.5, pluck, 0.055, -((-1) ** j) * 0.79)
        kicks = (0, 2, 4, 6) if rush else (0, 3, 5.5) if feel == "break" else (0, 4)
        for step in kicks:
            layer(kit, at + step, kick, 0.36 if rush else 0.31)
        for step in (2, 6) if rush or feel == "break" else (4,):
            layer(kit, at + step, snap, 0.176)
            layer(kit, at + step + 0.09, snap, 0.059, 0.54)
        for j in range(16):
            open_hat = j % 4 == 2
            hat = np.diff(rng.normal(size=len(t) + 1)) * np.exp(
                (-22 if open_hat else -84) * t
            )
            layer(
                kit,
                at + 0.5 * j + (j % 2) * 0.074,
                hat,
                0.013 if open_hat else 0.004,
                (-1) ** j * 0.58,
            )
    if feel == "rise":
        # Freeze one sixteenth and reverse alternate grains before the drop.
        n = RATE // 8
        grain = pad[-8 * n : -7 * n].copy() * np.hanning(n)[:, None]
        for j in range(8):
            pad[3 * RATE + j * n : 3 * RATE + (j + 1) * n] = grain[:: (-1) ** j] * (
                1.1 - j / 10
            )
            layer(kit, 12 + j * 0.5, snap, 0.022 + j * 0.016, j * 0.2 - 0.7)
        layer(pad, 12, tone(57, 1, 0.01, 3.6, 0.42)[::-1], 0.12)
    duck = 1 - 0.51 * np.exp(-(np.arange(2 * BAR) % (RATE // 2)) / 5200)
    bed = kit + pad * duck[:, None]
    bed[-2200:] *= np.linspace(1, 0, 2200)[:, None]
    return bed


def mix(takes):
    y = np.concatenate(
        [melody(t.current.notes) + backing(*BEDS[t.scene]) for t in takes]
    )
    y[-14400:] *= np.linspace(1, 0, 14400)[:, None]
    y = np.tanh(y * 1.42)
    return (0.84 * y / np.max(abs(y))).astype("f")
