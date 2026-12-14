"""Build Note Atlas. A source index travels with each transformed note."""

from collections import Counter, defaultdict, deque
from dataclasses import dataclass, replace
from graphlib import CycleError, TopologicalSorter
from itertools import islice
from pathlib import Path
from pprint import pformat
from random import Random

import numpy as np

from .afterglow_voices import voice
from .band import event, kit, percussion
from .export import encode, page, pcm, publish
from .reference.lesson import RATE, STEP_SAMPLES
from .soundscapes import voice as studio_voice


@dataclass(frozen=True)
class Strike:
    source: int
    step: int
    pitch: int | None
    gain: float = 1


# Two bars of D minor. F4 and A4 enter together. The rest owns its eighth.
LINE = (62, 65, 69, 62, 67, None, 69, 74, 67, 65, 62, 69, 65)
STEPS = (0, 2, 2, 3, 4, 5, 6, 8, 9, 10, 12, 13, 14)
SOURCE = tuple(Strike(i, t, n) for i, (t, n) in enumerate(zip(STEPS, LINE, strict=True)))


def first_hits(pitches):
    """Keep the first index of each pitch. Equal pitches can trade places.

    >>> first_hits((60, 60, 72, 64))
    (0, 2, 3)
    """
    first = {}
    for i, pitch in enumerate(pitches):
        first.setdefault(pitch, i)
    return tuple(first.values())


def take(label, code, guide, notes, cost="", *, blocked=False, inputs=""):
    notes = tuple(notes)
    return {
        "label": label,
        "inputs": inputs,
        "code": code,
        "guide": guide,
        "blocked": blocked,
        "cost": cost or f"{len(notes)} of {len(SOURCE)} events",
        "notes": [(n.source, n.step, n.pitch, n.gain) for n in notes],
    }


def place(ids):
    """Explicitly rescore one occurrence per eighth, including rests."""
    return [replace(SOURCE[i], step=step) for step, i in enumerate(ids)]


def sequences():
    shifted = deque(SOURCE)
    shifted.rotate(1)
    draft = list(SOURCE)
    shared = draft
    copied = draft.copy()
    draft[0] = replace(draft[0], pitch=74)
    flipped = sorted(SOURCE, key=lambda n: (n.step, -n.source))
    return {
        "Order": [
            take(
                "Written",
                "for n in notes:\n    schedule(n.step, n.pitch)",
                "D4 starts the phrase. F4 and A4 share step 2. Step 5 is a rest.",
                SOURCE,
            ),
            take(
                "Reverse tie",
                "sorted(notes, key=lambda n:\n    (n.step, -n.source))",
                "A4 now enters the list before F4. The pair still sounds together. Use the next two choices to hear which note wins.",
                flipped,
            ),
            take(
                "First wins",
                "by_step.setdefault(step, note)",
                "Keep the first note at each step. F4 wins the tie.",
                [SOURCE[i] for i in first_hits(STEPS)],
            ),
            take(
                "Last wins",
                "by_step[step] = note",
                "Write each key again. A4 replaces F4 on step 2.",
                {n.step: n for n in SOURCE}.values(),
            ),
        ],
        "Copy": [
            take(
                "Alias",
                "player = draft\ndraft[0] = high_d",
                "Both names point to one list. Raise the first D by an octave and the player hears D5.",
                shared,
            ),
            take(
                "List copy",
                "player = draft.copy()\ndraft[0] = high_d",
                "Replacing an entry in the draft leaves D4 in the copy. The entries themselves are immutable.",
                copied,
            ),
        ],
        "Move": [
            take(
                "Slice",
                "notes[6:10]",
                "Keep four events and their original start times. The first six steps stay open.",
                SOURCE[6:10],
            ),
            take(
                "Rotate",
                "wheel = deque(notes)\nwheel.rotate(1)",
                "Move the final F to the front. Fit the new order to the written slots. The rest moves to step 6.",
                [replace(n, step=t) for n, t in zip(shifted, STEPS, strict=True)],
            ),
            take(
                "Reverse",
                "notes[::-1]",
                "Read the events backward into the written slots. The tail starts the line.",
                [replace(n, step=t) for n, t in zip(reversed(SOURCE), STEPS, strict=True)],
            ),
        ],
    }


def readers():
    stream = (n for n in SOURCE)
    list(islice(stream, 3))
    remaining = list(stream)
    levels = (1.5, 0.45, 1.1, 0.6, 1.5)
    accents = iter(levels)
    return {
        "Reader": [
            take(
                "Preview three",
                "list(islice(stream, 3))\nplay(stream)",
                "The preview consumed D4, F4 and A4. Playback starts at the next D4.",
                remaining,
            ),
            take(
                "Read again",
                "play(stream)",
                "The same generator has reached the end. The lead stays silent.",
                stream,
            ),
            take(
                "Start fresh",
                "play(n for n in notes)",
                "A new traversal of the original tuple restores the opening chord.",
                (n for n in SOURCE),
            ),
        ],
        "Pair": [
            take(
                "Short zip",
                "zip(notes, levels)",
                "Five accents give five pairs. The last note lands on step 4.",
                [replace(n, gain=g) for n, g in zip(SOURCE, levels)],
                inputs=f"levels = {levels}",
            ),
            take(
                "Default",
                "levels = iter(accents)\nfor n in notes:\n    gain = next(levels, 1)",
                "Read one accent per event. Give later notes the usual volume and keep the rest.",
                [replace(n, gain=next(accents, 1)) for n in SOURCE],
                inputs=f"accents = {levels}",
            ),
        ],
    }


def mappings():
    by_pitch = defaultdict(list)
    for n in SOURCE:
        if n.pitch is not None:
            by_pitch[n.pitch].append(n)
    counts = Counter(n.pitch for n in SOURCE if n.pitch is not None)
    return {
        "Lookup": [
            take(
                f"D{octave}",
                f"by_pitch[{p}]",
                "Read every occurrence at this octave. Keep the written steps.",
                by_pitch[p],
                f"{len(by_pitch[p])} matches · one key",
            )
            for p, octave in [(62, 4), (74, 5)]
        ],
        "Group": [
            take(
                "By pitch",
                "by_pitch[n.pitch].append(n)",
                "Gather equal pitches in first-seen order. Play those groups back on consecutive eighths, skipping the rest.",
                place(n.source for group in by_pitch.values() for n in group),
                f"{len(by_pitch)} pitch groups",
            ),
            take(
                "By onset",
                "by_step[n.step].append(n)",
                "Keep both members of the chord in one bucket. Play each bucket at its own time.",
                group_by_step(),
                f"{len(set(STEPS))} occupied steps",
            ),
        ],
        "Count": [
            take(
                f"{p} or more",
                f"counts = Counter(pitches)\ncounts[n.pitch] >= {p}",
                "Count sounding events by exact pitch. Keep each qualifying strike at its original time.",
                [n for n in SOURCE if counts[n.pitch] >= p],
                f"D4 × {counts[62]} · D5 × {counts[74]}",
            )
            for p in (2, 3)
        ],
        "Membership": [
            take(
                "D minor",
                "n.pitch in {62, 65, 69}",
                "Keep D4, F4 and A4, including repeats. The high D sits outside this set.",
                [n for n in SOURCE if n.pitch in {62, 65, 69}],
            ),
            take(
                "Any octave",
                "n.pitch is not None and n.pitch % 12 in {2, 5, 9}",
                "Compare pitch classes. D5 joins D4 in the chord.",
                [n for n in SOURCE if n.pitch is not None and n.pitch % 12 in {2, 5, 9}],
            ),
        ],
        "First only": [
            take(
                "Exact pitch",
                "first_hits(line)",
                "Keep the first strike of each pitch and the rest. The higher D survives.",
                [SOURCE[i] for i in first_hits(LINE)],
            ),
            take(
                "Pitch class",
                "first_hits(classes)",
                "Collapse octaves too. D4 now represents both Ds.",
                [
                    SOURCE[i]
                    for i in first_hits(None if p is None else p % 12 for p in LINE)
                ],
            ),
        ],
    }


def group_by_step():
    groups = defaultdict(list)
    for n in SOURCE:
        groups[n.step].append(n)
    return [n for chord in groups.values() for n in chord]


def search():
    query = (62, 69, 65)
    width = len(query)
    stop = len(LINE) - width + 1

    def scan(hop):
        offsets = range(0, stop, hop)
        hits = [i for i in offsets if LINE[i : i + width] == query]
        return take(
            f"Hop {hop}",
            f"starts = range(0, {stop}, {hop})\n[i for i in starts\n if line[i:i+3] == query]",
            "Find D4 A4 F4. "
            + (
                "The last window starts at 9. The target starts at 10, so the part rests."
                if not hits
                else "Overlapping windows reach index 10. Listen on the last four steps."
            ),
            [n for i in hits for n in SOURCE[i : i + width]],
            f"{len(offsets)} windows examined",
            inputs=f"query = {query}\nstarts = {tuple(offsets)}",
        )

    index = {}
    for i in range(stop):
        node = index
        for p in LINE[i : i + width]:
            node = node.setdefault(p, {})
        node.setdefault("starts", []).append(i)
    node = index
    for p in query:
        node = node[p]
    target = set(query)

    def overlap(i):
        return len(set(LINE[i : i + width]) & target)

    def aligned(i):
        return sum(a == b for a, b in zip(LINE[i : i + width], query, strict=True))

    def best(k, backwards=False):
        offsets = range(stop)
        ranked = sorted(
            reversed(offsets) if backwards else offsets, key=overlap, reverse=True
        )
        winner = max(ranked[:k], key=aligned)
        tied = tuple(i for i in ranked if overlap(i) == width)
        return take(
            "Reverse ties" if backwards else f"Top {k}",
            ("starts = reversed(starts)\n" if backwards else "")
            + f"ranked = sorted(starts, key=overlap, reverse=True)\nmax(ranked[:{k}], key=aligned)",
            f"Four windows share D4, A4 and F4. Break ties by scan order. Check the first {k} for pitch order. Window {winner} matches {aligned(winner)} of 3 positions.",
            SOURCE[winner : winner + width],
            f"{k * width} pitch comparisons",
            inputs=f"query = {query}\ntied_starts = {tied}\n# Compare positions at each start",
        )

    return {
        "Window": [
            scan(3),
            scan(1),
            take(
                "Prefix index",
                "index[62][69][65]['starts']",
                "Build a tree of three-note windows once. Follow the D, A and F branches to retrieve offset 10.",
                [n for i in node["starts"] for n in SOURCE[i : i + width]],
                f"{stop} windows indexed · 3 lookups",
            ),
        ],
        "Rank": [best(1), best(3), best(4), best(1, True)],
    }


def walks():
    children = {0: (1, 7), 1: (2, 5), 2: (3, 4), 5: (6,), 7: (8, 10), 8: (9,), 10: (11, 12)}

    def visit(depth):
        pending = deque([0])
        while pending:
            i = pending.popleft()
            yield i
            branch = children.get(i, ())
            if depth:
                pending.extendleft(reversed(branch))
            else:
                pending.extend(branch)

    def wander(weight, budget):
        rng = Random(19)
        edges = {
            0: (1, 7),
            1: (2, 5),
            2: (3, 8),
            3: (7, 1),
            4: (6, 8),
            5: (6, 0),
            6: (0, 7),
            7: (8, 10),
            8: (9, 3),
            9: (6, 10),
            10: (11, 1),
            11: (12, 7),
            12: (0, 4),
        }
        step = 0
        path = []
        for _ in range(budget):
            path.append(step)
            step = rng.choices(edges[step], weights=(weight, 1))[0]
        return take(
            f"{budget} steps" + (" · 4 to 1" if weight > 1 else ""),
            f"rng = Random(19)\ni = 0\nfor _ in range({budget}):\n    path.append(i)\n    i, = rng.choices(\n        edges[i],\n        ({weight}, 1)\n    )",
            "Follow a seeded walk. "
            + (
                "Give the first exit four times the weight."
                if weight > 1
                else "Both exits have equal weight."
            )
            + " The budget ends the loop even on a return visit.",
            place(path),
            f"Seed 19 · {budget} visits",
            inputs="edges = " + pformat(edges, width=30),
        )

    return {
        "Section tree": [
            take(
                "Depth first",
                "i = pending.popleft()\nbranch = children.get(i, ())\npending.extendleft(\n    reversed(branch))",
                "Read the left branch to its leaves before crossing to the right. Each section plays one event.",
                place(visit(True)),
                inputs="children = " + pformat(children, width=30),
            ),
            take(
                "Breadth first",
                "i = pending.popleft()\nbranch = children.get(i, ())\npending.extend(branch)",
                "Queue the children behind their peers. The right section starts before the left section’s descendants.",
                place(visit(False)),
                inputs="children = " + pformat(children, width=30),
            ),
        ],
        "Walk": [wander(1, 6), wander(1, 12), wander(4, 12)],
        "Dependencies": [render_order(False), render_order(True)],
    }


def render_order(loop):
    graph = {"Call": (), "Reply": ("Call",), "Fill": ("Call",), "Mix": ("Reply", "Fill")}
    if loop:
        graph["Call"] = ("Mix",)
    try:
        order = tuple(TopologicalSorter(graph).static_order())
    except CycleError as error:
        cycle = " → ".join(error.args[1])
        return take(
            "Add feedback",
            "needs['Call'] = ('Mix',)",
            f"{cycle}. The call needs its own mix. Remove the feedback to play again.",
            [],
            "Cycle · render blocked",
            blocked=True,
            inputs="needs = " + pformat(graph, width=30),
        )
    # Render each local cue only after its inputs have been rendered.
    parts = {"Call": (0, 1, 2), "Reply": (6, 7, 8), "Fill": (3, 4, 5), "Mix": (10, 11, 12)}
    return take(
        "Acyclic",
        "TopologicalSorter(needs).static_order()",
        "Hear each render job’s cue after its prerequisites. The final three notes mark the mix.",
        place(i for job in order for i in parts[job]),
        " → ".join(order),
        inputs="needs = " + pformat(graph, width=30),
    )


def library():
    return {
        "Sequence": sequences() | readers(),
        "Mapping": mappings(),
        "Search": search(),
        "Structure": walks(),
    }


def studio():
    # Both palettes share the same attack grid. One transport pass is two bars.
    bank = kit()
    backing = []
    for n in sorted(set(LINE) - {None}):
        bank[f"reel-{n}"] = voice("pluck", n, 0.43, wobble=0.25)
        bank[f"plain-{n}"] = studio_voice("plain", n)[: STEP_SAMPLES * 2].copy()
        bank[f"plain-{n}"][-720:] *= np.linspace(1, 0, 720)
    for i, (root, chord) in enumerate([(38, (53, 57, 60, 64)), (31, (53, 57, 59, 64))]):
        start = i * 8
        bank[f"pad-{i}"] = sum(voice("pad", p, 2.16) for p in chord)
        backing.append(event(start, f"pad-{i}", 0.098, 0.3 if i else -0.3))
        for beat, offset, length in [
            (0, 0, 0.58),
            (3, 12, 0.26),
            (5.5, 7, 0.22),
            (7, 12, 0.17),
        ]:
            key = f"bass-{i}-{beat}"
            bank[key] = voice("bass", root + offset, length)
            backing.append(event(start + beat, key, 0.24))
        for t, key, l, r in percussion(49 + i):
            backing.append((start * STEP_SAMPLES + t, key, l * 0.7, r * 0.7))
    return {
        "rate": RATE,
        "drive": 1.16,
        "meter": (4, 4),
        "form": [],
        "rules": {},
        "patterns": [],
        "gains": {"guitar": [], "pluck": []},
        "bars": [
            {
                "edges": [i * STEP_SAMPLES for i in range(17)],
                "name": "Two bars",
                "guitar": [],
                "plucks": [],
                "bed": backing,
                "drums": [],
            }
        ],
        "bank": {key: encode(pcm(w / np.max(np.abs(w)))) for key, w in bank.items()},
        "groups": library(),
        "source": f"line = {LINE}\nsteps = {STEPS}",
    }


if __name__ == "__main__":
    target = Path("rehearsals/atlas.html")
    publish(target, page("atlas", studio()))
    print(target.resolve().as_uri())
