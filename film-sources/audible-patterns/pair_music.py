"""A five-beat synth duet. The answering instrument runs on an independent clock."""

from functools import lru_cache

import numpy as np

from breakbeat_music import kit
from duet_music import glass, string
from lesson import RATE
from loop_music import keys
from music import TAU, clock, hz
from order_music import reed
from textures import bloom
from verse_music import STEP, saw_bass

PITCH = {"F": 65, "A": 69, "C": 72, "E": 76, "D": 74}
BEAT = RATE
BAR = 5 * BEAT
# Bass root and upper voices for each quarter. The response enters between attacks.
DM = (38, (53, 57, 60, 64))
BB = (34, (53, 57, 60, 62))
G = (31, (53, 57, 58, 62))
AM = (33, (52, 55, 59, 60))
C = (36, (52, 55, 58, 62))
F = (29, (53, 57, 60, 67))
FORM = {
    "open": (DM, BB, F, C, DM),
    "verse": (BB, F, AM, C, G),
    "break": (G, DM, BB, AM, DM),
    "build": (DM, AM, F, AM, BB),
    "drop": (BB, DM, AM, C, G),
    "bridge": (G, BB, F, AM, DM),
    "close": (DM, BB, F, C, DM),
}
ANSWERS = {
    "open": (57, 62, 60, 58, 53),
    "verse": (62, 60, 55, 52, 58),
    "break": (58, 57, 53, 55, 53),
    "build": (60, 59, 57, 55, 53),
    "drop": (53, 57, 60, 64, 58),
    "bridge": (58, 62, 60, 55, 53),
    "close": (57, 62, 60, 58, 53),
}


def add(bus, beat, wave, level, pan=0):
    start = round(beat * BEAT)
    dest = bus[start : start + len(wave)]
    dest += wave[: len(dest), None] * level * np.sqrt([1 - pan, 1 + pan])


@lru_cache
def lead(n, plain):
    """A crystalline electric piano opens into a pair of softly detuned strings."""
    t = clock(0.72)
    attack = keys(n)[: len(t)]
    if plain:
        return attack
    phase = TAU * hz(n) * t
    body = np.sin(phase * 1.003) + np.sin(phase * 0.997)
    bow = (
        (body + 0.33 * np.sin(2 * phase)) * np.minimum(t / 0.042, 1) * np.exp(-2.3 * t)
    )
    y = attack * 0.65 + bow * 0.38 + glass(n, False)[: len(t)] * 0.24
    return y * np.minimum(1, (t[-1] - t) / 0.10)


@lru_cache
def answer(n, plain):
    if plain:
        return reed(n)
    y = string(n, False).copy()
    breath = reed(n)
    y[: len(breath)] += breath * 0.80
    return y


@lru_cache
def band(section, plain):
    bus = np.zeros((BAR, 2))
    drums = kit()
    for i, (root, chord) in enumerate(FORM[section]):
        add(bus, i + 0.5, answer(ANSWERS[section][i], plain), 0.178, 0.28)
        if plain:
            continue
        light = section in ("break", "bridge")
        wide = section in ("drop", "close")
        for j, n in enumerate(chord):
            side = (-1) ** j
            add(bus, i + 0.019 * j, keys(n), 0.043, 0.5 * side)
            if section != "break":
                add(bus, i, bloom(n, side), 0.033, 0.8 * side)
            if wide:
                add(bus, i + 0.25 + j * 0.125, string(n, False), 0.045, 0.64 * side)
        # Strong beats 1 and 4 outline a group of three and a group of two.
        strong = i in (0, 3)
        pulse = 0.65 if light else 0.34
        add(bus, i, saw_bass(root, pulse * BEAT / STEP), 0.176 if strong else 0.135)
        if not light:
            add(
                bus,
                i + 0.625,
                saw_bass(root + (12 if strong else 7), 0.24 * BEAT / STEP),
                0.126,
            )
        if strong or wide:
            add(bus, i, drums["Kick"], 0.31)
        if not light:
            add(bus, i + 0.5, drums["Snare"], 0.145)
            for tick in (0.125, 0.375, 0.625, 0.875):
                add(bus, i + tick, drums["Hi-hat"], 0.048, 0.34)
        if wide or section == "build":
            add(bus, i + 0.75, drums["Kick"], 0.184)
            if i == 2:
                for k in range(4):
                    add(
                        bus, i + 0.75 + k / 16, drums["Snare"], 0.034 + k * 0.023, -0.31
                    )
    bus[-4200:] *= np.linspace(1, 0, 4200)[:, None]
    return bus


def mix(scene, plain):
    bus = band(scene.section, plain).copy()
    for i, (note, accent) in enumerate(scene.take.events):
        wave = lead(PITCH[note], plain)
        add(bus, i, wave, 0.272 if accent == 2 else 0.176, -0.19)
        if not plain:
            add(bus, i + 0.25, wave, 0.045, 0.57)
    return bus


def soundtrack(scenes, plain=False):
    track = np.concatenate([mix(s, plain) for s in scenes])
    track[-7200:] *= np.linspace(1, 0, 7200)[:, None]
    return (0.90 * track).astype("f")
