"""Render the continuous music first so each cut keeps the tails from earlier bars."""

import numpy as np

from score.afterglow_voices import RATE, clock
from score.second_wind_voices import synth
from tools.scores.palette import floor, kit, low, send

from .cues import ANSWER, BAR_SECONDS, CHORDS, Cue

FILL_BARS = (3, 6)  # Zero-based. A roll leads into the answer and the final chord.


def _rhythm(cue, bar, root, drums, bass, duck, samples, dip):
    kick, snare, closed, open_hat = samples
    start = bar * BAR_SECONDS
    for i, beat in enumerate(cue.kick_times(bar)):
        at = start + beat
        send(drums, kick, at, 0.46)
        frame = round(at * RATE)
        tail = duck[frame : frame + len(dip)]
        np.maximum(tail, dip[: len(tail)], out=tail)
        if i != 2:
            note = root + 12 if i == 3 else root
            send(bass, low(note, 0.78 if i else 1.19, 1.65), at, 0.21)
    if bar == 7:
        return

    for beat in (0.5, 1.5) if cue.beat == "straight" else (1,):
        send(drums, snare, start + beat, 0.21, -0.09)
    divisions = 3 if cue.beat == "triplet" else 4
    for i in range(BAR_SECONDS * divisions):
        at = start + i / divisions + (cue.hat_delay if i % 2 else 0)
        send(
            drums,
            open_hat if i == 5 else closed,
            at,
            0.057 if i % 2 else 0.024,
            0.36 * (-1) ** i,
        )
    if bar in FILL_BARS:
        for i in range(6):
            send(
                drums,
                snare if i % 2 else closed,
                start + 1.5 + i / 12,
                0.035 + i * 0.016,
                i * 0.13 - 0.4,
            )


def _keys(cue, bar, notes, pad, lead):
    start = bar * BAR_SECONDS
    for i, note in enumerate(notes):
        side = (-1) ** i
        send(pad, floor(note, 2.5, side, 0.51), start + 0.013 * i, 0.072, side * 0.56)
        send(pad, synth("electric", note, 0.84), start + 0.018 * i, 0.075, side * 0.18)

    gain = 0.115 if cue.lead == "gaze" else 0.19
    for beat, tone, side in cue.melody(bar):
        wave = synth(cue.lead, notes[tone] + 12, 1.72 if bar == 7 else 0.52)
        send(lead, wave, start + beat, gain, side * 0.28)
    if 4 <= bar <= 6:
        for i, tone in enumerate(ANSWER):
            send(
                lead,
                synth(cue.answer, notes[tone], 0.28),
                start + 0.125 + 0.25 * i,
                0.081,
                -0.33,
            )


def _echoes(lead, air, interval):
    # Five repeating taps, then short cross-channel reflections.
    for i in range(1, 6):
        delay = int(interval * i * RATE)
        tap = lead[:-delay]
        air[delay:] += (tap[:, ::-1] if i % 2 else tap) * 0.34**i
    for i in range(14):
        delay = int((0.018 + i * 0.013) * RATE)
        air[delay:, i % 2] += (
            lead[:-delay, 1 - i % 2] * 0.083 * (-1) ** (i // 2) * np.exp(-i * 0.10)
        )


def render(cue: Cue) -> np.ndarray:
    """Return the uncut 48 kHz stereo bed as float32, before film mastering."""
    bars = cue.bars()
    frames = len(bars) * BAR_SECONDS * RATE
    lead, pad, bass, drums, air = (np.zeros((frames, 2)) for _ in range(5))
    rng = np.random.default_rng(2074 + cue.number)
    samples = kit(rng)
    duck = np.zeros(frames)
    t = clock(0.4)
    dip = np.exp(-12 * t) * (1 - np.exp(-2900 * t))
    for bar, symbol in enumerate(bars):
        root, notes = CHORDS[symbol]
        _keys(cue, bar, notes, pad, lead)
        _rhythm(cue, bar, root, drums, bass, duck, samples, dip)
        if bar in FILL_BARS:
            noise = np.convolve(rng.standard_normal(RATE), np.ones(16) / 16, "same")
            send(air, noise * np.linspace(0, 1, RATE) ** 3, bar * BAR_SECONDS + 1, 0.17)

    _echoes(lead, air, 1 / 3 if cue.beat == "triplet" else 0.375)
    mix = (
        drums
        + bass * (1 - 0.58 * duck[:, None])
        + (pad + lead + air) * (1 - 0.38 * duck[:, None])
    )
    mix = np.tanh(mix * 1.62) * 0.86
    mix[-RATE:] *= np.cos(np.linspace(0, np.pi / 2, RATE)[:, None]) ** 2
    return mix.astype("<f4")


def excerpts(cue: Cue, bed: np.ndarray):
    """Yield film start seconds and stereo samples after the original group gain and fades."""
    clips = []
    for cut in cue.cuts:
        start = cut.cue_start * RATE
        end = start + cut.seconds * RATE
        if not 0 <= start < end <= len(bed):
            raise ValueError(f"Film {cue.number} needs a cut inside the rendered cue.")
        clips.append(bed[start:end].astype(float))
    # Each repeated excerpt contributes once per appearance, as in the film timeline.
    group = np.concatenate(clips)
    gain = min(0.75 / np.max(np.abs(group)), 0.174 / np.std(group))
    for cut, clip in zip(cue.cuts, clips, strict=True):
        clip *= gain
        clip[:144] *= np.linspace(0, 1, 144)[:, None]
        clip[-576:] *= np.linspace(1, 0, 576)[:, None]
        if cut == cue.cuts[-1]:
            clip[-10000:] *= np.linspace(1, 0, 10000)[:, None]
        yield cut.film_start, clip * 10 ** (cue.master_db / 20)
