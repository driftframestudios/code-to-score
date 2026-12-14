"""Velvet in 6/8. The live take supplies the rhythm of two independent parts."""

from functools import lru_cache

import numpy as np

from arrangements import VELVET
from duet_music import bass, string
from hit_music import snare
from loop_music import keys
from music import TAU, clock, hz
from order_music import MS, add, reed
from revisions import BAR, SCENE, STEP

# Four bars per phrase. The edits change when the bass and lead answer each other.
# Each item gives a chord in the Velvet book and the three melody pitches.
VERSE = ((0, 72, 75, 79), (1, 74, 75, 70), (2, 72, 75, 80), (3, 77, 75, 72))
HOOK = ((2, 75, 77, 80), (3, 72, 75, 77), (0, 75, 79, 82), (5, 80, 77, 75))
TURN = ((4, 73, 77, 80), (5, 75, 77, 73), (1, 74, 75, 79), (2, 77, 75, 72))
CODA = ((3, 77, 80, 84), (6, 77, 73, 70), (5, 75, 77, 80), (7, 75, 72, 68))

# Match the music under both ways of submitting the same melody.
SOLO = (VERSE, "room")
ANSWER = (HOOK, "groove")
DROP = (TURN, "hush")
CHORUS = (HOOK, "bloom")
FORM = {
    "open": SOLO,
    "read": (TURN, "room"),
    "bass": (VERSE, "groove"),
    "accept": (VERSE, "groove"),
    "old": ANSWER,
    "lost": ANSWER,
    "why": DROP,
    "reset": (VERSE, "room"),
    "lock": (TURN, "lift"),
    "reject": ANSWER,
    "check": DROP,
    "reapply": CHORUS,
    "together": CHORUS,
    "again": (TURN, "lift"),
    "final": (CODA, "close"),
}


@lru_cache
def singer(note, plain):
    """A short electric piano attack and a breathy, gently bending answer."""
    t = clock(0.241)
    n = len(t)
    sound = keys(note)[:n]
    if not plain:
        phase = (
            TAU
            * hz(note)
            * (t - 0.00042 * (1 - np.exp(-60 * t)) + 0.00012 * np.sin(TAU * 5.4 * t))
        )
        hum = np.sin(phase) * np.minimum(1, t / 0.034) * np.exp(-4 * t)
        sound = (
            0.46 * sound
            + 0.55 * reed(note)[:n]
            + 0.33 * hum
            + 0.20 * string(note - 12, False)[:n]
        )
    return sound * np.minimum(1, (t[-1] - t) / 0.045)


@lru_cache
def low(note, length, plain):
    # The doubled octave gives the bass reply a pitch on small speakers.
    y = bass(note, length)
    if plain:
        return y
    shimmer = string(note + 12, False)[: len(y)]
    return y + 0.38 * shimmer * np.minimum(1, np.arange(len(y))[::-1] / (MS * 45))


def tracks(take, phrase, plain):
    y = np.zeros((SCENE * MS, 2))
    for bar, (chord, first, pickup, answer) in enumerate(phrase):
        root = VELVET.chords[chord][0]
        at = bar * BAR
        for slot, n, length in (
            (1, root, 0.68),
            (4, root + 12, 0.44),
            (6, root + 7, 0.234),
        ):
            if slot in take.bass:
                add(y, at + (slot - 1) * STEP, low(n, length, plain), 0.35)
        for slot, n in ((2, first), (3, pickup), (5, answer)):
            if slot in take.lead:
                add(
                    y,
                    at + (slot - 1) * STEP,
                    singer(n, plain),
                    0.32 if slot == 3 else 0.272,
                )
    return y


def percussion(style, plain):
    rng = np.random.default_rng(1127)
    y = np.zeros((SCENE * MS, 2))
    t = clock(0.34)
    tick = np.sin(TAU * 1480 * t) * np.exp(-142 * t)
    rim = np.sin(TAU * 490 * t) * np.exp(-47 * t) + 0.27 * rng.normal(
        size=len(t)
    ) * np.exp(-80 * t)
    kick = np.sin(TAU * (46 * t + 3.3 * (1 - np.exp(-69 * t)))) * np.exp(-13 * t)
    for i in range(4):
        at = i * BAR
        for j in range(6):
            add(y, at + j * STEP, tick, 0.098 if j % 3 == 0 else 0.033)
        if plain or style == "hush" or (style == "close" and i == 3):
            continue
        add(y, at, kick, 0.22)
        add(y, at + 750, rim, 0.123, 0.33)
        if style != "room":
            add(y, at + 764, snare(), 0.117, -0.15)
            add(y, at + 625, kick, 0.148)
        for j in range(12):
            # Only the shaker leans back. All watched notes stay on their slots.
            offset = (j // 2 + 0.575 * (j % 2)) * STEP
            sand = np.diff(rng.normal(size=len(t) + 1)) * np.exp(
                -(39 if j % 3 == 0 else 93) * t
            )
            add(y, at + offset, sand, 0.009 if j % 2 else 0.006, (-1) ** j * 0.61)
        if style in ("lift", "bloom") and i in (1, 3):
            for j in range(4):
                add(y, at + 1125 + j * 83, rim, 0.035 + j * 0.019, j * 0.3 - 0.48)
    return y


@lru_cache
def backing(section, plain):
    phrase, style = section
    y = percussion(style, plain)
    if plain or style == "hush":
        return y
    bed = np.zeros_like(y)
    for i, (index, *_) in enumerate(phrase):
        at = i * BAR
        _, *chord = VELVET.chords[index]
        for j, n in enumerate(chord):
            side = (-1) ** j
            add(bed, at + 14 * j, keys(n), 0.087, side * 0.55)
            if style in ("lift", "bloom", "close"):
                length = BAR * MS
                wash = string(n, True)[:length][::-1]
                add(
                    bed,
                    at,
                    wash * np.minimum(1, np.arange(length)[::-1] / (110 * MS)),
                    0.043,
                    -side * 0.72,
                )
        if style != "room":
            for j in (0, 1, 2):
                add(
                    bed,
                    at + 815 + 170 * j,
                    string(chord[2 - j], False),
                    0.064,
                    0.54 * (-1) ** j,
                )
        if style == "bloom":
            add(bed, at + 155, keys(chord[-1] + 12), 0.054, -0.63)
        if style == "close" and i == 3:
            for j, n in enumerate(chord):
                add(bed, at + j * 24, string(n, True), 0.072, (j - 1.5) * 0.45)
    offset = 375 * MS
    bed[offset:] += 0.22 * bed[:-offset, ::-1].copy()
    y += bed
    y[-3000:] *= np.linspace(1, 0, 3000)[:, None]
    return y


def soundtrack(scenes, plain=False):
    y = np.concatenate(
        [
            backing(FORM[s.name], plain) + tracks(s.live, FORM[s.name][0], plain)
            for s in scenes
        ]
    )
    y[-10000:] *= np.linspace(1, 0, 10000)[:, None]
    return (0.85 * np.tanh(1.49 * y)).astype("f")
