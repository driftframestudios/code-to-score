"""Original instrumental palettes for one onset comparison. No sample files."""

from functools import lru_cache

import numpy as np

from duet_music import bass, string
from hit_music import snare
from lesson import RATE
from loop_music import keys
from music import TAU, clock, hz, tone
from order import GRID

MS = RATE // 1000
# Each comparison uses exactly the same backing, including the noise seed.
LISTEN = (0, 1, 2, "open")
LIFT = (2, 3, 5, "lift")
TURN = (4, 2, 3, "lift")
CLOSE = (3, 7, 7, "close")
BEDS = {
    "raw": LISTEN,
    "snap": LISTEN,
    "delay": LISTEN,
    "first": LIFT,
    "reverse": LIFT,
    "compare": (4, 3, 6, "thin"),
    "pipeline": (6, 5, 1, "rise"),
    "forward": TURN,
    "back": TURN,
    "edge": (3, 6, 2, "thin"),
    "half": (6, 5, 1, "rise"),
    "second": LIFT,
    "cross": LIFT,
    "difference": (4, 3, 6, "thin"),
    "return": CLOSE,
    "finish": CLOSE,
}


def add(bus, ms, y, gain, pan=0):
    i = round(ms * MS)
    region = bus[i : i + len(y)]
    region += y[: len(region), None] * gain * np.sqrt([1 - pan, 1 + pan])


@lru_cache
def reed(note):
    """Rounded vowel-like partials, with a short breath made from filtered noise."""
    t = clock(0.32)
    f = hz(note)
    phase = TAU * f * (t - 0.00021 * (1 - np.exp(-95 * t)))
    air = np.random.default_rng(note).normal(size=len(t))
    air = np.convolve(air, np.hanning(21) / 10, mode="same")
    wave = np.sin(phase) + 0.21 * air * np.exp(-24 * t)
    for k in range(2, 9):
        peak = np.exp(-0.5 * ((k * f - (820 + 350 * np.exp(-16 * t))) / 310) ** 2)
        wave += np.sin(k * phase) * (0.08 + 0.64 * peak) / k
    return (
        np.tanh(wave * 1.48)
        * np.exp(-5.4 * t)
        * np.minimum(1, t / 0.006)
        * np.minimum(1, (t[-1] - t) / 0.06)
    )


@lru_cache
def pad(note, side, fast):
    """Roll off successive saw harmonics as the eighth-note gate closes."""
    t = clock(2.0)
    p = TAU * hz(note) * (t * (1 + side * 0.003) + side * 0.00034 * np.sin(4.2 * t))
    gate = 0.5 - 0.5 * np.cos(TAU * t * (8 if fast else 4))
    cutoff = 580 + 2000 * gate
    y = sum(
        np.sin(k * p) / (k * (1 + (k * hz(note) / cutoff) ** 4)) for k in range(1, 13)
    )
    return (
        np.tanh(1.6 * y)
        * (0.4 + 0.6 * gate)
        * np.minimum(t / 0.07, 1)
        * np.minimum((t[-1] - t) / 0.16, 1)
    )


@lru_cache
def pluck(note, plain, compound):
    t = clock(0.227)
    dry = keys(note)[: len(t)]
    if plain:
        y = dry
    elif compound:
        y = 0.73 * dry + 0.45 * string(note, False)[: len(t)]
    else:
        y = 0.54 * dry + 0.60 * reed(note)[: len(t)]
    return y * np.minimum((t[-1] - t) / 0.037, 1)


def lead(scene, arr, plain):
    """Only the second note moves. Give every note a full release before the next."""
    out = np.zeros((arr.scene_ms * MS, 2))
    for bar in range(arr.bars):
        for j, (slot, note) in enumerate(arr.motif):
            at = scene.onset if j == 1 else slot * GRID
            add(
                out,
                bar * arr.bar_ms + at,
                pluck(note, plain, arr.meter == "6/8"),
                0.316 if j == 1 else 0.21,
            )
    return out


def kit(arr, feel, plain):
    bus = np.zeros((arr.scene_ms * MS, 2))
    duck = np.ones(len(bus))
    compound = arr.meter == "6/8"
    rng = np.random.default_rng(1119)
    t = clock(0.395)
    kick = np.sin(TAU * (48 * t + 3.15 * (1 - np.exp(-53 * t)))) * np.exp(-9 * t)
    knock = np.sin(TAU * 1340 * t) * np.exp(-126 * t) + 0.13 * rng.normal(
        size=len(t)
    ) * np.exp(-170 * t)
    tick = knock + 0.36 * np.sin(TAU * 2230 * t) * np.exp(-94 * t)
    snap = snare()
    for bar in range(arr.bars):
        at = arr.bar_ms * bar
        for j in range(sum(arr.groups)):
            add(bus, at + GRID * j, tick, 0.18 if j == 2 else 0.105, -0.19)
        if plain:
            continue
        sparse = feel == "thin" or (feel == "close" and bar == arr.bars - 1)
        kicks = (0,) if sparse else (0, 4.5) if compound else (0, 3.5, 6)
        for k in kicks:
            start = at + k * GRID
            add(bus, start, kick, 0.31)
            i = round(start * MS)
            target = duck[i : i + len(t)]
            reduction = 0.46 if compound else 0.62
            target[:] = np.minimum(
                target, 1 - reduction * np.exp(-t[: len(target)] / 0.087)
            )
        if sparse:
            continue
        rim = at + (3 if compound else 4) * GRID
        add(bus, rim, snap, 0.145 if compound else 0.194)
        add(bus, rim + 21, knock, 0.105, 0.5)
        if feel == "lift":
            add(bus, rim + 38, snap, 0.063, -0.55)
        for j in range(2 * sum(arr.groups)):
            swing = 0.575 if compound else 0.53
            step = j // 2 + (j % 2) * swing
            sand = np.diff(rng.normal(size=len(t) + 1)) * np.exp(
                -(21 if j % 4 == 3 else 79) * t
            )
            add(
                bus,
                at + step * GRID,
                sand,
                0.012 if j % 4 == 3 else 0.005,
                (-1) ** j * 0.63,
            )
    if feel == "rise" and not plain:
        for j in range(8):
            add(
                bus,
                arr.scene_ms - 750 + j * GRID / 4,
                snap,
                0.019 + j * 0.01,
                j / 5 - 0.68,
            )
    return bus, duck


def harmony(arr, changes, feel, plain):
    bed = np.zeros((arr.scene_ms * MS, 2))
    pulse = np.zeros_like(bed)
    compound = arr.meter == "6/8"
    for bar, index in enumerate(changes[: arr.bars]):
        at = bar * arr.bar_ms
        root, *notes = arr.chords[index]
        last = feel == "close" and bar == arr.bars - 1
        for j, n in enumerate(notes):
            if plain:
                add(bed, at, keys(n), 0.053)
            elif compound:
                add(bed, at + j * 12, keys(n), 0.099, (-1) ** j * 0.41)
                add(bed, at + 880 - j * 10, string(n, False), 0.071, (-1) ** j * 0.65)
            else:
                for side in (-1, 1):
                    add(bed, at, pad(n, side, feel == "rise"), 0.038, side * 0.88)
            if not plain and feel in ("lift", "rise"):
                add(bed, at, string(n, True)[::-1], 0.043, (j - 1.5) * 0.34)
        add(pulse, at, bass(root, arr.bar_ms / 1000 if last else 0.81), 0.196)
        if plain or last:
            continue
        add(pulse, at + GRID * (3.5 if compound else 4.5), bass(root + 7, 0.48), 0.157)
        if compound:
            for j, k in enumerate((2, 1, 0)):
                add(bed, at + (j + 3) * GRID + 135, keys(notes[k]), 0.08, -0.66)
        elif feel in ("lift", "open"):
            for j, k in enumerate((1, 3, 2)):
                add(
                    bed,
                    at + (4.5 + j * 1.5) * GRID,
                    reed(notes[k] + 12),
                    0.106,
                    (-1) ** j * 0.58,
                )
    if not plain:
        # The echoes live on the backing bus, away from the timing demonstration.
        for ms, gain in ((375, 0.20), (750, 0.10)):
            n = ms * MS
            bed[n:] += gain * bed[:-n, ::-1].copy()
        if feel == "rise":
            add(
                bed,
                arr.scene_ms - 1000,
                tone(61 if not compound else 63, 1, 0.01, 3.4, 0.38)[::-1],
                0.15,
            )
    return bed + pulse


@lru_cache
def backing(arr, section, plain):
    *changes, feel = section
    drums, duck = kit(arr, feel, plain)
    result = drums + duck[:, None] * harmony(arr, changes, feel, plain)
    result[-1800:] *= np.linspace(1, 0, 1800)[:, None]
    return result


def soundtrack(scenes, arr, plain):
    y = np.concatenate(
        [backing(arr, BEDS[s.name], plain) + lead(s, arr, plain) for s in scenes]
    )
    y[-10000:] *= np.linspace(1, 0, 10000)[:, None]
    # Hold output gain across variants. The dry timing cue stays centered.
    return (0.858 * np.tanh(1.6 * y)).astype("f")
