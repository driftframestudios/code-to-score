"""Find an ending by slicing a string, ranking clips and comparing positions."""

from dataclasses import dataclass

tape = "GBEDBAGBDEGA"
query = "GBDE"


def cut(hop):
    """Advance by hop notes and keep whole clips.

    >>> cut(4)
    ['GBED', 'BAGB', 'DEGA']
    >>> cut(2)[3]
    'GBDE'
    """
    width = len(query)
    stop = len(tape) - width + 1
    starts = range(0, stop, hop)
    return [tape[i : i + width] for i in starts]


def shared(clip):
    return len(set(clip) & set(query))


def aligned(clip):
    pairs = zip(clip, query)
    return sum(a == b for a, b in pairs)


def rank(clips):
    return sorted(clips, key=shared, reverse=True)


@dataclass(frozen=True)
class Passage:
    """One four-note clip per bar. The camera and player share the same order."""

    label: str
    bars: tuple[str, ...]


def plan():
    chunks = cut(4)
    overlap = cut(2)
    ranked = rank(overlap)
    first = max(ranked[:1], key=aligned)
    best = max(ranked[:2], key=aligned)
    return (
        Passage("query", (query, query)),
        Passage("source", (tape[6:10],) * 2),
        Passage("split", tuple(chunks)),
        Passage("missing", (chunks[0],) * 2),
        Passage("slide", tuple(overlap)),
        Passage("found", (overlap[3],) * 2),
        Passage("sets", (ranked[0], ranked[1])),
        Passage("tie", (ranked[0], ranked[1])),
        Passage("positions", (ranked[0], ranked[1])),
        Passage("one", (first, first)),
        Passage("two", (best, best)),
        Passage("compare", (first, best)),
        Passage("resolve", (best, best)),
    )
