"""Develop Deadline's four-note timing study into a 32-bar two-step arrangement."""

from dataclasses import replace
from itertools import groupby

from tools.scores import cells
from tools.scores import perform as original
from tools.scores.chart import Cell

TIPS = {
    "On time": "The fourth pluck lands just before the last guitar note.",
    "Late": "The last note misses its deadline by one millisecond.",
    "Chase": "Follow the plucks as the kick moves between beats.",
    "Crossfade": "The plucks fade back and the guitar takes the lead.",
    "Return": "The missing note returns over the full band.",
    "Counterpoint": "The guitar answers the rising plucks in reverse.",
    "Rush": "Listen for the snare answering each short run.",
    "Button": "A final F♯ leads back into the first bar.",
}

# Chord index, then sixteenth-note positions for each degree of the opening pluck.
# The two chords share F♯, A♯ and C♯. The high E♯ returns over F♯ major.
PARTS = {
    "Chase": (
        (0, "0121", (0, 3, 8, 11)),
        (1, "201", (2, 5, 10)),
        (0, "01202", (0, 3, 6, 9, 14)),
        (1, "210", (2, 7, 10)),
    ),
    "Crossfade": (
        (1, "201", (0, 5, 12)),
        (0, "12", (3, 10)),
        (1, "0", (6,)),
        (0, "", ()),
    ),
    "Return": (
        (0, "0123", (0, 4, 7, 12)),
        (1, "210", (2, 5, 10)),
        (0, "01232", (0, 3, 6, 10, 14)),
        (1, "120", (1, 6, 11)),
        (0, "10231", (0, 3, 6, 9, 13)),
        (0, "3210", (0, 3, 7, 12)),
    ),
    "Counterpoint": (
        (1, "012", (0, 2, 5)),
        (0, "0123", (0, 2, 4, 6)),
        (1, "102", (0, 2, 5)),
        (0, "123", (0, 3, 6)),
        (1, "012", (1, 3, 5)),
        (0, "0123", (0, 2, 4, 6)),
    ),
    "Rush": (
        (0, "3012", (0, 3, 6, 9)),
        (1, "0121", (0, 2, 5, 8)),
        (0, "01232", (0, 2, 4, 6, 9)),
        (1, "20102", (0, 3, 4, 7, 9)),
        (0, "31210", (0, 2, 4, 6, 8)),
        (1, "210", (0, 2, 5)),
    ),
    "Button": (
        (1, "2012", (0, 3, 6, 11)),
        (0, "3210", (0, 3, 7, 14)),
    ),
}
KICKS = {
    "Chase": ((0, 5, 10), (0, 3, 9, 13)),
    "Crossfade": ((0, 11), (0, 7)),
    "Return": ((0, 5, 8, 13), (0, 3, 7, 10, 15)),
    "Counterpoint": ((0, 6, 11), (0, 7, 10)),
    "Rush": ((0, 3, 6, 10), (0, 4, 8, 11, 14)),
    "Button": ((0, 3, 6, 11), (0, 7, 14)),
}


def chart() -> tuple[Cell, ...]:
    """Keep the film's four bars intact, then reuse its plucks on a new grid.

    >>> notes = chart()
    >>> len(notes), len(notes[1].melody), len(notes[3].melody)
    (32, 1, 0)
    >>> notes[12].melody[-1][:2], notes[-1].melody[-1][:2]
    ((1.5, 77), (1.75, 66))
    """
    opening = cells("deadline")
    tones = tuple(p for cell in opening[:2] for _, p, _ in cell.melody)
    song = list(opening)
    for role, rows in PARTS.items():
        for i, (chord, degrees, steps) in enumerate(rows):
            melody = tuple(
                (slot / 8, tones[int(degree)], 0.46)
                for slot, degree in zip(steps, degrees, strict=True)
            )
            snare = (8,) if role == "Crossfade" else (4, 12)
            if role == "Button" and i:
                snare = (3, 7)
            song.append(
                replace(
                    opening[chord],
                    role=role,
                    kick=KICKS[role][i % 2],
                    snare=snare,
                    melody=melody,
                )
            )
    return tuple(song)


def perform(emit):
    """Reuse every voice from the film. The final pickup rings into the desk's fade."""
    from .band import percussion

    song = chart()
    notes, bass, pads, kit = {}, {}, {}, {}
    # The original kit preserves the written order, including simultaneous hits.
    drum_names = (name for _, name, *_ in percussion(49))

    def collect(track, wave, at, level, pan, voice, pitch):
        emit(track, wave, at, level, pan, voice, pitch)
        if at >= 4:
            return
        strike = (track, wave, level, pan, voice, pitch)
        if voice in ("deadline-pluck", "deadline-guitar"):
            notes[pitch] = strike
        elif voice == "deadline-pad":
            pads.setdefault(int(at / 2), []).append(strike)
        elif voice == "deadline-bass":
            bass.setdefault(int(at / 2), []).append(strike)
        elif track == 3 and at < 2:
            name = next(drum_names)
            if name not in kit or level > kit[name][2]:
                kit[name] = strike

    original("deadline", collect)
    kick, snare, brush, hat = (kit[name] for name in ("kick", "snare", "brush", "hat"))
    roots = {cell.root: i for i, cell in enumerate(song[:2])}

    def hit(strike, at, gain=1.0, pan=None):
        track, wave, level, side, voice, pitch = strike
        emit(track, wave, at, level * gain, side if pan is None else pan, voice, pitch)

    by_role = groupby(enumerate(song[4:], start=4), key=lambda entry: entry[1].role)
    for role, section in by_role:
        rows = tuple(section)
        for i, (bar, cell) in enumerate(rows):
            chord = roots[cell.root]
            start = 2 * bar
            final = bar == len(song) - 1
            if role != "Button" and not (role == "Rush" and i >= 4):
                for pad in pads[chord]:
                    hit(pad, start, 1.15 if role == "Crossfade" else 0.95)
            for j, (at, pitch, _) in enumerate(cell.melody):
                level = (0.8 - 0.24 * i) if role == "Crossfade" else 0.89
                hit(notes[pitch], start + at, level, 0.16 if not j % 2 else 0.29)
            if role == "Counterpoint":
                for j, (_, pitch, _) in enumerate(reversed(cell.melody)):
                    hit(notes[pitch - 12], start + 1 + j * 0.25, 1.6, -0.36)
            elif not final:
                guitar = cell.chord if i % 2 else cell.chord[::-1]
                for step, pitch in zip((2, 6, 9, 13), guitar, strict=True):
                    if role == "Rush" and step > 9:
                        continue
                    level = 1 + 0.23 * i if role == "Crossfade" else 0.93
                    hit(notes[pitch], start + step / 8, level)
            for j, step in enumerate(cell.kick):
                at = start + step / 8
                hit(kick, at, 1 if step == 0 or final else 0.84)
                hit(bass[chord][3 if final and step == 14 else j % 4], at, 0.94)
            for step in cell.snare:
                hit(snare, start + step / 8)
            if final:
                continue
            for j in range(8):
                at = start + j / 4
                hit(brush, at, 0.75 if j % 2 == 0 else 1.0)
                if role != "Crossfade" or j % 2:
                    hit(hat, at + 0.145)
            if role == "Rush" or (i == len(rows) - 1 and role != "Button"):
                count = 6 if role == "Rush" and i >= 4 else 3
                for j in range(count):
                    at = start + 1.5 + 0.5 * j / count
                    hit(hat if j % 2 == 0 else snare, at, 0.27 + j * 0.06, 0.3 - j * 0.1)
