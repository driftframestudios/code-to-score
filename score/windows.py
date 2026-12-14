"""Slide a four-note phrase across the tape from Where did the ending go?"""

from pathlib import Path

import numpy as np

from .afterglow_voices import voice
from .band import event, kit
from .export import encode, page, pcm, publish
from .reference.instruments import string
from .reference.lesson import RATE, STEP_SAMPLES

TAPE = "GBEDBAGBDEGA"
STRIDES = range(1, 5)
PITCH = {"G": 67, "A": 69, "B": 71, "D": 74, "E": 76}


def windows(tape: str, stride: int) -> dict[int, str]:
    """Keep the offset even when a phrase repeats.

    >>> windows(TAPE, 4)
    {0: 'GBED', 4: 'BAGB', 8: 'DEGA'}
    >>> [i for i, clip in windows(TAPE, 2).items() if clip == "GBDE"]
    [6]
    >>> windows("GBDEGBDE", 4)
    {0: 'GBDE', 4: 'GBDE'}
    """
    if type(stride) is not int or stride not in STRIDES:
        raise ValueError("Move by one to four notes.")
    return {i: tape[i : i + 4] for i in range(0, len(tape) - 3, stride)}


def fewer_windows(
    tape: str, query: str, *, start: int, stride: int
) -> tuple[int, int] | None:
    """Return (matching start, smaller search's stride) or decline.

    Prefer the selected occurrence. Otherwise find the first exact phrase.

    >>> fewer_windows(TAPE, "GBDE", start=0, stride=2)
    (6, 3)
    >>> fewer_windows(TAPE, "GBDE", start=0, stride=4) is None
    True
    """
    if (
        not isinstance(tape, str)
        or type(start) is not int
        or not 0 <= start <= len(tape) - 4
    ):
        raise ValueError("Start where four notes fit on the tape.")
    if (
        not isinstance(query, str)
        or len(query) != 4
        or any(note not in "ABCDEFG" for note in query)
    ):
        raise ValueError("Choose four notes from A to G.")
    if type(stride) is not int or stride not in STRIDES:
        raise ValueError("Move by one to four notes.")
    target = start if tape.startswith(query, start) else tape.find(query)
    if target == -1:
        return None
    step = _smaller_stride(len(tape), target, stride)
    return (target, step) if step is not None else None


def _smaller_stride(length: int, target: int, stride: int) -> int | None:
    """Compare range lengths without copying any slices of the tape."""
    starts = range(length - 3)
    eligible = (step for step in STRIDES if target in starts[::step])
    best = min(eligible, key=lambda step: len(starts[::step]))
    return best if len(starts[::best]) < len(starts[::stride]) else None


def studio():
    """Keep the C major ninth backing and the attacks fixed across searches."""
    drums = kit()
    bank = {name: drums[name] for name in ("kick", "brush", "snare")}
    rhythm = [event(i, "kick", level) for i, level in ((0, 0.32), (3.5, 0.18), (4, 0.21))]
    rhythm += [event(i, "snare", 0.13, -0.18) for i in (2, 6)]
    rhythm += [event(i, "brush", 0.05, 0.5) for i in (1, 3, 5, 7)]
    bed = []
    for i, note in enumerate((52, 55, 59, 62)):
        bank[f"pad{i}"] = voice("pad", note, 2)
        bed.append(event(0, f"pad{i}", 0.052, 0.4 * i - 0.6))
        bank[f"key{i}"] = voice("muted", note, 0.32)
        bed.append(event(2 * i + 0.5, f"key{i}", 0.08, -0.54))
    for i, note in enumerate((36, 36, 43, 36)):
        key = f"bass{note}"
        bank[key] = voice("bass", note, 0.39)
        bed.append(event(i * 2, key, 0.17))
    beat = 2 * STEP_SAMPLES
    for name, note in PITCH.items():
        # Release each pick inside its beat so a fresh comparison starts cleanly.
        pick = string(note, False)[:beat].copy()
        pick[-2400:] *= np.linspace(1, 0, 2400)
        bank[name] = pick + 0.42 * voice("pluck", note, beat / RATE)
    bar = {"edges": [i * beat for i in range(5)], "drums": rhythm, "bed": bed}
    return {
        "rate": RATE,
        "drive": 1.12,
        "bars": [bar],
        "bank": {k: encode(pcm(w / np.max(np.abs(w)))) for k, w in bank.items()},
        "tape": TAPE,
        "windows": {step: windows(TAPE, step) for step in STRIDES},
        "shorter": {
            i: {step: _smaller_stride(len(TAPE), i, step) for step in STRIDES}
            for i in range(len(TAPE) - 3)
        },
        "hits": {
            start: [event(i * 2, name, 0.32, 0.12) for i, name in enumerate(clip)]
            for start, clip in windows(TAPE, 1).items()
        },
    }


if __name__ == "__main__":
    target = Path("rehearsals/windows.html")
    publish(target, page("windows", studio()))
    print(target.resolve().as_uri())
