"""A 12/8 electric shuffle. Only the drum stem reads the simulated schedule."""

from functools import lru_cache

import numpy as np

from breakbeat_music import kit
from drift import BASS, BEAT, LENGTH
from duet_music import bass, string
from loop_music import keys
from music import TAU, clock, hz
from order_music import MS, add, reed

# Each bar pairs a bass walk and electric piano voicing with a reply from the lead.
D = ((38, 45, 42, 40), (54, 57, 61, 64), (78, 81, 83, 81, 76))
BM = ((35, 42, 45, 37), (50, 54, 57, 61), (74, 78, 81, 78, 73))
G = ((31, 38, 42, 45), (50, 54, 59, 69), (79, 83, 81, 78, 74))
A = ((33, 40, 43, 37), (49, 55, 59, 66), (76, 78, 81, 79, 76))
EM = ((40, 35, 38, 42), (50, 55, 59, 66), (79, 78, 74, 71, 74))
GM = ((31, 38, 41, 43), (50, 55, 58, 64), (82, 79, 76, 74, 70))
INTRO = (D, BM, "keys")
HOOK = (G, A, "chorus")
VERSE = (BM, EM, "answer")
BREAK = (D, A, "bare")
TURN = (G, GM, "lift")
END = (G, D, "home")
FORM = {
    "open": INTRO,
    "work": INTRO,
    "loop": VERSE,
    "early": BREAK,
    "gap": HOOK,
    "origin": HOOK,
    "fixed": VERSE,
    "wait": TURN,
    "before": HOOK,
    "after": HOOK,
    "stall": HOOK,
    "four": BREAK,
    "five": VERSE,
    "compare": TURN,
    "return": END,
    "land": END,
}


@lru_cache
def call(note):
    """A short slide into a reed doubled by a muted string."""
    t = clock(0.32)
    bend = TAU * hz(note) * (t - 0.0019 * (1 - np.exp(-40 * t)))
    body = np.sin(bend) * np.minimum(1, t / 0.012) * np.exp(-6 * t)
    return 0.54 * reed(note) + 0.47 * body + 0.21 * string(note - 12, False)[: len(t)]


@lru_cache
def backing(form, plain):
    first, second, style = form
    low = np.zeros((MS * LENGTH, 2))
    band = np.zeros_like(low)
    for bar, (walk, chord, hook) in enumerate((first, second)):
        start = bar * 4 * BEAT
        for j, note in enumerate(walk):
            at = BASS[4 * bar + j]
            add(low, at, bass(note, 0.49), 0.29)
            # This dry octave makes each reference attack audible on a phone.
            add(low, at, keys(note + 12), 0.126)
        if plain or style == "bare":
            continue
        for k, n in enumerate(chord):
            pan = (k - 1.5) * 0.35
            add(band, start + 11 * k, keys(n), 0.098, pan)
            add(band, start + BEAT * 2 + 8 * k, keys(n), 0.068, -pan)
            if style in ("lift", "home"):
                add(band, start + 500, string(n, True)[::-1], 0.034, pan)
        # Long-short shuffle. The hook leaves a gap for the next bass attack.
        for j, offset in enumerate((0, 2, 5, 6, 9)):
            note = hook[j]
            at = start + offset * BEAT / 3
            if style == "keys" and j % 2:
                continue
            add(band, at, call(note), 0.186)
            if style in ("chorus", "home"):
                add(band, at, string(note - 12, False), 0.095, -0.52)
        if style != "keys":
            for j, slot in enumerate((2, 5, 8, 11)):
                add(
                    band,
                    start + slot * BEAT / 3,
                    string(chord[(j + bar) % 4], False),
                    0.091,
                    0.56,
                )
    delay = BEAT * MS * 2 // 3
    band[delay:] += 0.19 * band[:-delay, ::-1].copy()
    y = band + low
    y[-2200:] *= np.linspace(1, 0, 2200)[:, None]
    return y


def drums(scene, plain):
    """Anchor each shuffled cell to its actual hit, including the late one."""
    y = np.zeros((MS * LENGTH, 2))
    sounds = kit()
    for i, at in enumerate(scene.hits):
        main = "Kick" if i % 2 == 0 else "Snare"
        add(y, at, sounds[main], 0.37 if main == "Kick" else 0.25)
        if plain:
            continue
        add(y, at, sounds["Hi-hat"], 0.096, 0.35)
        if i == 7:
            continue
        add(y, at + 2 * BEAT / 3, sounds["Hi-hat"], 0.104, -0.33)
        if i in (2, 6):
            add(y, at + BEAT / 3, sounds["Snare"], 0.054, -0.49)
            add(y, at + 2 * BEAT / 3, sounds["Kick"], 0.185)
        if i == 3:
            add(y, at + BEAT / 3, sounds["Hi-hat"], 0.044, 0.47)
    return y


def soundtrack(scenes, plain=False):
    y = np.concatenate([backing(FORM[s.name], plain) + drums(s, plain) for s in scenes])
    y[-8400:] *= np.linspace(1, 0, 8400)[:, None]
    return (0.85 * y).astype("f")
