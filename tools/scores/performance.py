"""Play the original instruments as notes, or print the stereo film mix."""

from base64 import b64decode
from typing import NamedTuple

import numpy as np

from score.afterglow_voices import RATE as R
from score.afterglow_voices import clock, release
from score.freeplay import afterglow, glass
from score.freeplay import voice as studio_voice
from score.second_wind_voices import synth

from .chart import SCORES, cells
from .palette import bell, fade, floor, kit, low, send


class Mix(NamedTuple):
    """Keep the original master trim (dB) fixed across both replies."""

    seed: int
    grit: float
    level: float
    drive: float
    trim: float


MIX = {
    "slow-glass": Mix(234, 0.69, 0.14, 1.3, -1.2),
    "night-dye": Mix(235, 0.97, 0.21, 2.2, -1.7),
    "cirrus": Mix(236, 0.73, 0.14, 1.4, -1.2),
    "slipstream": Mix(237, 0.78, 0.16, 2.9, -1.4),
    "violet-hour": Mix(238, 0.68, 0.18, 1.2, -1.5),
}
KEY, AIR, BASS, DRUM, ANSWER = range(5)


def _studio(palette, pitch):
    if palette == "Afterglow":
        return afterglow("pluck", pitch, 0.62)
    if palette == "Glass":
        return glass(pitch, False)
    return studio_voice({"Velvet": "velvet", "Halo": "finger"}[palette], pitch)


def _deadline(emit):
    """Recover the studio's actual guitar bed and deterministic stream demonstration."""
    from score.stream import studio

    data = studio()
    bank = {k: np.frombuffer(b64decode(v), "<i2") / 32767 for k, v in data["bank"].items()}
    pair = data["bars"][0]
    names = {
        "saw": (BASS, "deadline-bass"),
        "string": (KEY, "deadline-guitar"),
        "cloud": (AIR, "deadline-pad"),
        "kick": (DRUM, "kick"),
    }
    for start in (0, 4):
        for at, sample, left, right in (*pair["bed"], *pair["drums"]):
            family, _, rest = sample.partition("-")
            track, voice = names.get(family, (DRUM, None))
            pitch = int(rest.split("-")[0]) if rest and family != "cloud" else None
            energy = left**2 + right**2
            gain = 0.67 * np.sqrt(energy / 2)
            pan = (right**2 - left**2) / energy
            emit(track, bank[sample], start + at / R, gain, pan, voice, pitch)
    for bar, cell in enumerate(cells("deadline")):
        for at, pitch, _ in cell.melody:
            emit(KEY, bank[str(pitch)], bar * 2 + at, 0.28, 0, "deadline-pluck", pitch)


def perform(slug, emit, *, replies=False):
    """Send the band to the tape renderer. Add the two recorded leads on track 4 on request."""
    if slug == "deadline":
        _deadline(emit)
    else:
        _play(slug, emit, backing=not replies)


def render(slug, *, backing=False):
    """Print the mastered score. Deadline uses the same two cuts as the studio tour."""
    if slug == "deadline":
        from score.tour import streamed

        pcm = b"".join(b64decode(take["audio"]) for take in streamed())
        return np.frombuffer(pcm, "<i2").reshape(-1, 2) / 32767
    buses, duck, rng = _play(slug, None, backing=backing)
    return _master(slug, buses, duck, rng)


def _play(slug, emit, *, backing):
    chart = cells(slug)
    score = SCORES[slug]
    tri = score.edit_meter == "6/8"
    mix = MIX[slug]
    rng = np.random.default_rng(mix.seed)
    sounds = kit(rng)
    # Editable tapes need only the individual strikes. Skip the five stereo
    # buffers, sidechain envelope and effect passes when sending the notes.
    if emit is None:
        buses = [np.zeros((score.seconds * R, 2)) for _ in range(5)]
        duck = np.zeros(score.seconds * R)
        pulse = np.exp(-clock(0.42) * 10) * (1 - np.exp(-1300 * clock(0.42)))

    def strike(track, wave, start, gain, pan=0, voice=None, midi=None):
        if emit is None:
            send(buses[track], wave, start, gain, pan)
            if voice == "kick" and track == DRUM:
                pos = round(start * R)
                row = duck[pos : pos + len(pulse)]
                np.maximum(row, pulse * (gain / 0.6), out=row)
        else:
            emit(track, wave, start, gain, pan, voice, midi)

    def play(track, voice, pitch, start, gain, duration, pan=0):
        wave = bell(pitch, duration) if voice == "bell" else synth(voice, pitch, duration)
        strike(track, wave, start, gain, pan, voice, pitch)

    for b, cell in enumerate(chart):
        at = 2 * b
        comparison = cell.role == "Call"
        for n, p in enumerate(cell.chord):
            for side, voice in ((-1, "floor-left"), (1, "floor-right")):
                strike(
                    AIR,
                    floor(p, 2.4, side, mix.grit),
                    at,
                    0.030 if comparison else 0.047,
                    side * 0.75,
                    voice,
                    p,
                )
            play(
                KEY,
                "gaze" if slug == "night-dye" else "electric",
                p,
                at + 0.013 * n,
                0.074 if comparison else 0.113,
                1.28,
                (n - 1.5) * 0.24,
            )
        _bass(strike, cell, at, mix.drive, tri)
        if comparison:
            continue
        _melody(play, slug, cell, at, tri)
        if cell.kick:
            _rhythm(strike, cell, b, sounds, tri, mix.seed % 3)

    _comparisons(chart, play, strike, sounds, backing, DRUM if emit is not None else ANSWER)
    _transitions(chart, strike, sounds[1], rng, emit is not None)
    if emit is None:
        return buses, duck, rng


def _melody(play, slug, cell, at, tri):
    score = SCORES[slug]
    level = MIX[slug].level
    drop = cell.role in ("Drop", "Return")

    for a, (t, pitch, duration) in enumerate(cell.melody):
        play(
            KEY,
            score.voice,
            pitch,
            at + t,
            level * (0.82 if a % 2 else 1),
            duration,
            0.1 * (-1) ** a,
        )
        if drop and (cell.role == "Drop" or slug != "slipstream"):
            play(
                KEY,
                "gaze" if slug == "night-dye" else "silk",
                pitch - 12,
                at + t + 0.005,
                0.105,
                0.63,
                -0.22,
            )
    if not drop:
        return
    stack = cell.chord
    line = tuple(pitch for _, pitch, _ in cell.melody)
    for a in range(6 if tri else 8):
        if cell.role == "Return" and a % 2 == 0:
            continue
        p = stack[[0, 2, 1, 3, 2, 1, 3, 1][a]]
        play(
            KEY,
            "finger" if slug != "night-dye" else "hollow",
            p + (12 if slug != "slipstream" else 0),
            at + a * (1 / 3 if tri else 0.25) + 0.012,
            0.076,
            0.4,
            (-1) ** a * 0.46,
        )
    if slug == "slow-glass" and cell.role == "Return":
        play(AIR, "wash", line[0], at, 0.081, 1.85, 0.57)
        for a in range(3):
            play(
                KEY,
                "hollow",
                line[3 - a],
                at + 1.5 + a / 6,
                0.099,
                0.31,
                -0.34,
            )
    elif slug == "night-dye":  # Pulsed minor third shadow with a chopped release
        for m in range(4):
            play(
                AIR,
                "gaze",
                line[0] - 12,
                at + 0.5 * m,
                0.112,
                0.43 if cell.role == "Drop" else 0.23,
                (-1) ** m * 0.68,
            )
            play(
                AIR,
                "ember",
                stack[-1],
                at + 0.5 * m + 0.25,
                0.084,
                0.24,
                -((-1) ** m) * 0.64,
            )
    elif slug == "cirrus":  # Harmonic swells in contrary motion against the guitar
        for m, p in enumerate(line[::-1]):
            play(AIR, "wash", p, at + m / 3, 0.048, 0.92, (-1) ** m * 0.68)
        play(KEY, "chime", stack[1] + 12, at + 5 / 3, 0.086, 0.55, 0.36)
    elif slug == "slipstream" and cell.role == "Return":
        for m, p in enumerate(stack):
            play(KEY, "electric", p, at + 0.75 + 0.021 * m, 0.135, 0.72, 0.35)
            play(AIR, "finger", p + 12, at + 1.5 + m / 8, 0.069, 0.44, -0.57)
    elif slug == "violet-hour":
        for m in (0, 2, 3):
            play(
                KEY,
                "finger",
                stack[m],
                at + 2 / 3 + 0.008 * m,
                0.139,
                0.5,
                0.39,
            )
            play(
                KEY,
                "electric",
                stack[m],
                at + 1.5 + 0.015 * m,
                0.119,
                0.46,
                -0.49,
            )
        if cell.role == "Return":
            play(KEY, "silk", line[-1], at + 4 / 3, 0.152, 0.4, 0.1)


def _bass(strike, cell, at, drive, tri):
    root = cell.root
    if cell.role == "Call":
        strike(BASS, low(root, 1.63, 1.41), at, 0.191, voice="low", midi=root)
    elif at:
        drop = cell.role in ("Drop", "Return")
        strike(
            BASS,
            low(root, 0.68 if drop else 1.65, drive),
            at,
            0.298,
            voice="low",
            midi=root,
        )
        if drop:
            for t, p, d in (
                (5 / 6 if tri else 0.75, root + 7, 0.38),
                (4 / 3 if tri else 1.25, root, 0.63),
            ):
                slide = 7 if at % 4 and d > 0.5 else 0
                strike(
                    BASS,
                    low(p, d, 1.74, slide),
                    at + t,
                    0.229,
                    voice="slide" if slide else "low",
                    midi=p,
                )


def _rhythm(strike, cell, b, sounds, tri, phase):
    kick_wave, snare, hat, open_hat = sounds
    drop = cell.role in ("Drop", "Return")
    at = 2 * b
    unit = 2 / cell.grid
    for a in cell.kick:
        strike(DRUM, kick_wave, at + a * unit, 0.6 if not a else 0.54, voice="kick")
    for hit in cell.snare:
        t = hit * unit
        strike(DRUM, snare, at + t + 0.011, 0.32)
        strike(AIR, snare, at + t + 0.052, 0.106, -0.63)
    for a in range(cell.grid):
        if a % 2 and (not drop or (b + phase + a) % 3):
            continue
        strike(
            DRUM,
            hat,
            at + a * unit + (0.014 if a % 2 else 0),
            0.115 if not a % 4 else 0.185,
            (-1) ** (a // 2) * 0.26,
        )
    if drop:
        strike(DRUM, open_hat, at + (2 / 3 if tri else 0.25), 0.103, 0.42)
        if b % 2 == 0:
            strike(DRUM, snare, at + 1.75, 0.094, 0.33)
    if b in (3, 9, 11, 14):
        for a in range(6):
            strike(DRUM, hat, at + 1.5 + a / 12, 0.056 + 0.026 * a, 0.54 - 0.16 * a)
            if a % 2 == 0:
                strike(DRUM, snare, at + 1.5 + a / 12, 0.04 + 0.023 * a, -0.1)


def _comparisons(chart, play, strike, sounds, backing, lane):
    """Route each groove around the film's matched bed. Keep the written calls."""
    kick_wave, snare, hat, _ = sounds
    for bar in range(4, 8):
        cell, start = chart[bar], bar * 2
        for t, p, d in cell.melody:
            play(KEY, "silk", p, start + t, 0.14, d, -0.28)
        if not backing:
            for t, p, d in cell.reply:
                signal = _studio(cell.palette, p)[: round(d * R)].copy()
                signal *= min(0.39 / np.std(signal[: R // 4]), 1 / np.abs(signal).max())
                signal *= release(np.arange(len(signal)) / R, 0.02)
                strike(ANSWER, signal, start + t, 0.265, 0.19, "film-reply", p)
        for slot in cell.kick:
            strike(lane, kick_wave, start + slot / 8, 0.469, voice="kick")
        for slot in cell.snare:
            strike(lane, snare, start + slot / 8, 0.251)
        for slot in range(8):
            strike(DRUM, hat, start + slot * 0.25, 0.133 if slot % 2 else 0.078, -0.24)


def _transitions(chart, strike, snare, rng, tape):
    for end in (4, 8, 16, 24, 30):
        t = clock(1.08)
        wind = np.convolve(rng.normal(size=len(t)), np.hanning(19) / 10, mode="same")
        # The second comparison repeats the first bed. Its lead-in is the
        # same brush on both sides, with the wind returning on the downbeat.
        if not tape or end != 16:
            strike(AIR, wind * (t / 1.08) ** 3 * release(t, 0.03), end - 1.08, 0.127, 0.39)
            strike(
                AIR, synth("gaze", chart[0].melody[0][1], 1.0)[::-1], end - 1, 0.096, -0.53
            )
        release_wave = wind * np.exp(-t * 3)
        strike(AIR, release_wave, end, 0.159, -0.47)
        if tape and end == 8:
            strike(AIR, release_wave, 12, 0.159, -0.47)
    for a in range(3):
        strike(DRUM, snare, 16 + a / 12, 0.13 - 0.033 * a, -0.4 + 0.38 * a)
    if tape:
        # Draw the same eighteen reflection delays as the film desk before the brush.
        rng.random(18)
        brush = _brush(rng)
        for at in (11.5, 15.5):
            strike(AIR, brush, at, 0.088, -0.41)


def _brush(rng):
    noise = np.convolve(rng.normal(size=R // 2), np.hanning(11) / 6, mode="same")
    return noise * np.linspace(0, 1, len(noise)) ** 2


def _master(slug, buses, duck, rng):
    key, air, bass, drum, reply = buses
    tri = SCORES[slug].edit_meter == "6/8"
    # Cross-delays from the keys and eighteen room reflections. Bass stays dry.
    for a in range(1, 5):
        z = round(a * R * (1 / 3 if tri else 0.375))
        air[z:] += key[:-z, :: (-1 if a % 2 else 1)] * (0.34**a)
    refl = air + key
    for a in range(18):
        z = round(R * (0.021 + 0.017 * a + rng.random() * 0.011))
        air[z:, a % 2] += (
            refl[:-z, 1 - a % 2] * 0.087 * (-1) ** (a // 2) * np.exp(-a * 0.099)
        )
    depth = 0.62 if slug in ("night-dye", "slipstream") else 0.37
    bed = (
        drum + bass * (1 - duck[:, None] * 0.66) + (key + air) * (1 - duck[:, None] * depth)
    )
    send(bed, _brush(rng), 11.5, 0.088, -0.41)
    bed[8 * R : 12 * R] *= fade(clock(4), 0.002, 0.048)[:, None]
    bed[8 * R - 384 : 8 * R] *= np.linspace(1, 0, 384)[:, None]
    bed[16 * R : 16 * R + 96] *= np.linspace(0, 1, 96)[:, None]
    bed[12 * R : 16 * R] = bed[8 * R : 12 * R]
    audio = np.tanh((bed + reply) * 1.31) * 0.90
    audio *= fade(clock(32), 0.002, 1.17)[:, None]
    return audio * 10 ** (MIX[slug].trim / 20)
