"""Compare the same total delay across four beats.

>>> mean(steady), mean(spike), mean(split)
(60, 60, 60)
>>> peaks(spike), peaks(moved), peaks(split)
([3], [2], [2, 4])
"""

from dataclasses import dataclass
from statistics import mean

BEAT_MS = 625  # 96 quarter notes per minute.
BAR_MS = BEAT_MS * 4
SCENE_MS = BAR_MS * 2
Timing = tuple[int, int, int, int]
aligned = (0, 0, 0, 0)
steady = (60, 60, 60, 60)
spike = (0, 0, 240, 0)
moved = spike[1:] + spike[:1]
split = (0, 120, 0, 120)


def peaks(delays):
    high = max(delays)
    found = []
    for beat, ms in enumerate(delays, 1):
        if ms == high:
            found.append(beat)
    return found


def starts(delays: Timing) -> Timing:
    """Return the four actual start times in milliseconds from the bar line."""
    if len(delays) != 4 or any(not 0 <= ms < BEAT_MS for ms in delays):
        raise ValueError("Give each of the four notes a delay within its beat.")
    return tuple(i * BEAT_MS + ms for i, ms in enumerate(delays))


@dataclass(frozen=True)
class Scene:
    name: str
    delays: Timing

    @property
    def average(self):
        return mean(self.delays)


def plan():
    return (
        Scene("pulse", aligned),
        Scene("steady", steady),
        Scene("spike", spike),
        Scene("mean", steady),
        Scene("max", spike),
        Scene("locate", spike),
        Scene("move", moved),
        Scene("split", split),
        Scene("first", split),
        Scene("both", split),
        Scene("even", steady),
        Scene("third", spike),
        Scene("second", moved),
        Scene("pair", split),
    )
