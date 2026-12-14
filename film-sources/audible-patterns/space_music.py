"""A repeating rhythm section leaves a clear lane for each Python result."""

import numpy as np

from answer_music import HARMONY, PHRASES, horn
from duet_music import bass, glass, string
from lesson import STEP_SAMPLES, STEPS_PER_BAR
from loop_music import keys
from music import TAU, clock, tone

BAR = STEP_SAMPLES * STEPS_PER_BAR


def layer(bus, step, wave, gain, pan=0):
    i = round(step * STEP_SAMPLES)
    target = bus[i : i + len(wave)]
    target += wave[: len(target), None] * gain * np.sqrt([1 - pan, 1 + pan])


def groove(changes, *, finale=False):
    """Print the backing once. Include the previous chord's release at the seam."""
    rng = np.random.default_rng(1099)
    drums = np.zeros(((len(changes) + 1) * BAR, 2))
    strings = np.zeros_like(drums)
    duck = np.ones(len(drums))
    t = clock(0.46)
    kick = np.sin(TAU * (48 * t + 3.4 * (1 - np.exp(-54 * t)))) * np.exp(-10 * t)
    kick += 0.085 * rng.normal(size=len(t)) * np.exp(-310 * t)
    rim = tone(62, 0.46, 0.0015, 28, 0.65)
    for delay in (0, 0.011, 0.023):
        rim += (
            rng.normal(size=len(t))
            * 0.42
            * np.where(t >= delay, np.exp(-30 * (t - delay)), 0)
        )
    mute = clock(0.21)
    taper = np.minimum((mute[-1] - mute) / 0.085, 1)
    for bar, chord_id in enumerate((changes[-1], *changes)):
        start = bar * 8
        root, chord = HARMONY[chord_id]
        for beat in range(0, 8, 2):
            s = start + beat
            layer(drums, s, kick, 0.335)
            duck[s * STEP_SAMPLES : s * STEP_SAMPLES + len(t)] = 1 - 0.62 * np.exp(
                -13 * t
            )
            if beat in (2, 6):
                layer(drums, s + 0.025, rim, 0.14)
                layer(drums, s + 0.11, rim, 0.036, -0.68)
        for i in range(16):
            strong = i % 4 == 2
            noise = np.diff(rng.standard_normal(len(t) + 1))
            hat = noise * np.exp((-20 if strong else -68) * t)
            layer(
                drums, start + i / 2, hat, 0.019 if strong else 0.005, (-1) ** i * 0.54
            )
        for offset, jump, duration in (
            (0, 0, 0.45),
            (1.5, 12, 0.18),
            (3, 7, 0.24),
            (4, 0, 0.47),
            (5.5, 12, 0.24),
            (7, 7, 0.21),
        ):
            layer(
                drums,
                start + offset,
                bass(root + jump, duration, -4 if offset == 5.5 else 0),
                0.23 if jump == 0 else 0.116,
            )
        for k, pitch in enumerate(chord):
            for side in (-1, 1):
                layer(
                    strings,
                    start + k * 0.042,
                    tone(pitch, 2.32, 0.14, 0.56, 0.34, side * 0.003),
                    0.039,
                    side * 0.9,
                )
            for stroke in (1, 2.55, 5, 7):
                layer(
                    strings,
                    start + stroke + k * 0.019,
                    string(pitch, False)[: len(mute)] * taper,
                    0.047,
                    0.48 * (-1) ** k,
                )
        # Electric piano answers in the gaps between guitar upstrokes.
        for i, pos in enumerate((0, 2, 4, 3, 1, 3, 4, 2)):
            layer(strings, start + i + 0.5, keys(chord[pos]), 0.056, 0.69 * (-1) ** i)
            if finale:
                layer(
                    strings,
                    start + i,
                    glass(chord[pos] + 12, False),
                    0.041,
                    0.62 * (-1) ** (i + 1),
                )
        if bar == 2:
            for pos in range(6):
                layer(
                    drums, start + 5 + pos / 2, rim, 0.012 + 0.01 * pos, pos / 5 - 0.5
                )
    return (drums + strings * duck[:, None])[BAR:]


def mix(turns):
    intro = groove((2, 1, 0, 3))
    intro[: BAR * 2] *= np.linspace(0.35, 1, 2 * BAR)[:, None]
    bed = groove((1, 3, 0, 1, 2))
    out = np.concatenate((intro, bed, bed, bed, groove((0, 3, 1, 0, 2), finale=True)))
    # A short intake before each take. Keep the response bars identical underneath.
    for bar in (3, 8, 13, 18):
        for pitch, pan in ((66, -0.82), (73, 0.82)):
            layer(out, 8 * bar + 4, tone(pitch, 1, 0.01, 3, 0.46)[::-1], 0.065, pan)
    for bar, turn in enumerate(turns):
        if turn.play is None:
            continue
        for offset, pitch in PHRASES[turn.play]:
            s = bar * 8 + offset
            layer(out, s, horn(pitch), 0.142)
            layer(out, s, string(pitch, False), 0.157, -0.14)
            layer(out, s, keys(pitch - 12), 0.079, 0.21)
            layer(out, s + 0.75, glass(pitch, False), 0.025, 0.72)
    fade = clock(1.24)
    out[-len(fade) :] *= np.cos(TAU * fade / (4 * 1.24))[:, None] ** 2
    out[:960] *= np.linspace(0, 1, 960)[:, None]
    out = np.tanh(out * 1.32)
    return (out * (0.84 / np.max(np.abs(out)))).astype(np.float32)
