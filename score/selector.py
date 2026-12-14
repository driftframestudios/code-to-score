"""Choose a phrase and the end of the deque that supplies its next note."""

from collections import deque
from inspect import getsource
from pathlib import Path

import numpy as np

from .band import event, instruments
from .export import encode, page, pcm, publish, wav
from .motifs import pick
from .reference.instruments import glass
from .reference.lesson import STEP_SAMPLES


def queue(waiting):
    return waiting.popleft()


def stack(waiting):
    return waiting.pop()


def release(steps, take):
    waiting = deque(n for n in steps if n is not None)
    for step in steps:
        note = take(waiting) if step is not None else None
        yield note, tuple(waiting)


ORDERS = {"Queue": queue, "Stack": stack}
PHRASES = {
    name.title(): tuple(chord[0] if chord else None for chord in pick(name).slots)
    for name in ("tide", "reply", "theme")
}
PHRASES["Rise"] = tuple(step for n in pick("chord").slots[0] for step in (n, None))


def schedule(phrase, order):
    """Play the same rhythm from opposite ends. Each bar starts with a fresh deque.

    >>> first = schedule("Reply", "Queue")
    >>> last = schedule("Reply", "Stack")
    >>> first[1], last[1]
    ((73, (78, 70)), (70, (73, 78)))
    >>> first[2][0], first[4][0], last[4][0]
    (None, 78, 78)
    """
    return tuple(release(PHRASES[phrase], ORDERS[order]))


def player():
    """One clock, sample bank and set of precomputed results for both controls."""
    song, waves = instruments()
    backing = song["bars"][48]
    keys = {key for _, key, *_ in backing["bed"] + backing["drums"]}
    bank = {key: encode(pcm(waves[key])) for key in sorted(keys)}
    taps = {}
    for pitch in sorted({n for row in PHRASES.values() for n in row if n is not None}):
        sound = glass(pitch, False)
        sound = sound / np.max(np.abs(sound))
        bank[f"glass-{pitch}"] = encode(pcm(sound))
        attack = sound[:STEP_SAMPLES] * 0.3
        attack[-480:] *= np.linspace(1, 0, 480)
        taps[pitch] = encode(wav(np.column_stack((attack, attack))))

    takes = {}
    for phrase in PHRASES:
        takes[phrase] = {}
        for order in ORDERS:
            steps = schedule(phrase, order)
            hits = [
                event(slot, f"glass-{n}", 0.29)
                for slot, (n, _) in enumerate(steps)
                if n is not None
            ]
            takes[phrase][order] = {"steps": steps, "hits": hits}

    return {
        **song,
        "bars": [backing],
        "patterns": [],
        "form": [(1, "Which end plays first?")],
        "bank": bank,
        "taps": taps,
        "phrases": PHRASES,
        "orders": {name: getsource(fn).strip() for name, fn in ORDERS.items()},
        "release": getsource(release).strip(),
        "takes": takes,
    }


def main():
    target = Path("rehearsals/selector.html")
    publish(target, page("selector", player()))
    print(target.resolve().as_uri())


if __name__ == "__main__":
    main()
