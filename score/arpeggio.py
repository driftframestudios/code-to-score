"""Play the same chord together or as a bounded sequence of chord positions."""

import inspect
from itertools import cycle, islice, product
from pathlib import Path

import numpy as np

from .afterglow_cues import ARPEGGIO
from .afterglow_voices import HARMONICS, hz, voice
from .export import RATE, encode, page, pcm, publish

BAR = 2 * RATE

CHORDS = ((66, 70, 73, 77), (63, 66, 70, 73))
PITCHES = tuple(sorted({n + octave for row in CHORDS for n in row for octave in (0, 12)}))
LENGTHS = (100, 350, 1800)


def indices(size: int, order: str = "up", repeat: bool = False) -> tuple[int, ...]:
    """Choose the path before starting a fresh iterator for each player.

    >>> indices(4, "bounce")
    (0, 1, 2, 3, 2, 1)
    >>> indices(4, "bounce", repeat=True)
    (0, 1, 2, 3, 3, 2, 1, 0)
    >>> indices(4, "encore")
    (0, 1, 2, 1, 3, 2, 1, 2)
    """
    if type(size) is not int or not 1 <= size <= 128:
        raise ValueError("Choose a chord with 1 to 128 positions.")
    forward = tuple(range(size))
    match order:
        case "up":
            return forward
        case "down":
            return forward[::-1]
        case "bounce":
            return forward + (forward[::-1] if repeat else forward[-2:0:-1])
        case "encore":
            if size % 4:
                raise ValueError("Encore uses groups of four chord tones.")
            return tuple(base + i for base in range(0, size, 4) for i in ARPEGGIO[:8])
        case _:
            raise ValueError("Choose up, down, bounce or encore.")


def line(path, count, *, start=0, rest=None, advance=False):
    """Yield the sounding index and the next one. A rest can hold or spend a step.

    >>> list(line(indices(4), 3, rest=1))
    [(0, 1), (None, 1), (1, 2)]
    >>> list(line(indices(4), 3, rest=1, advance=True))
    [(0, 1), (None, 2), (2, 3)]
    """
    reader = islice(cycle(path), start, start + count + 1)
    index = next(reader)
    for slot in range(count):
        sound = None if slot == rest else index
        if sound is not None or advance:
            index = next(reader)
        yield sound, index


def phrase(order="up", span=1, steps=8, phase="carry", silence="play"):
    """Trace two bars as (absolute sample, chord index, MIDI pitch).

    >>> rising = phrase("up")
    >>> falling = phrase("down")
    >>> rising[0], falling[0]
    ((0, 0, 66), (0, 3, 77))
    >>> rising[1][0], rising[8][0], falling[8][0]
    (12000, 96000, 96000)
    """
    if span not in (1, 2) or steps not in (4, 8, 16):
        raise ValueError("Choose one or two octaves and 4, 8 or 16 steps.")
    if phase not in ("carry", "reset") or silence not in ("play", "hold", "spend"):
        raise ValueError("Choose how to handle the chord change and rest.")
    path = indices(4 * span, "bounce" if order == "repeat" else order, order == "repeat")
    rest = None if silence == "play" else 1
    spent = 0
    events = []
    for bar, chord in enumerate(CHORDS):
        reader = line(path, steps, start=spent, rest=rest, advance=silence == "spend")
        for slot, (index, _) in enumerate(reader):
            pitch = None if index is None else chord[index % 4] + 12 * (index // 4)
            events.append((bar * BAR + slot * BAR // steps, index, pitch))
        if phase == "carry":
            spent += steps - int(silence == "hold")
    return tuple(events)


def rhythm_section():
    samples = {}
    for name in ("dance kick", "clap", "dance closed hat"):
        samples[name] = voice(name, 36, 0.4)
    for root in (42, 39):
        samples[str(root)] = voice("bass", root, 0.41)
    return {key: encode(pcm(wave)) for key, wave in samples.items()}


def bank():
    """Render the full Python reference for comparing browser notes."""
    samples = rhythm_section()
    for note in PITCHES:
        for length in LENGTHS:
            seconds = length / 1000
            t = np.arange(round(RATE * seconds)) / RATE
            tone = np.sin(2 * np.pi * 440 * 2 ** ((note - 69) / 12) * t)
            envelope = np.minimum(1, np.minimum(t / 0.004, (seconds - t) / 0.03))
            samples[f"plain-{note}-{length}"] = encode(pcm(0.38 * tone * envelope))
            samples[f"pluck-{note}-{length}"] = encode(pcm(voice("pluck", note, seconds)))
    return samples


def backing(root):
    drums, bed = [], []
    for beat in range(4):
        at = beat * BAR // 4
        drums.append((at, "dance kick", 0.38, 0.38))
        drums.append((at + BAR // 8, "dance closed hat", 0.11, 0.13))
        if beat % 2:
            drums.append((at, "clap", 0.17, 0.14))
        bed.append((at, str(root), 0.34, 0.34))
    return {"edges": [0, BAR], "drums": drums, "bed": bed}


def studio():
    choices = product(
        ("up", "down", "bounce", "repeat", "encore"),
        (1, 2),
        (4, 8, 16),
        ("carry", "reset"),
        ("play", "hold", "spend"),
    )
    return {
        "rate": RATE,
        "drive": 1,
        "bank": rhythm_section(),
        "tones": {
            f"{kind}-{note}-{ms}": (kind, hz(note), round(ms * RATE / 1000))
            for kind, note, ms in product(("plain", "pluck"), PITCHES, LENGTHS)
        },
        "harmonics": HARMONICS,
        "bars": [backing(42), backing(39)],
        "chords": CHORDS,
        "source": inspect.getsource(line),
        "lines": {":".join(map(str, key)): phrase(*key) for key in choices},
    }


if __name__ == "__main__":
    target = Path("rehearsals/arpeggio.html")
    publish(target, page("arpeggio", studio()))
    print(target.resolve().as_uri())
