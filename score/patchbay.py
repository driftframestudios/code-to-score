"""Build Double Take, a short tape with two uses of one answering motif."""

import json
from dataclasses import asdict, dataclass, replace
from inspect import getsource
from pathlib import Path

import numpy as np

from .band import kit
from .export import encode, page, pcm, publish, publish_bank
from .reference.instruments import bass
from .reference.lesson import RATE
from .reference.music import TAU, clock, hz

PPQ = 480
BPM = 120
# Absolute ticks from the downbeat, MIDI pitch, note-on velocity. Zero releases.
CALL = (
    (-240, 64, 84),
    (0, 64, 0),
    (0, 60, 102),
    (420, 60, 0),
    (480, 67, 88),
    (720, 67, 0),
    (840, 71, 78),
    (1260, 71, 0),
    (1440, 69, 96),
    (2160, 69, 0),
)


@dataclass(frozen=True)
class Note:
    id: str
    beat: float
    duration: float
    pitch: int
    level: float


def adapt(messages, ppq=PPQ):
    """Convert one ordered stream of note-ons and zero-velocity releases to beats."""
    if type(ppq) is not int or ppq < 1:
        raise ValueError("Use a positive number of ticks per quarter.")
    held = {}
    notes = []
    last = None
    for tick, pitch, velocity in messages:
        if (
            any(type(n) is not int for n in (tick, pitch, velocity))
            or not 0 <= pitch <= 127
            or not 0 <= velocity <= 127
            or (last is not None and tick < last)
        ):
            raise ValueError("Use ordered MIDI notes and velocities.")
        last = tick
        if velocity:
            if pitch in held:
                raise ValueError("Release this pitch before striking it again.")
            held[pitch] = tick, velocity
        else:
            if pitch not in held or held[pitch][0] == tick:
                raise ValueError("Pair each release with an earlier attack.")
            start, strength = held.pop(pitch)
            notes.append((start, pitch, tick, strength))
    if held:
        raise ValueError("Release the held notes before playing.")
    return tuple(
        Note(str(i), start / ppq, (end - start) / ppq, pitch, velocity / 127)
        for i, (start, pitch, end, velocity) in enumerate(sorted(notes), 1)
    )


@dataclass(frozen=True)
class Phrase:
    span: int
    notes: tuple[Note, ...]


def group(children, *, parallel=False):
    """Place named children without changing the shared phrases."""
    notes = []
    span = 0
    for label, phrase, transpose in children:
        start = 0 if parallel else span
        notes.extend(
            replace(
                note,
                id=f"{label}/{note.id}",
                beat=start + note.beat,
                pitch=note.pitch + transpose,
            )
            for note in phrase.notes
        )
        span = max(span, start + phrase.span)
    return Phrase(span, tuple(notes))


def dry(phrase):
    """Start the trace with the unprocessed events."""
    return (phrase.notes,)


def delay(render):
    """Wrap a renderer in two quieter taps, one beat apart."""

    def delayed(phrase):
        stages = render(phrase)
        echoes = tuple(
            replace(
                note,
                id=note.id + suffix,
                beat=note.beat + beats,
                level=note.level * gain,
            )
            for suffix, beats, gain in (("", 0, 1), ("·1", 1, 0.46), ("·2", 2, 0.28))
            for note in stages[-1]
        )
        return *stages, echoes

    return delayed


def gate(render):
    """Clip the inner result at the written end of the phrase."""

    def gated(phrase):
        stages = render(phrase)
        clipped = tuple(
            replace(note, duration=min(note.duration, phrase.span - note.beat))
            for note in stages[-1]
            if note.beat < phrase.span
        )
        return *stages, clipped

    return gated


def route(answers, *, cut):
    """Inspect both returns. Only an outer gate can catch the delayed taps.

    >>> line = Phrase(2, (Note("A", 1.5, 0.5, 72, 1),))
    >>> [n.beat for n in route(line, cut=True)[-1]]
    [1.5]
    >>> [n.beat for n in route(line, cut=False)[-1]]
    [1.5, 2.5, 3.5]
    """
    render = gate(delay(dry)) if cut else delay(gate(dry))
    return render(answers)


def patch(*, parallel=False, cut=False):
    """Repeat the whole group. The length of the parent sets the next pickup."""
    call = Phrase(4, adapt(CALL))
    motif = Phrase(
        2,
        (
            Note("1", 0, 0.5, 72, 0.76),
            Note("2", 0.5, 0.5, 76, 0.62),
            Note("3", 1.5, 0.5, 69, 0.86),
        ),
    )
    answers = group((("A", motif, 0), ("B", motif, 7)), parallel=parallel)
    stages = route(answers, cut=cut)
    unit = group((("Call", call, 0), ("Reply", Phrase(answers.span, stages[-1]), 0)))
    tape = group((("1", unit, 0), ("2", unit, 0)))
    return {
        "span": unit.span,
        "notes": [asdict(n) for n in sorted(tape.notes, key=lambda n: n.beat)],
        "stages": [[asdict(n) for n in stage] for stage in stages],
    }


def voice(pitch, cloud=False):
    """An unarticulated oscillator bank. Each playback supplies its own envelope."""
    t = clock(1.5)
    phase = TAU * hz(pitch) * t
    if cloud:
        return (
            sum(
                np.sin(phase * ratio + 0.24 * np.sin(TAU * rate * t))
                for ratio, rate in ((0.998, 2.1), (1.002, 2.4), (0.5, 1.8), (2.003, 3.1))
            )
            / 4
        )
    return (np.sin(phase) + 0.31 * np.sin(2 * phase) + 0.16 * np.sin(3 * phase)) / 1.47


def pitches():
    return sorted({n["pitch"] for n in patch()["notes"]})


def cloud_module():
    """A separate local instrument. Only the requesting script receives its PCM."""
    bank = {pitch: encode(pcm(voice(pitch, True))) for pitch in pitches()}
    return ("document.currentScript.dataset.pcm = '" + json.dumps(bank) + "';\n").encode()


def pickup(velocity):
    tick, pitch, _ = CALL[0]
    stream = ((tick, pitch, velocity), *CALL[1:])
    return asdict(adapt(stream)[0])


def desk(cloud_url):
    bank = {str(pitch): voice(pitch) for pitch in pitches()}
    drums = kit()
    bank.update(
        hat=drums["hat"],
        kick=drums["kick"],
        rim=drums["rim"],
        low=bass(36, 0.8),
        high=bass(41, 0.8),
    )
    return page(
        "patchbay",
        {
            "cloudUrl": cloud_url,
            "bpm": BPM,
            "rate": RATE,
            "ppq": PPQ,
            "midi": CALL,
            "pickups": {v: pickup(v) for v in (42, 84, 127)},
            "code": "\n".join(map(getsource, (route, dry, delay, gate))),
            "plans": {
                layout: {
                    order: patch(parallel=layout == "parallel", cut=order == "cut")
                    for order in ("trail", "cut")
                }
                for layout in ("sequence", "parallel")
            },
            "bank": {
                key: encode(pcm(wave / max(1, np.max(np.abs(wave)))))
                for key, wave in bank.items()
            },
        },
    )


def main():
    folder = Path("rehearsals")
    target = folder / "patchbay.html"
    cloud = publish_bank(folder / "patchbay-cloud.js", cloud_module())
    publish(target, desk(cloud))
    print(target.resolve().as_uri())


if __name__ == "__main__":
    main()
