"""A simulated clock in milliseconds. Work starts after each hit.

>>> relative([25, 25])
[0, 650, 1300]
>>> fixed([25, 25])
[0, 625, 1250]
>>> fixed([25, 25, 800, 25])
[0, 625, 1250, 2050, 2500]
"""

from dataclasses import dataclass

BEAT = 625
BASS = tuple(i * BEAT for i in range(8))
LENGTH = len(BASS) * BEAT
USUAL = (25,) * 7
STALL = (25, 25, 800, 25, 25, 25, 25)


def relative(costs):
    hits = [0]
    for work in costs:
        ready = hits[-1] + work
        hits.append(ready + BEAT)
    return hits


def fixed(costs):
    hits = [0]
    for i, work in enumerate(costs, 1):
        ready = hits[-1] + work
        due = i * BEAT
        hits.append(max(ready, due))
    return hits


@dataclass(frozen=True)
class Scene:
    name: str
    hits: tuple[int, ...]


def plan():
    late = tuple(relative(USUAL))
    locked = tuple(fixed(USUAL))
    recovery = tuple(fixed(STALL))
    return (
        Scene("open", BASS),
        Scene("work", late),
        Scene("loop", late),
        Scene("early", late),
        Scene("gap", late),
        Scene("origin", locked),
        Scene("fixed", locked),
        Scene("wait", locked),
        Scene("before", late),
        Scene("after", locked),
        Scene("stall", recovery),
        Scene("four", recovery),
        Scene("five", recovery),
        Scene("compare", recovery),
        Scene("return", late),
        Scene("land", locked),
    )
