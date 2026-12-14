"""Soft strings against electric piano. The opening note has a bell on each side."""

from functools import lru_cache

import numpy as np

from duet_music import bass, string
from lesson import STEP_SAMPLES, STEPS_PER_BAR
from music import TAU, clock, hz, tone

PITCH = {1: 78, 2: 70, 3: 73, 4: 68, 5: 63, 6: 66, 7: 68, 8: 61, 9: 58}
# Bass and sustained upper voices. The two melodies keep their pitches throughout.
CHORDS = (
    (35, (54, 58, 61, 63, 68)),
    (37, (54, 56, 59, 63, 70)),
    (39, (53, 54, 58, 61, 68)),
    (42, (53, 58, 61, 68, 75)),
)


@lru_cache
def keys(pitch):
    t = clock(0.88)
    phase = TAU * hz(pitch) * t
    tine = np.sin(phase + 0.95 * np.sin(2 * phase) * np.exp(-22 * t))
    reed = np.sin(phase * 1.003) * 0.42 + np.sin(phase * 2) * 0.14
    return (
        (tine + reed)
        * np.minimum(t / 0.006, 1)
        * np.exp(-6.5 * t)
        * np.minimum(1, (t[-1] - t) / 0.07)
    )


def mix(steps):
    rng = np.random.default_rng(36)
    score = np.zeros((len(steps) * STEP_SAMPLES, 2))
    pad = np.zeros_like(score)
    duck = np.ones(len(score))

    def add(at, wave, gain, pan=0, bus=score):
        i = round(at * STEP_SAMPLES)
        target = bus[i : i + len(wave)]
        target += wave[: len(target), None] * gain * np.sqrt([1 - pan, 1 + pan])

    t = clock(0.45)
    kick = np.sin(TAU * (48 * t + 3.8 * (1 - np.exp(-49 * t)))) * np.exp(-10.5 * t)
    snap = tone(55, 0.45, 0.001, 22, 0.75)
    for offset in (0, 0.011, 0.024):
        snap += (
            rng.normal(size=len(t))
            * np.where(t >= offset, np.exp(-33 * (t - offset)), 0)
            * 0.48
        )
    chimes = (tone(78, 0.8, 0.003, 6, 0.24), tone(66, 0.9, 0.006, 5, 0.46))
    for at, step in enumerate(steps):
        a, b = step.notes
        bar = at // STEPS_PER_BAR
        # Give the answering part room. Keep the critical return free of echoes.
        guitar = string(PITCH[a], False)
        piano = keys(PITCH[b] - 12)
        add(at, guitar, 0.079 if 8 <= bar < 12 else 0.144, -0.68)
        add(at, piano, 0.049 if 4 <= bar < 8 else 0.087, 0.68)
        if a == 1:
            add(at, chimes[0], 0.178, -0.62)
        if b == 1:
            add(at, chimes[1], 0.173, 0.62)
        if bar < 18 or bar >= 22:
            add(at + 1.5, guitar, 0.024, 0.54)
            add(at + 3, piano, 0.015, -0.75)

    stab_time = clock(0.29)
    release = np.minimum(1, (0.29 - stab_time) / 0.038)
    for bar in range(len(steps) // STEPS_PER_BAR):
        at = bar * STEPS_PER_BAR
        root, chord = CHORDS[bar % 4 if bar < 20 else (2, 1, 0, 3)[bar - 20]]
        for k, pitch in enumerate(chord):
            for side in (-1, 1):
                add(
                    at + k * 0.045,
                    tone(pitch, 2.5, 0.17, 0.71, 0.21, 0.003 * side),
                    0.044,
                    0.87 * side,
                    pad,
                )
            if 4 <= bar < 18 or bar in (20, 21, 22):
                # Short syncopated chords above the bass.
                stab = keys(pitch)[: len(stab_time)] * release
                for off in (1.12, 4.5, 6.12):
                    add(
                        at + off,
                        stab,
                        0.026,
                        0.24,
                    )
        if bar in (18, 19):
            add(at, bass(root, 1.85), 0.19)
        else:
            add(
                at,
                bass(
                    root - 12 if root >= 39 else root,
                    1.23,
                    3 if bar in (4, 12, 20) else 0,
                ),
                0.305,
            )
            if bar < 23:
                add(at + 3.5, bass(root + 7, 0.31), 0.14)
                add(at + 5, bass(root, 0.67, -2), 0.235)
        # First a steady pulse, then a two-step beat. Strip back before step 64.
        kicks = (0, 2, 4, 6) if bar < 4 or 12 <= bar < 18 else (0, 3.5, 5)
        if bar in (11, 18, 19, 23):
            kicks = (0, 4) if bar == 18 else (0,)
        for off in kicks:
            add(at + off, kick, 0.33 if bar >= 4 else 0.23)
            start = round((at + off) * STEP_SAMPLES)
            duck[start : start + len(t)] = 1 - 0.58 * np.exp(-13 * t)
        if bar in (19, 23):
            continue
        if bar >= 2:
            for off in (2,) if bar in (11, 18) else (2, 6):
                add(at + off, snap, 0.128)
                add(at + off + 0.11, snap, 0.02, -0.7)
        for i in range(16):
            if bar < 2 and i % 2:
                continue
            u = clock(0.095)
            air = np.diff(rng.normal(size=len(u) + 1)) * np.exp(
                -u * (45 if i % 4 == 2 else 92)
            )
            add(
                at + i / 2 + (0.075 if i % 2 else 0),
                air,
                0.021 if i % 4 == 2 else 0.009,
                -0.45 if i % 2 else 0.45,
            )
        if bar in (3, 7, 11, 17, 21):
            for pitch, side in ((66, -0.8), (73, 0.8)):
                swell = tone(pitch, 1.5, 0.07, 2.35, 0.38)[::-1]
                add(at + 2, swell, 0.127, side)
    score += pad * duck[:, None]
    tail = clock(0.38)
    score[-len(tail) :] *= np.cos(np.pi / 2 * tail / 0.38)[:, None] ** 2
    score = np.tanh(1.25 * score)
    return (score * (0.84 / np.max(np.abs(score)))).astype(np.float32)
