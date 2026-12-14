"""Compare fixed, ordered phrases. Each note has an eighth-note start slot.

>>> totals(2, 1)
{'A': 11, 'B': 10}
>>> leaders(totals(1, 1))
['A', 'B']
"""

from dataclasses import dataclass

TARGET = ("FACG", (0, 2, 4, 6))
A = ("FACG", (0, 2, 5, 6))
B = ("FADG", (0, 2, 4, 6))
FIXED = (A[0], (0, 2, 4, 6))


def matches(xs, ys):
    pairs = zip(xs, ys, strict=True)
    return sum(x == y for x, y in pairs)


def score(take, pitch, timing):
    notes, slots = take
    p = matches(notes, TARGET[0])
    t = matches(slots, TARGET[1])
    return p * pitch + t * timing


def totals(pitch, timing, a=A):
    return {
        "A": score(a, pitch, timing),
        "B": score(B, pitch, timing),
    }


def leaders(points):
    best = max(points.values())
    tied = []
    for name, value in points.items():
        if value == best:
            tied.append(name)
    return tied


Phrase = tuple[str, tuple[int, ...]]


@dataclass(frozen=True)
class Scene:
    name: str
    label: str
    weights: tuple[int, int] | None = None
    a: Phrase = A

    @property
    def phrase(self):
        return {"Target": TARGET, "A": self.a, "B": B}[self.label]

    def results(self):
        if self.weights is None:
            return None
        return totals(*self.weights, a=self.a)


def plan():
    return (
        Scene("target", "Target"),
        Scene("grid", "Target"),
        Scene("late", "A"),
        Scene("other", "B"),
        Scene("notes", "A"),
        Scene("slots", "A"),
        Scene("check", "B"),
        Scene("rule", "A"),
        Scene("pitch", "A", (2, 1)),
        Scene("timing", "A", (1, 2)),
        Scene("best", "B", (1, 2)),
        Scene("equal", "A", (1, 1)),
        Scene("both", "B", (1, 1)),
        Scene("before", "A", (1, 2)),
        Scene("edit", "A", a=FIXED),
        Scene("after", "A", (1, 2), FIXED),
        Scene("winner", "A", (1, 2), FIXED),
        Scene("end", "A", (1, 2), FIXED),
    )
