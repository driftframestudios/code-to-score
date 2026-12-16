"""Keep a four-note search inside one reviewed source, even at a bar line."""

from collections.abc import Iterator
from dataclasses import dataclass

from .library import MAX_NOTES

MOTIF_NOTES = 4


@dataclass(frozen=True)
class Chunks:
    """Size and overlap count attacks. The final chunk may be shorter."""

    size: int
    overlap: int

    def __post_init__(self):
        if type(self.size) is not int or not MOTIF_NOTES <= self.size <= MAX_NOTES:
            raise ValueError(f"Choose a chunk size of {MOTIF_NOTES} to {MAX_NOTES} notes.")
        if type(self.overlap) is not int or not 0 <= self.overlap < self.size:
            raise ValueError("Choose a nonnegative overlap smaller than the chunk.")

    def bounds(self, length: int) -> Iterator[tuple[int, int]]:
        """Skip tails too short for a query. Stop after the final covered note."""
        for start in range(0, length - MOTIF_NOTES + 1, self.size - self.overlap):
            stop = min(length, start + self.size)
            yield start, stop
            if stop == length:
                break

    def spans(self, length: int) -> Iterator[tuple[int, int]]:
        """Keep the first owner of each four-note occurrence.

        >>> list(Chunks(8, 2).bounds(12))
        [(0, 8), (6, 12)]
        >>> (5, 9) in Chunks(8, 2).spans(12)
        False
        >>> (5, 9) in Chunks(8, 3).spans(12)
        True
        """
        next_start = 0
        for left, right in self.bounds(length):
            end = right - MOTIF_NOTES + 1
            for start in range(max(left, next_start), end):
                yield start, start + MOTIF_NOTES
            next_start = end


# Limit the parent to eight attacks. Three shared notes cover every way
# a four-note query can straddle a cut, regardless of the rhythm.
MOTIF_CHUNKS = Chunks(8, MOTIF_NOTES - 1)


def pitch_match(notes, query, *, transpose: bool) -> bool:
    """A transposition uses one fixed shift for all pitches, including repeats."""
    if not notes or len(notes) != len(query):
        return False
    shift = notes[0] - query[0] if transpose else 0
    return all(n - q == shift for n, q in zip(notes, query, strict=True))
