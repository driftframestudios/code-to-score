"""Pair notes with accents. The rhythm section keeps its own clock.

>>> record(stream, "FACED", (2, 1, 1, 2)).notes
'FACE'
>>> record(checked, "FACED", (2, 1, 1, 2)).notes
''
>>> record(defaults, "FACED", (2, 1, 1, 2)).notes
'FACED'
"""

from dataclasses import dataclass
from inspect import getsource
from textwrap import dedent

NOTES = "FACED"
SHORT = (2, 1, 1, 2)
FULL = (*SHORT, 1)


def shortest(notes, accents, play):
    pairs = zip(notes, accents, strict=False)
    for note, level in pairs:
        play(note, level)


def stream(notes, accents, play):
    pairs = zip(notes, accents, strict=True)
    for note, level in pairs:
        play(note, level)


def checked(notes, accents, play):
    pairs = zip(notes, accents, strict=True)
    score = tuple(pairs)
    for note, level in score:
        play(note, level)


def defaults(notes, accents, play):
    levels = iter(accents)
    for note in notes:
        level = next(levels, 1)
        play(note, level)


@dataclass(frozen=True)
class Recording:
    events: tuple[tuple[str, int], ...]
    mismatch: bool

    @property
    def notes(self):
        return "".join(n for n, _ in self.events)


def record(method, notes, accents):
    """Capture calls already made when strict zip detects an unequal input."""
    events = []

    def play(note, level):
        events.append((note, level))

    try:
        method(notes, accents, play)
    except ValueError:
        # The film supplies literal strings and integer tuples. Only strict zip can fail.
        return Recording(tuple(events), True)
    return Recording(tuple(events), False)


@dataclass(frozen=True)
class Scene:
    first: str
    last: str
    hint: str
    code: str
    focus: int
    section: str
    accents: tuple[int, ...]
    take: Recording
    fills: bool


def shot(method, accents, section, first, last, hint, line):
    body = dedent("\n".join(getsource(method).splitlines()[1:]))
    header = f'notes = "{NOTES}"\naccents = {list(accents)}\n'
    code = header + body
    (focus,) = (
        i
        for i, row in enumerate(code.splitlines())
        if row.strip().startswith((line + " ", line + "("))
    )
    return Scene(
        first,
        last,
        hint,
        code,
        focus,
        section,
        accents,
        record(method, NOTES, accents),
        method is defaults,
    )


def plan():
    return (
        shot(
            shortest,
            FULL,
            "open",
            "Why did the duet",
            "end early?",
            "Listen for the high D on beat five.",
            "notes",
        ),
        shot(
            shortest,
            SHORT,
            "open",
            "One accent",
            "goes missing",
            "The answer keeps playing. Where did D go?",
            "accents",
        ),
        shot(
            shortest,
            FULL,
            "verse",
            "Pair notes",
            "with accents",
            "1 plays softly. 2 gives the note more weight.",
            "play",
        ),
        shot(
            shortest,
            SHORT,
            "verse",
            "Stop at the",
            "shorter input",
            "zip stops when it runs out of accents.",
            "pairs",
        ),
        shot(
            stream,
            SHORT,
            "break",
            "Ask for",
            "equal lengths",
            "Python checks the lengths as it reads the pairs.",
            "pairs",
        ),
        shot(
            stream,
            SHORT,
            "break",
            "Four notes",
            "get through",
            "Asking for pair five raises ValueError.",
            "for",
        ),
        shot(
            stream,
            SHORT,
            "build",
            "Can Python",
            "take them back?",
            "The error leaves the first four notes in the recording.",
            "play",
        ),
        shot(
            checked,
            SHORT,
            "build",
            "Check before",
            "playing",
            "Build the tuple before playing the first note.",
            "score",
        ),
        shot(
            checked,
            FULL,
            "drop",
            "Restore the",
            "last accent",
            "Now the whole phrase passes the check.",
            "accents",
        ),
        shot(
            checked,
            SHORT,
            "drop",
            "A required",
            "accent",
            "One missing value holds back the entire lead.",
            "score",
        ),
        shot(
            defaults,
            SHORT,
            "drop",
            "An optional",
            "accent",
            "Let the notes decide how long the phrase lasts.",
            "for",
        ),
        shot(
            defaults,
            SHORT,
            "bridge",
            "Give D a",
            "soft landing",
            "next() returns 1 when the accents run out.",
            "level",
        ),
        shot(
            defaults,
            (*FULL, 2),
            "bridge",
            "One extra",
            "accent",
            "The loop ends with D. The spare 2 stays unused.",
            "for",
        ),
        shot(
            shortest,
            SHORT,
            "close",
            "Stop",
            "early",
            "The loop plays every complete pair.",
            "pairs",
        ),
        shot(
            stream,
            SHORT,
            "close",
            "Check as",
            "you go",
            "The error comes after the fourth call to play.",
            "play",
        ),
        shot(
            checked,
            SHORT,
            "close",
            "Check the",
            "whole phrase",
            "The error comes before the first call to play.",
            "score",
        ),
        shot(
            defaults,
            SHORT,
            "close",
            "Let the melody",
            "finish",
            "The default gives D its missing accent.",
            "level",
        ),
    )
