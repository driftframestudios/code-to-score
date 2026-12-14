# Adapted from Audible Patterns under Apache-2.0. Use the package-local lesson.

"""Original stereo score. The lead and the camera read the same cues."""

import numpy as np

from .lesson import RATE, STEP_SAMPLES, remove, restore

# Bass root and electric piano voicings. The lead supplies the upper extensions.
CHORDS = (
    (42, (53, 58, 61, 68)),  # F#maj9
    (39, (54, 58, 61, 65)),  # D#m9
    (35, (51, 54, 58, 61)),  # Bmaj9
    (37, (47, 54, 56, 63)),  # C#9sus4
)
TAU = 2 * np.pi


def hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def clock(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def tone(note, length, attack, decay, brightness, detune=0):
    t = clock(length)
    phase = TAU * hz(note) * (1 + detune) * t
    # The upper partials fade sooner than the fundamental.
    bell = np.sin(phase + brightness * np.exp(-18 * t) * np.sin(phase * 2))
    glow = np.sin(phase * 2.002) * brightness * np.exp(-8 * t) * 0.42
    envelope = np.minimum(t / attack, 1) * np.exp(-decay * t)
    return (bell + glow) * envelope * np.minimum(1, (length - t) / 0.04)


def mix(cues):
    bus = np.zeros((len(cues) * STEP_SAMPLES, 2))
    rng = np.random.default_rng(307)

    def add(step, wave, gain, pan=0):
        start = round(step * STEP_SAMPLES)
        chunk = bus[start : start + len(wave)]
        chunk += wave[: len(chunk), None] * gain * np.sqrt([1 - pan, 1 + pan])

    t = clock(0.48)
    kick = np.sin(TAU * (49 * t + 2.8 * (1 - np.exp(-48 * t)))) * np.exp(-10 * t)
    for cue in cues:
        step = cue.step
        bar, slot = divmod(cue.local, 8)
        half = cue.scene.action is remove and bar >= 1
        finale = cue.scene.action is restore
        root, chord = CHORDS[0 if finale and bar == 2 else bar % 4]
        # A louder attack identifies the phrase start, even off the downbeat.
        lead = tone(cue.pitch, 0.62, 0.004, 7, 0.56)
        level = 0.24 if cue.index == 0 else 0.145
        add(step, lead, level)
        add(step + 1.5, lead, level * 0.19, 0.72)
        add(step + 3, lead, level * 0.11, -0.72)
        if slot == 0:
            for i, pitch in enumerate(chord):
                for side in (-1, 1):
                    pad = tone(pitch, 2.65, 0.29, 0.76, 0.21, side * 0.0024)
                    add(step + i * 0.028, pad, 0.044, side * 0.75)
        if slot in ((0, 5) if half else (0, 3, 6)):
            for i, pitch in enumerate(chord):
                add(
                    step + i * 0.024,
                    tone(pitch, 0.72, 0.008, 5, 0.85),
                    0.061,
                    (i - 1.5) * 0.33,
                )
        if slot in (0, 4, 7):
            note = root + (7 if slot == 7 else 0)
            add(step, tone(note, 0.84 if slot != 7 else 0.22, 0.012, 3, 0.35), 0.21)
        # A quiet quarter-note pulse continues under the half-time snare.
        if slot % 2 == 0:
            add(step, kick, 0.32 if slot == 0 else 0.14)
        if slot in ((4,) if half else (2, 6)):
            noise = rng.normal(size=t.size) * np.exp(-25 * t)
            add(step, noise, 0.062 if half else 0.032)
            add(step, tone(55 if half else 76, 0.18, 0.001, 32, 1.1), 0.12, -0.19)
        for tick in range(4 if half and slot == 7 else 2):
            hat_t = clock(0.08)
            hiss = np.diff(rng.normal(size=hat_t.size + 1)) * np.exp(-74 * hat_t)
            add(
                step + tick * (0.25 if half and slot == 7 else 0.5),
                hiss,
                0.021 if slot % 2 and tick == 0 else 0.009,
                0.38 if tick else -0.4,
            )
        if finale and slot in (1, 3, 5, 7):
            add(step, tone(chord[bar] + 12, 1, 0.04, 4.5, 0.46), 0.068, -0.45)

    fade = round(0.42 * RATE)
    bus[-fade:] *= np.linspace(1, 0, fade)[:, None]
    peak = np.abs(bus).max()
    if not np.isfinite(peak) or peak == 0:
        raise ValueError("Check voice levels before encoding the mix.")
    return (bus * (0.86 / peak)).astype(np.float32)
