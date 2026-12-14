"""Compare one four-bar duet brief across three read-only arrangement paths."""

import argparse
import asyncio
import json
import random
import tracemalloc
from base64 import b64decode
from itertools import combinations
from pathlib import Path
from tempfile import mkdtemp
from time import monotonic

import numpy as np

from .arrangement import render
from .duet import DEGREES, ROOTS, SHAPES, contours, instruments, phrase, route_slots
from .export import publish, wav
from .inference.models import selected
from .reference.lesson import RATE, STEP_SAMPLES

CALL = tuple(phrase(9))
ENTRY = 16
JAM_CUTOFF = ENTRY * STEP_SAMPLES / RATE - 0.09
DEADLINE = 45
LANES = ("rhythm", "harmony")
OPTIONS = {"rhythm": ("echo", "late", "sparse"), "harmony": SHAPES}
TASK = "Leave room at the end. Answer the guitar with a clear change of direction."
SNAPSHOT = json.dumps(
    {
        "revision": "duet-9-C-v1",
        "brief": TASK,
        "call_eighth_and_pad": CALL,
        "pitches": [ROOTS["C"] + n for n in DEGREES],
        "chords": ["C", "Am", "F", "G"],
        "reply_bars": [3, 4],
        "meter": "4/4",
        "bpm": 120,
        "locks": ["guitar", "bass", "drums", "pad"],
    }
)
INSTRUCTIONS = (
    "Choose the requested fields for a glass answer. Echo keeps timing. Late shifts "
    "one eighth and drops overflow. Sparse keeps alternate attacks. Repeat copies "
    "the call. Mirror inverts pad numbers. Rise and fall step by attack index "
    "modulo five. Return only JSON for the assigned fields."
)


def merge(drafts):
    """Keep competing proposals separate. Order disjoint edits by score lane.

    >>> merge(({"rhythm": "echo"}, {"harmony": "rise"}))
    ({'rhythm': 'echo', 'harmony': 'rise'}, {})
    >>> merge(({"bass": "root"}, {"bass": "fifth"}))
    ({}, {'bass': ['root', 'fifth']})
    """
    joined, conflicts = {}, {}
    for part in (*LANES, "bass"):
        choices = [draft[part] for draft in drafts if part in draft]
        if len(choices) == 1:
            joined[part] = choices[0]
        elif choices:
            conflicts[part] = choices
    return joined, conflicts


def read(raw, scope):
    pairs = json.loads(raw, object_pairs_hook=tuple)
    if (
        type(pairs) is not tuple
        or len(pairs) != len(scope)
        or set(dict(pairs)) != set(scope)
        or any(choice not in OPTIONS[key] for key, choice in pairs)
    ):
        raise ValueError("Choose one approved value per assigned part.")
    return dict(pairs)


async def propose(lane, scope, seconds, timing):
    """One call gets the full cap. The two jobs each get half, including input."""
    if lane is None:
        fixtures = {
            LANES: {"rhythm": "late", "harmony": "rise"},
            ("rhythm",): {"rhythm": "sparse"},
            ("harmony",): {"harmony": "rise"},
        }
        return json.dumps(fixtures[scope])
    schema = {
        "type": "object",
        "required": list(scope),
        "additionalProperties": False,
        "properties": {
            key: {"type": "string", "enum": list(OPTIONS[key])} for key in scope
        },
    }
    reply = await lane.run(
        [("system", INSTRUCTIONS + " Choose: " + ", ".join(scope)), ("human", SNAPSHOT)],
        schema,
        timing=timing,
        seconds=seconds,
        limits=(2048, 96) if scope == LANES else (1024, 48),
    )
    usage = reply.usage_metadata or {}
    timing.update(
        input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens")
    )
    return reply.content


async def drafts(route, lane, deadline):
    """Each turn owns its tasks. A late sibling cannot publish into another trial."""
    if route == "function":
        return [{"rhythm": "sparse", "harmony": "mirror"}], {}
    scopes = [LANES] if route == "single" else [(part,) for part in LANES]
    metrics = {}

    async def ask(scope):
        timing = metrics["+".join(scope)] = {}
        remaining = deadline - monotonic()
        if remaining <= 0:
            return {}
        try:
            raw = await propose(lane, scope, remaining, timing)
            draft = read(raw, scope)
            if monotonic() < deadline:
                return draft
        except (RuntimeError, TimeoutError, ValueError, RecursionError):
            timing["status"] = "unavailable or invalid"
        return {}

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(ask(scope)) for scope in scopes]
        _, stalled = await asyncio.wait(tasks, timeout=max(0, deadline - monotonic()))
        for task in stalled:
            task.cancel()
    return [t.result() for t in tasks if not t.cancelled() and t.result()], metrics


def answer(rhythm, harmony):
    """Use the duet's eighth-note grid and contour table."""
    pattern = contours()[harmony]
    slots = route_slots((slot for slot, _ in CALL), 2, delayed=rhythm == "late")
    return [
        (ENTRY + slot, ROOTS["C"] + DEGREES[pattern[CALL[i][1]][i]])
        for i, slot in enumerate(slots)
        if rhythm != "sparse" or i % 2 == 0
    ]


def clip(bank, reply):
    groove, sounds = bank
    bars = [
        {"edges": [i * STEP_SAMPLES for i in range(9)], "drums": [], "bed": list(hits)}
        for hits in groove["C"]
    ]
    for slot, pad in CALL:
        name = f"call-{ROOTS['C'] + DEGREES[pad]}"
        bars[slot // 8]["bed"].append(((slot % 8) * STEP_SAMPLES, name, 0.21, 0.15))
    for slot, note in reply:
        bars[slot // 8]["bed"].append(
            ((slot % 8) * STEP_SAMPLES, f"reply-{note}", 0.12, 0.18)
        )
    data = {
        "bars": bars,
        "patterns": [{"guitar": (), "plucks": ()}] * 2,
        "gains": {},
        "drive": 1.0,
    }
    return render(
        data, {name: b64decode(sounds[name]) for bar in bars for _, name, *_ in bar["bed"]}
    )


async def trial(route, lane, bank):
    start = monotonic()
    tracemalloc.start()
    try:
        parts, metrics = await drafts(route, lane, start + DEADLINE)
        plan, conflicts = merge(parts)
        notes = answer(**plan) if set(plan) == set(LANES) and not conflicts else []
        audio = clip(bank, notes) if notes and monotonic() < start + DEADLINE else None
        elapsed = monotonic() - start
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    if elapsed >= DEADLINE:
        audio = None
    return audio, {
        "seconds": elapsed,
        "peak_traced_bytes": peak,
        "jobs": metrics,
        "drafts": parts,
        "conflicts": conflicts,
        "answer_eighth_midi": notes,
        "status": "late" if elapsed >= DEADLINE else "ready" if notes else "incomplete",
        "missed_jam_entry": elapsed >= JAM_CUTOFF if notes else None,
        "missed_at_request_start": sum(
            elapsed > slot * STEP_SAMPLES / RATE for slot, _ in notes
        )
        if notes
        else None,
    }


def blind(clips):
    """Keep the route names in the answer key. Each pair has the same gain target."""
    rng = random.SystemRandom()
    levels = {key: float(np.sqrt(np.mean(x**2))) for key, x in clips.items()}
    pairs = list(combinations(clips, 2))
    rng.shuffle(pairs)
    order = []
    chunks = []
    for pair in pairs:
        pair = list(pair)
        rng.shuffle(pair)
        order.append(pair)
        for key in pair:
            if chunks:
                chunks.append(np.zeros((RATE // 2, 2), dtype=np.float32))
            chunks.append(clips[key] * (min(levels.values()) / levels[key]))
    return order, wav(np.concatenate(chunks))


async def run(lane=None, split_first=False):
    bank = instruments()
    routes = (
        ["function", "split", "single"] if split_first else ["function", "single", "split"]
    )
    trials, clips = {}, {}
    for route in routes:
        audio, result = await trial(route, lane, bank)
        trials[route] = result
        if audio is not None:
            clips[route] = audio
    path = Path("rehearsals/workers")
    path.mkdir(parents=True, exist_ok=True)
    dest = Path(mkdtemp(prefix="local-" if lane else "fixture-", dir=path))
    order = []
    if len(clips) == len(routes):
        order, audio = blind(clips)
        publish(dest / "listen.wav", audio)
    report = {
        "score": json.loads(SNAPSHOT),
        "model": {"name": lane.model.name, "digest": lane.model.digest}
        if lane
        else "scripted",
        "budget": {
            "seconds": DEADLINE,
            "context": 2048,
            "prediction": 96,
            "jam_cutoff_seconds": JAM_CUTOFF,
        },
        "trials": trials,
        "pairs": order,
        "accepted": None,
        "preference": None,
    }
    publish(dest / "reveal.json", json.dumps(report, indent=2).encode())
    return dest, bool(order)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--local", action="store_true", help="Run the two model routes on the selected local runner."
    )
    parser.add_argument(
        "--split-first",
        action="store_true",
        help="Run the split route before the single call.",
    )
    args = parser.parse_args()
    lane = None
    if args.local:
        try:
            from .local_ollama import Lane
        except ModuleNotFoundError:
            parser.error("Use the optional model command in score/workers.md.")
        lane = Lane(selected())
    path, ready = asyncio.run(run(lane, args.split_first))
    if not ready:
        parser.exit(1, f"Comparison incomplete. Review {path}/reveal.json.\n")
    print(f"Open {path}/listen.wav. {TASK} Compare A and B in each pair.")
    print("Record your choices before opening reveal.json.")


if __name__ == "__main__":
    main()
