"""Save a complete take only while its starting revision is current.

>>> first = Take(1, (1,), (2, 5))
>>> deck = Deck(first)
>>> save(deck, replace(first, bass=(1, 4, 6)))
True
>>> save(deck, replace(first, lead=(2, 3, 5)))
False
>>> deck.live
Take(rev=2, bass=(1, 4, 6), lead=(2, 5))
"""

from dataclasses import dataclass, replace
from threading import Lock

STEP = 250
SLOTS = range(1, 7)
BAR = len(SLOTS) * STEP
SCENE = BAR * 4


@dataclass(frozen=True)
class Take:
    rev: int
    bass: tuple[int, ...]
    lead: tuple[int, ...]


class Deck:
    def __init__(self, take):
        self.live = take
        self.lock = Lock()


def save(deck, draft):
    with deck.lock:
        if draft.rev != deck.live.rev:
            return False
        rev = draft.rev + 1
        deck.live = replace(draft, rev=rev)
        return True


def reapply(first, latest, draft):
    if latest.lead != first.lead:
        raise ValueError("Compare melodies")
    return replace(latest, lead=draft.lead)


@dataclass(frozen=True)
class Scene:
    name: str
    live: Take
    draft: Take | None = None
    saved: bool | None = None


def plan():
    first = Take(1, (1,), (2, 5))
    yield Scene("open", first)
    a = b = first
    yield Scene("read", first, b)
    a = replace(a, bass=(1, 4, 6))
    yield Scene("bass", first, a)
    second = replace(a, rev=2)
    yield Scene("accept", second, a)
    b = replace(b, lead=(2, 3, 5))
    yield Scene("old", second, b)

    # A counterexample: the next revision number alone cannot protect the bass.
    lost = replace(b, rev=second.rev + 1)
    yield Scene("lost", lost, b)
    yield Scene("why", lost, b)

    deck = Deck(second)
    yield Scene("reset", deck.live, b)
    yield Scene("lock", deck.live, b)
    saved = save(deck, b)
    yield Scene("reject", deck.live, b, saved)

    latest = deck.live
    yield Scene("check", latest, b)
    retry = reapply(first, latest, b)
    yield Scene("reapply", deck.live, retry)
    saved = save(deck, retry)
    yield Scene("together", deck.live, retry, saved)
    saved = save(deck, retry)
    yield Scene("again", deck.live, retry, saved)
    yield Scene("final", deck.live)
