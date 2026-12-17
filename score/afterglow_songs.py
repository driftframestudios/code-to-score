"""Original songs for the Afterglow bank. Each phrase owns its local clock."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

from .afterglow_cues import BAR, Cue, Note
from .reference.duet import GUITAR, PLUCKS, earlier


def reply_steps(bar: int) -> tuple[int, ...]:
    """Shift only the plucked answer when Rain Room reaches the third section.

    >>> GUITAR, reply_steps(11), reply_steps(12)
    ((0, 3, 6), (1, 4, 7), (0, 3, 6))
    """
    return earlier(PLUCKS) if 12 <= bar < 20 else PLUCKS


# Bass, close voicing and hook. Change the order at the second Black Ice drop.
ICE = (
    (30, (54, 57, 61, 64), (73, 69, 66, 64)),
    (38, (54, 57, 61, 62), (69, 73, 74, 69)),
    (37, (52, 56, 59, 61), (68, 71, 73, 64)),
    (40, (52, 56, 59, 66), (71, 68, 66, 64)),
)
RAIN = (
    (31, (54, 57, 59, 62), (71, 74, 69, 66)),
    (40, (55, 59, 62, 66), (67, 71, 74, 66)),
    (36, (52, 55, 59, 62), (67, 64, 71, 74)),
    (38, (54, 57, 62, 64), (69, 66, 74, 76)),
)


def black_ice(bar: int) -> Iterator[Cue]:
    """Swing short cowbell attacks against a legato bass and a shifting offbeat."""
    root, notes, hook = ICE[(bar + (2 if 24 <= bar < 32 else 0)) % 4]
    start = bar * BAR
    drive = 12 <= bar < 20 or 24 <= bar < 32
    exposed = bar < 4 or 20 <= bar < 24 or bar >= 38
    for j, p in enumerate(notes):
        yield Cue(
            start, Note("wobble", p, 1.94), 0.092 if drive else 0.064, (-1) ** j * 0.52
        )
    if 20 <= bar < 24:
        for j, degree in enumerate((2, 3, 1, 0)):
            yield Cue(start + j * 0.375, Note("open", notes[degree], 0.4), 0.29, 0.42)
    offsets = (0, 3, 6, 10, 13) if drive else (0, 3, 10)
    if bar % 4 == 3:
        offsets = (0, 3, 7, 8, 11, 14)
    for j, step in enumerate(offsets):
        at = start + step / 8 + 0.012 * (step % 2)
        pitch = hook[(j + (bar // 8)) % 4]
        bell = Note("bell", pitch, 0.32)
        yield Cue(at, bell, 0.23 if j else 0.31, -0.15)
        yield Cue(at + 0.188, bell, 0.078, 0.56)
        if drive and j % 2:
            yield Cue(at, Note("muted", pitch, 0.4), 0.21, -0.45)
    if exposed:
        return
    kicks = (0, 4, 8, 12) if drive else (0, 5, 11, 14)
    for step in kicks:
        yield Cue(start + step / 8, "kick", 0.88 if step == 0 else 0.76)
    for step in (4, 12) if drive else (8,):
        yield Cue(start + step / 8, "clap", 0.53)
    for j in (0, 6, 11) if drive else (0, 11):
        yield Cue(start + j / 8 + 0.013, Note("glide", root, 0.61), 0.65)
    for j in range(1, 16, 1 if 24 <= bar < 32 else 2):
        yield Cue(
            start + j / 8,
            "open hat" if j == 13 else "closed hat",
            0.064 if j % 2 else 0.035,
            -0.36,
        )
    if bar % 4 == 3:
        for i in range(6):
            yield Cue(start + 1.625 + i / 16, "clap", 0.042 + i * 0.023, i * 0.13 - 0.32)


def rain_room(bar: int) -> Iterator[Cue]:
    """Fingerpicked gaps become paired attacks, then a descending waterfall."""
    start = bar * BAR
    root, notes, hook = RAIN[bar % 4]
    cloud = 24 <= bar < 32 or 40 <= bar < 46
    falls = 20 <= bar < 24 or bar >= 40
    for j, p in enumerate(notes):
        yield Cue(start, Note("pad", p, 2.13, 1), 0.084, (-1) ** j * 0.58)
    if falls:
        for j in range(10):
            strike = Note("pluck", hook[(j // 2) % 4] + (12 if j % 2 == 0 else 0), 0.32)
            at = start + j / 6
            yield Cue(at, strike, 0.16 - j * 0.007, (-1) ** j * 0.5)
            yield Cue(at + 0.27, strike, 0.054, (-1) ** j * -0.45)
    else:
        # The guitar's four attacks frame the opening of Measure the music.
        steps = (0, 1, 5, 6) if bar < 4 else GUITAR
        for j, step in enumerate(steps):
            chord = Note("open", notes[(j + 1) % 4], 0.4)
            yield Cue(start + step / 4, chord, 0.38, -0.3)
            yield Cue(start + step / 4 + 0.015, chord, 0.19, 0.48)
            yield Cue(start + step / 4, Note("muted", hook[j], 0.4), 0.19, -0.46)
        if bar >= 4:
            for j, step in enumerate(reply_steps(bar)):
                lead = Note("pluck", hook[j], 0.32)
                yield Cue(start + step / 4, lead, 0.28, 0.32)
                yield Cue(start + step / 4 + 0.19, lead, 0.083, -0.62)
    if falls and not cloud:
        return
    for j in (0, 7, 11) if cloud else (0, 6, 8, 14):
        yield Cue(start + j / 8, "kick", 0.71 if cloud else 0.45)
    for j in (8,) if cloud else (0, 3, 6, 10, 13):
        yield Cue(start + j / 8, "rim", 0.5 if cloud else 0.23, -0.19)
    for j in (0, 8):
        yield Cue(
            start + j / 8 + 0.012,
            Note("glide" if cloud else "bass", root, 0.61 if cloud else 0.43),
            0.59,
        )
    for j in range(8):
        yield Cue(
            start + j / 4 + 0.008 * (j % 2), "closed hat", 0.039 if j % 2 else 0.07, 0.34
        )
    if cloud:
        for j in range(6):
            yield Cue(start + 1.5 + j / 12, "closed hat", 0.072, 0.45 - j * 0.18)


# The repeating figure starts on the third of each chord. On the second
# pass, shift one melody note by an octave without moving the other voices.
FOLDED_BPM = 160
FOLDED = (
    (40, (55, 59, 62, 66)),  # Em9
    (38, (54, 57, 62, 64)),  # Dadd9
    (36, (55, 59, 62, 64)),  # Cmaj9
    (35, (54, 57, 59, 62)),  # Bm7
    (36, (55, 59, 62, 64)),
    (38, (54, 57, 62, 64)),
    (40, (55, 59, 62, 66)),
    (35, (54, 59, 62, 64)),  # Em9/B
)


def ghost_steps(bar: int) -> tuple[int, ...]:
    """Double the last roll using alternate slots on a 32nd-note grid.

    >>> ghost_steps(26), ghost_steps(27)
    ((26, 28, 30), (26, 27, 28, 29, 30, 31))
    """
    return tuple(range(26, 32, 1 if bar % 4 == 3 else 2))


def folded_light(bar: int) -> Iterator[Cue]:
    """Keep the ostinato on a steady clock while the kit subdivides around it."""
    unit = 60 / FOLDED_BPM / 8
    start = 32 * bar * unit
    root, chord = FOLDED[bar % 8]
    rip = 16 <= bar < 32 or 40 <= bar < 56
    rest = 32 <= bar < 40 or bar >= 56
    # A 3 + 3 + 2 accent crosses the even eighths. Reverse the answering
    # half after the interlude, then stretch the figure over the last bars.
    figure = (0, 2, 1, 3, 1, 2, 3, 2)
    if 40 <= bar < 56:
        figure = (*figure[:4], *reversed(figure[4:]))
    if rest:
        figure = (0, 2, 1, 3)
    for i, degree in enumerate(figure):
        pitch = chord[degree] + (12 if i in (3, 6) and 8 <= bar < 56 else 0)
        at = start + i * (32 // len(figure)) * unit
        weight = 0.38 if i in (0, 3, 6) else 0.24
        key = Note("felt", pitch, 0.94)
        yield Cue(at, key, weight, -0.25)
        yield Cue(at + 0.155, key, weight * 0.21, 0.61)
    if bar >= 4:
        for k, pitch in enumerate(chord):
            yield Cue(start, Note("pad", pitch, 2.13, 1), 0.065, (-1) ** k * 0.54)
    if bar >= 8:
        # The high answer holds its shape through the break in the drums.
        for step, degree in ((6, 1), (18, 0), (24, 2)):
            t = start + step * unit
            yield Cue(t, Note("open", chord[degree] + 12, 0.4), 0.27, 0.34)
            yield Cue(t + 0.155, Note("muted", chord[degree], 0.4), 0.12, -0.45)
    if bar < 8 or rest:
        yield Cue(start + 0.013, Note("bass", root, 0.43), 0.39)
        return

    if not rip:
        kicks = (0, 14, 22)
    else:
        kicks = ((0, 10, 20), (0, 6, 14, 22), (0, 10, 18, 28), (0, 12, 20))[bar % 4]
    for i, step in enumerate(kicks):
        at = start + step * unit
        yield Cue(at, "kick", 0.84 if i == 0 else 0.67)
        if not i:
            yield Cue(at + 0.011, Note("glide", root, 0.61), 0.48)
        elif step >= 14:
            yield Cue(at + 0.008, Note("bass", root, 0.23), 0.51)
    for step in (8, 24) if rip else (16,):
        yield Cue(start + step * unit, "rim", 0.77)
        yield Cue(start + step * unit + 0.025, "rim", 0.22, -0.27)
    for step in range(0, 32, 2 if rip else 4):
        yield Cue(
            start + step * unit,
            "open hat" if step == 12 else "closed hat",
            0.037 if step % 4 else 0.064,
            0.31,
        )
    if rip:
        for step in (5, 13, 19, 21):
            yield Cue(start + step * unit, "rim", 0.16 if step == 13 else 0.085, -0.4)
        if bar >= 40 or bar % 2:
            for i, step in enumerate(ghost_steps(bar)):
                yield Cue(start + step * unit, "rim", 0.105 + 0.041 * i, -0.54 + 0.18 * i)
        if bar >= 40:
            for i in range(6):
                yield Cue(
                    start + (16 + 8 * i / 6) * unit, "closed hat", 0.057, 0.5 - i * 0.18
                )


SIGNAL_BPM = 128
# Each row pairs the walking bass, piano chord and a swung melody.
# E minor ninth, A thirteenth, D major ninth and B minor seventh.
HEAD = (
    ((40, 43, 47, 46), (55, 59, 62, 66), (67, 71, 74, 78, 76, 74, 71)),
    ((45, 49, 52, 39), (55, 61, 64, 66), (69, 73, 76, 79, 78, 76, 73)),
    ((38, 42, 45, 36), (54, 57, 61, 64), (74, 69, 66, 73, 71, 69, 66)),
    ((35, 38, 42, 39), (54, 57, 59, 62), (66, 69, 71, 74, 78, 74, 66)),
)
# An eight-bar refrain over D, A/C#, Bm, G, D/F#, G, A and Bm.
REFRAIN = (
    (38, (54, 57, 61, 64), (66, 69, 74, 76, 78)),
    (37, (52, 57, 61, 64), (76, 73, 69, 71, 73)),
    (35, (54, 57, 59, 62), (71, 74, 78, 81, 78)),
    (31, (55, 59, 62, 66), (79, 78, 74, 71, 69)),
    (42, (54, 57, 61, 64), (66, 69, 74, 78, 81)),
    (31, (55, 59, 62, 66), (83, 79, 78, 74, 71)),
    (33, (52, 57, 61, 64), (73, 76, 78, 81, 76)),
    (35, (54, 57, 59, 62), (74, 71, 69, 66, 71)),
)


def answer_octave(hook: tuple[int, ...]) -> tuple[int, ...]:
    """Answer the last three notes in reverse, one octave lower.

    >>> answer_octave(REFRAIN[0][2])
    (66, 64, 62)
    """
    return tuple(pitch - 12 for pitch in hook[:-4:-1])


def night_signal(bar: int) -> Iterator[Cue]:
    """Turn a swung head into a straight refrain and a half-time answer."""
    beat = 60 / SIGNAL_BPM
    start = bar * 4 * beat
    if bar in (9, 11):
        # Leave two whole bars to the drummer, alternating with the piano.
        for i, step in enumerate((0, 2, 3, 5, 8, 9, 10, 11)):
            at = start + step * beat / 3
            yield Cue(
                at, "kick" if step in (0, 5, 10) else "clap", 0.64 if i % 3 == 0 else 0.37
            )
            yield Cue(at + beat / 6, "closed hat", 0.09, (-1) ** i * 0.38)
        return
    if bar < 12:
        walk, chord, line = HEAD[bar % 4]
        for i, pitch in enumerate(walk):
            yield Cue(start + i * beat, Note("bass", pitch, 0.43), 0.52)
            yield Cue(start + i * beat, "closed hat", 0.046, 0.36)
            if i % 2:
                yield Cue(start + i * beat, "clap", 0.24)
                yield Cue(start + (i + 2 / 3) * beat, "open hat", 0.073, -0.31)
        for offset in (0, 5 / 3, 3):
            for i, pitch in enumerate(chord):
                yield Cue(
                    start + offset * beat + i * 0.009,
                    Note("felt", pitch, 0.94),
                    0.153,
                    -0.38,
                )
        for i, step in enumerate((0, 2, 3, 5, 6, 8, 11)):
            pitch = line[i if bar < 4 else -1 - i]
            at = start + step * beat / 3
            yield Cue(at, Note("open", pitch, 0.4), 0.36, 0.23)
            yield Cue(at, Note("pluck", pitch, 0.32), 0.22, -0.11)
        return

    if bar >= 60:
        walk, chord, line = HEAD[bar % 4]
        for i, pitch in enumerate(chord):
            yield Cue(start, Note("pad", pitch, 2.13, 1), 0.095, (-1) ** i * 0.67)
            at = start + i * beat
            yield Cue(at, Note("felt", line[2 * i] - 12, 0.94), 0.33, 0.26)
            yield Cue(at + beat / 2, Note("bass", walk[0], 0.23), 0.47)
        return

    dark = 32 <= bar < 56
    halftime = 32 <= bar < 40
    build = bar < 16
    # Start the darker version on B minor. The bass and hook travel together.
    root, chord, hook = REFRAIN[(bar + (2 if dark else 0)) % 8]
    for i, pitch in enumerate(chord):
        yield Cue(start, Note("pad", pitch, 2.13, 1), 0.095, (-1) ** i * 0.67)
    if build:
        for i, pitch in enumerate(hook[: bar - 10]):
            yield Cue(start + i * beat / 2, Note("pluck", pitch, 0.32), 0.30, 0.45)
        rolls = 2 ** (bar - 11)
        for i in range(rolls):
            yield Cue(start + 4 * beat * i / rolls, "clap", 0.22 + 0.014 * i)
        return

    for i, step in enumerate((0, 6, 12) if halftime else (0, 4, 8, 12)):
        yield Cue(start + step * beat / 4, "kick", 0.87 if i == 0 else 0.73)
    for step in (8,) if halftime else (4, 12):
        yield Cue(start + step * beat / 4, "clap", 0.57)
    for i in range(8):
        yield Cue(
            start + i * beat / 2,
            "open hat" if i % 2 and not halftime else "closed hat",
            0.077 if i % 2 else 0.044,
            (-1) ** i * 0.34,
        )
    if 24 <= bar < 32 or 48 <= bar < 56:
        for i, pitch in enumerate(chord):
            yield Cue(
                start + (i + 0.5) * beat,
                Note("open", pitch + 12, 0.4),
                0.19,
                (-1) ** i * 0.68,
            )
        if bar % 4 == 3:
            for i in range(6):
                yield Cue(
                    start + (3 + i / 6) * beat,
                    "closed hat",
                    0.04 + 0.012 * i,
                    0.51 - 0.18 * i,
                )
    for step in (0, 10) if dark else (2, 6, 10, 14):
        yield Cue(
            start + step * beat / 4,
            Note("glide" if dark else "bass", root, 0.61 if dark else 0.23),
            0.55,
        )
    for i, step in enumerate((0, 3, 6, 9, 11)):
        pitch = hook[i] - (12 if dark else 0)
        lead = Note("felt", pitch, 0.94) if dark else Note("pluck", pitch, 0.32)
        at = start + step * beat / 4
        yield Cue(at, lead, 0.39, -0.26)
        yield Cue(at + 0.188, lead, 0.11, 0.54)
        if not halftime:
            yield Cue(at + 0.015, Note("open", pitch, 0.4), 0.21, 0.37)
    for i, pitch in enumerate(answer_octave(hook)):
        at = start + (13 + i) * beat / 4
        yield Cue(at, Note("muted", pitch, 0.4), 0.34, -0.54)
        yield Cue(at, Note("pluck", pitch + 12 if dark else pitch, 0.32), 0.24, 0.54)


@dataclass(frozen=True)
class Song:
    key: str
    style: str
    bars: int
    markers: tuple[tuple[int, str], ...]
    pads: tuple[int, ...]
    write_bar: Callable[[int], Iterator[Cue]]
    dance_kit: bool
    gain: float
    bpm: int = 120

    def cues(self) -> Iterator[Cue]:
        for bar in range(self.bars):
            yield from self.write_bar(bar)


SONGS = {
    "Black Ice": Song(
        "F♯ minor",
        "Dark phonk · Witch house",
        40,
        (
            (0, "Bell"),
            (4, "Half-time"),
            (12, "Drive"),
            (20, "Undertow"),
            (24, "Double time"),
            (32, "Return"),
            (38, "Tail"),
        ),
        (54, 57, 61, 64, 66, 69, 73, 76),
        black_ice,
        dance_kit=True,
        gain=0.80,
    ),
    "Rain Room": Song(
        "G major",
        "Bossa nova · Ambient trap",
        48,
        (
            (0, "Guitar"),
            (4, "Answer"),
            (12, "Together"),
            (20, "Cascade"),
            (24, "Low end"),
            (32, "Reprise"),
            (40, "Rain"),
            (46, "Tail"),
        ),
        (55, 59, 62, 64, 67, 71, 74, 76),
        rain_room,
        dance_kit=False,
        gain=0.93,
    ),
    "Folded Light": Song(
        "E minor",
        "Modern classical · Braindance · Breakcore",
        64,
        (
            (0, "Ostinato"),
            (8, "Half-time"),
            (16, "Breaks"),
            (32, "Still"),
            (40, "Drill"),
            (56, "Return"),
        ),
        (55, 59, 62, 64, 66, 67, 71, 74),
        folded_light,
        dance_kit=False,
        gain=0.86,
        bpm=FOLDED_BPM,
    ),
    "Night Signal": Song(
        "D major",
        "Bop · Dance · Alternative R&B",
        64,
        (
            (0, "Head"),
            (8, "Trade"),
            (12, "Build"),
            (16, "Anthem"),
            (32, "Half-time"),
            (40, "Club"),
            (56, "Reprise"),
            (60, "Coda"),
        ),
        (54, 57, 59, 61, 62, 66, 69, 74),
        night_signal,
        dance_kit=True,
        gain=0.84,
        bpm=SIGNAL_BPM,
    ),
}
