"""Two speakers trade a call over guitar swells and a sequenced rhythm section."""

from functools import lru_cache

import numpy as np

from answer_music import horn
from duet_music import bass, glass, string
from hit_music import snare
from lesson import RATE
from loop_music import keys
from music import TAU, clock, tone
from space_music import BAR, layer
from textures import bloom, squelch

PITCH = {"Bb": 70, "Ab": 68, "Gb": 66, "Db": 61}
# MIDI bass and upper voicings. Cb and Fb sound like B and E.
CHORDS = {
    "Gb": (42, (49, 54, 58, 61)),
    "Db": (37, (49, 53, 56, 61)),
    "Ebm": (39, (51, 54, 58, 63)),
    "Cb": (35, (51, 54, 59, 63)),
    "Ebm7": (39, (49, 54, 58, 63)),
    "Abm7": (32, (51, 54, 59, 63)),
    "Db7": (37, (49, 53, 59, 68)),
    "Gbmaj7": (42, (49, 53, 58, 66)),
    "Cbm7": (35, (50, 54, 57, 59)),
    "Fbmaj7": (40, (51, 56, 59, 64)),
}
ANTHEM = ("Gb", "Db", "Ebm", "Cb")
HOUSE = ("Ebm", "Cb", "Gb", "Db")
TURN = ("Ebm7", "Abm7", "Db7", "Gbmaj7")
BORROW = ("Gbmaj7", "Cbm7", "Fbmaj7", "Gbmaj7")

# The first and second requests for Db use the same backing in both takes.
ARRANGEMENT = {
    "opening": (ANTHEM[:2], "haze"),
    "lookup": (ANTHEM[2:], "haze"),
    "reuse": (TURN, "build"),
    "old": (HOUSE, "drive"),
    "inspect": (("Gb", "Db"), "space"),
    "pair": (TURN[:2], "haze"),
    "repeat": (TURN[2:], "build"),
    "new": (HOUSE, "drive"),
    "store": (("Gb", "Db"), "space"),
    "first": (BORROW, "haze"),
    "second": (HOUSE, "drive"),
    "remove": (("Db",), "build"),
    "rebuild": (ANTHEM[:2], "lift"),
    "return": (ANTHEM[2:], "lift"),
    "away": (HOUSE, "lift"),
    "home": (BORROW, "resolve"),
}


@lru_cache
def voice(name, reply):
    note = PITCH[name]
    if not reply:
        return 0.69 * string(note, False)[: len(keys(note))] + 0.49 * keys(note)
    wave = tone(note, 0.93, 0.006, 3.5, 0.28)
    wave[: len(horn(note))] += 0.58 * horn(note)
    wave += 0.23 * glass(note - 12, False)[: len(wave)]
    return wave


def exchange(take):
    stereo = np.zeros((2 * BAR, 2))
    for step, name in take.events():
        reply = step >= 8
        layer(
            stereo,
            step,
            voice(name, reply),
            0.263 if step == 12 else 0.212,
            0.34 if reply else -0.4,
        )
    return stereo


def backing(changes, feel):
    """Start with fresh oscillator and noise state for each listening comparison."""
    rng = np.random.default_rng(1108)
    rhythm = np.zeros((2 * BAR, 2))
    wash = np.zeros_like(rhythm)
    t = clock(0.45)
    kick = np.sin(TAU * (48 * t + 3.85 * (1 - np.exp(-44 * t)))) * np.exp(-8.6 * t)
    kick += rng.normal(size=len(t)) * 0.085 * np.exp(-245 * t)
    snap = snare()
    drive = feel in ("drive", "lift")
    width = 16 // len(changes)
    for j, name in enumerate(changes):
        root, chord = CHORDS[name]
        at = j * width
        seconds = width / 4
        layer(rhythm, at, bass(root, seconds), 0.158 if drive else 0.218)
        for k, note in enumerate(chord):
            pan = 0.45 * k - 0.68
            layer(rhythm, at + k * 0.031, string(note, False), 0.067, pan)
            # Fade each pair of wide, detuned swells at the chord boundary.
            for side in (-1, 1):
                swell = bloom(note, side)[: round(seconds * RATE)]
                fade = np.minimum(1, np.arange(len(swell))[::-1] / 12000)
                layer(wash, at, swell * fade, 0.024 if drive else 0.037, 0.88 * side)
            if feel in ("haze", "resolve", "build"):
                pick = string(note, True)[: round(seconds * RATE)][::-1]
                layer(wash, at, pick * np.hanning(len(pick)), 0.085, -pan)
            if drive:
                pos = at + k * width / 4 + 0.49
                layer(rhythm, pos, keys(note), 0.071, (-1) ** k * 0.7)
                if feel == "lift":
                    layer(
                        rhythm,
                        pos + 0.26,
                        glass(note + 12, False),
                        0.045,
                        (-1) ** (k + 1) * 0.67,
                    )
        if drive:
            for tick in range(1, 2 * width):
                if tick % 4:
                    jump = 12 if tick % 8 == 3 else 7 if tick % 8 == 7 else 0
                    layer(
                        rhythm,
                        at + tick / 2,
                        squelch(
                            root + jump,
                            4 + 2 * j + (4 if jump else 0),
                            -7 if jump else 0,
                        ),
                        0.124 if tick % 4 == 2 else 0.062,
                    )
    if feel == "lift":
        # Answer the call in the gap before the saved phrase starts.
        pitches = CHORDS[changes[(len(changes) - 1) // 2]][1]
        for j, k in enumerate((0, 2, 1, 3, 2, 3)):
            layer(
                rhythm,
                4 + j * 0.625,
                glass(pitches[k] + 12, False),
                0.045 + j * 0.006,
                (-1) ** j * 0.76,
            )
            layer(
                rhythm,
                4 + j * 0.625 + 0.25,
                keys(pitches[k]),
                0.038,
                -((-1) ** j) * 0.71,
            )
    if feel in ("haze", "build"):
        # Repeat a short, windowed guitar grain just before the answer.
        size = RATE // 16
        edge = BAR - 8 * size
        grain = wash[edge : edge + size].copy() * np.hanning(size)[:, None]
        for j in range(8):
            wash[edge + j * size : edge + (j + 1) * size] = grain[:: (-1) ** j] * (
                0.45 + j * 0.21
            )
    for j in range(2):
        at = j * 8
        if feel == "resolve" and j:
            continue
        kicks = (0, 2, 4, 6) if drive else (0, 3, 5.5) if feel == "haze" else (0,)
        for k in kicks:
            layer(rhythm, at + k, kick, 0.355 if drive else 0.263)
        if feel != "space":
            for k in (2, 6) if drive else (4,):
                layer(rhythm, at + k, snap, 0.212)
                layer(rhythm, at + k + 0.16, snap, 0.041, -0.72)
            for k in range(16):
                off = k % 4 == 2
                hat = np.diff(rng.normal(size=len(t) + 1)) * np.exp(
                    (-20 if off else -67) * t
                )
                level = 0.014 if off else 0.004
                layer(
                    rhythm,
                    at + k * 0.5 + 0.04 * (k % 2),
                    hat,
                    level if drive else level * 0.58,
                    0.63 * (-1) ** k,
                )
    if feel == "build":
        for j in range(12):
            layer(rhythm, 13 + j * 0.25, snap, 0.016 + 0.008 * j, j * 0.13 - 0.73)
    duck = 1 - 0.55 * np.exp(-(np.arange(len(wash)) % (RATE // 2)) / 4300)
    stereo = rhythm + wash * duck[:, None]
    stereo[-1800:] *= np.linspace(1, 0, 1800)[:, None]
    return stereo


def mix(takes):
    score = np.concatenate(
        [exchange(take) + backing(*ARRANGEMENT[take.scene]) for take in takes]
    )
    score[-24000:] *= np.linspace(1, 0, 24000)[:, None]
    score = np.tanh(1.44 * score)
    return (score * 0.83 / np.max(np.abs(score))).astype("f")
