"""A part name and a beat number are two different places to merge.

>>> left, right = {5: 72}, {5: 79}
>>> (left | right)[5], (right | left)[5]
(79, 72)
>>> duet(left, right)[5]
(72, 79)
"""

from dataclasses import dataclass

BEAT = 500
BEATS = range(1, 8)
BAR = BEAT * len(BEATS)
SCENE = 2 * BAR
Voice = tuple[tuple[int, ...], ...]


def duet(left, right):
    notes = {k: (n,) for k, n in (right | left).items()}
    for k in left.keys() & right.keys():
        notes[k] = (left[k], right[k])
    return notes


@dataclass(frozen=True)
class Scene:
    name: str
    left: Voice
    right: Voice
    mix: Voice
    keys: tuple[int, ...]


def slots(notes):
    """Look up the beats in time order, even when keys arrived out of order."""
    return tuple((notes[k],) if k in notes else () for k in BEATS)


def plan():
    a = {"lead": {2: 69, 5: 72}}
    yield Scene(
        "first", slots(a["lead"]), slots({}), slots(a["lead"]), tuple(a["lead"])
    )
    b = {"lead": {4: 76, 7: 74}}
    left, right = a["lead"], b["lead"]

    def record(name, lead):
        return Scene(name, slots(left), slots(right), slots(lead), tuple(lead))

    yield record("answer", right)
    mix = a.copy()
    yield record("copy", mix["lead"])
    mix.update(b)
    yield record("replace", mix["lead"])
    yield record("missing", mix["lead"])
    lead = left | right
    yield record("merge", lead)
    yield record("time", lead)

    right[5] = 79
    yield record("conflict", lead)
    yield record("right", left | right)
    yield record("left", right | left)
    voices = duet(left, right)
    chord = tuple(voices.get(k, ()) for k in BEATS)
    yield Scene("stack", slots(left), slots(right), chord, tuple(voices))
    yield Scene("finish", slots(left), slots(right), chord, tuple(voices))
