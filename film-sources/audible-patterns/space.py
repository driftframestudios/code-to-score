"""One space left. A producer offers C while A and B occupy both slots.

>>> [turn.play for turn in asyncio.run(take(Policy.WAIT))[-3:]]
['A', 'B', 'C']
"""

import asyncio
from collections import deque
from dataclasses import dataclass
from enum import Enum, auto


class Policy(Enum):
    WAIT = auto()
    REJECT = auto()
    EVICT = auto()


@dataclass(frozen=True)
class Turn:
    policy: Policy
    calls: str
    slots: tuple[str, ...]
    waiting: str | None = None
    dropped: str | None = None
    play: str | None = None


async def take(policy: Policy, calls: str = "ABC") -> tuple[Turn, ...]:
    """Capture a full buffer, the third offer and three consumer ticks."""
    first, second, third = calls
    if policy is Policy.EVICT:
        tape = deque([first, second], maxlen=2)
        full = Turn(policy, calls, tuple(tape))
        tape.append(third)
        turns = [full, Turn(policy, calls, tuple(tape), dropped=first)]
        for _ in calls:
            note = tape.popleft() if tape else None
            turns.append(Turn(policy, calls, tuple(tape), play=note))
        return tuple(turns)

    q = asyncio.Queue(maxsize=2)
    q.put_nowait(first)
    q.put_nowait(second)
    # Record successful changes for the camera using only the public queue API.
    slots = [first, second]
    turns = [Turn(policy, calls, tuple(slots))]
    pending = None
    if policy is Policy.WAIT:
        started = asyncio.Event()

        async def produce():
            started.set()
            await q.put(third)
            slots.append(third)

        pending = asyncio.create_task(produce())
        await started.wait()
        turns.append(Turn(policy, calls, tuple(slots), waiting=third))
    else:
        try:
            q.put_nowait(third)
        except asyncio.QueueFull:
            turns.append(Turn(policy, calls, tuple(slots), dropped=third))

    for _ in calls:
        note = q.get_nowait() if not q.empty() else None
        if note is not None:
            slots.pop(0)
        if pending is not None:
            await pending
            pending = None
        turns.append(Turn(policy, calls, tuple(slots), play=note))
    return tuple(turns)


async def plan():
    """Each turn occupies one bar. Preview the calls before the comparisons."""
    wait = await take(Policy.WAIT)
    intro = (
        Turn(Policy.WAIT, "ABC", ("A",), play="A"),
        Turn(Policy.WAIT, "ABC", ("A", "B"), play="B"),
        Turn(Policy.WAIT, "ABC", ("A", "B"), play="C"),
        wait[0],
    )
    return (
        *intro,
        *wait,
        *await take(Policy.REJECT),
        *await take(Policy.EVICT),
        *await take(Policy.EVICT, "BCA"),
    )
