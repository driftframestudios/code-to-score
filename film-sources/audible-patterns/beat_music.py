"""A swung rhythm section under eight straight quarter-note decisions."""

from functools import lru_cache

import numpy as np

from answer_music import horn
from duet_music import bass, glass, string
from hit_music import snare
from lesson import RATE
from loop_music import keys
from music import TAU, clock, hz, tone
from space_music import BAR, layer
from textures import bloom, squelch

PITCH = {
    "Keys": {"D": 62, "B": 59, "A": 57, "G": 55},
    "Horn": {"E": 76, "D": 74},
    "Bell": {"B": 83, "A": 81},
}
PAN = {"Keys": -0.39, "Horn": 0.32, "Bell": 0.52}
# Bass, then a close voicing for the filtered guitar.
CHORDS = {
    "D69": (38, (52, 54, 59, 69)),
    "Bm7": (35, (50, 54, 57, 62)),
    "Gmaj9": (31, (50, 54, 57, 59)),
    "Em9": (40, (50, 54, 55, 59)),
    "A13": (33, (49, 55, 59, 66)),
    "Asus": (33, (50, 55, 59, 64)),
    "Cmaj9": (36, (50, 55, 59, 64)),
    "Gm6": (31, (50, 55, 58, 64)),
}
# The same backing returns when the scheduling policy changes.
DUET = (("Bm7", "Gmaj9"), "break")
REPRISE = (("Em9", "Asus"), "disco")
BEDS = {
    "keys": (("D69", "Gmaj9"), "intro"),
    "horn": (("Bm7", "Asus"), "intro"),
    "load": (("Em9", "A13"), "rise"),
    "fifo": DUET,
    "wait": (("D69", "Gmaj9"), "disco"),
    "separate": (("Cmaj9", "Gmaj9"), "wash"),
    "predict": (("Gm6", "A13"), "rise"),
    "rotate": DUET,
    "empty": (("D69", "Gmaj9"), "disco"),
    "cost": (("Bm7", "Em9"), "wash"),
    "before": REPRISE,
    "after": REPRISE,
    "bell": (("Gmaj9", "Gm6"), "rise"),
    "three": (("Bm7", "Gmaj9"), "lift"),
    "finish": (("Em9", "A13"), "lift"),
    "close": (("Gm6", "D69"), "last"),
}


@lru_cache
def voice(player, note):
    pitch = PITCH[player][note]
    if player == "Keys":
        wave = 0.69 * keys(pitch) + 0.21 * keys(pitch + 12)
        wave += 0.36 * string(pitch, False)[: len(wave)]
    elif player == "Horn":
        wave = 0.70 * horn(pitch) + 0.18 * horn(pitch - 12)
    else:
        t = clock(0.81)
        phase = TAU * hz(pitch) * t
        wave = (
            (np.sin(phase) + 0.18 * np.sin(2.71 * phase) * np.exp(-8 * t))
            * np.minimum(1, t / 0.007)
            * np.exp(-4.2 * t)
            * 0.86
        )
    # Each scheduled player owns one beat, including the release.
    return wave[: RATE // 2] * np.minimum(1, np.arange(RATE // 2)[::-1] / 3600)


def players(take):
    out = np.zeros((BAR * 2, 2))
    for beat, strike in enumerate(take.strikes):
        layer(
            out, 2 * beat, voice(strike.player, strike.note), 0.272, PAN[strike.player]
        )
    return out


@lru_cache
def rhythm(changes, feel):
    """Keep the accompaniment independent of every dispatch decision."""
    rng = np.random.default_rng(1111)
    drums = np.zeros((BAR * 2, 2))
    music = np.zeros_like(drums)
    t = clock(0.46)
    kick = np.sin(TAU * (49 * t + 3.25 * (1 - np.exp(-48 * t)))) * np.exp(-9 * t)
    kick += rng.normal(size=len(t)) * 0.094 * np.exp(-260 * t)
    snap = snare()
    mute = clock(0.165)
    taper = np.minimum(1, (mute[-1] - mute) / 0.064)
    full = feel in ("disco", "break", "lift")
    for i, chord in enumerate(changes):
        root, voicing = CHORDS[chord]
        start = i * 8
        last = feel == "last" and i == 1
        for k, note in enumerate(voicing):
            for side in (-1, 1):
                layer(
                    music,
                    start + k * 0.035,
                    bloom(note, side),
                    0.021 if full else 0.028,
                    side * 0.82,
                )
            if full:
                stab = string(note, False)[: len(mute)] * taper
                for step in (1.025, 2.57, 4.56, 7.04):
                    layer(
                        music, start + step + k * 0.022, stab, 0.072, (k - 1.5) * 0.44
                    )
            else:
                layer(
                    music, start + 0.05 * k, string(note, True), 0.087, (k - 1.5) * 0.44
                )
            if feel in ("rise", "wash", "last"):
                layer(
                    music,
                    start + k * 0.018,
                    string(note, True)[::-1],
                    0.056,
                    (-1) ** k * 0.7,
                )
        if last:
            layer(music, start, bass(root, 1.98), 0.201)
            continue
        if full:
            for step, interval, length in (
                (0, 0, 0.38),
                (1.56, 12, 0.22),
                (3, 7, 0.21),
                (4, 0, 0.40),
                (5.56, 12, 0.26),
                (7, 7, 0.21),
            ):
                layer(
                    music,
                    start + step,
                    bass(root + interval, length, -4 if interval == 12 else 0),
                    0.211 if not interval else 0.122,
                )
        else:
            layer(music, start, bass(root, 1.83), 0.19)
        if feel in ("rise", "lift"):
            for j, k in enumerate((0, 2, 1, 3, 1, 2, 3, 2)):
                at = start + j + 0.54
                layer(
                    music,
                    at,
                    squelch(root + (j % 2) * 12, 5 + j, -5 if j % 2 else 0),
                    0.064,
                )
                layer(music, at, glass(voicing[k], False), 0.047, (-1) ** j * 0.7)
                layer(music, at + 1.5, keys(voicing[k]), 0.025, -((-1) ** j) * 0.7)
        kicks = (0, 3, 5.5) if feel == "break" else (0, 2, 4, 6) if full else (0, 4)
        if feel == "rise" and i:
            kicks = (0,)
        for step in kicks:
            layer(drums, start + step, kick, 0.349 if full else 0.25)
        for step in (2, 6) if full else (4,):
            layer(drums, start + step, snap, 0.195 if full else 0.132)
            layer(drums, start + step + 0.09, snap, 0.041, -0.63)
        for j in range(16):
            off = j % 4 == 2
            hat = np.diff(rng.normal(size=len(t) + 1)) * np.exp(
                (-18 if off else -70) * t
            )
            gain = (0.014 if off else 0.004) * (1 if full else 0.45)
            layer(drums, start + j * 0.5 + 0.068 * (j % 2), hat, gain, (-1) ** j * 0.58)
        if i and feel in ("rise", "lift"):
            for j in range(8):
                layer(drums, 14 + j * 0.25, snap, 0.015 + j * 0.011, 0.72 - j * 0.19)
            layer(music, 12, tone(voicing[0] + 12, 1, 0.01, 4, 0.45)[::-1], 0.11, -0.35)
    if feel in ("wash", "rise"):
        size = RATE // 16
        at = 2 * BAR - size * 8
        grain = music[at : at + size].copy() * np.hanning(size)[:, None]
        for j in range(8):
            music[at + j * size : at + (j + 1) * size] = grain[:: (-1) ** j] * (
                1.5 - 0.15 * j
            )
    duck = 1 - 0.47 * np.exp(-(np.arange(len(drums)) % (RATE // 2)) / 4650)
    out = drums + music * duck[:, None]
    out[-1600:] *= np.linspace(1, 0, 1600)[:, None]
    return out


def mix(takes):
    score = np.concatenate(
        [rhythm(*BEDS[take.scene]) + players(take) for take in takes]
    )
    score[-10500:] *= np.linspace(1, 0, 10500)[:, None]
    wave = np.tanh(score * 1.36)
    return (wave * 0.835 / np.max(np.abs(wave))).astype("f")
