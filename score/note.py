"""Compile the editable Python calls into a closed set of playable outcomes."""

from inspect import getsourcelines

LIMIT = 12
INTERVALS = {"Fifth up": 7, "Fourth down": -5}


def transpose(pitch: int, *, semitones: int) -> int:
    """Move one pitch by up to an octave. A shared shift preserves the interval.

    >>> call, answer = 73, 61
    >>> call, transpose(answer, semitones=7)
    (73, 68)
    >>> tuple(transpose(n, semitones=7) for n in (call, answer))
    (80, 68)
    """
    if type(semitones) is not int or abs(semitones) > LIMIT:
        raise ValueError("Choose a whole number from −12 through 12.")
    if type(pitch) is not int or not 0 <= pitch <= 127 or not 0 <= pitch + semitones <= 127:
        raise ValueError("Keep both pitches within MIDI 0–127.")
    return pitch + semitones


def suggestions(shift: int) -> dict[str, int]:
    """Offer intervals from the draft, within one octave of the source pitch.

    >>> shift = suggestions(0)["Fifth up"]
    >>> 73, transpose(61, semitones=shift), 66
    (73, 68, 66)
    """
    if type(shift) is not int or abs(shift) > LIMIT:
        raise ValueError("Start with a shift from −12 through 12 semitones.")
    return {
        request: shift + interval
        for request, interval in INTERVALS.items()
        if abs(shift + interval) <= LIMIT
    }


def snare(*, echo: bool) -> str:
    """Select the attack alone or the attack and both echoes."""
    if type(echo) is not bool:
        raise ValueError("Choose True or False.")
    return "echo" if echo else "dry"


def choices(sound: str) -> list[dict]:
    """Bind each editable literal to its call and the resulting sample key."""
    if sound in ("dry", "echo"):
        return [
            {"call": f"snare(echo={echo})", "key": snare(echo=echo), "value": int(echo)}
            for echo in (False, True)
        ]
    voice, raw = sound.split("-")
    pitch = int(raw)
    return [
        {
            "call": f"transpose({pitch}, semitones={delta})",
            "key": f"{voice}-{transpose(pitch, semitones=delta)}",
            "value": delta,
        }
        for delta in range(-LIMIT, LIMIT + 1)
    ]


def source(fn):
    lines, start = getsourcelines(fn)
    return {
        "span": f"score/note.py · lines {start}–{start + len(lines) - 1}",
        "code": "".join(lines),
    }
