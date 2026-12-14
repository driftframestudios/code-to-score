"""Window Seat. One shared rhythm per pair of bars, with separate voicings."""

from dataclasses import dataclass
from inspect import getsource
from textwrap import dedent

from .reference.duet import GUITAR, PLUCKS, voices
from .reference.lesson import STEP_SAMPLES, STEPS_PER_BAR

BAR = STEP_SAMPLES * STEPS_PER_BAR
FORM = (
    (1, "Guitar call"),
    (9, "Glass reply"),
    (25, "Saw bass"),
    (41, "Keys alone"),
    (49, "Two-step"),
    (65, "Both parts"),
    (81, "Trading fours"),
    (89, "Rim echo"),
)
LENGTH = 96


def exclusive(slot, guitar, plucks):
    if slot in guitar:
        yield "guitar"
    elif slot in plucks:
        yield "pluck"


RULES = {"if": voices, "elif": exclusive}


def compile_rule(rule):
    """Export the actual branches and all local membership outcomes.

    >>> compile_rule(voices)["outcomes"][3]
    ('guitar', 'pluck')
    >>> compile_rule(exclusive)["outcomes"][3]
    ('guitar',)
    """
    source = getsource(rule)
    return {
        "body": dedent(source[source.index("    if slot") :]).rstrip(),
        "outcomes": [
            tuple(rule(0, (0,) if mask & 1 else (), (0,) if mask & 2 else ()))
            for mask in range(4)
        ],
    }


@dataclass(frozen=True)
class Rhythm:
    guitar: tuple[int, ...] = GUITAR
    plucks: tuple[int, ...] = PLUCKS
    branch: str = "if"

    def __post_init__(self):
        if self.branch not in RULES:
            raise ValueError("Choose if or elif for the second condition.")
        for slots in (self.guitar, self.plucks):
            if (
                type(slots) is not tuple
                or any(type(i) is not int or i not in range(8) for i in slots)
                or tuple(sorted(set(slots))) != slots
            ):
                raise ValueError("Use ordered, distinct eighths from 0 through 7.")


def rhythm(bar):
    """Use one-based bar numbers in the score and the control labels."""
    if bar < 9:
        return Rhythm(plucks=())
    if bar < 25:
        return Rhythm() if bar <= 16 else Rhythm(GUITAR, (1, 4, 5, 7))
    if bar < 41:
        return Rhythm(() if bar < 33 else (0, 6), (0, 3, 5, 7))
    if bar < 49:
        return Rhythm((), ())
    if bar < 65:
        return Rhythm((0, 3, 5), (1, 3, 6) if bar < 57 else (1, 2, 5, 7))
    if bar < 81:
        return Rhythm(GUITAR, GUITAR if bar < 73 else (0, 2, 3, 6, 7))
    if bar < 89:
        return Rhythm(plucks=()) if bar < 85 else Rhythm(guitar=())
    return Rhythm((0, 3, 6), (1, 4)) if bar < 93 else Rhythm((0, 6), (3,))


# Bass, upper voicing and the answering contour. The first reply takes the guitar top.
HARMONY = (
    ("F♯maj7", 42, (53, 58, 66, 73), (73, 78, 70, 73, 77)),
    ("Bmaj7", 35, (54, 59, 63, 70), (70, 75, 78, 73, 71)),
    ("G♯m7", 32, (54, 59, 63, 68), (68, 75, 71, 78, 75)),
    ("C♯7", 37, (53, 59, 61, 68), (68, 73, 77, 80, 71)),
)


def harmony(bar):
    name, root, chord, notes = HARMONY[(bar - 1) % 4]
    if bar > 8 and bar % 8 == 5 and not 41 <= bar <= 48:
        name, root = "D♯m9", 39
    if bar % 8 in (6, 7, 0):
        notes = (notes[0], notes[2], notes[1], notes[4], notes[3])
    return name, root, chord, notes
