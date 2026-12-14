"""A shallow copy gives two tracks different outer lists and the same chords.

>>> base = [[60, 64, 67], [55, 59, 62]]
>>> take = base.copy()
>>> take[0] is base[0]
True
>>> take[0] = take[0].copy()
>>> take[0][1] = 63
>>> base[0][1], take[0][1], take[1] is base[1]
(64, 63, True)
"""

from dataclasses import dataclass

BEAT = 500  # milliseconds
BAR = 5 * BEAT
SCENE = 2 * BAR
Track = tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class Scene:
    name: str
    base: Track
    take: Track
    shared: tuple[bool, ...]
    same_outer: bool


def capture(name, base, take):
    """Record identity before freezing the notes for later playback."""
    shared = tuple(a is b for a, b in zip(base, take, strict=True))
    return Scene(
        name, tuple(map(tuple, base)), tuple(map(tuple, take)), shared, base is take
    )


def plan():
    base = [[60, 64, 67], [55, 59, 62]]
    take = base.copy()
    yield capture("start", base, take)
    yield capture("outer", base, take)
    yield capture("inner", base, take)
    yield capture("predict", base, take)

    take[0][1] = 63
    yield capture("lower", base, take)
    yield capture("both", base, take)

    base[0][1] = 64
    yield capture("restore", base, take)
    take[0] = take[0].copy()
    yield capture("split", base, take)
    yield capture("equal", base, take)

    take[0][1] = 63
    yield capture("edit", base, take)
    yield capture("solo", base, take)
    yield capture("last", base, take)

    take[1].append(65)
    yield capture("append", base, take)
    yield capture("finish", base, take)


def phrase(track):
    """Play each chord in list order. The last eighth is free for an extra note."""
    for index, note in enumerate(track[0]):
        yield index * BEAT, 0, index, note
    for index, note in enumerate(track[1]):
        yield 3 * BEAT + index * BEAT // 2, 1, index, note
