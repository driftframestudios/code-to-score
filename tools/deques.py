"""Feed the two Python players' schedules to the optional Java comparison."""

import asyncio

from score import queue_study as queue
from score.reference.lesson import STEP_SAMPLES, STEPS_PER_BAR, THEME, plan, rebind, remove


def row(name, clock, arrivals, events):
    values = " ".join(
        f"{sample}:{pitch if pitch is not None else '-'}" for sample, pitch in events
    )
    return f"{name} {clock} {' '.join(map(str, arrivals))} | {values}"


async def fixture():
    """Report sample offsets relative to the beginning of each take."""
    cues = plan()
    for action in (rebind, remove):
        events = [
            (cue.local * STEP_SAMPLES, cue.pitch)
            for cue in cues
            if cue.scene.action is action and cue.local <= STEPS_PER_BAR
        ]
        print(row(action.__name__, STEP_SAMPLES, THEME, events))

    arrivals = tuple(queue.PITCH[n] for n in (queue.LOW, queue.MID, queue.HIGH))
    for policy in ("wait", "stack", "drop"):
        beats = await queue.bounded(policy)
        events = [
            (i * queue.BEAT, queue.PITCH.get(beat.note))
            for i, beat in enumerate(beats)
            if i >= 4
        ]
        print(row(policy, queue.BEAT, arrivals, events))


if __name__ == "__main__":
    asyncio.run(fixture())
