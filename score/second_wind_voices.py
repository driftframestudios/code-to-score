"""Second Wind instruments and arrival signals at the studio sample rate."""

import math
from functools import lru_cache

import numpy as np

from . import afterglow_voices as ag
from . import soundscapes
from .reference.instruments import bass, glass, string

R = ag.RATE


def sample(t):
    return round(t * R)


def driven_bass(pitch, duration):
    """Open the filter over one held bass note. Crush the overtones in parallel."""
    t = ag.clock(duration)
    # Integrate a short entry bend, then hold the root under a slowly detuned saw.
    phase = ag.TAU * np.cumsum(ag.hz(pitch + 2.5 * np.exp(-24 * t))) / R
    cutoff = 2 + 14 * np.sin(np.pi * t / duration) ** 2
    buzz = sum(
        (np.sin(phase * i) + 0.63 * np.sin(phase * i * 1.006))
        / (i * (1 + (i / cutoff) ** 4))
        for i in range(2, 21)
    )
    drive = np.tanh(2.6 * buzz)
    # Six-bit sample and hold. Smooth each edge before blending with the dry sub.
    grit = np.repeat(np.rint(31 * drive[::9]) / 31, 9)[: len(t)]
    grit = np.convolve(grit, [0.125, 0.25, 0.25, 0.25, 0.125], mode="same")
    body = 0.74 * np.sin(phase) + 0.16 * drive + 0.31 * grit
    return np.tanh(1.36 * body) * ease(t / 0.024) * ag.release(t, 0.068)


@lru_cache(490)
def synth(voice, p, dur):
    if voice == "electric":
        x = soundscapes.voice("velvet", p) * 0.85
    elif voice == "finger":
        x = string(p, True) * 1.3
    elif voice == "chime":
        x = glass(p, True) * 0.8
    elif voice in ("silk", "hollow", "ember"):
        t = ag.clock(dur)
        phase = ag.TAU * ag.hz(p) * t
        if voice == "silk":
            # Gently round off the saw. High partials decay faster than the body.
            x = sum(
                np.sin(phase * n) * np.exp(-(0.54 * n) * t) / n**1.42 for n in range(1, 11)
            )
            x = 0.86 * np.tanh(1.18 * x)
        elif voice == "hollow":
            x = sum(np.sin(n * phase) / n**1.45 for n in (1, 3, 5, 7, 9))
        else:
            x = sum(
                np.sin(n * math.pi * 0.32) * np.sin(n * phase) / n**1.24
                for n in range(1, 12)
            )
            x = np.tanh((1.13 + 0.81 * np.exp(-11 * t)) * x)
        x = x * ease(t / 0.009) * np.exp(-4.7 * t)
    elif voice == "drive":
        x = driven_bass(p, dur)
    elif voice == "phonk":
        x = ag.bell(p, dur)
    elif voice == "sub":
        t = ag.clock(dur)
        f = ag.hz(p) * 2 ** ((0.5 * np.exp(-18 * t) + 7 * np.exp(-t * 52)) / 12)
        phase = 2 * np.pi * f.cumsum() / R
        x = (
            np.tanh(
                1.15 * np.sin(phase) + 0.25 * np.sin(2 * phase) + 0.09 * np.sin(3 * phase)
            )
            * np.exp(-0.64 * t)
            * (1 - np.exp(-t * 105))
        )
    elif voice == "round":
        x = bass(p, dur, 1)
    elif voice == "saw":
        x = soundscapes.voice("saw", p) * 0.88
    elif voice == "acid":
        x = soundscapes.voice("acid", p) * 0.68
    elif voice == "wash":
        t = ag.clock(dur)
        w = 2 * np.pi * ag.hz(p) * t
        x = np.sin(w + 0.13 * np.sin(4 * t)) + 0.24 * np.sin(2.005 * w)
        x = x * np.minimum(1, t / 0.35)
    elif voice == "gaze":
        t = ag.clock(dur)
        w = 2 * np.pi * ag.hz(p) * t + 0.11 * np.sin(t * 10)
        x = (
            sum(
                np.tanh(
                    sum(
                        np.sin(n * w * z) * np.sin(0.78 * n) / n * np.exp(-n * 1.75 * t)
                        for n in range(1, 8)
                    )
                    * 2.3
                )
                for z in (1.003, 0.997)
            )
            * 0.55
        )
        x *= 1 - np.exp(-t * 160)
    else:
        x = ag.voice(voice, p, dur)
    x = x[: sample(dur)].copy()
    x[-min(len(x) // 3, sample(0.041)) :] *= np.linspace(
        1, 0, min(len(x) // 3, sample(0.041))
    )
    return x


def ease(x):
    return np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


SIGNALS = ("harbor", "glass", "wood")


def signal(kind, bpm, root, notes):
    """Anchor the signal to the chord where the full band comes back."""
    beat = 60 / bpm
    tonic = root + 24
    third = 3 if any((p - root) % 12 == 3 for p in notes) else 4
    events = []
    count = sample(beat * 3 + 1.42)

    def put(degree, at, life, level, pos, partials, attack, bend=0, reverse=False):
        frame = sample((1 + at) * beat)
        events.append(
            {
                "at": at,
                "frames": frame + 1 if reverse else count - frame,
                "anchor": frame if reverse else 0,
                "offset": frame / R - (1 + at) * beat,
                "freq": ag.hz(tonic + degree),
                "life": life,
                "level": level,
                "pan": pos,
                "partials": partials,
                "attack": attack,
                "bend": bend,
            }
        )

    if kind == "harbor":
        horn = (1, 0.53, 0.23, 0.13, 0.06, 0.02)
        put(-17, -0.81, 0.115, 0.69, -0.15, horn, 0.022, 0.026)
        put(-12, 0, 0.25, 0.92, 0.04, horn, 0.032, 0.033)
        put(-5, 0.06, 0.215, 0.38, 0.2, horn, 0.042, 0.018)
        put(third, 0.17, 0.24, 0.115, -0.3, (1, 0.14), 0.05)
    elif kind == "glass":
        for p, a, side in ((-5, 0.45, -0.4), (third, 0.33, 0.48), (7, 0.19, -0.2)):
            put(p, 0, 0.14, a, side, (1, 0.18, 0.06), 0.014, reverse=True)
        put(0, 0, 0.26, 0.51, 0, (1, 0.12, 0.05), 0.013)
        put(12, 0.03, 0.20, 0.16, 0.26, (1, 0.1), 0.016)
        put(7, 0.5, 0.32, 0.10, -0.35, (1, 0.09), 0.023)
    elif kind == "wood":
        for p, at, a, side in (
            (7, -2 / 3, 0.52, -0.27),
            (third, -1 / 3, 0.47, 0.28),
            (0, 0, 0.83, 0),
            (-12, 0, 0.64, 0),
            (7, 2 / 3, 0.18, 0.44),
            (third, 1, 0.1, -0.36),
        ):
            put(p, at, 0.109, a, side, (1, 0.095, 0.05, 0.18), 0.004, 0.055)
    else:
        raise ValueError(kind)
    return events
