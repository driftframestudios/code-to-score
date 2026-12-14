"""Hear the order in which three producers reach a two-slot instrument."""

import argparse
import asyncio
from collections import deque
from dataclasses import asdict, dataclass
from heapq import heappop, heappush
from inspect import getsource
from pathlib import Path

from .reference.lesson import RATE, STEP_SAMPLES

BEAT = 2 * STEP_SAMPLES
PITCH = {"F♯": 66, "A♯": 70, "C♯": 73}
LOW, MID, HIGH = PITCH


@dataclass(frozen=True)
class Beat:
    slots: tuple[str, ...]
    action: str
    note: str = ""
    future: tuple[str, ...] = ()
    focus: str = ""


async def offer(slots, room, note, drop=False):
    if drop and room.locked():
        return False
    await room.acquire()
    slots.append(note)
    return True


def play(slots, room, newest=False):
    """An empty beat is a rest. Only a played note frees a slot.

    >>> slots, room = deque([LOW, MID]), asyncio.Semaphore(0)
    >>> play(slots, room, newest=True), play(slots, room), play(slots, room)
    ('A♯', 'F♯', '')
    >>> slots.append(HIGH)
    >>> play(slots, room)
    'C♯'
    """
    if not slots:
        return ""
    note = slots.pop() if newest else slots.popleft()
    room.release()
    return note


async def cancel(pending):
    pending.cancel()
    await asyncio.wait({pending})


async def bounded(policy):
    """Rehearse against an explicit release. The producer runs until it blocks."""
    slots = deque()
    room = asyncio.BoundedSemaphore(2)
    offered = asyncio.Event()

    async def third():
        offered.set()
        return await offer(slots, room, HIGH, drop=policy == "drop")

    frames = []
    for note in (LOW, MID):
        await offer(slots, room, note)
        frames.append(Beat(tuple(slots), f"{note} takes a slot.", focus="slots.append"))

    async with asyncio.TaskGroup() as group:
        pending = group.create_task(third())
        await offered.wait()
        state = Beat(tuple(slots), "C♯ waiting", focus="await room.acquire")
        if pending.done():
            state = Beat(tuple(slots), "C♯ dropped", focus="return False")
        frames.append(state)
        if policy == "cancel":
            await cancel(pending)
            state = Beat(tuple(slots), "C♯ cancelled", focus="pending.cancel()")
        frames.append(state)
        newest = policy == "stack"
        first = play(slots, room, newest)
        admitted = not pending.cancelled() and await pending
        frames.append(
            Beat(
                tuple(slots), "C♯ admitted" if admitted else "", first, focus="room.release"
            )
        )
        for _ in range(2):
            note = play(slots, room, newest)
            frames.append(
                Beat(tuple(slots), "", note, focus="slots.pop" if note else "if not slots")
            )

    # Reuse the same two slots after the rest, including on the cancelled path.
    await offer(slots, room, LOW)
    note = play(slots, room)
    frames.append(Beat(tuple(slots), "Fresh call", note, focus="room.release"))
    return tuple(frames)


def release(future, ready, beat, priority):
    while future and future[0][0] <= beat:
        due, serial, rank, note = heappop(future)
        key = rank if priority else due
        heappush(ready, (key, serial, note))
    return heappop(ready)[2] if ready else ""


def delayed(priority):
    """Due beat gates admission. Smaller ranks win only after admission.

    >>> [b.note for b in delayed(True) if b.note]
    ['F♯', 'C♯', 'A♯', 'F♯']
    """
    future, ready, frames = [], [], []
    jobs = {1: (5, 2, LOW), 2: (5, 2, MID), 3: (6, 1, HIGH), 8: (8, 2, LOW)}
    for beat in range(1, 9):
        if beat in jobs:
            due, rank, pitch = jobs[beat]
            heappush(future, (due, beat, rank, pitch))
        note = release(future, ready, beat, priority)
        waiting = tuple(f"{pitch} · {due}" for due, _, _, pitch in sorted(future))
        slots = tuple(pitch for _, _, pitch in sorted(ready))
        focus = "return heappop" if note else "while future"
        frames.append(Beat(slots, "", note, waiting, focus))
    return tuple(frames)


TAKES = {
    "wait": ("Wait", "C♯ enters as soon as the first note leaves."),
    "drop": (
        "Drop newest",
        "A full queue rejects C♯ immediately. Hear the rest on beat 7.",
    ),
    "stack": ("Latest first", "Take the newest note each time. F♯ waits until the end."),
    "cancel": ("Cancel", "Cancel the waiting C♯ on beat 4. The next call still plays."),
    "due": ("Due time", "F♯ and A♯ share beat 5. Their arrival order breaks the tie."),
    "rank": ("Priority", "C♯ has rank 1. It passes A♯, rank 2, when beat 6 arrives."),
}


async def study():
    result = {}
    for policy, (label, caption) in TAKES.items():
        timed = policy in ("due", "rank")
        beats = delayed(policy == "rank") if timed else await bounded(policy)
        result[policy] = {
            "label": label,
            "caption": caption,
            "timed": timed,
            "beats": [asdict(beat) for beat in beats],
        }
    return result


def main():
    from .export import encode, page, publish, wav
    from .queue_music import mix

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-o", "--output", type=Path, default=Path("rehearsals/one-space-left.html")
    )
    parser.add_argument("--plain", action="store_true", help="isolate the notes and drums")
    args = parser.parse_args()
    target = args.output
    if target.suffix.lower() not in (".html", ".wav"):
        parser.error("Choose .html or .wav for the output.")
    try:
        takes = asyncio.run(study())
        content = wav(mix(takes, PITCH, args.plain))
        if target.suffix.lower() == ".html":
            content = page(
                "queue",
                {
                    "takes": takes,
                    "step": BEAT / RATE,
                    "audio": encode(content),
                    "bounded": getsource(offer) + "\n" + getsource(play),
                    "cancel": getsource(cancel),
                    "delayed": getsource(release),
                },
            )
        publish(target, content)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Could not save {target}. {exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Export interrupted. Check the destination before retrying.\n")
    print(target.resolve().as_uri())


if __name__ == "__main__":
    main()
