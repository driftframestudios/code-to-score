"""Play two arpeggios against a clock that keeps time through a missed reply."""

from collections import defaultdict
from dataclasses import dataclass
from heapq import heapify, heappop
from inspect import getsource
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

import numpy as np

from .afterglow_voices import voice
from .arpeggio import CHORDS, indices
from .band import backing, event, kit, percussion
from .export import encode, page, pcm, publish
from .reference.lesson import RATE, STEP_SAMPLES
from .reference.music import tone

PARTS = ("Guitar", "Bell")
POLICIES = ("Round robin", "Earliest deadline first")
SEEDS = (19, 41)
LAG = {"On time": 0, "+1 step": 1, "+3 steps": 3}
PACE = {"Each step": 1, "Alternate steps": 2, "Stalled": 0}
FAULTS = ("Current take", "Cancel bells in bar 2", "Old reply for B5")
TAKE = 2


@dataclass(frozen=True)
class Request:
    slot: int
    pitch: int
    arrival: int
    take: int = TAKE

    @property
    def part(self):
        return PARTS[self.slot % 2]

    @property
    def due(self):
        return self.slot - self.slot % 2


def arrival_key(job):
    return job.arrival, job.slot


def score(seed, lag, fault):
    """Prepare one immutable burst. Both policies receive the same jitter."""
    rng = Random(seed)
    paths = indices(4), indices(4, "down")
    jobs = []
    for slot in range(16):
        pair, lane = divmod(slot, 2)
        bar, degree = divmod(pair, 4)
        pitch = CHORDS[bar][paths[lane][degree]] - (0 if lane else 12)
        arrival = pair * 2 - rng.randrange(4) + lane * LAG[lag]
        old = fault == "Old reply for B5" and slot == 9
        if old:
            arrival = max(8, arrival)
        jobs.append(Request(slot, pitch, arrival, TAKE - 1 if old else TAKE))
    return tuple(jobs)


def earliest(waiting, first):
    """Resolve a shared deadline before looking at the request itself.

    >>> pair = [Request(0, 54, -1), Request(1, 77, -1)]
    >>> earliest(pair, "Guitar").part
    'Guitar'
    """
    heap = [(job.due, job.part != first, arrival_key(job), job) for job in waiting]
    heapify(heap)
    return heappop(heap)[-1]


def alternate(waiting, first):
    for job in waiting:
        if job.part == first:
            return job
    return waiting[0]


def schedule(jobs, policy, first, limit, pace, cancel):
    """Admit before dispatch. Release at most one request per service turn."""
    if policy not in POLICIES or first not in PARTS or limit < 1:
        raise ValueError("Choose a schedule, a tie breaker and a positive queue limit.")
    waiting = []
    results = {}
    bursts = defaultdict(list)
    for job in sorted(jobs, key=arrival_key):
        bursts[job.arrival].append(job)
    turn = "Guitar"
    stride = PACE[pace]
    last = max(max(bursts), max(job.due for job in jobs))
    for tick in range(min(bursts), last + 1):
        for job in bursts.get(tick, ()):
            if job.take != TAKE:
                results[job.slot] = (None, "Old take")
            elif cancel and job.part == "Bell" and job.slot >= 8:
                results[job.slot] = (None, "Cancelled")
            elif job.arrival > job.due:
                results[job.slot] = (None, "Late arrival")
            elif len(waiting) >= limit:
                results[job.slot] = (None, "Queue full")
            else:
                waiting.append(job)
        if waiting and stride and tick % stride == 0:
            if policy == "Round robin":
                job = alternate(waiting, turn)
                turn = "Bell" if job.part == "Guitar" else "Guitar"
            else:
                job = earliest(waiting, first)
            results[job.slot] = tick, "Plays"
            waiting.remove(job)
        for job in waiting.copy():
            if job.due == tick:
                results[job.slot] = None, "Expired"
                waiting.remove(job)
    return results


def longest_gap(played):
    """Count consecutive empty eighths, including a rest across the loop join."""
    hits = [i for i, yes in enumerate(played) if yes]
    if not hits:
        return len(played)
    return max(b - a - 1 for a, b in zip(hits, hits[1:] + [hits[0] + len(played)]))


def summarize(jobs, results, barrier):
    """Retain the release time even when a missing partner silences the pair."""
    notes, waits = [], {part: [] for part in PARTS}
    for job in jobs:
        release, reason = results[job.slot]
        if release is not None:
            waits[job.part].append(release - job.arrival)
            if barrier and results[job.slot ^ 1][0] is None:
                reason = "Barrier"
        notes.append((release, reason))
    played = [state == "Plays" for _, state in notes]
    return {
        "notes": notes,
        "wait": [round(mean(line) * 250) if line else None for line in waits.values()],
        "misses": played.count(False),
        "gap": longest_gap(played) * 250,
    }


OPTIONS = {
    "seed": SEEDS,
    "lag": tuple(LAG),
    "fault": FAULTS,
    "limit": (4, 2, 1),
    "pace": tuple(PACE),
    "first": PARTS,
    "join": ("Play ready notes", "Pair barrier"),
}


def comparisons():
    takes = {}
    for seed, lag, fault, limit, pace, first in product(
        *(OPTIONS[k] for k in OPTIONS if k != "join")
    ):
        jobs = score(seed, lag, fault)
        plans = [
            schedule(jobs, rule, first, limit, pace, fault == FAULTS[1])
            for rule in POLICIES
        ]
        for join in OPTIONS["join"]:
            key = "|".join(map(str, (seed, lag, fault, limit, pace, first, join)))
            takes[key] = {
                "arrivals": [[j.arrival, j.take] for j in jobs],
                "plans": [summarize(jobs, p, join == "Pair barrier") for p in plans],
            }
    return takes


def studio():
    bank = kit()
    bars = []
    for i, root in enumerate((42, 39)):
        pad = tuple(p - 12 for p in CHORDS[i])
        bed = list(backing(49 + i, root, pad, (), bank))
        bars.append(
            {
                "name": ("F♯maj7", "D♯m7")[i],
                "edges": [j * STEP_SAMPLES for j in range(9)],
                "drums": list(percussion(49 + i)),
                "bed": bed,
            }
        )
    attacks = []
    for job in score(SEEDS[0], "On time", FAULTS[0]):
        guitar = job.part == "Guitar"
        key = f"{job.part}-{job.pitch}"
        bank[key] = voice("open" if guitar else "pluck", job.pitch, 0.235)
        attacks.append(
            {
                "id": job.part[0] + str(job.slot // 2 + 1),
                "part": job.part,
                "pitch": job.pitch,
                "due": job.due,
                "hit": event(
                    job.slot % 8, key, 0.27 if guitar else 0.21, -0.43 if guitar else 0.43
                ),
            }
        )
    bank["click"] = tone(88, 0.047, 0.0008, 65, 0.42)
    bank["accent"] = tone(95, 0.058, 0.0008, 50, 0.42)
    return {
        "rate": RATE,
        "drive": 1.16,
        "bars": bars,
        "bank": {k: encode(pcm(w / np.max(np.abs(w)))) for k, w in bank.items()},
        "click": [event(i, "accent" if i == 0 else "click", 0.145) for i in range(0, 8, 2)],
        "attacks": attacks,
        "policies": POLICIES,
        "options": OPTIONS,
        "takes": comparisons(),
        "code": {
            fn.__name__: getsource(fn) for fn in (alternate, earliest, schedule, summarize)
        },
    }


if __name__ == "__main__":
    target = Path("rehearsals/interlock.html")
    publish(target, page("interlock", studio()))
    print(target.resolve().as_uri())
