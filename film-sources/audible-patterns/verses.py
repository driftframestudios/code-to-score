"""Give a preview and a player a short phrase. Both read left to right.

>>> notes = verse("ACD")
>>> next(notes)
'A'
>>> "".join(notes)
'CD'
>>> next(notes, "end")
'end'
>>> next(notes, "end")
'end'
"""

from dataclasses import dataclass
from inspect import getsource
from textwrap import dedent

LINE = "ACDFEDCA"


def verse(line):
    yield from line


def opening(line):
    notes = (n for n in line)
    preview = "".join(notes)
    player = "".join(notes)
    return preview, player


def shared(line):
    notes = verse(line)
    preview = "".join(notes)
    player = "".join(notes)
    return preview, player


def one_each(line):
    notes = verse(line)
    preview = next(notes)
    player = next(notes)
    return preview, player


def remainder(line):
    notes = verse(line)
    preview = next(notes)
    player = "".join(notes)
    return preview, player


def same_cursor(line):
    notes = verse(line)
    preview = "".join(notes)
    again = iter(notes)
    player = "".join(again)
    return preview, player


def fresh(line):
    preview = "".join(verse(line))
    player = "".join(verse(line))
    return preview, player


def spent_source(line):
    source = iter(line)
    preview = "".join(verse(source))
    player = "".join(verse(source))
    return preview, player


def saved(line):
    take = tuple(verse(line))
    preview = "".join(take)
    player = "".join(take)
    return preview, player


def live_edit(line):
    preview = "".join(verse(line))
    line[-1] = "F"
    player = "".join(verse(line))
    return preview, player


def saved_edit(line):
    take = tuple(verse(line))
    preview = "".join(take)
    line[-1] = "F"
    player = "".join(take)
    return preview, player


@dataclass(frozen=True)
class Scene:
    title: str
    accent: str
    hints: tuple[str, str]
    section: str
    code: str
    rows: tuple[int, int]
    heard: tuple[str, str]


def scene(read, title, accent, before, after, section):
    # Show the executed statements in a single session. Each edit gets a new list.
    body = dedent("\n".join(getsource(read).splitlines()[1:-1]))
    if read in (opening, shared, fresh, live_edit, saved_edit):
        body = f'line = list("{LINE}")\n' + body
    if read is shared:
        body = getsource(verse) + "\n" + body
    lines = body.splitlines()

    def row(name):
        return next(i for i, line in enumerate(lines) if line.startswith(name + " ="))

    return Scene(
        title,
        accent,
        (before, after),
        section,
        body,
        (row("preview"), row("player")),
        read(list(LINE)),
    )


def plan():
    return (
        scene(
            opening,
            "Why did the second",
            "verse vanish?",
            "The preview joins the notes into one string.",
            "The player gets an empty string. The drums carry on.",
            "hook",
        ),
        scene(
            shared,
            "One",
            "generator",
            "Each call to verse creates a generator.",
            "Both reads used the same one. It’s exhausted.",
            "verse",
        ),
        scene(
            one_each,
            "Ask for",
            "one note",
            "The first next() returns A and pauses the generator.",
            "The next call continues at C.",
            "air",
        ),
        scene(
            remainder,
            "Play",
            "what’s left",
            "The preview takes just the opening A.",
            "The player starts on C and plays the remaining notes.",
            "verse",
        ),
        scene(
            same_cursor,
            "Can iter()",
            "rewind it?",
            "The preview reaches the end again.",
            "iter(notes) returns the same generator at the end.",
            "turn",
        ),
        scene(
            fresh,
            "Start a",
            "fresh pass",
            "Read the phrase from a list.",
            "A new generator can read the list from the start.",
            "hook",
        ),
        scene(
            spent_source,
            "Check the",
            "input",
            "This time the source is an iterator over the list.",
            "The new generator starts with an exhausted iterator.",
            "turn",
        ),
        scene(
            saved,
            "Save the",
            "phrase",
            "Collect the short verse in a tuple before listening.",
            "Each pass over the tuple starts on A.",
            "lift",
        ),
        scene(
            live_edit,
            "Change the",
            "last note",
            "Listen for A at the end of the preview.",
            "The new generator reads the edit. The ending rises to F.",
            "lift",
        ),
        scene(
            saved_edit,
            "Keep the",
            "first ending",
            "Save the notes before changing the list.",
            "The tuple still ends on A. The list ends on F.",
            "lift",
        ),
        scene(
            shared,
            "One pass",
            "only",
            "Listen once more to the whole verse.",
            "The preview used every note. The player gets none.",
            "close",
        ),
        scene(
            saved,
            "Play it",
            "again",
            "Save the take both listeners want to hear.",
            "The second verse plays all the way through.",
            "close",
        ),
    )
