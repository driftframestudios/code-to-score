"""Stereo score instruments. The same sounds also back the short title sequences."""

from functools import lru_cache

import numpy as np

from score.afterglow_voices import RATE as R
from score.afterglow_voices import clock, hz, pad, release

sin, exp, tau = np.sin, np.exp, 2 * np.pi


tan = np.tanh


def fade(t, a=0.006, r=0.04):
    return (1 - exp(-t / a)) * release(t, r)


def bell(p, d):
    t = clock(d)
    w = tau * hz(p) * t
    return (
        tan(
            1.7
            * (sin(w) + 0.38 * sin(1.512 * w) + 0.25 * sin(3 * w) + 0.17 * sin(4.54 * w))
        )
        * exp(-6 * t)
        * fade(t, 0.001)
    )


def low(p, d, hot, slide=0):
    t = clock(d)
    drift = np.clip((t - d + 0.18) / 0.11, 0, 1) ** 2 * slide
    w = np.cumsum(tau * hz(p + drift + 4 * exp(-t * 61)) / R)
    return (
        tan(hot * (sin(w) + 0.24 * sin(2 * w) + 0.16 * sin(3 * w) + 0.09 * sin(5 * w)))
        * exp(-0.63 * t)
        * fade(t)
    )


@lru_cache(100)
def floor(p, d, side, grit):
    t = clock(d)
    w = tau * hz(p) * t * (1 + 0.0025 * side) + 0.13 * sin(12 * t)
    return 0.53 * pad(p, d, side) + 0.43 * tan(
        sum(sin(w * n + 0.3 * side) * grit**n / n for n in range(1, 9))
    ) * fade(t, 0.17, 0.39)


def kit(rng):
    t = clock(0.47)
    k = (
        tan(1.6 * sin(tau * (49 * t + 2.8 * (1 - exp(-46 * t)))))
        * exp(-t * 9)
        * fade(t, 0.001)
    )
    noise = rng.normal(size=len(t))
    h = np.diff(noise, prepend=0)
    h = np.convolve(h, [0.2, 0.44, 0.57, 0.44, 0.2], mode="same")
    clap = 0.46 * sin(tau * (179 * t + 0.4 * (1 - exp(-t * 80)))) * exp(-31 * t) + 0.54 * (
        h + 0.46 * noise
    ) * (
        exp(-22 * t) + 0.51 * exp(-155 * abs(t - 0.014)) + 0.44 * exp(-147 * abs(t - 0.033))
    )
    return (
        k,
        np.convolve(clap, [0.23, 0.54, 0.23], mode="same") * fade(t, 0.001),
        h * exp(-58 * t),
        h * exp(-13 * t),
    )


def send(bus, x, start, gain, pan=0):
    """Mix a mono note into a stereo bus at an offset in seconds."""
    i = round(start * R)
    n = min(len(bus) - i, len(x))
    if n > 0:
        bus[i : i + n, 0] += x[:n] * (gain * np.sqrt(1 - pan))
        bus[i : i + n, 1] += x[:n] * (gain * np.sqrt(1 + pan))
