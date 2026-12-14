"""A phrase travels as one item. Each pair gives an eighth-note offset and MIDI pitch."""

from functools import lru_cache

import numpy as np

from duet_music import bass, string
from lesson import RATE, STEP_SAMPLES, STEPS_PER_BAR
from loop_music import keys
from music import TAU, clock, hz, tone

PHRASES = {
    "A": ((0, 66), (1, 70), (2, 73), (4, 78)),
    "B": ((0, 78), (2, 73), (3, 70), (5, 66)),
    "C": ((0, 73), (1, 73), (3, 73), (4, 73), (6, 70)),
    "D": ((0, 63), (1.5, 75), (3, 63), (4.5, 75), (6, 73)),
}

# Bmaj9, D#m9, F#maj9, C#13sus. Both solo passes share the same harmony.
HARMONY = (
    (35, (51, 54, 58, 61, 68)),
    (39, (53, 54, 58, 61, 65)),
    (42, (53, 58, 61, 68, 73)),
    (37, (54, 56, 59, 63, 70)),
)
PROGRESSION = (0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 3, 0, 1, 2, 3, 0, 3, 1, 0, 3, 0, 2)


@lru_cache
def horn(pitch):
    """A breath, a short pitch scoop and a soft, widening vibrato."""
    t = clock(0.74)
    bend = -0.6 * np.exp(-70 * t) + 0.082 * np.sin(TAU * 5.1 * t) * np.minimum(
        t / 0.28, 1
    )
    phase = TAU * hz(pitch) * np.cumsum(2 ** (bend / 12)) / RATE
    bright = (1 - np.exp(-65 * t)) * np.exp(-7 * t)
    wave = np.sin(phase) + bright * (
        0.48 * np.sin(2 * phase) + 0.23 * np.sin(3 * phase)
    )
    air = np.sin(phase * 0.501) * 0.28 + np.sin(phase * 0.997) * 0.32
    return (
        (wave + air)
        * np.minimum(t / 0.019, 1)
        * np.exp(-4.3 * t)
        * np.minimum((t[-1] - t) / 0.16, 1)
    )


def mix(turns):
    rng = np.random.default_rng(405)
    out = np.zeros((len(turns) * STEPS_PER_BAR * STEP_SAMPLES, 2))
    pads = np.zeros_like(out)
    duck = np.ones(len(out))

    def add(at, wave, gain, pan=0, bus=out):
        first = round(at * STEP_SAMPLES)
        dest = bus[first : first + len(wave)]
        dest += wave[: len(dest), None] * gain * np.sqrt([1 - pan, 1 + pan])

    t = clock(0.44)
    kick = np.sin(TAU * (49 * t + 3.9 * (1 - np.exp(-48 * t)))) * np.exp(-11 * t)
    kick += 0.17 * rng.normal(size=len(t)) * np.exp(-300 * t)
    clap = tone(57, 0.44, 0.001, 22, 0.54)
    for delay in (0, 0.008, 0.017, 0.029):
        clap += (
            0.48
            * rng.normal(size=len(t))
            * np.where(t >= delay, np.exp(-38 * (t - delay)), 0)
        )
    hat_time = clock(0.15)
    mute = clock(0.18)
    palm = np.minimum((mute[-1] - mute) / 0.07, 1)

    for bar, turn in enumerate(turns):
        start = bar * STEPS_PER_BAR
        root, chord = HARMONY[PROGRESSION[bar]]
        # The first three bars audition each incoming phrase. The later D waits.
        parts = (
            ((turn.added, 0),) if bar < 3 else ((turn.left, -0.61), (turn.right, 0.61))
        )
        for name, pan in parts:
            if name is None:
                continue
            for slot, note in PHRASES[name]:
                at = start + slot
                level = 0.78 if turn.left and turn.right else 1
                add(at, string(note, False), 0.137 * level, pan)
                add(at, horn(note), 0.117 * level, pan)
                add(at, keys(note - 12), 0.072 * level, pan)
                if 12 <= bar < 22:
                    add(at + 1.5, horn(note), 0.021, -pan)

        # Sustained harmony behind the sharp chord upstrokes.
        for k, note in enumerate(chord):
            for side in (-1, 1):
                add(
                    start + k * 0.048,
                    tone(note, 2.42, 0.18, 0.65, 0.38, side * 0.0025),
                    0.037,
                    side * 0.88,
                    pads,
                )
            if bar not in (3, 7, 11, 12, 18, 23):
                for off in (1.04, 3.03, 4.55, 7.04):
                    add(
                        start + off + k * 0.015,
                        string(note, False)[: len(mute)] * palm,
                        0.041,
                        (-1) ** k * 0.45,
                    )
        if bar in (3, 7, 11, 12, 18, 23):
            add(start, bass(root, 1.7), 0.18)
        else:
            for off, semitones, duration in (
                (0, 0, 0.59),
                (2.6, 12, 0.23),
                (3.5, 7, 0.33),
                (5, 0, 0.48),
                (7, 12, 0.21),
            ):
                add(
                    start + off,
                    bass(root + semitones, duration, -3 if off == 3.5 else 0),
                    0.254 if semitones == 0 else 0.121,
                )
        if bar in (3, 11, 12, 18, 23):
            kicks = (0,)
        elif bar in (7, 16):
            kicks = (0, 4)
        else:
            kicks = (0, 2, 4, 6)
        for off in kicks:
            add(start + off, kick, 0.36 if bar >= 4 else 0.22)
            i = (start + off) * STEP_SAMPLES
            duck[i : i + len(t)] = 1 - 0.57 * np.exp(-13 * t)
        if bar not in (0, 3, 11, 12, 18, 23):
            for off in (2, 6):
                add(start + off, clap, 0.138)
                add(start + off + 0.08, clap, 0.029, 0.64)
            for i in range(16):
                noise = np.diff(rng.normal(size=len(hat_time) + 1))
                offbeat = i % 4 == 2
                add(
                    start + i / 2 + 0.04 * (i % 2),
                    noise * np.exp(-(37 if offbeat else 98) * hat_time),
                    0.022 if offbeat else 0.006,
                    0.35 * (-1) ** i,
                )
        if bar in (3, 7, 11, 12, 18, 21):
            for pan, pitch in ((-0.85, 66), (0.85, 73)):
                add(start + 3, tone(pitch, 1.25, 0.03, 2.65, 0.41)[::-1], 0.096, pan)
        if bar in (12, 18):
            for i in range(8):
                add(start + 6 + i / 4, clap, 0.012 + 0.009 * i, (i - 4) / 6)
        if bar >= 22:
            for k, note in enumerate(chord):
                add(start + k * 0.07, string(note, True), 0.103, 0.48 - k * 0.23)
                add(start + k * 0.07, keys(note), 0.067)
    out += pads * duck[:, None]
    fade = clock(0.9)
    out[-len(fade) :] *= np.cos(np.pi / 2 * fade / 0.9)[:, None] ** 2
    out = np.tanh(out * 1.34)
    return (out * (0.84 / np.max(np.abs(out)))).astype(np.float32)
