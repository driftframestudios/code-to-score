"""Rotate a phrase until it matches, repeats or runs out of edits.

>>> [(s.notes, s.action) for s in revise("DFAE", 2, 3)]
[('DFAE', 'rotate'), ('AEDF', 'rotate'), ('DFAE', 'cycle')]
>>> rotate("DFAE", 1)
'FAED'
"""

from dataclasses import dataclass

START = "DFAE"
GOAL = "EDFA"


def rotate(notes, step):
    return notes[step:] + notes[:step]


def decide(notes, seen, left):
    if notes == GOAL:
        return "match"
    if notes in seen:
        return "cycle"
    if left == 0:
        return "limit"
    return "rotate"


@dataclass(frozen=True)
class Check:
    notes: str
    action: str
    left: int


def revise(notes: str, step: int, limit: int) -> tuple[Check, ...]:
    """One run fixes the goal and step, so the notes determine the next phrase."""
    if not 0 < step < len(notes) or limit < 0:
        raise ValueError("Move part of the phrase and allow zero or more edits.")
    seen = set()
    trace = []
    left = limit
    while True:
        action = decide(notes, seen, left)
        trace.append(Check(notes, action, left))
        if action != "rotate":
            return tuple(trace)
        seen.add(notes)
        notes = rotate(notes, step)
        left -= 1


@dataclass(frozen=True)
class Take:
    scene: str
    step: int
    path: tuple[Check, ...]

    @property
    def current(self):
        return self.path[-1]


def plan():
    """Hold each check for two bars. Replays use the recorded result."""
    cycle = revise(START, 2, 3)
    short = revise(START, 1, 2)
    full = revise(START, 1, 3)
    return (
        Take("opening", 2, cycle[:1]),
        Take("goal", 2, cycle[:1]),
        Take("slice", 2, cycle[:1]),
        Take("half", 2, cycle[:2]),
        Take("back", 2, cycle),
        Take("seen", 2, cycle),
        Take("stop", 2, cycle),
        Take("single", 1, short[:1]),
        Take("second", 1, short[:2]),
        Take("limit", 1, short),
        Take("reset", 1, full[:1]),
        Take("move", 1, full[:2]),
        Take("last", 1, full[:3]),
        Take("land", 1, full),
        Take("replay", 1, full),
        Take("finale", 1, full),
    )
