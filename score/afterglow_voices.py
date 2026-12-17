"""Super Reel voices by Driftframe Studios, Apache-2.0. See afterglow.md and reference/LICENSE.

Adapted from score.py. Carry the measured harmonic weights instead of a recording.
The studio adds a bounded note interface, seeded kit selection and optional effects.
"""

import math

import numpy as np

from .afterglow_cues import BEAT, Note
from .reference.lesson import RATE

TAU = math.tau
TONES = ("pluck", "muted", "open", "pad", "pulsing pad", "bass", "felt")
VOICES = (
    *TONES,
    "kick",
    "rim",
    "closed hat",
    "open hat",
    "dance kick",
    "clap",
    "dance closed hat",
    "dance open hat",
)
# Eight partials from the original 180 ms C4 analysis, rounded to eight places.
HARMONICS = (
    1.0,
    0.02082737,
    0.24387030,
    0.01941207,
    0.10710194,
    0.01379422,
    0.05818528,
    0.01385591,
)


def clock(duration):
    return np.arange(round(duration * RATE), dtype=np.float64) / RATE


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def release(t, seconds):
    return np.minimum(1, np.maximum(0, (len(t) / RATE - t) / seconds))


def pluck(note, length, harmonics):
    t = clock(length)
    f = hz(note)
    phase = TAU * f * t + 0.12 * np.sin(TAU * 2.6 * t)
    voice = sum(
        g * np.sin(k * phase) * np.exp(-(4 + k * 1.7) * t)
        for k, g in enumerate(harmonics, 1)
        if k * f < RATE / 2
    )
    return voice * (1 - np.exp(-t * 330)) * release(t, 0.035)


def string(note, length, open_string=False):
    t = clock(length)
    f = hz(note)
    partials = range(1, 10)
    # Pick position, short mute, and a small double-tracked tuning difference.
    phase = TAU * f * t + 0.28 * np.sin(TAU * 0.83 * t)
    voice = sum(
        math.sin(k * 0.72)
        / k
        * np.sin(k * phase)
        * np.exp(-(2.5 if open_string else 8) * t - k * 1.9 * t)
        for k in partials
        if k * f < RATE / 2
    )
    return voice * (1 - np.exp(-240 * t)) * release(t, 0.028)


def pad(note, length, side):
    t = clock(length)
    pitch = hz(note) * (1 + side * 0.0014)
    phase = TAU * pitch * t + 0.16 * np.sin(TAU * (0.31 + side * 0.02) * t)
    voice = np.sin(phase) + 0.20 * np.sin(2 * phase) + 0.09 * np.sin(3 * phase)
    return voice * np.minimum(1, t / 0.24) * release(t, 0.26)


def bass(note, length):
    t = clock(length)
    phase = TAU * hz(note) * t + 0.30 * (1 - np.exp(-t * 36))
    return (
        (
            np.sin(phase)
            + 0.20 * np.sin(2 * phase)
            + 0.11 * np.sin(3 * phase) * np.exp(-5 * t)
        )
        * (1 - np.exp(-180 * t))
        * np.exp(-1.8 * t)
        * release(t, 0.048)
    )


def drums(rng, tail):
    """Draw the kit before the hats so the seeded noise stays in performance order."""
    if tail:
        t = clock(0.38)
        kick = (
            np.sin(TAU * (49 * t + 2.7 * (1 - np.exp(-t * 52))))
            * np.exp(-12 * t)
            * (1 - np.exp(-800 * t))
        )
        t = clock(0.25)
        noise = rng.normal(size=t.size)
        clap = (
            0.24 * np.sin(TAU * 187 * t) * np.exp(-32 * t)
            + 0.28
            * np.diff(noise, prepend=0)
            * (
                np.exp(-t * 27)
                + 0.56 * np.exp(-np.abs(t - 0.022) * 190)
                + 0.30 * np.exp(-np.abs(t - 0.039) * 170)
            )
        ) * release(t, 0.04)
        return {"kick": kick, "clap": clap}

    k = clock(0.28)
    kick = (
        (
            np.sin(TAU * (48 * k + 3.7 * (1 - np.exp(-k * 36)))) * np.exp(-16 * k)
            + 0.10 * rng.normal(size=k.size) * np.exp(-220 * k)
        )
        * (1 - np.exp(-650 * k))
        * release(k, 0.03)
    )
    t = clock(0.2)
    noise = rng.normal(size=t.size)
    rim = (
        (
            0.28 * np.sin(TAU * 194 * t) * np.exp(-32 * t)
            + 0.22 * np.sin(TAU * 1780 * t) * np.exp(-100 * t)
            + 0.30 * np.diff(noise, prepend=0) * np.exp(-30 * t)
        )
        * (1 - np.exp(-400 * t))
        * release(t, 0.02)
    )
    return {"kick": kick, "rim": rim}


def hat(rng, opened, tail):
    if tail:
        t = clock(0.19 if opened else 0.06)
        envelope = np.exp(-t * (28 if opened else 95))
    else:
        length = 0.12 if opened else 0.055
        t = clock(length)
        envelope = np.exp(-t * 6 / length)
    return np.diff(rng.normal(size=t.size), prepend=0) * envelope


def glide(pitch, length):
    """Integrate a three-semitone approach into one continuous phase."""
    t = clock(length)
    u = np.minimum(t / 0.164, 1)
    bend = 3 * (1 - u) ** 2 * (1 + 2 * u)
    phase = TAU * np.cumsum(hz(pitch + bend)) / RATE
    body = np.sin(phase) + 0.27 * np.sin(2 * phase) + 0.115 * np.sin(3 * phase)
    return np.tanh(body * 1.45) * (1 - np.exp(-120 * t)) * release(t, 0.115)


def wobble(pitch, length):
    """Open the upper partials twice per beat while the root holds."""
    t = clock(length)
    phase = TAU * hz(pitch) * t
    gate = 0.5 - 0.5 * np.cos(TAU * 4 * t)
    cutoff = 480 + 1850 * gate
    y = sum(
        np.sin(k * phase) / (k * (1 + (k * hz(pitch) / cutoff) ** 4)) for k in range(1, 11)
    )
    return (
        np.tanh(1.4 * y) * (0.35 + 0.65 * gate) * np.minimum(1, t / 0.08) * release(t, 0.18)
    )


def bell(pitch, length):
    """Fold a six-bit, sample-held reflection under a clean metallic strike."""
    t = clock(length)
    p = TAU * hz(pitch) * t
    dry = np.sin(p + 0.41 * np.sin(2.83 * p)) + 0.29 * np.sin(1.497 * p)
    grit = np.repeat(np.rint(31 * np.clip(dry[::6], -1, 1)) / 31, 6)[: len(t)]
    return (
        np.tanh(1.42 * dry + 0.42 * grit)
        * np.exp(-7 * t)
        * (1 - np.exp(-450 * t))
        * release(t, 0.04)
    )


def felt(pitch, length):
    """A felted hammer excites two slightly detuned strings and a short octave."""
    t = clock(length)
    frequency = hz(pitch)
    phase = TAU * frequency * t
    piano = sum(
        level
        * np.exp(-decay * t)
        * (np.sin(phase * ratio) + 0.72 * np.sin(phase * ratio * 1.0013))
        for ratio, level, decay in (
            (1, 0.5, 2.9),
            (2.002, 0.19, 4.8),
            (3.007, 0.082, 9),
            (5.03, 0.05, 20),
        )
        if frequency * ratio * 1.0013 < RATE / 2
    )
    return piano * (1 - np.exp(-320 * t)) * release(t, 0.16)


def synthesize(note: Note) -> np.ndarray:
    pitch, length = note.pitch, note.duration
    match note.voice:
        case "felt":
            return felt(pitch, length)
        case "bell":
            return bell(pitch, length)
        case "wobble":
            return wobble(pitch, length)
        case "glide":
            return glide(pitch, length)
        case "pluck":
            return pluck(pitch, length, HARMONICS)
        case "open" | "muted":
            return string(pitch, length, note.voice == "open")
        case "bass":
            return bass(pitch, length)
        case "pad":
            return pad(pitch, length, note.detune)
        case "pulsing pad":
            line = pad(pitch, length, note.detune)
            # The pad recovers between kicks.
            phase = (np.arange(len(line)) / RATE) % BEAT
            return line * (0.30 + 0.70 * (1 - np.exp(-phase * 12)))
    raise ValueError(f"Unknown instrument {note.voice}")


def kit(tail: bool):
    """Give each take its own noise sequence. Hats consume it after the kit."""
    rng = np.random.default_rng(3481 if tail else 910)
    samples = drums(rng, tail)

    def hit(name: str):
        if name in ("open hat", "closed hat"):
            return hat(rng, name == "open hat", tail)
        return samples[name]

    return hit


def shape(line, *, wobble=0.0, haze=0.0, glitch=0.0):
    """Add a pitch drift, blurred taps and a gated sixteenth repeat to one note."""
    if not all(0 <= amount <= 1 for amount in (wobble, haze, glitch)):
        raise ValueError("Choose effect depths from zero to one.")
    if wobble:
        frames = np.arange(len(line))
        shift = 0.0018 * RATE * np.sin(TAU * 2 * frames / RATE)
        line = np.interp(frames - wobble * shift, frames, line)
    if haze:
        cloud = np.zeros_like(line)
        for seconds in (0.027, 0.043, 0.079, 0.127):
            delay = round(RATE * seconds)
            cloud[delay:] += 0.25 * line[:-delay]
        line = (1 - 0.45 * haze) * line + 0.75 * haze * cloud
    if glitch:
        period = round(BEAT * RATE / 4)
        steps = np.arange(len(line))
        gate = np.sin(math.pi * (steps % period) / period) ** 2
        repeat = line[steps - steps % (4 * period) + steps % period]
        line = line * (1 - glitch * gate) + repeat * glitch * gate
    return line


def voice(
    name: str,
    midi: int,
    seconds: float = 0.42,
    *,
    wobble: float = 0,
    haze: float = 0,
    glitch: float = 0,
) -> np.ndarray:
    """Play a mono note at 48 kHz. Kit pieces use their written pitch and decay."""
    if name not in VOICES:
        raise ValueError("Choose an Afterglow voice.")
    if type(midi) is not int or not 0 <= midi <= 127 or not 0.03 <= seconds <= 12:
        raise ValueError("Use MIDI 0–127 and a length of 0.03–12 seconds.")
    if name in TONES:
        line = synthesize(Note(name, midi, seconds))
    else:
        hit = kit(name.startswith("dance ") or name == "clap")
        line = np.zeros(round(seconds * RATE))
        sample = hit(name.removeprefix("dance "))
        size = min(len(line), len(sample))
        line[:size] = sample[:size]
    shaped = shape(line, wobble=wobble, haze=haze, glitch=glitch)
    if wobble or haze or glitch or name not in TONES:
        shaped *= release(clock(seconds), 0.008)
    return shaped / max(1.0, float(np.max(np.abs(shaped))))
