"""Rehearse release order, synchronization and command recovery in four bars."""

from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from heapq import heapify, heappop
from inspect import getsource
from itertools import product
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .afterglow_voices import voice
from .band import backing, event, kit, percussion
from .export import encode, page, pcm, publish
from .reference.lesson import RATE, STEP_SAMPLES


class Job(NamedTuple):
    arrival: int
    due: int
    producer: str
    hook: str


# Both producers finish before dispatch. The beat-four arrival takes a slot first.
HOOKS = (
    Job(1, 8, "Guitar", "A"),
    Job(2, 12, "Guitar", "B"),
    Job(3, 4, "Keys", "C"),
    Job(4, 6, "Keys", "D"),
)
RULES = ("FIFO", "Stack", "Due-time heap", "Delayed queue", "Round robin")
WORKER = {"On time": 4, "Hold until beat 10": 10, "Stalled": None}
ROUTES = ("Fan-out", "Competing", "Barrier")
LAG = {"On time": 0, "Two beats late": 2, "Stalled": None}


class Entry(NamedTuple):
    hook: str
    part: str
    arrival: int
    target: int
    eligible: int | None
    release: int | None
    sound: int | None
    state: str


def order(jobs, rule):
    """Return the four-beat burst in service order. Admission precedes release on a tie.

    >>> [job.hook for job in order(HOOKS, "Round robin")]
    ['A', 'C', 'B', 'D']
    """
    if rule == "Stack":
        return reversed(jobs)
    if rule == "Round robin":
        lanes = {}
        for job in jobs:
            lanes.setdefault(job.producer, deque()).append(job)
        return rotate(lanes)
    if rule in ("Due-time heap", "Delayed queue"):
        return by_due(jobs)
    if rule == "FIFO":
        return iter(jobs)
    raise ValueError("Choose a release rule.")


def rotate(lanes):
    while any(lanes.values()):
        for lane in lanes.values():
            if lane:
                yield lane.popleft()


def by_due(jobs):
    heap = [(job.due, job.arrival, job) for job in jobs]
    heapify(heap)
    while heap:
        yield heappop(heap)[2]


def service(rule, worker, capacity):
    if capacity not in (2, 4):
        raise ValueError("Choose two or four slots.")
    start = WORKER[worker]
    slots = iter(range(start, 16, 2)) if start else iter(())
    ready, release = {}, {}
    for arrival, due, _, hook in order(HOOKS[:capacity], rule):
        ready[hook] = due if rule == "Delayed queue" else arrival
        release[hook] = next((t for t in slots if t >= ready[hook]), None)
    return ready, release


def queue(rule, worker, capacity):
    ready, release = service(rule, worker, capacity)
    rows = []
    for arrival, due, producer, hook in HOOKS:
        at = release.get(hook)
        outcome = "Waiting" if hook in ready else "Full"
        rows.append(
            Entry(
                hook,
                producer,
                arrival,
                due,
                ready.get(hook),
                at,
                at + 1 if at else None,
                "Plays" if at else outcome,
            )
        )
    return rows


def rendezvous(route, lag, limit):
    """Dispatch on beats 4 and 10. A worker needs one beat plus its lag."""
    if route not in ROUTES or lag not in LAG.values() or limit not in (1, 3):
        raise ValueError("Use a listed route, lag and deadline.")
    for turn, sent in enumerate((4, 10)):
        finish = [sent + 1, None if lag is None else sent + 1 + lag]
        if route == "Competing":
            chosen = turn if lag is not None else 0
            finish[1 - chosen] = None
        if route == "Barrier":
            joined = max(finish) if None not in finish else None
            finish = [joined, joined]
        for name, at in zip(("Guitar", "Keys"), finish):
            assigned = route != "Competing" or at is not None
            sound = at if at and at <= sent + limit else None
            result = "Plays" if sound else ("Deadline" if assigned else "Idle")
            yield Entry(
                "AC"[turn],
                name,
                sent - 2,
                sent + limit,
                sent - 1,
                sent if assigned else None,
                sound,
                result,
            )


@dataclass(frozen=True)
class Edit:
    command: str
    base: int
    sound: str


class Desk:
    """One simulated session. Keep command identity separate from rendered sound."""

    def __init__(self):
        self.version = 1
        self.pending: Edit | None = None
        self.receipts = {}
        self.cache = {}
        self.fill = None
        self.pickup = False

    def send(self, edit):
        if edit.command in self.receipts:
            original, revision = self.receipts[edit.command]
            if edit != original:
                raise ValueError("Use a fresh ID for a different edit.")
            return f"Receipt replay · r{revision}"
        if edit == self.pending:
            return "Joined the pending edit"
        if self.pending:
            raise ValueError("Finish or cancel the pending edit.")
        self.pending = edit
        return "Queued"

    def cancel(self, edit):
        if self.pending == edit:
            self.pending = None

    def finish(self, edit):
        if self.pending != edit:
            return "Turn closed"
        self.pending = None
        if edit.base != self.version:
            return "Stale base"
        self.fill = edit.sound
        self.version += 1
        self.receipts[edit.command] = edit, self.version
        return "Applied"

    def preview(self, sound):
        key = (self.version, sound)
        if key in self.cache:
            return self.cache[key], "Cache hit"
        self.cache[key] = roll(sound)
        return self.cache[key], "Rendered"


def roll(sound):
    return [
        event(slot, sound, level, pan)
        for slot, level, pan in ((4.5, 0.14, -0.3), (5, 0.24, 0.08), (5.65, 0.16, 0.4))
    ]


def recover():
    """Export a small graph of repeatable paths through one edit."""
    desk = Desk()
    edit = Edit("S1", 1, "snare")
    scenes = {}

    def keep(key, owner, status, hint, actions, fn, preview=None):
        sound = preview or owner.fill
        strokes, render = owner.preview(sound) if sound else ([], "Original")
        scenes[key] = {
            "version": owner.version,
            "pickup": owner.pickup,
            "status": status,
            "hint": hint,
            "actions": actions,
            "code": getsource(fn),
            "sound": sound,
            "strokes": strokes,
            "render": render,
        }

    keep(
        "send",
        desk,
        desk.send(edit),
        "S1 asks for a snare roll on score revision r1. Retry while it waits, or let it finish and lose the confirmation (the receipt).",
        {
            "Retry S1": "join",
            "Lose receipt": "lost",
            "Cancel S1": "cancel",
            "Edit bass first": "late",
        },
        Desk.send,
    )
    keep(
        "join",
        desk,
        desk.send(edit),
        "Both callers wait for one edit. Finish it, then retry after the response goes missing.",
        {"Lose receipt": "lost", "Cancel S1": "cancel"},
        Desk.send,
    )
    cancelled = deepcopy(desk)
    cancelled.cancel(edit)
    keep(
        "cancel",
        cancelled,
        "S1 cancelled",
        "The original groove keeps playing. The pending edit leaves the queue.",
        {"Start over": "send"},
        Desk.cancel,
    )
    late = deepcopy(desk)
    late.version += 1
    late.pickup = True
    keep(
        "late",
        late,
        late.finish(edit),
        "A bass edit moved the score to r2. Listen for the extra low pickup. Review it before adding the roll.",
        {"Apply as S2 on r2": "new", "Keep bass only": "bass"},
        Desk.finish,
    )
    keep(
        "bass",
        late,
        "Kept r2",
        "Only the bass changed. Try the proposed roll when ready.",
        {"Apply as S2 on r2": "new"},
        Desk.finish,
    )
    rebased = Edit("S2", late.version, "snare")
    late.send(rebased)
    keep(
        "new",
        late,
        late.finish(rebased),
        "S2 keeps the pickup and adds one snare roll.",
        {"Start over": "send"},
        Desk.finish,
    )
    desk.finish(edit)
    keep(
        "lost",
        desk,
        "S1 applied · receipt lost",
        "Listen for the roll. Retry the original command ID and base revision.",
        {"Retry S1": "replay"},
        Desk.finish,
    )
    keep(
        "replay",
        desk,
        desk.send(edit),
        "S1 returns its stored receipt. The roll plays once per bar. Try another sound as a preview.",
        {"Preview rim": "rim"},
        Desk.send,
    )
    keep(
        "rim",
        desk,
        "Preview · rim",
        "Changing the instrument changes the cache key. S1 still owns the snare edit.",
        {"Preview snare": "back"},
        Desk.preview,
        "rim",
    )
    keep(
        "back",
        desk,
        "Preview · snare",
        "The snare rendering for r2 is already in the cache.",
        {"Start over": "send"},
        Desk.preview,
        "snare",
    )
    return scenes


def studio():
    bank = kit()
    bars = []
    chords = (
        (37, (52, 56, 59, 63)),
        (33, (49, 52, 56, 59)),
        (40, (51, 56, 59, 66)),
        (35, (49, 52, 54, 59)),
    )
    for i, (root, chord) in enumerate(chords):
        bars.append(
            {
                "name": ("C♯m9", "Amaj9", "Emaj9", "Bsus4")[i],
                "edges": [j * STEP_SAMPLES for j in range(9)],
                "drums": list(percussion(49 + i)),
                "bed": list(backing(49 + i, root, chord, (), bank)),
            }
        )
    hooks = {}
    for part, color, pan in (("Guitar", "open", -0.46), ("Keys", "pluck", 0.48)):
        for name, notes in zip(
            "ABCD+",
            ((64, 68, 71), (73, 71, 68), (76, 71, 73), (68, 66, 64), (71, 68, 64)),
            strict=True,
        ):
            line = []
            for i, pitch in enumerate(notes):
                note = pitch if part == "Keys" else pitch - 12
                key = f"{color}-{note}"
                bank[key] = voice(color, note, 0.49)
                slot = (0, 1.1, 2.5)[i]
                line += [
                    event(slot, key, (0.25, 0.19, 0.21)[i], pan),
                    event(slot + 0.75, key, 0.044, -pan),
                ]
            hooks[part + name] = line
    for part in ("Guitar+", "Keys+"):
        bars[0]["bed"].extend(hooks.pop(part))
    bank["pickup"] = voice("bass", 47, 0.2)
    return {
        "rate": RATE,
        "drive": 1.11,
        "bars": bars,
        "bank": {k: encode(pcm(v / np.max(np.abs(v)))) for k, v in bank.items()},
        "hooks": hooks,
        "pickup": event(7, "pickup", 0.245),
        "queue": {
            "|".join((r, w, str(c))): queue(r, w, c)
            for r, w, c in product(RULES, WORKER, (4, 2))
        },
        "join": {
            "|".join((r, l, str(d))): list(rendezvous(r, LAG[l], d))
            for r, l, d in product(ROUTES, LAG, (3, 1))
        },
        "options": {
            "rule": RULES,
            "worker": list(WORKER),
            "route": ROUTES,
            "lag": list(LAG),
        },
        "recovery": recover(),
        "code": {
            f.__name__: getsource(f) for f in (service, order, rotate, by_due, rendezvous)
        },
    }


if __name__ == "__main__":
    target = Path("rehearsals/relay.html")
    publish(target, page("relay", studio()))
    print(target.resolve().as_uri())
