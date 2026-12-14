"""A musical pulse, a chord book and a motif stay independent of the chosen voice."""

from dataclasses import dataclass

from order import GRID


@dataclass(frozen=True)
class Arrangement:
    meter: str
    groups: tuple[int, ...]  # Eighth notes in each pulse.
    bars: int
    motif: tuple[tuple[int, int], ...]  # grid position and MIDI note
    chords: tuple[tuple[int, ...], ...]  # bass, then upper voices

    @property
    def bar_ms(self):
        return sum(self.groups) * GRID

    @property
    def scene_ms(self):
        return self.bar_ms * self.bars


# The second note moves. Its neighbors leave space on either side.
HALO = Arrangement(
    "4/4",
    (2, 2, 2, 2),
    2,
    ((0, 66), (2, 76), (4, 69), (6, 71), (7, 69)),
    (
        (38, 50, 54, 57, 64),  # Dadd9
        (37, 49, 52, 57, 64),  # A/C#
        (35, 47, 54, 57, 62, 64),  # Bm7 add 11
        (31, 50, 54, 57, 59),  # Gmaj9
        (30, 49, 52, 57, 61),  # F#m7
        (33, 52, 55, 59, 62),  # A9sus4
        (40, 50, 54, 55, 59),  # Em9
        (38, 49, 54, 57, 64),  # Dmaj9
    ),
)

VELVET = Arrangement(
    "6/8",
    (3, 3),
    3,
    ((0, 63), (2, 72), (4, 67), (5, 65)),
    (
        (32, 48, 55, 58, 63),  # Abmaj9
        (36, 46, 51, 55, 62),  # Cm9
        (29, 48, 51, 55, 56),  # Fm9
        (37, 48, 53, 56, 63),  # Dbmaj9
        (34, 49, 53, 56, 60),  # Bbm9
        (39, 49, 53, 56, 60),  # Eb13sus4
        (30, 49, 53, 56, 58),  # Gbmaj9
        (32, 48, 53, 58, 63),  # Ab6/9
    ),
)
ARRANGEMENTS = {"halo": HALO, "velvet": VELVET}
