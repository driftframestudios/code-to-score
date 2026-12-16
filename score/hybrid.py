"""Rank playable Window Seat phrases against a selected guitar and a musical brief."""

from collections.abc import Callable
from dataclasses import dataclass

from .briefs import BRIEFS
from .library import Library, Phrase
from .ranking import Projection, fuse, passages, tokens
from .search import MAX_HITS, search


@dataclass(frozen=True)
class Ranked:
    """One reviewed bar. Tuple order gives its final place after the slot check."""

    id: str
    digest: str
    bar: int
    slots: tuple[int, ...]
    lexical: int | None
    vector: int | None
    fused: int
    reason: str


def _fit(mood, slots, guitar, preference):
    """Lower costs come first. Preserve the fused order for equal costs."""
    if mood == "together":
        extra = len(slots) - len(guitar)
        penalty = extra
        reason = f"Doubles the guitar with {extra} extra attacks"
    elif mood == "push":
        penalty = int((slots[0], slots[-1]) != (1, 7))
        reason = "Pickup on eighth 7" if 7 in slots else f"Ends on eighth {slots[-1]}"
    else:
        penalty = int(len(slots) != 2 or slots[0] % 2 == 0 or slots[-1] > 4)
        reason = f"First attack on eighth {slots[0]}, last on {slots[-1]}"
    density = 0
    if preference:
        density = len(slots) if preference == "space" else -len(slots)
        reason += f" · {preference} favors {'fewer' if density > 0 else 'more'} attacks"
    return (density, penalty), reason


def rank(
    library: Library,
    project: str,
    mood: str,
    guitar: tuple[int, ...],
    preference: str | None,
    playable: Callable[[Phrase], bool],
) -> tuple[Ranked, ...]:
    """Fit a fresh projection on the same admitted phrases as the word search.

    >>> from .library import examples
    >>> with Library() as lib:
    ...     lib.rebuild(examples())
    ...     def pickup(allowed):
    ...         rows = rank(lib, "studio", "push", (0, 3, 6), None,
    ...                     lambda p: p.bar in allowed)
    ...         return rows[0].bar, rows[0].slots
    ...     pickup({49, 57})
    ...     pickup({49})
    (57, (1, 2, 5, 7))
    (49, (1, 3, 6))
    """
    eligible = {
        p.id: p
        for p in library.eligible(project)
        if playable(p)
        and (mood != "together" or (guitar and set(guitar).issubset(p.slots)))
    }
    if not eligible:
        return ()
    words = search(library, project, mood, include=lambda p: eligible.get(p.id) == p)
    # Each approved bar is one occurrence. Both branches vote by its original ID.
    rows = {
        row[0].id: row for _, row in passages(eligible.values(), context=True, chunks=None)
    }
    projected = Projection(rows).rank(tokens(f"{mood} {BRIEFS[mood]}", ()))
    lexical = {hit.id: i for i, hit in enumerate(words, 1)}
    vector = {key: i for i, key in enumerate(projected, 1)}
    candidates = []
    for i, key in enumerate(fuse(lexical, vector)[:MAX_HITS], 1):
        p = eligible[key]
        cost, why = _fit(mood, p.slots, guitar, preference)
        evidence = Ranked(
            key, p.digest, p.bar, p.slots, lexical.get(key), vector.get(key), i, why
        )
        candidates.append((cost, evidence))
    return tuple(item for _, item in sorted(candidates, key=lambda pair: pair[0]))
