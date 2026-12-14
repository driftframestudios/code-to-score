"""Write the rhythm section and build a reusable bank of mono instruments."""

from dataclasses import asdict
from fractions import Fraction
from functools import lru_cache

import numpy as np

from .clock import eighth_edges
from .reference.instruments import bass, glass, saw_bass, string
from .reference.lesson import RATE, STEP_SAMPLES
from .reference.music import TAU, clock, tone
from .window_seat import BAR, FORM, LENGTH, RULES, compile_rule, harmony, rhythm

KIT_SEED = 418


def kit():
    rng = np.random.default_rng(KIT_SEED)
    t = clock(0.46)
    kick = np.sin(TAU * (47 * t + 3.35 * (1 - np.exp(-55 * t)))) * np.exp(-11 * t)
    snap = rng.normal(size=len(t))
    clap = tone(56, 0.46, 0.001, 19, 0.48) * 0.5
    for delay in (0, 0.011, 0.024):
        clap += 0.29 * snap * np.where(t >= delay, np.exp(-37 * (t - delay)), 0)
    rim = tone(77, 0.14, 0.001, 30, 1.2) + 0.5 * tone(84, 0.14, 0.001, 55, 0.4)
    h = clock(0.16)
    hat = np.diff(rng.normal(size=len(h) + 1)) * np.exp(-51 * h)
    brush = (
        np.diff(rng.normal(size=len(h) + 1)) * np.minimum(1, h / 0.023) * np.exp(-35 * h)
    )
    return {"kick": kick, "snare": clap, "rim": rim, "hat": hat, "brush": brush}


def event(slot, name, level, pan=0.0):
    return (
        round(Fraction(str(slot)) * STEP_SAMPLES),
        name,
        round(level * (1 - pan) ** 0.5, 6),
        round(level * (1 + pan) ** 0.5, 6),
    )


def percussion(bar):
    if 41 <= bar <= 48:
        return
    closing = bar >= 93
    trap = 17 <= bar <= 40
    garage = 49 <= bar <= 80
    if garage:
        kicks = (0, 2.5, 5.5) if bar % 2 else (0, 3.5, 5, 7.5)
    elif trap:
        kicks = (0, 3, 5.5) if bar % 2 else (0, 2.5, 6)
    else:
        kicks = (0, 4) if closing else (0, 3.5, 4)
    for slot in kicks:
        yield event(slot, "kick", 0.35 if slot == 0 or garage else 0.23)
    if garage or trap or 9 <= bar < 17:
        for slot in (2, 6) if garage else (4,):
            yield event(slot, "snare", 0.245 if garage else 0.18, -0.09)
    if bar < 25 or bar >= 65:
        for slot in (2, 5, 7):
            yield event(slot, "rim", 0.079, -0.25)
    if bar == LENGTH:
        for slot, level, pan in ((7.5, 0.05, 0.6), (7.9, 0.026, -0.5)):
            yield event(slot, "rim", level, pan)
    if closing:
        return
    for i in range(8):
        yield event(i, "brush", 0.064 if i % 2 else 0.038, 0.46)
        if trap or garage or bar >= 9:
            yield event(
                i + (0.58 if garage else 0.5), "hat", 0.066 if garage else 0.036, -0.35
            )
    if (trap or garage) and bar % 4 == 0:
        for i in range(7):
            yield event(6.25 + i / 4, "snare" if bar % 8 == 0 else "hat", 0.022 + i * 0.01)


@lru_cache
def strum(chord):
    out = np.zeros(RATE)
    for i, note in enumerate(chord):
        offset = round(i * 0.0055 * RATE)
        wave = string(note, False)
        out[offset : offset + len(wave)] += wave * (1.55 if i == 3 else 1)
    return out


def backing(bar, root, chord, notes, bank):
    """Give the bass to one voice at a time. Leave room for the edited answer."""
    keys = 41 <= bar <= 48
    garage = 49 <= bar <= 80
    saw = 25 <= bar <= 40 or garage
    if not keys:
        for slot, delta, length in (
            ((0, 0, 0.46), (3, 7, 0.22), (5.5, 0, 0.31), (7, 12, 0.17))
            if saw
            else ((0, 0, 0.71), (3, 7, 0.21), (4, 0, 0.6))
        ):
            name = f"{'saw' if saw else 'bass'}-{root + delta}-{length}"
            if name not in bank:
                bank[name] = (saw_bass if saw else bass)(root + delta, length)
            yield event(slot, name, 0.218 if saw else 0.20)

    for side in (-1, 1):
        name = f"cloud-{chord[-1]}-{chord[1]}-{chord[0]}-{side}"
        if name not in bank:
            bank[name] = sum(tone(n, 1.98, 0.21, 0.82, 0.15, 0.0025 * side) for n in chord)
        yield event(0, name, 0.092 if bar >= 17 else 0.058, 0.77 * side)

    # Let the keys carry the melody through the break, then answer the last chorus.
    if keys or bar in range(65, 81) or bar % 8 == 0:
        hook = (0, 1.5, 3, 4.5, 6, 7) if keys else (2, 4.5, 7)
        for i, slot in enumerate(hook):
            pitch = notes[i % len(notes)] - (12 if keys and i % 3 == 0 else 0)
            name = f"keys-{pitch}"
            if name not in bank:
                bank[name] = tone(pitch, 1.18, 0.009, 3.8, 0.57)
            yield event(slot, name, 0.15 if keys else 0.069, -0.49)
    if bar % 8 == 0 and bar != LENGTH:
        yield event(7.25, "breath", 0.062, 0.33)


def instruments():
    bank = kit()
    bank["breath"] = bank["brush"][::-1]
    bars = []
    for bar, edges in enumerate(eighth_edges(LENGTH), 1):
        name, root, chord, notes = harmony(bar)
        guitar = []
        for shape in (chord, (*chord[:3], notes[1]), (*chord[:3], notes[2])):
            key = "strum-" + "-".join(map(str, shape))
            bank[key] = strum(shape)
            guitar.append(key)
        plucks = []
        for note in notes:
            key = f"glass-{note}"
            bank[key] = glass(note, False)
            plucks.append(key)
        bars.append(
            {
                "name": name,
                "edges": edges,
                "guitar": guitar,
                "plucks": plucks,
                "drums": list(percussion(bar)),
                "bed": list(backing(bar, root, chord, notes, bank)),
            }
        )
    data = {
        "rate": RATE,
        "meter": (4, 4),
        "drive": 1.20,
        "bar": BAR,
        "form": FORM,
        "bars": bars,
        "patterns": [asdict(rhythm(i)) for i in range(1, LENGTH, 2)],
        "rules": {name: compile_rule(rule) for name, rule in RULES.items()},
        "gains": {
            "guitar": [event(0, "", 0.24, -0.29), event(0.38, "", 0.039, 0.63)],
            "pluck": [
                event(0, "", 0.17, 0.27),
                event(1.5, "", 0.04, -0.65),
                event(3, "", 0.021, 0.65),
            ],
        },
    }
    return data, {name: sample / np.max(np.abs(sample)) for name, sample in bank.items()}
