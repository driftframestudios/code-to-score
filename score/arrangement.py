"""Audition the studio's default performance with or without a browser."""

from itertools import chain

import numpy as np

from .band import instruments
from .export import encode, page, pcm, wav
from .window_seat import RULES, Rhythm


def parts(bar, pattern: Rhythm, gains):
    """Index the contour by the written rhythm, including a skipped pluck."""
    for slot, onset in enumerate(bar["edges"][:-1]):
        for voice in RULES[pattern.branch](slot, pattern.guitar, pattern.plucks):
            lane = "guitar" if voice == "guitar" else "plucks"
            notes = bar[lane]
            ordinal = getattr(pattern, lane).index(slot)
            for offset, _, left, right in gains[voice]:
                yield (
                    onset + offset,
                    notes[ordinal % len(notes)],
                    left,
                    right,
                )


def samples(bank):
    """Quantize once so the two players receive the same instrument samples."""
    return {name: pcm(wave) for name, wave in bank.items()}


def render(data, bank):
    """Wrap tails at the seam, including the last rim tap over the opening."""
    frames = sum(bar["edges"][-1] for bar in data["bars"])
    audio = np.zeros((frames, 2), dtype=np.float32)
    start = 0
    waves = {
        name: np.frombuffer(raw, "<i2").astype(np.float32) / 32767
        for name, raw in bank.items()
    }
    for index, bar in enumerate(data["bars"]):
        rhythm = Rhythm(**data["patterns"][index // 2])
        hits = parts(bar, rhythm, data["gains"])
        for offset, name, left, right in chain(bar["bed"], bar["drums"], hits):
            begin = (start + offset) % frames
            sound = waves[name][:, None] * np.array([left, right], dtype=np.float32)
            stop = min(len(audio), begin + len(sound))
            audio[begin:stop] += sound[: stop - begin]
            audio[: begin + len(sound) - stop] += sound[stop - begin :]
        start += bar["edges"][-1]
    return np.tanh(audio * data["drive"])


def window_seat(as_audio=False, *, proposal=None):
    data, bank = instruments()
    raw = samples(bank)
    if as_audio:
        return wav(render(data, raw))
    data["bank"] = {key: encode(value) for key, value in raw.items()}
    if proposal:
        data["proposal"] = proposal
    return page("studio", data)
