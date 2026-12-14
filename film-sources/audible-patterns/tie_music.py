"""A half-time dub groove. Each snare strike takes a snapshot of its sound."""

from functools import lru_cache

import numpy as np

from breakbeat_music import kit
from duet_music import bass, glass, string
from loop_music import keys
from music import TAU, clock, hz
from order_music import MS, add
from textures import bloom

BEAT_MS = 500
LENGTH_MS = 8 * BEAT_MS
TAP_MS = 3 * BEAT_MS / 8
GAINS = (1, 0.70, 0.48, 0.30)

# Bass root, offbeat voicing and the short horn line for each bar.
CM = (36, (51, 58, 62, 67), (67, 70, 74, 72))
F = (29, (51, 57, 60, 67), (69, 72, 75, 74))
AB = (32, (55, 60, 63, 70), (72, 75, 79, 77))
G = (31, (53, 59, 62, 68), (74, 71, 68, 67))
EB = (39, (55, 58, 62, 65), (70, 74, 77, 79))
BB = (34, (53, 58, 62, 67), (77, 74, 72, 70))
FORM = {
    "intro": (CM, F),
    "verse": (CM, BB),
    "turn": (AB, G),
    "chorus": (CM, F),
    "bridge": (EB, BB),
    "break": (AB, G),
    "close": (F, CM),
}


@lru_cache
def horn(note):
    """Bend into the note and let the high partial fade first."""
    t = clock(0.46)
    phase = TAU * hz(note) * (t - 0.002 * (1 - np.exp(-35 * t)))
    sweep = np.exp(-7 * t)
    wave = np.sin(phase) + 0.47 * np.sin(2 * phase) + 0.25 * np.sin(3 * phase)
    wave += 0.16 * sweep * np.sin(5.009 * phase)
    env = np.minimum(t / 0.035, 1) * np.minimum((t[-1] - t) / 0.18, 1)
    return np.tanh(1.45 * wave) * env * (0.45 + 0.55 * sweep)


@lru_cache
def band(section, plain):
    bus = np.zeros((LENGTH_MS * MS, 2))
    kit_sounds = kit()
    for bar, (root, chord, line) in enumerate(FORM[section]):
        start = bar * 4 * BEAT_MS
        for at in (0, 750, 1625):
            add(bus, start + at, kit_sounds["Kick"], 0.34 if at == 0 else 0.23)
        for at, step, length in (
            (0, 0, 0.57),
            (625, 12, 0.17),
            (875, 7, 0.6),
            (1625, 0, 0.32),
        ):
            add(
                bus, start + at, bass(root + step, length, -2 if at == 875 else 0), 0.24
            )
            add(bus, start + at, keys(root + step + 12), 0.081)
        if plain:
            continue
        if section in ("turn", "chorus", "bridge", "close"):
            for j, n in enumerate(chord):
                swell = bloom(n, (-1) ** j)[: 2 * 1000 * MS]
                swell = swell * np.minimum(1, np.linspace(6, 0, len(swell)))
                add(bus, start, swell, 0.041, 0.68 * (-1) ** j)
        if section == "break":
            continue
        for at in (250, 750, 1750):
            for j, n in enumerate(chord):
                chop = keys(n)[: MS * 154] * np.linspace(1, 0, MS * 154)
                add(bus, start + at + 4 * j, chop, 0.094, (j - 1.5) * 0.45)
        for k in (0, 2, 4, 5, 6, 8, 12, 14, 15):
            add(
                bus,
                start + k * 125 + (13 if k % 2 else 0),
                kit_sounds["Hi-hat"],
                0.044 if k % 2 else 0.062,
                0.36,
            )
        for j, n in enumerate(line):
            at = start + (0, 375, 625, 1625)[j]
            if section in ("intro", "verse") and j == 1:
                continue
            add(bus, at, string(n - 12, False), 0.14, -0.48)
            if section in ("intro", "turn", "bridge"):
                add(bus, at, glass(n, False), 0.12, 0.12)
            else:
                add(bus, at, horn(n), 0.165, 0.14)
                add(bus, at + 9, horn(n - 12), 0.079, -0.24)
    bus[-3840:] *= np.linspace(1, 0, 3840)[:, None]
    return bus


@lru_cache
def strike(tap):
    """Each return loses a little treble and pitch."""
    source = kit()["Snare"]
    if tap:
        # Smooth the wire noise before slowing the playback head.
        source = np.convolve(source, np.ones(3 * tap) / (3 * tap), mode="same")
        source = np.interp(
            np.arange(len(source)) * (1 - 0.035 * tap), np.arange(len(source)), source
        )
    return source * np.minimum(1, np.linspace(4, 0, len(source)))


def attacks(take):
    for beat, sound in take.hits:
        for tap in range(len(GAINS) if sound == "echo" else 1):
            yield (beat - 1) * BEAT_MS + tap * TAP_MS, tap


def mix(page, plain):
    bus = band(page.section, plain).copy()
    for ms, tap in attacks(page.take):
        add(bus, ms, strike(tap), 0.39 * GAINS[tap], (0, -0.41, 0.41, -0.16)[tap])
    return bus


def soundtrack(pages, plain=False):
    track = np.concatenate([mix(page, plain) for page in pages])
    track[-6000:] *= np.linspace(1, 0, 6000)[:, None]
    return (0.88 * track).astype("f")
