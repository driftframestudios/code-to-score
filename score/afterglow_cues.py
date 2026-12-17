"""Super Reel by Driftframe Studios, Apache-2.0. See afterglow.md and reference/LICENSE.

Adapted from score_cues.py for the Afterglow instrument. Keep the original mixing
order, including echo offsets. Cue times are seconds within the master or dance tail.
"""

import math
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Literal

BEAT = 0.5
BAR = 4 * BEAT
BARS = 56
MASTER_SECONDS = int(BARS * BAR)
REVEAL = 44
RETURN = 8
FINAL_CHORD = 46
TAIL_SECONDS = 48
DANCE_BARS = round((FINAL_CHORD - RETURN) / BAR)
ARPEGGIO = (0, 1, 2, 1, 3, 2, 1, 2) * 2

# A phrase pairs each beat offset with a MIDI note. MIDI 66 is F-sharp above middle C.
Phrase = tuple[tuple[float, int], ...]
MELODIES = (
    ((0, 66), (0.75, 70), (1.5, 73), (2.75, 68)),
    ((0.5, 70), (1.25, 73), (2.5, 75), (3.25, 73)),
    ((0, 78), (1.5, 73), (2.25, 70), (3, 68)),
    ((0.5, 66), (1.75, 63), (3, 68)),
)


@dataclass(frozen=True)
class Note:
    voice: Literal[
        "bass",
        "pluck",
        "muted",
        "open",
        "pad",
        "pulsing pad",
        "wobble",
        "glide",
        "bell",
        "felt",
    ]
    pitch: int
    duration: float
    detune: int = 0


@dataclass(frozen=True)
class Cue:
    at: float
    sound: Note | Literal["kick", "rim", "clap", "open hat", "closed hat"]
    level: float
    pan: float = 0


def section(bar: int) -> Literal["breath", "closing", "chorus", "verse"]:
    if 20 <= bar < 22:
        return "breath"
    if bar >= BARS - 2:
        return "closing"
    return "chorus" if 22 <= bar < 52 else "verse"


def groove(bar: int, root: int, chord: tuple[int, ...], chorus: bool) -> Iterator[Cue]:
    base = bar * BAR
    drums = 0.92 if chorus else (0.74 if bar > 3 else 0.52)
    for beat in range(4):
        at = base + BEAT * beat
        yield Cue(at, "kick", drums)
        if beat in (1, 3):
            yield Cue(at, "rim", 0.63 if chorus else 0.46, -0.09)
    for step in range(8):
        hat = "open hat" if step == 7 and bar % 4 == 3 else "closed hat"
        yield Cue(base + step * BEAT / 2, hat, (0.092 if step % 2 else 0.060) * drums, 0.27)
    for beat, interval, length in (
        (0, 0, 0.43),
        (1.5, 12, 0.18),
        (2, 0, 0.39),
        (3.5, 7, 0.21),
    ):
        yield Cue(
            base + beat * BEAT + 0.014,
            Note("bass", root + interval, length),
            0.53 if chorus else 0.43,
        )
    for step, degree in enumerate((1, 2, 0, 3, 1, 2, 3, 0)):
        if step % 2 or chorus:
            pitch = chord[degree] + (12 if step % 2 else 0)
            guitar = Note("open" if chorus else "muted", pitch, 0.40)
            at = base + step * BEAT / 2 + 0.012
            yield Cue(at, guitar, 0.23 if step % 2 else 0.13, -0.46)
            yield Cue(at + 0.015, guitar, 0.12, 0.54)
            yield Cue(at + 0.155, guitar, 0.042, 0.72)


def phrase(bar: int, melody: Phrase | None = None) -> Iterator[Cue]:
    """Change the lead for this bar while preserving its rhythmic backing."""
    if bar not in range(BARS):
        raise ValueError(f"Choose a bar from 0 through {BARS - 1}")
    base = BAR * bar
    part = section(bar)
    minor = (bar // 2) % 2 == 1 and part != "closing"
    chord = (54, 58, 61, 63 if minor else 65)
    for index, pitch in enumerate(chord):
        for side in (-1, 1):
            pad = Note("pad", pitch + (12 if index == 0 and minor else 0), BAR + 0.13, side)
            yield Cue(
                base,
                pad,
                0.047 if part in ("breath", "closing") else 0.037,
                side * (0.32 + 0.14 * index),
            )
    if part == "closing":
        if bar == BARS - 2:
            for beat, pitch in ((0, 73), (0.75, 70), (2, 66)):
                yield Cue(base + beat * BEAT, Note("pluck", pitch, 1.5), 0.23)
            yield Cue(base, Note("bass", 42, 1.9), 0.49)
        else:
            yield Cue(base, Note("bass", 42, 1.9), 0.31)
            yield Cue(base + 0.03, Note("open", 61, 1.7), 0.16, 0.2)
        return
    if part == "breath":
        if bar == 20:
            for beat, pitch in ((0, 70), (1, 73), (1.75, 78)):
                yield Cue(base + beat * BEAT, Note("pluck", pitch, 0.6), 0.15, 0.12)
        return

    chorus = part == "chorus"
    yield from groove(bar, 39 if minor else 42, chord, chorus)
    if melody is None:
        melody = MELODIES[bar % len(MELODIES)]
    for beat, pitch in melody:
        at = base + beat * BEAT + (0.008 if beat % 1 else 0)
        pop = Note("pluck", pitch, 0.72)
        yield Cue(at, pop, 0.28 if chorus else 0.24, 0.06)
        yield Cue(at + 0.19, pop, 0.060, -0.51)
        yield Cue(at + 0.32, pop, 0.033, 0.62)
    if chorus and bar % 4 in (2, 3):
        answer = (73, 75, 78, 82) if bar % 4 == 2 else (80, 78, 75, 73)
        for j, pitch in enumerate(answer):
            yield Cue(
                base + j * BEAT / 2 + 1, Note("pluck", pitch, 0.45), 0.13, (-1) ** j * 0.36
            )
    if base in (REVEAL, REVEAL + BAR):
        for j, pitch in enumerate((66, 70, 73, 77, 78, 82)):
            yield Cue(
                base + j * BEAT / 4,
                Note("pluck", pitch, 0.55),
                0.18 + j * 0.006,
                (j - 2.5) * 0.19,
            )


def encore_cues(dance: Mapping[int, tuple[int, ...]] | None = None) -> Iterator[Cue]:
    """The tail starts at the end of the long cut. Its clock begins at zero."""
    for at, pitch in ((0.85, 78), (2.2, 73), (3.5, 80), (6.55, 82)):
        bell = Note("pluck", pitch, 1)
        yield Cue(at, bell, 0.145, 0.1)
        yield Cue(at + 0.27, bell, 0.04, -0.65)
    for pitch in (54, 61, 65, 70):
        for side in (-1, 1):
            yield Cue(5.8, Note("pad", pitch, 2.25, side), 0.032, side * 0.65)
    for bar in range(DANCE_BARS):
        yield from dance_bar(bar, dance.get(bar, ARPEGGIO) if dance else ARPEGGIO)
    for j, pitch in enumerate((54, 61, 66, 70, 73, 80)):
        yield Cue(
            FINAL_CHORD + 0.037 * j,
            Note("pad", pitch, 1.9, 1 if j % 2 else -1),
            0.086,
            (j - 2.5) / 4,
        )
    yield Cue(FINAL_CHORD, Note("bass", 42, 1.75), 0.51)


def dance_bar(bar: int, pattern: tuple[int, ...] = ARPEGGIO) -> Iterator[Cue]:
    at = RETURN + bar * BAR
    minor = bar % 4 in (2, 3)
    root = 39 if minor else 42
    notes = (63, 70, 73, 78) if minor else (66, 70, 73, 77)
    for beat in range(4):
        yield Cue(at + beat * BEAT, "kick", 0.91)
        if beat in (1, 3):
            yield Cue(at + beat * BEAT + 0.008, "clap", 0.58, 0.06)
            yield Cue(at + beat * BEAT + 0.033, "clap", 0.14, -0.43)
    for step in range(16):
        if step % 4 == 0 or (step % 2 and (step + bar) % 3):
            continue
        opened = step % 4 == 2
        yield Cue(
            at + step * BEAT / 4,
            "open hat" if opened else "closed hat",
            0.087 if opened else 0.035,
            (-1) ** (step // 2) * 0.45,
        )
    if bar % 4 == 3:
        yield Cue(at + 1.875, "clap", 0.26, -0.2)
    for beat, interval in (
        (0.5, 0),
        (1.375, 12),
        (1.75, 0),
        (2.5, 0),
        (3.25, 7),
        (3.75, 12),
    ):
        yield Cue(at + beat * BEAT, Note("bass", root + interval, 0.23), 0.66)
    for j, pitch in enumerate(notes):
        for side in (-1, 1):
            yield Cue(
                at,
                Note("pulsing pad", pitch - 12 if j else pitch, BAR + 0.08, side),
                0.053,
                side * 0.72,
            )
    for i, degree in enumerate(pattern):
        pitch = notes[degree] + (12 if (i // 4 + bar) % 4 == 3 else 0)
        arp = Note("pluck", pitch, 0.32)
        yield Cue(
            at + i * BEAT / 4, arp, 0.145 if i % 4 else 0.22, 0.50 * math.sin(i * 0.7)
        )
        yield Cue(at + i * BEAT / 4 + 0.188, arp, 0.046, -0.48 * math.sin(i * 0.7))
    if bar % 2 == 0:
        for i in (1, 3, 6):
            yield Cue(
                at + i * BEAT / 2, Note("open", notes[(bar + i) % 4], 0.36), 0.20, -0.62
            )
