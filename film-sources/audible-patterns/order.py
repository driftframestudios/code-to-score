"""Compare two orders of the same edits. All times are integer milliseconds.

>>> delay(snap(460)), snap(delay(460))
(600, 500)
>>> snap(624), snap(625)
(500, 750)
"""

from collections.abc import Callable
from dataclasses import dataclass

GRID = 250
SOURCE = 460
LATER = 560


def snap(ms):
    half = GRID // 2
    return ((ms + half) // GRID) * GRID


def delay(ms):
    return ms + 100


def trace(ms, steps):
    times = [ms]
    for edit in steps:
        ms = edit(ms)
        times.append(ms)
    return tuple(times)


@dataclass(frozen=True)
class Scene:
    name: str
    source: int
    steps: tuple[Callable[[int], int], ...]

    @property
    def times(self):
        return trace(self.source, self.steps)

    @property
    def onset(self):
        return self.times[-1]


def plan():
    a = (snap, delay)
    b = (delay, snap)
    return (
        Scene("raw", SOURCE, ()),
        Scene("snap", SOURCE, (snap,)),
        Scene("delay", SOURCE, (delay,)),
        Scene("first", SOURCE, a),
        Scene("reverse", SOURCE, b),
        Scene("compare", SOURCE, b),
        Scene("pipeline", SOURCE, b),
        Scene("forward", SOURCE, a),
        Scene("back", SOURCE, b),
        Scene("edge", LATER, ()),
        Scene("half", LATER, (snap,)),
        Scene("second", LATER, a),
        Scene("cross", LATER, b),
        Scene("difference", LATER, b),
        Scene("return", SOURCE, a),
        Scene("finish", SOURCE, b),
    )
