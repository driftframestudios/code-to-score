"""Two original arrangements on one 96 BPM clock. Only the lead moves."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

import numpy as np

from delays import BAR_MS, BEAT_MS, starts
from duet_music import bass, string
from hit_music import snare
from lesson import RATE
from music import TAU, clock, hz, tone
from textures import bloom

BEAT = RATE * BEAT_MS // 1000
BAR = RATE * BAR_MS // 1000


@dataclass(frozen=True)
class Mix:
    ensemble: Literal["dub", "nylon"]
    motif: tuple[int, int, int, int]
    # Each voicing starts with its bass note.
    chords: tuple[tuple[int, ...], ...]


# E minor with a Dorian lift. The last chord raises G to G sharp.
DUB = Mix(
    "dub",
    (64, 71, 74, 66),
    (
        (28, 50, 55, 59, 66),  # Em9
        (36, 52, 55, 59, 66),  # Cmaj7 sharp 11
        (33, 48, 55, 59, 64),  # Am9
        (35, 45, 52, 54, 59),  # B7sus4
        (38, 49, 54, 57, 64),  # Dmaj9
        (33, 49, 54, 59, 64),  # A6/9
        (31, 50, 54, 57, 59),  # Gmaj9
        (28, 50, 56, 59, 66),  # E9
    ),
)
# G major with a borrowed minor iv and a backdoor cadence.
NYLON = Mix(
    "nylon",
    (67, 74, 69, 71),
    (
        (31, 47, 52, 57, 62),  # G6/9
        (35, 50, 54, 57, 62),  # Bm7
        (33, 48, 52, 55, 59),  # Am9
        (38, 48, 54, 59, 64),  # D13
        (36, 47, 52, 55, 62),  # Cmaj9
        (36, 51, 55, 57, 62),  # Cm6/9
        (29, 51, 57, 60, 62),  # F13
        (31, 47, 50, 54, 57),  # Gmaj9
    ),
)
MIXES = {"dub": DUB, "nylon": NYLON}
# Share the same accompaniment across the listening comparisons.
PAIR = (0, 1, "space")
REPLAY = (4, 5, "lift")
BEDS = {
    "pulse": (0, 0, "intro"),
    "steady": PAIR,
    "spike": PAIR,
    "mean": PAIR,
    "max": PAIR,
    "locate": (2, 3, "break"),
    "move": (2, 3, "break"),
    "split": (4, 5, "bridge"),
    "first": (6, 3, "bridge"),
    "both": (2, 3, "build"),
    "even": REPLAY,
    "third": REPLAY,
    "second": REPLAY,
    "pair": (6, 7, "close"),
}


def add(bus, start, wave, gain, pan=0):
    i = round(start * BEAT)
    region = bus[i : i + len(wave)]
    region += wave[: len(region), None] * gain * np.sqrt([1 - pan, 1 + pan])


@lru_cache
def chime(note, wood):
    t = clock(0.369)
    p = TAU * hz(note) * t
    # Rounded wooden bars and a longer, metallic electric reed.
    if wood:
        body = np.sin(p) + 0.34 * np.sin(3.94 * p) * np.exp(-31 * t)
        body += 0.24 * np.sin(2.001 * p) * np.exp(-11 * t)
    else:
        body = np.sin(p + 0.78 * np.sin(2.01 * p) * np.exp(-24 * t))
        body += 0.32 * np.sin(1.004 * p) + 0.18 * np.sin(2.98 * p) * np.exp(-12 * t)
    gate = np.minimum(t / 0.003, 1) * np.minimum((t[-1] - t) / 0.042, 1)
    return body * np.exp((-7 if wood else -4.7) * t) * gate


def lead(scene, mix):
    part = np.zeros(BAR)
    for at, note in zip(starts(scene.delays), mix.motif, strict=True):
        i = at * RATE // 1000
        wave = chime(note, mix.ensemble == "nylon")
        samples = min(len(wave), BAR - i)
        part[i : i + samples] += wave[:samples]
    return np.tile(part, 2)[:, None] * (0.36 if mix.ensemble == "nylon" else 0.28)


@lru_cache
def percussion(style, wood):
    rng = np.random.default_rng(1117)
    bus = np.zeros((2 * BAR, 2))
    t = clock(0.39)
    tick = (np.sin(TAU * 1780 * t) + 0.65 * np.sin(TAU * 2450 * t)) * np.exp(-116 * t)
    kick = np.sin(TAU * (49 * t + 3.3 * (1 - np.exp(-40 * t)))) * np.exp(-8 * t)
    hand = np.sin(TAU * (181 * t + 0.45 * (1 - np.exp(-87 * t)))) * np.exp(-17 * t)
    hand += 0.24 * rng.normal(size=len(t)) * np.exp(-46 * t)
    snap = snare()
    full = style in ("lift", "break", "build")
    for beat in range(8):
        add(bus, beat, tick, 0.14, -0.12)
    for bar in (0, 4):
        if style == "close" and bar:
            add(bus, bar, kick, 0.27)
            continue
        if wood:
            for step in (0, 1.5, 3):
                add(bus, bar + step, kick, 0.20)
                add(bus, bar + step, hand, 0.088, -0.45)
            for k in (0.75, 1.75, 2.5, 3.75) if full else (1.75, 3.5):
                add(bus, bar + k, hand[::-1] if k == 2.5 else hand, 0.10, 0.45)
        else:
            for k in (0, 0.75, 1.75, 2.5, 3.25) if full else (0, 2.5):
                add(bus, bar + k, kick, 0.32)
            for k in (0.5, 1.5, 2.75, 3.5) if style == "lift" else (2,):
                add(bus, bar + k, snap, 0.14 if style == "lift" else 0.20)
                add(bus, bar + k + 0.055, snap, 0.052, 0.56)
            if full:
                for k in (1.28, 2.28, 3.79):
                    add(bus, bar + k, snap, 0.054, -0.5)
        for k in range(16):
            shape = np.exp(-t * (27 if k % 4 == 2 else 70))
            sand = np.diff(rng.normal(size=len(t) + 1)) * shape
            add(
                bus,
                bar + k / 4 + (k % 2) * 0.037,
                sand,
                0.011 if k % 4 == 2 else 0.004,
                (-1) ** k * 0.67,
            )
    if style == "build":
        for j in range(12):
            add(bus, 6 + j / 8, hand if wood else snap, 0.018 + 0.009 * j, j / 8 - 0.7)
    return bus


def dub(bus, bar, root, chord, style):
    for step, interval, length in (
        (0, 0, 0.85),
        (1.75, 7, 0.32),
        (2.5, 0, 0.54),
        (3.5, 12, 0.22),
    ):
        add(bus, bar + step, bass(root + interval, length, -3 if interval else 0), 0.21)
    for j, n in enumerate(chord):
        for side in (-1, 1):
            add(bus, bar + j * 0.023, bloom(n, side), 0.024, side * 0.83)
        chop = tone(n, 0.24, 0.014, 7, 0.77)
        for k in (0.5, 2.5):
            for echo in range(3):
                add(
                    bus,
                    bar + k + 0.75 * echo,
                    chop,
                    0.113 * 0.48**echo,
                    (-1) ** echo * 0.56,
                )
    if style in ("bridge", "build", "lift"):
        for j, k in enumerate((2, 0, 1, 3, 1, 0, 2, 1)):
            glitter = tone(chord[k] + 12, 0.24, 0.012, 9, 0.38)
            add(bus, bar + j / 2 + 0.25, glitter, 0.088, (-1) ** j * 0.61)
            add(bus, bar + j / 2 + 1, glitter, 0.032, -((-1) ** j) * 0.74)


def nylon(bus, bar, root, chord, style):
    for step, interval in ((0, 0), (1.5, 7), (3, 0)):
        add(bus, bar + step, bass(root + interval, 0.52), 0.176)
    for k in (0, 1.5, 3):
        for j, n in enumerate(chord):
            add(bus, bar + k + j * 0.026, string(n, False), 0.122, (j - 1.5) * 0.38)
    # Answer on the other side of the stereo field.
    for j, k in enumerate((3, 2, 1, 0, 2, 3, 2, 1)):
        add(bus, bar + 0.25 + j / 2, string(chord[k], True), 0.074, 0.68)
    if style in ("bridge", "lift", "build"):
        for j, k in enumerate((0, 1, 2, 3)):
            add(
                bus,
                bar + j + 0.51,
                tone(chord[k] + 12, 0.45, 0.059, 5, 0.23),
                0.119,
                -0.58,
            )


@lru_cache
def backing(mix, first, second, style):
    bus = np.zeros((2 * BAR, 2))
    play = nylon if mix.ensemble == "nylon" else dub
    for bar, index in ((0, first), (4, second)):
        root, *chord = mix.chords[index]
        if style == "close" and bar:
            add(bus, bar, bass(root, 2.45), 0.25)
            for j, n in enumerate(chord):
                add(bus, bar + j * 0.045, string(n, True), 0.14, (j - 1.5) * 0.45)
                add(bus, bar, bloom(n, 1), 0.061, (1.5 - j) * 0.45)
        else:
            play(bus, bar, root, chord, style)
    if style == "build":
        add(bus, 6, tone(60, 1.25, 0.013, 2.55, 0.51)[::-1], 0.151)
    y = bus + percussion(style, mix.ensemble == "nylon")
    y[-2500:] *= np.linspace(1, 0, 2500)[:, None]
    return y


def soundtrack(scenes, mix):
    score = np.concatenate([backing(mix, *BEDS[s.name]) + lead(s, mix) for s in scenes])
    score[-15200:] *= np.linspace(1, 0, 15200)[:, None]
    y = np.tanh(score * 1.4)
    return (0.835 * y / np.max(abs(y))).astype("f")
