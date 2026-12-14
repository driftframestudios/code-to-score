"""Keep a repeated figure, a quarter pulse and the bar line on one sample clock."""

from fractions import Fraction
from itertools import product
from math import lcm
from pathlib import Path

from .afterglow_voices import voice
from .arpeggio import CHORDS
from .export import RATE, encode, page, pcm, publish

# One tick is a twelfth of a quarter. These are attack distances in ticks.
GRIDS = {"cross": 16, "eighth": 6, "triplet": 4}
BARS = {"4/4": 48, "7/8": 42}
TEMPOS = (96, 120, 135)
GROUPS = (3, 4, 5, 7)
NOTES = CHORDS[0] + tuple(n + 12 for n in CHORDS[0][:3])


def coordinate(tick, bpm):
    return Fraction(tick * 60 * RATE, 12 * bpm)


def timing(grid="cross", group=3, meter="4/4", bpm=120):
    """Return the second attack and the first joint return in sample frames.

    >>> timing("cross")
    (32000, 96000)
    >>> timing("eighth")
    (12000, 288000)
    >>> timing("triplet")
    (8000, 96000)
    """
    step = GRIDS[grid]
    joint = lcm(step * group, 12, BARS[meter])
    return round(coordinate(step, bpm)), round(coordinate(joint, bpm))


def arrangement(grid, group, meter, bpm):
    step, width = GRIDS[grid], BARS[meter]
    period = lcm(step * group, 12, width)
    # Some musical returns fall between samples. Carry their fraction into
    # later bars until both the musical and the sample clock repeat exactly.
    horizon = period * coordinate(period, bpm).denominator
    bars = []
    for start in range(0, horizon, width):
        origin = round(coordinate(start, bpm))

        def at(tick, origin=origin):
            return round(coordinate(tick, bpm)) - origin

        pulses = [at(t) for t in range(start, start + width) if t % 12 == 0]
        notes = [
            (at(t), (t // step) % group)
            for t in range(start, start + width)
            if t % step == 0
        ]
        bars.append({"edges": [0, at(start + width)], "pulses": pulses, "notes": notes})
    return {
        "bars": bars,
        "returnBars": period // width,
        "returnFrame": timing(grid, group, meter, bpm)[1],
    }


def studio():
    bank = {"pulse": voice("rim", 36, 0.13), "bar": voice("kick", 36, 0.32)}
    for pitch in NOTES:
        for name, seconds in (("pluck", 0.12), ("pad", 0.72)):
            bank[f"{name}-{pitch}"] = voice(name, pitch, seconds)
    return {
        "bank": {key: encode(pcm(wave)) for key, wave in bank.items()},
        "rate": RATE,
        "drive": 1,
        "notes": NOTES,
        "charts": {
            ":".join(map(str, key)): arrangement(*key)
            for key in product(GRIDS, GROUPS, BARS, TEMPOS)
        },
    }


if __name__ == "__main__":
    target = Path("rehearsals/phase.html")
    publish(target, page("phase", studio()))
    print(target.resolve().as_uri())
