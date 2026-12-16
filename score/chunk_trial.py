"""Choose chunk boundaries on Window Seat and score two separate songs offline."""

import json
from collections import defaultdict
from dataclasses import asdict
from itertools import pairwise
from statistics import mean

from .chunks import MOTIF_CHUNKS, MOTIF_NOTES, Chunks
from .library import STUDIO, WINDOW, Phrase, examples
from .reference.lesson import STEPS_PER_BAR
from .search import MAX_HITS, motif_hits
from .window_seat import harmony, rhythm

POLICIES = tuple(Chunks(w, o) for w in (4, 6, 8) for o in (0, 2, 3))


def tuning_phrase():
    """Keep the written plucks from bars 73–76 local to the study."""
    events = [
        ((bar - 73) * STEPS_PER_BAR + slot, pitch)
        for bar in range(73, 77)
        for slot, pitch in zip(rhythm(bar).plucks, harmony(bar)[3], strict=True)
    ]
    slots, notes = zip(*events, strict=True)
    return Phrase(
        "training-window",
        WINDOW,
        f"{STUDIO}/{WINDOW}/score/window_seat.py",
        "rhythm(bar).plucks",
        "Four bars of Window Seat.",
        "Compare the repeated contour with a different key.",
        "Glass plucks at bars 73 through 76.",
        73,
        slots,
        notes,
        "MIT",
    )


def references(sources):
    """Use every uncut occurrence as ground truth, grouped by adjacent intervals."""
    labels = defaultdict(set)
    for phrase in sources:
        for start in range(len(phrase.notes) - MOTIF_NOTES + 1):
            stop = start + MOTIF_NOTES
            contour = tuple(b - a for a, b in pairwise(phrase.notes[start:stop]))
            labels[contour].add((phrase.id, start, stop))
    return labels


def compare(sources, labels, chunks, *, absent=()):
    """Retrieve transposed queries. The reference labels stay out of the search."""
    lengths = [end - start for p in sources for start, end in chunks.bounds(len(p.notes))]
    recalls = []
    missed = []
    for contour, targets in labels.items():
        notes = [60]
        for interval in contour:
            notes.append(notes[-1] + interval)
        query = " ".join(map(str, notes))
        found = [(p.id, a, b) for p, _, a, b in motif_hits(sources, query, chunks)]
        if len(targets) > MAX_HITS or len(found) != len(set(found)) or set(found) - targets:
            raise ValueError("Check the result limit, order and distinct source offsets.")
        recalls.append(len(found) / len(targets))
        missed.extend(sorted(targets.difference(found)))
    empty = sum(not list(motif_hits(sources, q, chunks)) for q in absent)
    return {
        **asdict(chunks),
        "parents": len(lengths),
        "note_references": sum(lengths),
        "queries": len(labels),
        "with_hit": sum(bool(r) for r in recalls),
        "recall_at_3": round(mean(recalls), 4),
        "occurrences": sum(map(len, labels.values())),
        "missed": missed,
        "absent": len(absent),
        "abstained": empty,
    }


def study():
    tune = (tuning_phrase(),)
    labels = references(tune)
    choices = [compare(tune, labels, policy) for policy in POLICIES]
    # Require full coverage before comparing the repeated notes and parent count.
    selected = min(
        (row for row in choices if not row["missed"]),
        key=lambda row: (row["note_references"], row["parents"]),
    )
    if (selected["size"], selected["overlap"]) != (MOTIF_CHUNKS.size, MOTIF_CHUNKS.overlap):
        raise ValueError("Review the tuning results before changing the motif policy.")

    held = tuple(p for p in examples() if p.id in {"ending", "one-note-early"})
    targets = references(held)
    absent = ("60 60 60 60", "60 67 64 69")
    for query in absent:
        contour = tuple(b - a for a, b in pairwise(map(int, query.split())))
        if contour in labels or contour in targets:
            raise ValueError("Review the empty queries against the current notes.")
    if labels.keys() & targets.keys():
        raise ValueError("Separate the tuning and held-out contours.")
    return {
        "tuning": choices,
        "selected": asdict(MOTIF_CHUNKS),
        "held_out": [compare(held, targets, policy, absent=absent) for policy in POLICIES],
    }


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
