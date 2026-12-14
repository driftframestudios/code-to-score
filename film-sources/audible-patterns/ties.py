"""Play equal beats by action name or by arrival in a single batch.

>>> play(by_name(EVENTS))
['dry', 'echo']
>>> play(by_arrival(EVENTS))
['echo', 'echo']
>>> play(by_arrival(REVERSED))
['dry', 'echo']
"""

from dataclasses import dataclass
from functools import cached_property
from heapq import heapify, heappop, heappush

Event = tuple[int, str]
EVENTS = ((3, "switch"), (3, "hit"), (7, "hit"))
REVERSED = (EVENTS[1], EVENTS[0], EVENTS[2])
LATER_FIRST = (EVENTS[2], EVENTS[0], EVENTS[1])


def by_name(events):
    q = list(events)
    heapify(q)
    while q:
        yield heappop(q)


def by_arrival(events):
    q = []
    for i, (b, a) in enumerate(events):
        heappush(q, (b, i, a))
    while q:
        b, _, a = heappop(q)
        yield b, a


def play(order):
    sound = "dry"
    heard = []
    for beat, action in order:
        if action == "switch":
            sound = "echo"
        elif action == "hit":
            heard.append(sound)
    return heard


@dataclass(frozen=True)
class Take:
    events: tuple[Event, ...]
    numbered: bool

    @cached_property
    def order(self):
        pop = by_arrival if self.numbered else by_name
        return tuple(pop(self.events))

    @cached_property
    def hits(self):
        beats = (b for b, action in self.order if action == "hit")
        return tuple(zip(beats, play(self.order), strict=True))


NAME = Take(EVENTS, False)
ARRIVAL = Take(EVENTS, True)
REVERSE = Take(REVERSED, True)
LATER = Take(LATER_FIRST, True)
