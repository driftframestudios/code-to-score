"""A two-bar rhythm section in 7/4. The merged lead gets its own dry channel."""

from functools import lru_cache

import numpy as np

from changes import BAR, BEAT, SCENE
from duet_music import bass, string
from hit_music import snare
from loop_music import keys
from music import TAU, clock
from order_music import MS, add, pad, reed

# One open chord per group. The lead supplies the upper color.
DM = (38, 53, 60, 64, 69)
BB = (34, 53, 57, 60, 65)
F = (41, 53, 57, 60, 67)
G = (31, 50, 53, 58, 69)
C = (36, 52, 55, 62, 67)
AM = (33, 52, 55, 60, 64)
# Keep both bars unchanged for each operation under comparison.
OPEN = ((DM, BB, F), (G, AM, C), "space")
VERSE = ((BB, C, DM), (F, G, AM), "step")
LIFT = ((DM, F, BB), (G, AM, C), "rise")
HOOK = ((F, AM, DM), (BB, C, F), "dance")
CODA = ((G, AM, BB), (F, G, DM), "resolve")
SCORE = {
    "first": OPEN,
    "answer": OPEN,
    "copy": VERSE,
    "replace": VERSE,
    "missing": LIFT,
    "merge": LIFT,
    "time": OPEN,
    "conflict": HOOK,
    "right": HOOK,
    "left": HOOK,
    "stack": HOOK,
    "finish": CODA,
}


@lru_cache
def voice(n, plain):
    # Keep the octave shimmer quiet enough to distinguish C5 from G5.
    t = clock(0.44)
    k = len(t)
    y = keys(n)[:k]
    if not plain:
        y = 0.48 * y + 0.41 * string(n, False)[:k]
        y[: len(reed(n))] += 0.62 * reed(n)
    return y * np.minimum(1, (t[-1] - t) / 0.09)


def lead(mix, plain):
    bar = np.zeros((BAR * MS, 2))
    for i, notes in enumerate(mix):
        for n in notes:
            add(bar, i * BEAT, voice(n, plain), 0.33)
    return np.tile(bar, (2, 1))


def kit(style, plain):
    bus = np.zeros((SCENE * MS, 2))
    rng = np.random.default_rng(1124)
    t = clock(0.37)
    pulse = np.sin(TAU * (50 * t + 2.85 * (1 - np.exp(-65 * t)))) * np.exp(-9 * t)
    tick = np.sin(TAU * 1510 * t) * np.exp(-124 * t)
    for i in range(2):
        bar = i * BAR
        for j in range(7):
            add(bus, bar + j * BEAT, tick, 0.135 if j in (0, 2, 4) else 0.048)
        if plain:
            continue
        for j in (0, 2, 4):
            add(bus, bar + j * BEAT, pulse, 0.318)
        if style == "space":
            continue
        for j in (1, 3, 5.5):
            add(bus, bar + j * BEAT, snare(), 0.175)
            add(bus, bar + j * BEAT + 24, tick, 0.12, 0.55)
        if style in ("dance", "rise"):
            for j in (1.75, 4.75, 6.5):
                add(bus, bar + j * BEAT, pulse, 0.17)
        for j in range(28):
            noise = np.diff(rng.normal(size=len(t) + 1))
            hat = noise * np.exp(-(30 if j % 4 == 2 else 100) * t)
            add(
                bus,
                bar + j * 125,
                hat,
                0.012 if j % 2 == 0 else 0.005,
                (-1) ** j * 0.58,
            )
        if i and style == "rise":
            for j in range(6):
                add(
                    bus,
                    bar + 3000 + 62.5 * j,
                    snare(),
                    0.02 + j * 0.017,
                    (j - 3) * 0.16,
                )
    return bus


@lru_cache
def backing(section, plain):
    first, second, style = section
    bed = np.zeros((SCENE * MS, 2))
    low = np.zeros_like(bed)
    for bar, chords in enumerate((first, second)):
        for start, length, (root, *notes) in zip(
            (0, 2, 4), (2, 2, 3), chords, strict=True
        ):
            at = bar * BAR + start * BEAT
            add(low, at, bass(root, 0.84), 0.207)
            if plain:
                continue
            held = length * BEAT * MS
            envelope = np.minimum(1, np.arange(held)[::-1] / (MS * 130))
            for j, n in enumerate(notes):
                for side in (-1, 1):
                    y = pad(n, side, style == "rise")[:held] * envelope
                    add(bed, at, y, 0.031, 0.84 * side)
                add(bed, at + j * 16, keys(n), 0.072, 0.46 * (j - 1.5))
                if style == "rise":
                    add(
                        bed,
                        at,
                        string(n, True)[:held][::-1] * envelope,
                        0.046,
                        (-1) ** j * 0.65,
                    )
            if style != "space":
                add(low, at + BEAT * 0.75, bass(root + 12, 0.275), 0.127)
                add(low, at + BEAT * 1.5, bass(root + 7, 0.233), 0.158)
                # Interlock a muted guitar answer with the lead on the offbeats.
                for j in range(length):
                    note = notes[(j + bar) % len(notes)]
                    add(
                        bed,
                        at + (j + 0.5) * BEAT,
                        string(note, False),
                        0.105,
                        (-1) ** j * 0.67,
                    )
            if length == 3:
                add(low, at + BEAT * 2, bass(root, 0.46), 0.155)
                if style == "dance":
                    add(bed, at + BEAT * 1.5, reed(notes[-1]), 0.114, -0.6)
    if not plain:
        bed[375 * MS :] += 0.19 * bed[: -375 * MS, ::-1].copy()
    mix = bed + low + kit(style, plain)
    mix[-2800:] *= np.linspace(1, 0, 2800)[:, None]
    return mix


def soundtrack(scenes, plain=False):
    bus = np.concatenate(
        [backing(SCORE[s.name], plain) + lead(s.mix, plain) for s in scenes]
    )
    bus[-10000:] *= np.linspace(1, 0, 10000)[:, None]
    return (0.85 * np.tanh(1.58 * bus)).astype("f")
