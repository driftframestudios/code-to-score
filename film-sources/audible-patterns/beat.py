"""One beat buys one note. All requests arrive before the first beat."""

from collections import deque
from dataclasses import dataclass

DUO = {"Keys": "DBAGAD", "Horn": "ED"}
TRIO = {"Keys": "DABD", "Horn": "ED", "Bell": "BA"}


def shared(parts):
    line = deque()
    for name, notes in parts.items():
        for note in notes:
            line.append((name, note))
    return line


def prepare(parts):
    queues = {}
    for name, notes in parts.items():
        if notes:
            queues[name] = deque(notes)
    ready = deque(queues)
    return queues, ready


def turn(queues, ready):
    name = ready.popleft()
    note = queues[name].popleft()
    if queues[name]:
        ready.append(name)
    return name, note


@dataclass(frozen=True)
class Strike:
    player: str
    note: str
    ready: tuple[str, ...] = ()


def fifo(parts):
    line = shared(parts)
    while line:
        name, note = line.popleft()
        yield Strike(name, note)


def rotate(parts):
    """Keep the order within each part as the musicians trade beats.

    >>> [(s.player, s.note) for s in rotate({"Keys": "DB", "Horn": "E"})]
    [('Keys', 'D'), ('Horn', 'E'), ('Keys', 'B')]
    """
    queues, ready = prepare(parts)
    while ready:
        name, note = turn(queues, ready)
        yield Strike(name, note, tuple(ready))


@dataclass(frozen=True)
class Take:
    scene: str
    strikes: tuple[Strike, ...] = ()


def plan():
    """Each take lasts eight beats. Empty takes leave space for a prediction."""
    line = tuple(fifo(DUO))
    pair = tuple(rotate(DUO))
    trio = tuple(rotate(TRIO))
    return (
        Take("keys", tuple(fifo({"Keys": DUO["Keys"]}))),
        Take("horn", tuple(fifo({"Horn": DUO["Horn"]}))),
        Take("load"),
        Take("fifo", line),
        Take("wait", line),
        Take("separate"),
        Take("predict"),
        Take("rotate", pair),
        Take("empty", pair),
        Take("cost", pair),
        Take("before", line),
        Take("after", pair),
        Take("bell"),
        Take("three", trio),
        Take("finish", trio),
        Take("close", trio),
    )
