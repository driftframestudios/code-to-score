"""Who answers first? Each letter names one whole phrase.

>>> [(turn.left, turn.right) for turn in plan()[17:22]]
[('A', 'C'), (None, None), ('B', 'D'), ('C', 'B'), ('D', 'A')]
"""

from collections import deque
from dataclasses import dataclass
from enum import Enum, auto


class Action(Enum):
    ADD = auto()
    WAIT = auto()
    QUEUE = auto()
    STACK = auto()
    BOTH = auto()
    LOAD = auto()
    FINISH = auto()


@dataclass(frozen=True)
class Turn:
    """Snapshot after one operation. Each turn lasts one bar."""

    action: Action
    queue: tuple[str, ...]
    stack: tuple[str, ...]
    left: str | None = None
    right: str | None = None
    added: str | None = None


def perform():
    queue = deque()
    stack = []
    calls = ["A", "B", "C"]
    for call in calls:
        queue.append(call)
        stack.append(call)
        yield Turn(Action.ADD, tuple(queue), tuple(stack), added=call)
    yield Turn(Action.WAIT, tuple(queue), tuple(stack))

    # Let the listener hear each policy solo, including its first empty read.
    for _ in range(len(calls) + 1):
        a = queue.popleft() if queue else None
        yield Turn(Action.QUEUE, tuple(queue), tuple(stack), left=a)
    for _ in range(len(calls) + 1):
        b = stack.pop() if stack else None
        yield Turn(Action.STACK, tuple(queue), tuple(stack), right=b)

    calls[1] = "D"
    yield from duet(calls)
    yield from duet(["A", "B", "C"], arrival="D")
    yield Turn(Action.FINISH, (), ())
    yield Turn(Action.FINISH, (), ())


def duet(calls, arrival=None):
    queue = deque(calls)
    stack = list(calls)
    yield Turn(Action.LOAD, tuple(queue), tuple(stack))
    while queue and stack:
        a = queue.popleft()
        b = stack.pop()
        yield Turn(Action.BOTH, tuple(queue), tuple(stack), a, b)
        if arrival is not None:
            queue.append(arrival)
            stack.append(arrival)
            yield Turn(Action.ADD, tuple(queue), tuple(stack), added=arrival)
            arrival = None


def plan():
    return tuple(perform())
