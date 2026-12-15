"""Turn the film phrases into songs. Each source bar supplies its own harmony and timbre."""

from dataclasses import dataclass
from itertools import groupby

from tools.bumpers.cues import CUES
from tools.scores import SCORES, cells
from tools.scores import perform as film

from . import deadline_parts


@dataclass(frozen=True)
class Reprise:
    bumper: str
    order: tuple[int, ...]
    run: tuple[int, ...]
    ending: tuple[float, ...]


# Chord order in the bridge, upper voice order in the answer, final hits in seconds.
# The last two seconds turn the rhythm back toward the top of the song.
REPRISES = {
    "slow-glass": Reprise("neon-rain", (1, 2, 0, 3), (2, 0, 1, 3), (0, 0.75, 1.375, 1.75)),
    "night-dye": Reprise(
        "twice-the-input", (2, 1, 0, 3), (3, 2, 1, 0), (0, 0.375, 0.875, 1.5, 1.75)
    ),
    "cirrus": Reprise("two-slots", (2, 0, 3, 1), (1, 3, 0, 2), (0, 2 / 3, 1, 5 / 3)),
    "slipstream": Reprise(
        "make-it-yours", (2, 3, 1, 0), (0, 3, 1, 2), (0, 0.5, 1, 1.25, 1.5, 1.75)
    ),
    "violet-hour": Reprise(
        "one-millisecond", (1, 3, 2, 0), (2, 1, 0, 3), (0, 1 / 3, 5 / 6, 1.5, 5 / 3)
    ),
}
TIPS = {
    "Intro": "The first two bars introduce the lead.",
    "Hook": "Listen for the drums coming in under the hook.",
    "Call": "Mute Reply to hear the call alone, or replace the film’s answer with your own.",
    "Drop": "A second melody moves under the hook.",
    "Return": "The hook returns over a lighter pulse.",
    "Bridge": "The bass changes direction. A new rhythm answers the chords.",
    "Lift": "The two rhythms trade places over the full kit.",
    "Turn": "Listen for the bass and kick landing together before the loop starts again.",
}


def form(key):
    """Pair each section with its source bars. Bar 15 is the held film ending."""
    order = REPRISES[key].order
    return {
        "Intro": (0, 1),
        "Hook": (2, 3),
        "Call": (4, 5, 6, 7),
        "Drop": (8, 9, 10, 11),
        "Return": (12, 13, 14, 11),
        "Bridge": tuple(8 + i for i in order),
        "Lift": (8, 9, 10, 11, 12, 13, 14, 11),
        "Turn": (10, 9, 11, 8),
    }


def sections(key):
    """Use the playing order for the score map, chord fitting and pickup tuning."""
    if key == "deadline":
        for role, group in groupby(deadline_parts.chart(), key=lambda c: c.role):
            yield role, tuple(group), deadline_parts.TIPS[role]
        return
    chart = cells(key)
    for role, bars in form(key).items():
        yield role, tuple(chart[i] for i in bars), TIPS[role]


def perform(key, emit):
    """Keep both film responses on their own fader and reuse notes across sections."""
    if key == "deadline":
        deadline_parts.perform(emit)
        return
    from .second_wind_voices import synth

    chart = cells(key)
    source = [[] for _ in chart]

    def remember(track, wave, at, gain, pan, voice, pitch):
        bar, offset = divmod(at, 2)
        source[int(bar)].append((track, wave, offset, gain, pan, voice, pitch))

    film(key, remember, replies=True)
    reprise = REPRISES[key]
    cue = CUES[reprise.bumper]
    triple = SCORES[key].edit_meter == "6/8"
    # Keep the pitches on this song's chords. Quantize the guest rhythm to this meter.
    grid = 6 if triple else 8
    rhythm = tuple(round(t * grid) / grid for t in cue.onsets)
    kick = next(wave for track, wave, _, _, _, voice, _ in source[8] if voice == "kick")
    bar = 0
    for role, indices in form(key).items():
        for j, index in enumerate(indices):
            start = 2 * bar
            bar += 1
            cell = chart[index]
            if role == "Turn" and j == len(indices) - 1:
                _tag(emit, start, cell, reprise.ending, kick, cue.answer)
                continue
            bridge = role == "Bridge"
            counter = role == "Lift" and j % 2 == 1
            for track, wave, offset, gain, pan, voice, pitch in source[index]:
                if bridge:
                    # Pull back to bass, air and a spare kick before the kit re-enters.
                    if track in (0, 3):
                        continue
                    gain *= 0.88
                elif counter and track == 0 and offset > 0.06 or role == "Turn" and track == 1:
                    continue
                emit(track, wave, start + offset, gain, pan, voice, pitch)
            if bridge:
                for t in cue.kicks[: 1 + j]:
                    emit(3, kick, start + round(t * grid) / grid, 0.47, 0, "kick", None)
            if bridge or counter:
                line = reprise.run if bridge else reprise.run[::-1]
                for i, (at, degree) in enumerate(zip(rhythm, line, strict=True)):
                    pitch = cell.chord[degree] + (12 if counter else 0)
                    voice = cue.answer if counter else cue.lead
                    emit(
                        0,
                        synth(voice, pitch, 0.49),
                        start + at,
                        0.18,
                        (-1) ** i * 0.24,
                        voice,
                        pitch,
                    )


def _tag(emit, start, cell, hits, kick, voice):
    """A descending answer and a short unison pickup in place of the film fade."""
    from .second_wind_voices import synth

    for i, offset in enumerate(hits):
        end = i == len(hits) - 1
        pitch = cell.root + 36 if end else cell.chord[(len(hits) - i - 1) % 4] + 12
        emit(0, synth(voice, pitch, 0.31), start + offset, 0.23, 0, voice, pitch)
        if end or i % 2 == 0:
            emit(3, kick, start + offset, 0.55, 0, "kick", None)
            emit(
                2, synth("sub", cell.root, 0.28), start + offset, 0.27, 0, "sub", cell.root
            )
