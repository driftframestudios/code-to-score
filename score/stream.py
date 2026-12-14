"""Compare two release policies for the same bounded recording of a note stream."""

import json
from inspect import getsource
from pathlib import Path

import numpy as np

from .afterglow_voices import voice
from .arpeggio import CHORDS, indices
from .band import backing, event, kit, percussion
from .export import encode, page, pcm, publish
from .reference.lesson import RATE, STEP_SAMPLES

REVISION = 1
TONES = tuple(CHORDS[0][i] for i in indices(4))
LINE_LIMIT, CHUNK_LIMIT, CHUNKS = 48, 128, 6
BEAT = 2 * STEP_SAMPLES * 1000 // RATE
LEAD, LAST = 100, 7 * BEAT


def slot(ready: int, previous: int) -> int:
    """Reserve one beat per note. Times are milliseconds from the request.

    >>> slot(400, 0), slot(401, 0), slot(401, 1000)
    (500, 1000, 1500)
    """
    earliest = ((ready + LEAD + BEAT - 1) // BEAT) * BEAT
    return max(previous + BEAT, earliest)


def schedule(arrivals, *, batch):
    """A batch needs room for every note. A stream can preview a prefix."""
    previous = 0
    attacks = []
    for ready in arrivals:
        previous = slot(arrivals[-1] if batch else ready, previous)
        if previous > LAST:
            return [] if batch else attacks
        attacks.append(previous)
    return attacks


def validate(line: bytearray, revision: int) -> tuple[int, int]:
    fields = json.loads(line.decode(), object_pairs_hook=tuple)
    required = {"seq", "rev", "pitch"}
    if type(fields) is not tuple or len(fields) != len(required):
        raise ValueError("Send one note with three fields.")
    note = dict(fields)
    if note.keys() != required or any(type(n) is not int for n in note.values()):
        raise ValueError("Use integer seq, rev and pitch fields.")
    seq = note["seq"]
    if note["rev"] != revision:
        raise ValueError("Start again on the current revision.")
    if not 1 <= seq <= len(TONES) or note["pitch"] not in TONES:
        raise ValueError("Choose a position and pitch from this chord.")
    return seq, note["pitch"]


def replay(chunks, *, revision=REVISION):
    """Read UTF-8 JSON lines. The recording ends with the final newline."""
    partial = bytearray()
    notes, arrivals, trace = [], [], []
    previous = 0
    for i, (ms, chunk) in enumerate(chunks):
        if i >= CHUNKS or type(chunk) is not bytes or not 0 < len(chunk) <= CHUNK_LIMIT:
            raise ValueError("Use up to six chunks of 1–128 bytes each.")
        if type(ms) is not int or not previous <= ms <= 8 * BEAT:
            raise ValueError("Order chunks within the two bars.")
        previous = ms
        actions = []
        for byte in chunk:
            if byte != 10:
                if len(partial) >= LINE_LIMIT:
                    raise ValueError("A note can use up to 48 bytes before the newline.")
                partial.append(byte)
                continue
            seq, pitch = validate(partial, revision)
            partial.clear()
            if seq <= len(notes):
                if notes[seq - 1] != pitch:
                    raise ValueError("The retry changed the pitch.")
                actions.append(f"Skip retry #{seq}")
            elif seq == len(notes) + 1:
                notes.append(pitch)
                arrivals.append(ms)
                actions.append(f"Valid #{seq}")
            else:
                raise ValueError("Send the missing note first.")
        if partial:
            actions.append(f"Hold {len(partial)} bytes")
        trace.append((ms, chunk.decode(), " · ".join(actions)))
    if partial or len(notes) != len(TONES):
        raise ValueError("Finish all four notes before keeping the phrase.")
    return {
        "revision": revision,
        "trace": trace,
        "notes": notes,
        "arrivals": arrivals,
        "stream": schedule(arrivals, batch=False),
        "batchStart": slot(arrivals[-1], 0),
        "batch": schedule(arrivals, batch=True),
    }


def recording(last=900, *, retry=False):
    """Author a repeatable wire trace. Each tuple records one chunk arrival."""
    first, second, third, fourth = (
        f'{{"seq":{i},"rev":{REVISION},"pitch":{pitch}}}\n'.encode()
        for i, pitch in enumerate(TONES, 1)
    )
    yield 80, first[:13]
    yield 270, first[13:]
    yield 600, second + third
    if retry:
        yield 780, second
    yield last, fourth


def studio():
    bank = kit()
    bed, drums = [], []
    guitar = []
    for i, chord in enumerate(CHORDS):
        start = 8 * i * STEP_SAMPLES
        low = tuple(n - 12 for n in chord)
        harmony = backing(49 + i, chord[0] - 24, low, (), bank)
        for part, hits in ((bed, harmony), (drums, percussion(49 + i))):
            part.extend((at + start, *mix) for at, *mix in hits)
        for j, pos in enumerate(indices(4, "down")):
            key = f"string-{low[pos]}"
            bank[key] = voice("muted", low[pos], 0.35, haze=0.35)
            step = i * 8 + (1, 3, 4.5, 6.5)[j]
            bed.append(event(step, key, 0.135, -0.32))
            guitar.append(round(step * BEAT / 2))
    for pitch in TONES:
        bank[str(pitch)] = voice("pluck", pitch, 0.46, wobble=0.16, haze=0.28)
    return {
        "rate": RATE,
        "drive": 1,
        "bars": [{"edges": [0, STEP_SAMPLES * 16], "drums": drums, "bed": bed}],
        "bank": {k: encode(pcm(v / np.max(np.abs(v)))) for k, v in bank.items()},
        "guitar": guitar,
        "beat": BEAT,
        "lead": LEAD,
        "last": LAST,
        "names": dict(zip(TONES, ("F♯", "A♯", "C♯", "E♯"), strict=True)),
        "takes": {
            "Recorded": replay(recording()),
            "Delay note 4": replay(recording(1850)),
            "Retry note 2": replay(recording(retry=True)),
            "One slot left": replay(recording(3400)),
            "Miss the beat": replay(recording(3401)),
        },
        "code": {f.__name__: getsource(f) for f in (slot, schedule, validate, replay)},
    }


if __name__ == "__main__":
    target = Path("rehearsals/stream.html")
    publish(target, page("stream", studio()))
    print(target.resolve().as_uri())
