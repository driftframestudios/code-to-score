"""A plucked string, a glass answer and two kits. All voices are synthesized."""

from functools import lru_cache

import numpy as np

from duet import events
from lesson import RATE, STEP_SAMPLES
from music import TAU, clock, hz, tone

# Hold the original master gain across guitar takes so the backing stays level.
REFERENCE_GAIN = 1.0043295136846773
FINGER_ROLLOFF_HZ = 1550
FINGER_ATTACK_SECONDS = 0.007

# Revoice F#maj7 to put C#, A# and E# on top in turn.
STRINGS = ((54, 58, 65, 73), (53, 54, 61, 70), (54, 58, 61, 77))
ANSWERS = ((78, 73, 70), (78, 80, 77), (78, 73, 70), (73, 77, 82))


@lru_cache(maxsize=64)
def string(note, ring):
    t = clock(2 if ring else 0.98)
    # A wider fingertip damps the upper partials most on the high strings.
    fundamental = hz(note)
    phase = TAU * fundamental * (t + 0.00015 * (1 - np.exp(-95 * t)))
    signal = sum(
        np.sin(phase * n * (1 + 0.000035 * n * n))
        * (np.sin(0.78 * n) / n)
        * np.exp(-(1.6 + 0.7 * n) * t)
        / (1 + (fundamental * n / FINGER_ROLLOFF_HZ) ** 2) ** 0.85
        for n in range(1, 13)
    )
    attack = np.sin(np.minimum(t / FINGER_ATTACK_SECONDS, 1) * np.pi / 2) ** 2
    # Ease the first transient and restore the body as the string rings.
    body = 1.10 * (1 - 0.12 * np.exp(-32 * t))
    return signal * attack * body * np.minimum((t[-1] - t) / 0.12, 1)


@lru_cache(maxsize=64)
def glass(note, ring):
    t = clock(2 if ring else 1.15)
    phase = TAU * hz(note) * t
    attack = np.sin(phase + 1.45 * np.sin(2.01 * phase) * np.exp(-34 * t))
    body = 0.42 * np.sin(phase * 1.004) + 0.21 * np.sin(0.5 * phase)
    envelope = np.minimum(1, t / 0.004) * np.exp(-(2 if ring else 5.5) * t)
    return (attack + body) * envelope * np.minimum(1, (t[-1] - t) / 0.09)


def bass(note, length, glide=0):
    t = clock(length)
    # Integrate the pitch slide to keep phase continuous.
    phase = TAU * np.cumsum(hz(note) * 2 ** (glide * np.exp(-16 * t) / 12)) / RATE
    env = (
        np.minimum(t / 0.012, 1)
        * np.minimum(1, (length - t) / 0.068)
        * np.exp(-1.85 * t)
    )
    return (
        np.tanh(
            1.5 * np.sin(phase) + 0.24 * np.sin(2 * phase) + 0.19 * np.sin(3 * phase)
        )
        * env
    )


def mix(bars):
    audio = np.zeros((len(bars) * 8 * STEP_SAMPLES, 2))
    rng = np.random.default_rng(202)
    pad = np.zeros_like(audio)
    duck = np.ones(len(audio))

    def add(slot, signal, gain, pan=0, bus=audio):
        start = round(slot * STEP_SAMPLES)
        target = bus[start : start + signal.size]
        target += signal[: len(target), None] * gain * np.sqrt([1 - pan, 1 + pan])

    t = clock(0.46)
    kick = np.sin(TAU * (47 * t + 3.45 * (1 - np.exp(-52 * t)))) * np.exp(
        -10 * t
    ) + 0.16 * rng.normal(size=len(t)) * np.exp(-530 * t)
    rim = tone(76, 0.14, 0.001, 30, 1.35) + 0.52 * tone(83, 0.14, 0.001, 65, 0.5)
    clap = 0.36 * tone(54, 0.46, 0.002, 18, 0.2)
    for offset in (0, 0.009, 0.018, 0.032):
        clap += (
            0.32
            * rng.normal(size=t.size)
            * np.where(t >= offset, np.exp(-42 * (t - offset)), 0)
        )
    for step, voice in events(bars):
        b, i = divmod(step, 8)
        last = b == len(bars) - 1
        if voice == "guitar":
            shape = STRINGS[bars[b].guitar.index(i)]
            for k, pitch in enumerate(shape):
                wave = string(pitch, last)
                at = step + k * 0.022
                add(at, wave, 0.15 if k == 3 else 0.089, -0.44 + 0.09 * k)
                add(at + 0.34, wave, 0.022, 0.68)
        elif voice == "pluck":
            pitch = ANSWERS[b % 4][bars[b].plucks.index(i)] if not last else 78
            note = glass(pitch, last)
            add(step, note, 0.138, 0.28)
            add(step + 1.5, note, 0.036, -0.71)
            add(step + 3, note, 0.017, 0.72)
        elif voice == "kick":
            add(step, kick, 0.36 if i == 0 or b >= 12 else 0.20)
            duck[step * STEP_SAMPLES : step * STEP_SAMPLES + len(t)] = (
                1 - 0.51 * np.exp(-11 * t)
            )
        elif voice == "rim":
            add(step, rim, 0.079 if b < 12 else 0.055, -0.26)
        elif voice == "snare":
            add(step, clap, 0.176)

    for b, bar in enumerate(bars):
        start = b * 8
        last = b == len(bars) - 1
        root = 42 if b < 4 else 39
        if b >= 12:
            # D#m9, Bmaj9, F#maj9, C#9sus4, then return to the D# pedal.
            root = (39, 35, 42, 37, 39, 35, 37, 39)[b - 12]
        if last:
            add(start, bass(root - 12, 1.94), 0.31)
        elif b < 4:
            for i, p in ((0, root), (3.5, root + 7), (4, root), (7, root - 2)):
                add(start + i, bass(p, 0.37 if i in (3.5, 7) else 0.65), 0.215)
        elif b < 8 or b >= 12:
            add(start, bass(root - 12, 1.19, 5 if b in (4, 12, 16) else 0), 0.326)
            add(start + 5, bass(root if b % 2 else root - 12, 0.69, -3), 0.264)

        if 8 <= b < 12:
            # Keep a D# pedal below both percussion examples.
            add(start, bass(39, 1.95), 0.18)
        if b < 8 or b >= 12:
            voicing = {
                39: (54, 58, 61, 65),
                35: (54, 58, 61, 63),
                42: (53, 58, 61, 68),
                37: (54, 56, 59, 63),
            }[root]
            for k, note in enumerate(voicing):
                for side in (-1, 1):
                    add(
                        start + k * 0.06,
                        tone(note, 2.48, 0.24, 0.72, 0.24, 0.003 * side),
                        0.043 if b >= 4 else 0.022,
                        side * 0.86,
                        pad,
                    )
        if last:
            continue
        for i in range(8):
            # A soft shaker gives way to a closed hat with a short turnaround.
            subdivisions = 4 if bar.snare and i == 7 and b % 2 else 2
            for j in range(subdivisions):
                u = clock(0.088)
                hiss = np.diff(rng.normal(size=len(u) + 1))
                air = (
                    hiss
                    * np.exp(-u * (88 if bar.snare else 55))
                    * np.minimum(u / 0.002, 1)
                )
                add(
                    start + i + j / subdivisions,
                    air,
                    (0.025 if i % 2 and j == 0 else 0.012),
                    -0.48 if j else 0.44,
                )
        if b in (3, 7, 11, 15, 18):
            u = clock(0.83)
            wash = np.diff(rng.normal(size=len(u) + 1)) * (u / 0.83) ** 3
            add(start + 4.68, wash, 0.035)
        if b in (11, 15):
            # Reverse the next chord into the change, then give the attack room.
            for pitch, side in ((61, -0.76), (65, 0.76)):
                pickup = tone(pitch, 1.2, 0.035, 3.6, 0.63)[::-1]
                add(start + 3, pickup, 0.105, side)
        if 12 <= b < 19:
            # A quiet octave double opens out in the last chorus.
            for i in bar.guitar:
                add(
                    start + i,
                    tone(STRINGS[bar.guitar.index(i)][-1] - 12, 0.65, 0.008, 4, 0.7),
                    0.065,
                    0.42,
                )
    audio += pad * duck[:, None]
    tail = round(0.6 * RATE)
    audio[-tail:] *= np.cos(np.linspace(0, np.pi / 2, tail))[:, None] ** 2
    audio = np.tanh(1.33 * audio)
    peak = np.max(np.abs(audio))
    if not np.isfinite(peak) or peak == 0:
        raise ValueError("Check the instrument gains before rendering.")
    return (audio * min(REFERENCE_GAIN, 0.86 / peak)).astype(np.float32)
