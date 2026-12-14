"""Print the drum clock once. Each queue policy gets the same two bars."""

import numpy as np

from .reference.lesson import RATE, STEP_SAMPLES
from .reference.music import CHORDS, TAU, clock, tone


def groove(plain):
    bus = np.zeros((16 * STEP_SAMPLES, 2))
    rng = np.random.default_rng(1099)

    def add(step, sound, gain, pan=0):
        start = round(step * STEP_SAMPLES)
        bus[start : start + len(sound)] += (
            sound[:, None] * gain * np.sqrt([1 - pan, 1 + pan])
        )

    t = clock(0.42)
    kick = np.sin(TAU * (48 * t + 3 * (1 - np.exp(-52 * t)))) * np.exp(-13 * t)
    rim = tone(62, 0.42, 0.0015, 28, 0.65)
    rim += rng.standard_normal(t.size) * 0.44 * np.exp(-32 * t)
    for beat in range(8):
        add(beat * 2, kick, 0.29 if beat % 4 == 0 else 0.2)
        if beat % 2:
            add(beat * 2, rim, 0.12, -0.25)
        for offset in (0, 1, 1.5):
            noise = np.diff(rng.standard_normal(round(RATE * 0.1) + 1))
            hat = noise * np.exp(-62 * clock(0.1))
            add(beat * 2 + offset, hat, 0.019 if offset == 1 else 0.007, 0.45)

    if not plain:
        for start, (root, chord) in zip((0, 8), (CHORDS[1], CHORDS[0]), strict=True):
            for step, jump in ((0, 0), (3, 7), (5, 12)):
                add(start + step, tone(root + jump, 0.58, 0.01, 4, 0.4), 0.18)
            for i, note in enumerate(chord):
                for side in (-1, 1):
                    pad = tone(note, 1.91, 0.12, 0.92, 0.18, 0.002 * side)
                    add(start + i * 0.035, pad, 0.049, side * 0.85)
                for tick in (1, 4.5, 6):
                    key = tone(note, 0.38, 0.011, 7, 0.35)
                    add(start + tick + i * 0.025, key, 0.062, (i - 1.5) / 2)
    return bus


def mix(takes, pitches, plain=False):
    bed = groove(plain)
    lead = {
        note: tone(midi, 0.48, 0.005, 5.6, 0 if plain else 0.36)
        for note, midi in pitches.items()
    }
    beat = 2 * STEP_SAMPLES
    takes_audio = []
    for take in takes.values():
        bus = bed.copy()
        for index, frame in enumerate(take["beats"]):
            if frame["note"]:
                wave = lead[frame["note"]]
                start = index * beat
                bus[start : start + len(wave)] += wave[:, None] * 0.34
        takes_audio.append(bus)
    return np.tanh(np.concatenate(takes_audio) * 1.54)
