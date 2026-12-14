"""Glass mallets over garage, half-time trap and a final breakbeat in F."""

from functools import lru_cache

import numpy as np

from breakbeat_music import kit
from duet_music import string
from lesson import RATE
from loop_music import keys
from music import TAU, clock, hz
from textures import bloom

# A 128 BPM sixteenth is 5,625 samples. Index attacks from the phrase origin.
STEP = RATE * 60 // (128 * 4)
LENGTH = 32 * STEP
SLOTS = (0, 3, 6, 10, 16, 19, 22, 26)
PITCH = {"A": 69, "C": 72, "D": 74, "E": 76, "F": 77}
DM = (38, (53, 57, 60, 64))
BB = (34, (53, 57, 60, 62))
F = (29, (53, 57, 60, 67))
C = (36, (52, 58, 62, 67))
GM = (31, (53, 57, 58, 62))
AM = (33, (52, 55, 59, 60))
CHORDS = {
    "hook": (DM, BB, F, C),
    "air": (BB, AM, GM, DM),
    "verse": (F, AM, DM, BB),
    "turn": (GM, AM, BB, C),
    "lift": (BB, C, DM, F),
    "close": (DM, BB, C, F),
}


def add(bus, slot, wave, gain, pan=0):
    start = round(slot * STEP)
    dest = bus[start : start + len(wave)]
    dest += wave[: len(dest), None] * gain * np.sqrt([1 - pan, 1 + pan])


@lru_cache
def mallet(note, plain):
    t = clock(0.78)
    f = hz(note)
    phase = TAU * f * t
    body = np.sin(phase + 0.57 * np.exp(-25 * t) * np.sin(2.004 * phase))
    wood = 0.19 * np.sin(3.92 * phase) * np.exp(-21 * t)
    sound = (body * np.exp(-4.5 * t) + wood) * np.minimum(1, t / 0.003)
    if not plain:
        sound += 0.29 * string(note - 12, False)[: len(t)]
        sound += (
            0.28 * np.sin(phase * 1.004) * np.exp(-3 * t) * np.minimum(1, t / 0.047)
        )
    return sound * np.minimum(1, (t[-1] - t) / 0.085)


@lru_cache
def melody(phrase, plain):
    bus = np.zeros((LENGTH, 2))
    for i, name in enumerate(phrase):
        wave = mallet(PITCH[name], plain)
        slot = SLOTS[i]
        add(bus, slot, wave, 0.24)
        if not plain:
            add(bus, slot + 1.5, wave, 0.048, -0.64)
            add(bus, slot + 3, wave, 0.031, 0.68)
    bus[-2400:] *= np.linspace(1, 0, 2400)[:, None]
    return bus


@lru_cache
def saw_bass(note, steps):
    """Hold pitch steady while the upper harmonics close down after the attack."""
    t = np.arange(round(steps * STEP)) / RATE
    phase = TAU * hz(note) * t
    cutoff = 3 + 10 * np.exp(-18 * t)
    saw = sum(np.sin(n * phase) / (n * (1 + (n / cutoff) ** 4)) for n in range(1, 21))
    envelope = np.minimum(t / 0.006, 1) * np.minimum((t[-1] - t) / 0.038, 1)
    return (0.74 * saw + 0.32 * np.sin(phase)) * envelope * np.exp(-1.35 * t)


# Sixteenth offset, semitones above the chord root, gate in sixteenths.
SKIP = ((0, 0, 2.7), (3.15, 7, 1.4), (5.15, 12, 1.35), (7, 0, 0.82))
HALF = ((0, 0, 5.25), (6, 7, 1.65))
OFFBEAT = ((1.5, 0, 1.9), (4.5, 0, 1.15), (6, 12, 1.5))
BREAK = ((0, 0, 1.8), (2.5, 12, 1.3), (4, 7, 1.5), (6.5, 0, 1.4))
BASS_LINES = {"air": HALF, "turn": HALF, "lift": OFFBEAT, "close": BREAK}


@lru_cache
def backing(section, plain):
    bus = np.zeros((LENGTH, 2))
    drums = kit()
    if plain:
        for i in range(0, 32, 4):
            add(
                bus,
                i,
                drums["Kick" if i % 8 == 0 else "Snare"],
                0.19 if i % 8 == 0 else 0.086,
            )
        return bus
    for i, (root, chord) in enumerate(CHORDS[section]):
        start = i * 8
        for j, n in enumerate(chord):
            side = (-1) ** j
            add(bus, start + 0.05 * j, keys(n), 0.059, side * 0.36)
            if section in ("air", "turn", "lift", "close"):
                add(bus, start, bloom(n, side), 0.033, side * 0.76)
            if section in ("lift", "close"):
                add(bus, start + 2.12 + 0.047 * j, string(n, False), 0.073, side * 0.46)
        for offset, interval, gate in BASS_LINES.get(section, SKIP):
            note = root + interval
            add(
                bus,
                start + offset,
                saw_bass(note, gate),
                0.213 if not interval else 0.157,
            )
    if section in ("air", "turn"):
        kicks = (0, 6, 14, 16, 19, 26.5)
        snares = (8, 24)
        hats = (
            0,
            2,
            4,
            6,
            7,
            7.5,
            8,
            11,
            14,
            16,
            18,
            20,
            22,
            23,
            23.33,
            23.67,
            24,
            27,
            30,
        )
    elif section == "lift":
        kicks = range(0, 32, 4)
        snares = (4, 12, 20, 28)
        hats = (2, 6, 10, 14, 15.5, 18, 22, 26, 30, 31.5)
    elif section == "close":
        kicks = (0, 3, 6.5, 10, 13.5, 16, 18, 22.5, 26, 29)
        snares = (4, 12, 20, 28)
        hats = tuple(range(0, 32, 2))
        for i in (7, 9.5, 14, 15, 23, 25.5, 30, 30.5, 31, 31.5):
            add(bus, i, drums["Snare"], 0.073, (-1) ** int(i) * 0.34)
    else:
        kicks = (0, 6.15, 10, 16, 19.15, 26)
        snares = (4, 12, 20, 28)
        hats = tuple(i + 0.15 * (i % 2) for i in range(32) if i % 4 != 0)
    for i in kicks:
        add(bus, i, drums["Kick"], 0.29)
    for i in snares:
        add(bus, i, drums["Snare"], 0.181)
        add(bus, i + 0.11, drums["Snare"], 0.069, -0.43)
    for k, i in enumerate(hats):
        add(bus, i, drums["Hi-hat"], 0.052 if i % 2 == 0 else 0.033, (-1) ** k * 0.38)
    if section == "lift":
        # Leave room for each downbeat in the sustained parts of the backing.
        phase = np.arange(LENGTH) % (4 * STEP)
        bus *= (1 - 0.26 * np.exp(-phase / (0.09 * RATE)))[:, None]
    bus[-2880:] *= np.linspace(1, 0, 2880)[:, None]
    return bus


def soundtrack(scenes, plain=False):
    parts = []
    for i, scene in enumerate(scenes):
        band = backing(scene.section, plain)
        parts.extend(band + melody(phrase, plain) for phrase in scene.heard)
        following = scenes[i + 1].section if i + 1 < len(scenes) else None
        if (
            not plain
            and following != scene.section
            and following in ("air", "hook", "lift")
        ):
            # Pull the groove out at the cut, then let the next kick through.
            tail = parts[-1][-2 * STEP :]
            t = np.linspace(0, 1, len(tail))[:, None]
            tail *= (1 - t) ** 1.5
            rush = kit()["Snare"][: len(tail)][::-1, None]
            tail += 0.18 * rush * np.sin(np.pi * t)
    y = np.concatenate(parts)
    y[-4800:] *= np.linspace(1, 0, 4800)[:, None]
    return (0.86 * y).astype("f")
