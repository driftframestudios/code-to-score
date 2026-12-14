"""A synth waltz in E. The two channel gains act on separate audio stems."""

from functools import lru_cache

import numpy as np

from breakbeat_music import kit
from duet_music import bass, string
from lesson import RATE
from loop_music import keys
from music import TAU, clock, hz
from order_music import reed
from textures import bloom

# At 144 quarter notes per minute, one eighth spans 10,000 samples.
STEP = RATE * 60 // (144 * 2)
BAR = 6
STEPS = 4 * BAR

# Root, chord color and a melody with alternating long and short replies.
E = (40, (51, 56, 59, 66), (76, 78, 83, 80))
CS = (37, (52, 56, 59, 63), (80, 78, 76, 73))
A = (33, (52, 56, 59, 61), (76, 83, 85, 83))
B = (35, (51, 57, 61, 66), (78, 76, 75, 71))
FS = (30, (52, 56, 57, 61), (73, 76, 80, 78))
AM = (33, (52, 55, 59, 60), (79, 76, 72, 71))
GS = (32, (51, 54, 59, 61), (75, 78, 80, 83))
HOME = (40, (52, 56, 59, 66), (76, 71, 75, 76))
FORM = {
    "hook": (A, E, CS, B),
    "verse": (CS, GS, A, E),
    "rise": (FS, GS, A, B),
    "break": (CS, B, A, AM),
    "bridge": (A, AM, GS, B),
    "finale": (A, AM, B, HOME),
}


@lru_cache
def melody(note, steps, plain):
    """A glassy attack opens into a bowed lead with a slow vibrato."""
    t = clock(steps * STEP / RATE)
    if plain:
        voice = keys(note)[: len(t)]
    else:
        f = hz(note)
        vibrato = 0.00014 * np.sin(TAU * 5.2 * t) * np.minimum(t / 0.25, 1)
        phase = TAU * f * (t + vibrato - 0.00077 * (1 - np.exp(-60 * t)))
        bow = np.sin(phase) + 0.21 * np.sin(2.002 * phase) + 0.12 * np.sin(3 * phase)
        voice = 0.44 * keys(note)[: len(t)] + 0.52 * bow * np.minimum(
            t / 0.073, 1
        ) * np.exp(-1.1 * t)
        n = min(len(t), len(reed(note)))
        voice[:n] += 0.31 * reed(note)[:n]
    return voice * np.minimum(1, (t[-1] - t) / 0.049)


def notes(section):
    for bar, (root, _, line) in enumerate(FORM[section]):
        for slot, j, length in ((0, 0, 2), (2, 1, 1), (3, 2, 2), (5, 3, 1)):
            if section == "finale" and bar == 3:
                if slot == 0:
                    yield "lead", bar * BAR, line[-1], 4
                continue
            yield "lead", bar * BAR + slot, line[j], length
        for slot, interval, length in ((0, 0, 3), (3, 7, 1), (4, 12, 2)):
            yield "bass", bar * BAR + slot, root + interval, length


def add(bus, at, voice, volume, pan=0):
    start = round(at * STEP)
    region = bus[start : start + len(voice)]
    region += voice[: len(region), None] * volume * np.sqrt([1 - pan, 1 + pan])


@lru_cache
def stems(section, plain):
    lead = np.zeros((STEPS * STEP, 2))
    low = np.zeros_like(lead)
    bed = np.zeros_like(lead)
    for part, slot, n, length in notes(section):
        if part == "lead":
            wave = melody(n, length, plain)
            add(lead, slot, wave, 0.245)
            if not plain:
                add(lead, slot + 0.048, string(n - 12, False), 0.106, -0.28)
                add(lead, slot + 1.5, wave, 0.056, 0.68)
                add(lead, slot + 3, wave, 0.029, -0.68)
        else:
            add(low, slot, bass(n, length * STEP / RATE), 0.235)
            add(low, slot, keys(n + 12), 0.097)
    if not plain:
        backing(bed, section)
    for bus in (lead, low, bed):
        bus[-3200:] *= np.linspace(1, 0, 3200)[:, None]
    return lead, low, bed


def backing(bus, section):
    drums = kit()
    for bar, (_, chord, _) in enumerate(FORM[section]):
        start = bar * BAR
        for j, n in enumerate(chord):
            side = (-1) ** j
            add(bus, start + 0.035 * j, keys(n), 0.061, 0.44 * side)
            if section != "break":
                add(bus, start, bloom(n, side), 0.032, 0.72 * side)
            for pulse in (2, 4):
                add(
                    bus,
                    start + pulse + j * 0.013,
                    string(n, False),
                    0.042,
                    -0.45 * side,
                )
        if section == "break":
            continue
        add(bus, start, drums["Kick"], 0.292)
        add(bus, start + 4, drums["Snare"], 0.137, -0.1)
        if section in ("hook", "finale", "rise"):
            add(bus, start + 3.5, drums["Kick"], 0.153)
            for i in range(6):
                add(bus, start + i, drums["Hi-hat"], 0.057 if i % 2 else 0.031, 0.36)
            if bar == 3 and section != "finale":
                for i in range(4):
                    add(bus, start + 5 + i / 4, drums["Snare"], 0.039 + i * 0.018, 0.22)


def soundtrack(scenes, plain=False):
    track = []
    for scene in scenes:
        lead, low, bed = stems(scene.section, plain)
        track.append(bed + scene.bass * low + scene.audible_lead * lead)
    y = np.concatenate(track)
    y[-12600:] *= np.linspace(1, 0, 12600)[:, None]
    return (0.91 * y).astype("f")
