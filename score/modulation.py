"""Play a queue through a pad and compare it with a melody on its own clock."""

from dataclasses import asdict, dataclass
from inspect import getsource
from math import sqrt
from pathlib import Path
from random import Random

import numpy as np

from .afterglow_voices import HARMONICS, pluck
from .band import kit
from .export import encode, page, pcm, publish
from .reference.instruments import bass, glass
from .reference.lesson import RATE
from .soundscapes import voice

# Two bars of F-sharp major seventh and D-sharp minor ninth.
CHORDS = ((54, 58, 61, 65), (51, 54, 61, 65))
LINE = (((1, 73), (2, 70), (5, 68), (6, 66)), ((0, 70), (2, 66), (3, 65), (6, 61)))
PALETTES = {
    "Halo": "finger",
    "Velvet": "velvet",
    "Afterglow": "pluck",
    "Glass": "glass",
    "Dub": "dub",
    "Acid": "acid",
    "Plain": "plain",
}
GROOVES = {"Straight": (8, 0), "Swing": (8, 75), "Seven": (7, 0)}
TRANSITIONS = ("Steady", "Stop", "Echo", "Roll", "Half-time")
SEEDS = (418, 611, 937)


def cutoff(depth):
    """Four arrivals open the filter two octaves. A fifth needs a free slot.

    >>> cutoff(2), cutoff(4)
    (800, 1600)
    """
    if type(depth) is not int or not 0 <= depth <= 4:
        raise ValueError("Use a queue depth from zero to four.")
    return round(400 * 2 ** (depth / 2))


def controls(depth):
    """Read the same queue as six bounded musical parameters."""
    return {
        "Cutoff": cutoff(depth),
        "Pitch": -12 + 3 * depth,
        "Width": 14 + 9 * depth,
        "Delay": 25 * depth,
        "Gain": -16 + 4 * depth,
        "Send": 15 * depth,
    }


def mapped(values, depth, amount, reverse):
    """Blend between the unpatched middle point and the selected value."""
    if not 0 <= amount <= 100:
        raise ValueError("Use a mapping amount between zero and 100.")
    target = values[4 - depth if reverse else depth]
    centre = values[2]
    return centre + (target - centre) * amount / 100


@dataclass(frozen=True)
class Strike:
    ms: float
    key: str
    level: float
    pan: float = 0


def answer(groove):
    """Move the second eighth in each pair. Keep the downbeats anchored."""
    slots, delay = GROOVES[groove]
    return [
        Strike(
            (bar * slots + step) * 250 + (step % 2) * delay,
            str(pitch),
            0.165,
            (-1) ** index * 0.26,
        )
        for bar, notes in enumerate(LINE)
        for index, (step, pitch) in enumerate(notes)
    ]


def section(groove, change, seed):
    """Write the drums and bass separately from the lead. Rolls occupy the final beat."""
    slots, delay = GROOVES[groove]
    rng = Random(seed)
    end = slots * 500
    for bar, root in enumerate(("low", "lower")):
        start = bar * slots * 250
        for i in range(slots):
            t = start + 250 * i + (i % 2) * delay
            level = rng.uniform(0.032, 0.071)
            if slots == 7 and i in (0, 2, 4):
                level *= 1.6
            if change in ("Stop", "Roll") and t >= end - 500:
                continue
            yield Strike(t, "hat", level, 0.44 * (-1) ** i)
            if i in (0, 3, 4):
                yield Strike(t, "kick", 0.32 if i == 0 else 0.18)
            if i in ((4,) if change == "Half-time" else (2, 6)):
                yield Strike(t, "snare", 0.19)
            if i in (0, 3):
                yield Strike(t, root, 0.18, -0.08)
    if change == "Roll":
        for index in range(8):
            yield Strike(
                end - 500 + index * 62.5,
                "snare",
                0.043 + index * 0.015,
                (-1) ** index * 0.32,
            )
    elif change == "Echo":
        for i, level in enumerate((0.18, 0.12, 0.08, 0.05)):
            yield Strike(end - 250 + 187.5 * i, "rim", level, 0.56 * (-1) ** i)


def sample(wave, level=0.19):
    """Use the same short-window RMS target for the lead, with a peak ceiling."""
    window = wave[: RATE // 3]
    factor = min(level / sqrt(np.mean(window**2)), 0.94 / np.max(np.abs(wave)))
    return encode(pcm(wave * factor))


def performance():
    pitched = {}
    for name, instrument in PALETTES.items():
        bank = {}
        for pitch in sorted({p for notes in LINE for _, p in notes}):
            match instrument:
                case "pluck":
                    wave = pluck(pitch, 0.92, HARMONICS)
                case "glass":
                    wave = glass(pitch, False)
                case _:
                    wave = voice(instrument, pitch)
            bank[str(pitch)] = sample(wave)
        pitched[name] = bank
    groove = {**kit(), "low": bass(42, 0.67), "lower": bass(39, 0.67)}
    drums = {k: encode(pcm(0.95 * w / np.max(np.abs(w)))) for k, w in groove.items()}
    paths = {}
    for name in controls(0):
        values = [controls(i)[name] for i in range(5)]
        paths[name] = [
            [
                [mapped(values, i, amount, reverse) for i in range(5)]
                for amount in range(0, 101, 5)
            ]
            for reverse in (False, True)
        ]
    return {
        "rate": RATE,
        "chords": CHORDS,
        "voices": pitched,
        "bank": drums,
        "paths": paths,
        "code": {f.__name__: getsource(f) for f in (cutoff, controls, mapped)},
        "changes": TRANSITIONS,
        "seeds": SEEDS,
        "grooves": {
            name: {
                "slots": slots,
                "lead": [asdict(n) for n in answer(name)],
                "parts": {
                    change: {
                        seed: [asdict(n) for n in section(name, change, seed)]
                        for seed in SEEDS
                    }
                    for change in TRANSITIONS
                },
            }
            for name, (slots, _) in GROOVES.items()
        },
    }


if __name__ == "__main__":
    target = Path("rehearsals/modulation.html")
    publish(target, page("modulation", performance()))
    print(target.resolve().as_uri())
