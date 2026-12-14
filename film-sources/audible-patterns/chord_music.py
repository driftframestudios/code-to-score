"""Five quarter notes, grouped 3 + 2. The two tracks get the same backing."""

from functools import lru_cache

import numpy as np

from chords import BAR, BEAT, SCENE, phrase
from duet_music import bass, string
from hit_music import snare
from loop_music import keys
from music import TAU, clock
from order_music import MS, add, pad, reed

# Open voicings leave the third of C to the Python lists.
HOME = ((36, 48, 55, 62, 69), (31, 50, 55, 59, 69))
FLOAT = ((41, 48, 57, 60, 67), (38, 50, 57, 60, 67))
LIFT = ((38, 48, 57, 62, 67), (43, 50, 57, 59, 67))
LAND = ((36, 48, 55, 62, 67), (36, 48, 55, 59, 62))
# Hold harmony, drums and dynamics steady across each before/after pair.
SCORE = {
    "start": (HOME, "air"),
    "outer": (FLOAT, "pulse"),
    "inner": (LIFT, "rise"),
    "predict": (HOME, "pluck"),
    "lower": (HOME, "pluck"),
    "both": (FLOAT, "rise"),
    "restore": (LIFT, "air"),
    "split": (HOME, "pulse"),
    "equal": (HOME, "pluck"),
    "edit": (HOME, "pluck"),
    "solo": (FLOAT, "rise"),
    "last": (LIFT, "bloom"),
    "append": (LIFT, "bloom"),
    "finish": (LAND, "air"),
}


@lru_cache
def voice(note, plain):
    """A short, centered attack and a softer octave on the plucked string."""
    t = clock(0.242)
    n = len(t)
    y = keys(note)[:n]
    if not plain:
        y = 0.54 * y + 0.54 * reed(note)[:n] + 0.26 * string(note + 12, False)[:n]
    return y * np.minimum(1, (t[-1] - t) / 0.055)


def melody(track, plain):
    bus = np.zeros((BAR * MS, 2))
    for at, chord, index, note in phrase(track):
        spotlight = (chord, index) in {(0, 1), (1, 3)}
        add(bus, at, voice(note, plain), 0.41 if spotlight else 0.31)
    return bus


def rhythm(style, plain):
    bus = np.zeros((BAR * MS, 2))
    duck = np.ones(len(bus))
    rng = np.random.default_rng(1121)
    t = clock(0.38)
    click = np.sin(TAU * 1620 * t) * np.exp(-135 * t)
    for beat in range(5):
        add(bus, beat * BEAT, click, 0.14 if beat in (0, 3) else 0.061)
    if plain or style == "air":
        return bus, duck
    kick = np.sin(TAU * (49 * t + 3.4 * (1 - np.exp(-50 * t)))) * np.exp(-10 * t)
    for slot in (0, 3) if style == "pulse" else (0, 1.75, 3, 3.75):
        add(bus, slot * BEAT, kick, 0.31)
        start = round(slot * BEAT * MS)
        duck[start : start + len(t)] = 1 - 0.63 * np.exp(-t / 0.085)
    for slot in (2, 4):
        add(bus, slot * BEAT, snare(), 0.157)
        add(bus, slot * BEAT + 28, click, 0.055, -0.42)
    for k in range(20):
        if style == "pulse" and k % 2:
            continue
        noise = np.diff(rng.normal(size=len(t) + 1))
        tick = noise * np.exp(-(27 if k % 4 == 2 else 84) * t)
        add(bus, k * BEAT / 4, tick, 0.013 if k % 2 == 0 else 0.006, (-1) ** k * 0.55)
    return bus, duck


@lru_cache
def backing(changes, style, plain):
    drums, duck = rhythm(style, plain)
    bed = np.zeros_like(drums)
    for start, beats, (root, *notes) in zip((0, 3), (3, 2), changes, strict=True):
        at = BEAT * start
        add(bed, at, bass(root, 0.88), 0.2)
        if plain:
            continue
        n = beats * BEAT * MS
        env = np.minimum(1, np.arange(n)[::-1] / (160 * MS))
        for j, note in enumerate(notes):
            for side in (-1, 1):
                sound = pad(note, side, style in ("rise", "bloom"))[:n] * env
                add(bed, at, sound, 0.037, side * 0.85)
            if style == "rise":
                add(bed, at, string(note, True)[:n][::-1] * env, 0.038, j / 3 - 0.5)
        if style in ("pluck", "rise", "bloom"):
            add(bed, at + BEAT * 0.75, bass(root + 12, 0.43), 0.109)
            # A high answer in the spaces between the three longer notes.
            if start == 0:
                for j, pitch in enumerate((79, 81, 74)):
                    add(
                        bed,
                        BEAT * (j + 0.52),
                        string(pitch, False),
                        0.077,
                        (-1) ** j * 0.64,
                    )
            if style == "bloom":
                add(bed, at + 130, reed(notes[-1] + 12), 0.083, -0.54)
    if not plain:
        echo = 375 * MS
        bed[echo:] += 0.19 * bed[:-echo, ::-1].copy()
    mix = drums + duck[:, None] * bed
    mix[-1800:] *= np.linspace(1, 0, 1800)[:, None]
    return mix


def soundtrack(scenes, plain=False):
    mix = np.empty((len(scenes) * SCENE * MS, 2))
    for i, scene in enumerate(scenes):
        bed = backing(*SCORE[scene.name], plain)
        for side, track in enumerate((scene.base, scene.take)):
            start = (2 * i + side) * BAR * MS
            mix[start : start + len(bed)] = bed + melody(track, plain)
    mix[-4800:] *= np.linspace(1, 0, 4800)[:, None]
    return (0.85 * np.tanh(mix * 1.6)).astype("f")
