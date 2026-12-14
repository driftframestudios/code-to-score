"""When loops split. Numbers identify notes. Each bar has eight slots."""

from collections import deque
from dataclasses import dataclass

from lesson import STEPS_PER_BAR

THEME = (1, 2, 3, 4, 5, 6, 7, 8)


@dataclass(frozen=True)
class Step:
    elapsed: int
    wheel: tuple[int, ...]
    tape: tuple[int, ...]

    @property
    def slot(self):
        return self.elapsed % STEPS_PER_BAR

    @property
    def index(self):
        return self.elapsed % len(self.tape)

    @property
    def notes(self):
        return self.wheel[self.slot], self.tape[self.index]


def compare(bars, *, rotate=True, extend=True):
    """The same accent can hide two different sequences.

    >>> phrase = tuple(compare(2))
    >>> phrase[8].notes, phrase[9].notes
    ((8, 9), (1, 1))
    """
    wheel = deque(THEME)
    tape = list(THEME)
    if extend:
        tape.append(9)
    frozen_tape = tuple(tape)
    for bar in range(bars):
        if bar and rotate:
            wheel.rotate(1)
        row = tuple(wheel)
        for slot in range(STEPS_PER_BAR):
            yield Step(bar * STEPS_PER_BAR + slot, row, frozen_tape)


def plan():
    return (
        *compare(4, rotate=False, extend=False),
        *compare(4, extend=False),
        *compare(4, rotate=False),
        *compare(10),
        *compare(2, rotate=False, extend=False),
    )
