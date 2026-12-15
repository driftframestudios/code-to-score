"""Scores and edit points for the nine Learn by Playing interludes."""

from dataclasses import dataclass
from typing import Literal, NamedTuple

# Separate the bass note from the four keys. These voicings set the lead register too.
CHORDS = {
    "F#m": (30, (57, 61, 64, 68)),
    "Gm": (31, (58, 62, 65, 69)),
    "Bm": (35, (54, 57, 62, 66)),
    "Dm": (38, (53, 57, 60, 64)),
    "Em": (40, (55, 59, 62, 66)),
    "D": (38, (54, 57, 61, 64)),
    "A": (33, (56, 59, 61, 64)),
    "B": (35, (54, 58, 63, 66)),
    "C": (36, (55, 59, 62, 64)),
    "Am": (33, (55, 59, 60, 64)),
    "G": (31, (54, 57, 59, 62)),
    "F": (29, (57, 60, 64, 67)),
    "F#": (30, (53, 58, 61, 68)),
    "D#m": (39, (54, 58, 61, 65)),
    "C#": (37, (53, 59, 63, 68)),
    "G#m": (32, (54, 59, 63, 70)),
    "Bb": (34, (53, 57, 60, 62)),
}


BAR_SECONDS = 2
ANSWER = (0, 2, 1, 3, 2, 1, 2, 1)


class Cut(NamedTuple):
    film_start: int
    cue_start: int
    seconds: int


@dataclass(frozen=True)
class Cue:
    """All offsets use seconds. A stable film number seeds the kit independently."""

    number: int
    chords: tuple[str, str, str, str]
    lead: str
    onsets: tuple[float, float, float, float]
    kicks: tuple[float, ...]
    beat: Literal["half", "straight", "triplet"]
    answer: str
    master_db: float
    cuts: tuple[Cut, ...]
    hat_delay: float = 0

    def bars(self):
        """Repeat the opening and land on the first chord in bar eight.

        >>> CUES["follow-the-beat"].bars()
        ('D', 'F#m', 'Bm', 'A', 'D', 'F#m', 'Bm', 'D')
        """
        return self.chords + self.chords[:3] + self.chords[:1]

    def kick_times(self, bar):
        if bar == 7:
            return (0,)
        return (0, 1.375) if bar in (0, 3) else self.kicks

    def melody(self, bar):
        """Keep each onset attached to its original chord index, even through a rest."""
        if bar in (0, 4, 7):
            order = (2, 1, 3, 0)
        else:
            order = (1, 3, 2, 1) if bar % 2 else (3, 1, 0, 2)
        for i, (at, tone) in enumerate(zip(self.onsets, order, strict=True)):
            if (bar == 7 and i > 0) or (bar in (0, 3) and i == 2):
                continue
            yield at, tone, (-1) ** i


CUES = {
    "follow-the-beat": Cue(
        1,
        ("D", "F#m", "Bm", "A"),
        "gaze",
        (0, 1, 1.375, 1.75),
        (0, 0.875, 1.375, 1.75),
        "half",
        "silk",
        0.2,
        (Cut(0, 0, 8), Cut(28, 4, 4), Cut(40, 4, 12)),
        hat_delay=0.018,
    ),
    "make-it-yours": Cue(
        2,
        ("Em", "D", "Bm", "A"),
        "hollow",
        (0, 0.375, 0.625, 1.5),
        (0, 0.5, 1, 1.5),
        "straight",
        "finger",
        -0.3,
        (Cut(32, 4, 12),),
    ),
    "two-slots": Cue(
        3,
        ("D#m", "F#", "B", "C#"),
        "finger",
        (0, 0.5, 1.25, 1.75),
        (0, 0.625, 1.375),
        "triplet",
        "silk",
        0.1,
        (Cut(0, 0, 8), Cut(28, 4, 12)),
    ),
    "neon-rain": Cue(
        4,
        ("D", "D", "B", "C"),
        "chime",
        (0, 0.75, 1.125, 1.75),
        (0, 0.75, 1.25, 1.75),
        "half",
        "finger",
        -0.35,
        (Cut(12, 0, 8), Cut(40, 12, 4)),
    ),
    "one-millisecond": Cue(
        5,
        ("F#", "D#m", "G#m", "C#"),
        "electric",
        (0, 0.333, 0.833, 1.5),
        (0, 2 / 3, 1.5),
        "triplet",
        "silk",
        0.3,
        (Cut(0, 0, 8), Cut(24, 8, 4), Cut(32, 4, 12)),
    ),
    "the-missing-pluck": Cue(
        6,
        ("C", "Am", "F", "G"),
        "silk",
        (0, 0.5, 1, 1.75),
        (0, 0.75, 1.125, 1.75),
        "half",
        "finger",
        0.25,
        (Cut(4, 0, 8), Cut(16, 4, 8), Cut(40, 8, 8)),
        hat_delay=0.018,
    ),
    "twice-the-input": Cue(
        7,
        ("Dm", "Bb", "Gm", "A"),
        "ember",
        (0, 0.625, 1.375, 1.75),
        (0, 0.375, 0.875, 1.5),
        "straight",
        "silk",
        0.35,
        (Cut(0, 0, 4), Cut(32, 4, 12)),
        hat_delay=0.018,
    ),
    "measure-the-music": Cue(
        8,
        ("G", "Em", "C", "D"),
        "finger",
        (0, 0.25, 1.25, 1.5),
        (0, 0.5, 0.875, 1.375, 1.75),
        "straight",
        "finger",
        0,
        (Cut(0, 0, 4), Cut(10, 2, 6), Cut(28, 8, 4), Cut(40, 4, 12)),
    ),
    "the-score-is-the-camera": Cue(
        9,
        ("F#", "D#m", "B", "C#"),
        "chime",
        (0, 0.375, 1, 1.75),
        (0, 0.5, 1, 1.5),
        "straight",
        "silk",
        -0.35,
        (Cut(4, 0, 4), Cut(12, 4, 4), Cut(26, 2, 2), Cut(28, 4, 12)),
    ),
}
