"""A plucked lead and a soft brass reply over a transposing rhythm section."""

from functools import lru_cache

import numpy as np

from answer_music import horn
from duet_music import bass, glass, string
from harmony import STEPS
from hit_music import snare
from lesson import STEP_SAMPLES
from loop_music import keys
from music import TAU, clock, hz, tone
from space_music import BAR, layer

# Cmaj9, Am9, Fmaj9, G13sus. Move every part up two semitones in D.
CHANGES = (
    (36, (47, 52, 55, 62)),
    (33, (48, 52, 55, 59)),
    (29, (45, 48, 52, 55)),
    (31, (48, 50, 53, 57)),
)


@lru_cache
def wood(note):
    """Marimba-like attack with a short upper mode and a warm resonator."""
    t = clock(0.66)
    p = TAU * hz(note) * t
    wave = np.sin(p) + 0.26 * np.sin(p * 3.97) * np.exp(-28 * t)
    return (
        wave
        * np.minimum(1, t / 0.004)
        * np.exp(-7 * t)
        * np.minimum(1, (t[-1] - t) / 0.05)
    )


def parts(bars):
    """Return separate stems so a listener can isolate the scheduled entrance."""
    melody = np.zeros((len(bars) * BAR, 2))
    answer = np.zeros_like(melody)
    for i, bar in enumerate(bars):
        if i and bars[i - 1].take != bar.take:
            # End both phrase tails at the replay boundary.
            cut = i * BAR
            for stem in (melody, answer):
                stem[cut - 960 : cut] *= np.linspace(1, 0, 960)[:, None]
                stem[cut:] = 0
        for j, step in enumerate(STEPS):
            note, upper = bar.pitches(j)
            at = i * 8 + step
            strength = (1, 0.77, 0.8, 0.96, 0.89)[j]
            layer(melody, at, wood(note), 0.19 * strength, -0.19)
            layer(melody, at, string(note, False), 0.145 * strength, -0.36)
            if upper is not None:
                layer(answer, at, horn(upper), 0.177 * strength, 0.37)
                layer(answer, at, glass(upper, False), 0.096 * strength, 0.16)
                layer(answer, at + 0.76, keys(upper), 0.035, -0.7)
    return melody, answer


def band(bars):
    rng = np.random.default_rng(1103)
    out = np.zeros((len(bars) * BAR, 2))
    pad = np.zeros_like(out)
    t = clock(0.43)
    kick = np.sin(TAU * (47 * t + 3.3 * (1 - np.exp(-54 * t)))) * np.exp(-11 * t)
    kick += 0.11 * rng.normal(size=len(t)) * np.exp(-320 * t)
    drum = snare()
    mute = clock(0.176)
    taper = np.minimum(1, (mute[-1] - mute) / 0.07)
    for i, bar in enumerate(bars):
        start = i * 8
        shift = 0 if bar.lead.key == "C" else 2
        root, voicing = CHANGES[i % 4 if i < len(bars) - 1 else 0]
        root += shift
        chord = [n + shift for n in voicing]
        last = i == len(bars) - 1
        lift = i >= 22 and not last
        thin = i in (0, 8, 14, 15, 16, 17, 18, 19) or last
        # The lead sets the pulse through the breakdown and the missed entrance.
        for k, pitch in enumerate(chord):
            for side in (-1, 1):
                layer(
                    pad,
                    start + k * 0.04,
                    tone(pitch, 2.18, 0.12, 0.49, 0.29, side * 0.0026),
                    0.046,
                    side * 0.86,
                )
            if last or thin:
                layer(out, start + k * 0.08, string(pitch, True), 0.067, 0.3 * k - 0.46)
            else:
                stroke = string(pitch, False)[: len(mute)] * taper
                for s in (1.05, 2.56, 5.05, 7.06):
                    layer(out, start + s + k * 0.022, stroke, 0.064, 0.56 * (-1) ** k)
        if thin:
            layer(out, start, bass(root, 1.9), 0.18)
        else:
            for s, semi, duration in (
                (0, 0, 0.62),
                (1.5, 12, 0.25),
                (3, 7, 0.27),
                (4, 0, 0.54),
                (5.5, 12, 0.32),
                (7, 7, 0.21),
            ):
                layer(
                    out,
                    start + s,
                    bass(root + semi, duration, -3 if s == 5.5 else 0),
                    0.234 if semi == 0 else 0.127,
                )
        if last:
            continue
        if i not in (15, 19):
            for s in (0, 4) if thin else (0, 2, 4, 6):
                layer(out, start + s, kick, 0.30 if thin else 0.37)
        if not thin:
            for s in (2, 6):
                layer(out, start + s, drum, 0.235)
                layer(out, start + s + 0.09, drum, 0.036, -0.7)
        elif i in (14, 16, 17):
            layer(out, start + 4, drum, 0.156)
        for j in range(16):
            noise = np.diff(rng.standard_normal(len(t) + 1))
            open_hat = j % 4 == 2
            level = (0.016 if open_hat else 0.004) * (0.27 if thin else 1)
            layer(
                out,
                start + j / 2 + 0.044 * (j % 2),
                noise * np.exp((-19 if open_hat else -62) * t),
                level,
                (-1) ** j * 0.64,
            )
        if i in (3, 7, 11, 19, 23, 26):
            for side, pitch in ((-0.74, 60 + shift), (0.74, 67 + shift)):
                layer(out, start + 4, tone(pitch, 1, 0.009, 3, 0.42)[::-1], 0.068, side)
        if i in (19, 23):
            for j in range(8):
                layer(out, start + 4 + 0.375 * j, drum, 0.018 + 0.013 * j, 0.6 - j / 6)
        if not thin or i == 18:
            for j, k in enumerate((0, 2, 1, 3, 2, 0, 3, 1)):
                layer(out, start + j + 0.51, keys(chord[k]), 0.049, 0.61 * (-1) ** j)
                if lift:
                    layer(
                        out,
                        start + j + 0.5,
                        glass(chord[k] + 12, False),
                        0.05,
                        -0.68 * (-1) ** j,
                    )
    phase = np.arange(len(out)) % (STEP_SAMPLES * 2)
    return out + pad * (1 - 0.55 * np.exp(-phase / 3500))[:, None]


def mix(bars):
    melody, answer = parts(bars)
    out = band(bars) + melody + answer
    out[:240] *= np.linspace(0, 1, 240)[:, None]
    out[-STEP_SAMPLES * 2 :] *= np.linspace(1, 0, STEP_SAMPLES * 2)[:, None]
    out = np.tanh(out * 1.28)
    return (out * 0.84 / np.max(np.abs(out))).astype(np.float32)
