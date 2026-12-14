"""A single snare stem exposes the difference between the two retries."""

import numpy as np

from answer_music import horn
from duet_music import bass, glass, string
from lesson import RATE
from loop_music import keys
from music import TAU, clock, tone
from space_music import BAR, layer

# Bass and upper voices for Gmaj9, A6/9, F#m7, Bm9 and the final Dmaj9.
CHORDS = (
    (31, (54, 57, 59, 62, 66)),
    (33, (52, 57, 59, 61, 66)),
    (30, (52, 57, 61, 66, 69)),
    (35, (54, 57, 61, 62, 66)),
    (38, (54, 57, 61, 64, 69)),
)


def snare():
    """A descending shell resonance, wire rattle and short room reflections."""
    rng = np.random.default_rng(1101)
    t = clock(0.43)
    shell = np.sin(TAU * (175 * t + 1.7 * (1 - np.exp(-60 * t)))) * np.exp(-19 * t)
    wire = rng.normal(size=len(t))
    wire = np.convolve(wire, [0.18, 0.49, 0.17, -0.34, -0.4, -0.1], mode="same")
    body = 0.7 * shell + 0.54 * np.sin(TAU * 336 * t) * np.exp(-32 * t)
    body += wire * (0.5 * np.exp(-22 * t) + 0.13 * np.exp(-10 * t))
    for delay, gain in ((0.012, 0.28), (0.026, 0.16), (0.049, 0.1)):
        i = round(delay * RATE)
        body[i:] += body[:-i].copy() * gain
    return np.tanh(body * 1.45) * np.minimum(1, (t[-1] - t) / 0.04)


def band(changes, *, breakdown=False, finale=False):
    """Arrange a take in eighth notes. Keep the snare out of the backing."""
    rng = np.random.default_rng(94)
    out = np.zeros((BAR * len(changes), 2))
    pad = np.zeros_like(out)
    t = clock(0.46)
    kick = np.sin(TAU * (49 * t + 3.6 * (1 - np.exp(-43 * t)))) * np.exp(-10 * t)
    kick += 0.11 * rng.normal(size=len(t)) * np.exp(-220 * t)
    palm = clock(0.23)
    for bar, chord in enumerate(changes):
        root, voicing = CHORDS[chord]
        start = 8 * bar
        ending = finale and bar == len(changes) - 1
        for i, note in enumerate(voicing):
            for side in (-1, 1):
                layer(
                    pad,
                    start + 0.044 * i,
                    tone(note, 2.38, 0.13, 0.53, 0.33, side * 0.003),
                    0.048,
                    side * 0.81,
                )
            if ending:
                layer(out, start + 0.09 * i, string(note, True), 0.1, 0.21 * i - 0.5)
            elif not breakdown:
                chop = string(note, False)[: len(palm)] * np.minimum(
                    1, (palm[-1] - palm) / 0.08
                )
                for offset in (1, 2.51, 4.52, 7):
                    layer(
                        out, start + offset + 0.018 * i, chop, 0.055, (-1) ** i * 0.63
                    )
        for off in (0, 2, 4, 6):
            if not (ending or breakdown) or off == 0:
                layer(out, start + off, kick, 0.35)
        if ending or breakdown:
            layer(out, start, bass(root, 1.8), 0.21)
            if breakdown:
                for side, pitch in ((-0.8, 69), (0.8, 78)):
                    layer(
                        out,
                        start + 3,
                        tone(pitch, 1.25, 0.012, 3, 0.26)[::-1],
                        0.065,
                        side,
                    )
        else:
            for off, semi, length in (
                (0, 0, 0.54),
                (1.5, 12, 0.23),
                (3, 7, 0.34),
                (4, 0, 0.43),
                (5, 12, 0.25),
                (6.5, 7, 0.32),
                (7.5, 12, 0.12),
            ):
                layer(
                    out,
                    start + off,
                    bass(root + semi, length, -3 if off == 6.5 else 0),
                    0.234 if semi == 0 else 0.124,
                )
            for i in range(16):
                air = np.diff(rng.normal(size=len(t) + 1))
                offbeat = i % 4 == 2
                layer(
                    out,
                    start + i / 2,
                    air * np.exp(-(21 if offbeat else 58) * t),
                    0.017 if offbeat else 0.004,
                    (-1) ** i * 0.56,
                )
        if ending:
            continue
        for i, j in enumerate((0, 2, 4, 1, 3, 2, 4, 1)):
            note = voicing[j]
            layer(out, start + i + 0.5, keys(note), 0.07, 0.42 * (-1) ** i)
            if finale:
                layer(out, start + i, glass(note + 12, False), 0.049, -0.48 * (-1) ** i)
        melody = (
            ((0, 71), (1, 74), (3, 73), (4.5, 69))
            if bar % 2 == 0
            else ((1, 66), (3, 69), (4, 71), (5, 73))
        )
        if not breakdown:
            for off, pitch in melody:
                layer(out, start + off, horn(pitch), 0.085, 0.1)
                layer(out, start + off, string(pitch, False), 0.118, -0.21)
                if finale:
                    layer(out, start + off + 1.5, keys(pitch - 12), 0.055, 0.65)
    phase = (np.arange(len(out)) % (BAR // 4)) / RATE
    out += pad * (1 - 0.53 * np.exp(-11 * phase))[:, None]
    # Taper only the section seams, preserving the kick on each downbeat.
    out[-960:] *= np.linspace(1, 0, 960)[:, None]
    return out


def mix(takes):
    common = band((0, 1, 2, 3, 0, 1))
    bridge = band((2, 3), breakdown=True)
    lift = band((2, 3, 0, 1, 2, 3, 0, 4), finale=True)
    out = np.concatenate((common, bridge, common, bridge, lift))
    if len(out) != len(takes) * 2 * BAR:
        raise ValueError("Give each score snapshot two bars of backing.")
    drum = snare()
    for i, take in enumerate(takes):
        for start in (16 * i, 16 * i + 8):
            for beat in take.beats:
                layer(out, start + 2 * (beat - 1), drum, 0.47)
    out[-BAR // 4 :] *= np.linspace(1, 0, BAR // 4)[:, None]
    for start in (0, 8 * BAR):
        out[start : start + 480] *= np.linspace(0, 1, 480)[:, None]
    out = np.tanh(out * 1.28)
    return (out * (0.84 / np.max(np.abs(out)))).astype(np.float32)
