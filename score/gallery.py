"""A view suggests two ways to play a note. The original slot remains the anchor."""

from .second_wind_voices import synth

LEADS = (
    "Glass",
    "Halo",
    "Velvet",
    "Silk",
    "Hollow",
    "Ember",
    "Sweep",
    "Afterglow",
    "Plain",
)
TONICS = ("C", "Cs", "D", "Ds", "E", "F", "Fs", "G", "Gs", "A", "As", "B")
SCALES = {
    "Ionian": (0, 2, 4, 5, 7, 9, 11),
    "Dorian": (0, 2, 3, 5, 7, 9, 10),
    "Aeolian": (0, 2, 3, 5, 7, 8, 10),
    "Mixolydian": (0, 2, 4, 5, 7, 9, 10),
}


def spellings(mode, tonic):
    """Spell each degree once. Keep the borrowed flat seventh in Original.

    >>> spellings("Ionian", "Fs")[5], spellings("Dorian", "C")[3]
    ('E♯', 'E♭')
    """
    root = TONICS.index(tonic)
    steps = SCALES["Ionian" if mode == "Original" else mode]
    naturals = (0, 2, 4, 5, 7, 9, 11)

    def candidate(start):
        names = [""] * 12
        weight = 0
        degrees = list(enumerate(steps))
        if mode == "Original":
            degrees.append((6, 10))
        for degree, step in degrees:
            i = (start + degree) % 7
            pitch = (root + step) % 12
            delta = (pitch - naturals[i] + 6) % 12 - 6
            if step in steps:
                weight += delta**2
            names[pitch] = "CDEFGAB"[i] + ("♯" if delta > 0 else "♭") * abs(delta)
        return weight, names

    return min(map(candidate, range(7)), key=lambda pair: pair[0])[1]


def seventh(scale, degree):
    """Build a seventh on a zero-based scale degree, wrapping into the next octave.

    >>> seventh(SCALES["Ionian"], 0), seventh(SCALES["Dorian"], 0)
    (((0, 4, 7, 11), 'maj7'), ((0, 3, 7, 10), 'm7'))
    >>> seventh(SCALES["Ionian"], 4)
    ((7, 11, 14, 17), '7')
    """
    notes = tuple(scale[i % 7] + 12 * (i // 7) for i in range(degree, degree + 7, 2))
    quality = {
        (4, 7, 11): "maj7",
        (3, 7, 10): "m7",
        (4, 7, 10): "7",
        (3, 6, 10): "m7♭5",
    }
    return notes, quality[tuple(n - notes[0] for n in notes[1:])]


def voicings(chords):
    # Keep the written inversions and borrowed Emaj7 for Original.
    degrees = {"F♯maj7": 0, "D♯m7": 5, "Bmaj7": 3, "C♯7": 4, "G♯m7": 1, "Emaj7": 6}
    modes = {"Original": {}}
    for chord, (root, notes) in chords.items():
        suffix = chord.lstrip("ABCDEFG♯")
        modes["Original"][chord] = {"root": root, "notes": notes, "quality": suffix}
    for name, scale in SCALES.items():
        shapes = modes[name] = {}
        for chord, degree in degrees.items():
            tones, quality = seventh(scale, degree)
            shapes[chord] = {
                "root": 32 + (42 + tones[0] - 32) % 12,
                "notes": sorted(63 + (66 + n - 63) % 12 for n in tones),
                "quality": quality,
            }
    return modes


def lead(name, note):
    """Use the 490 ms comparison envelope from Second Wind."""
    if name not in ("Silk", "Hollow", "Ember"):
        raise ValueError("Choose Silk, Hollow or Ember.")
    return synth(name.lower(), note, 0.49)


# Each additional voice is (delay in ms, steps along the chord, gain, instrument).
# A blank instrument follows the selected lead. Percussion uses a kit sample.
GESTURES = {
    "pickup": ("Glass pickup", (125, 1, 0.55, "Glass")),
    "double": ("Soft unison", (18, 0, 0.68, "Velvet")),
    "pair": ("Two voices", (0, 2, 0.68, "Halo")),
    "orbit": ("Triplet", (166.67, 1, 0.53, ""), (333.33, 2, 0.46, "")),
    "rim": ("Rim answer", (125, 0, 0.58, "rim")),
    "brush": ("Brush reply", (80, 0, 0.57, "brush")),
    "kick": ("Double kick", (0, 0, 0.6, "kick"), (187.5, 0, 0.43, "kick")),
    "glow": ("Late harmony", (187.5, 1, 0.61, "Afterglow")),
    "hold": ("Soft harmony", (0, 1, 0.6, "Velvet")),
    "last": ("Last word", (375, -1, 0.58, "Silk")),
    "echo": ("Tape echo", (375, 0, 0.54, ""), (750, 0, 0.28, "")),
    "slap": ("Slapback", (90, 0, 0.56, "")),
    "bounce": ("Ping pong", (150, 0, 0.56, ""), (300, 0, 0.4, "Glass")),
    "hat": ("Two hats", (0, 0, 0.35, "hat"), (125, 0, 0.5, "hat")),
    # The player releases these figures at the next anchor or bar line.
    "open": ("Open rise · eighths", (250, 1, 0.55, ""), (500, 2, 0.36, "")),
    "fall": ("Open fall · eighths", (250, -1, 0.55, ""), (500, -2, 0.36, "")),
    "skip": ("Skip and settle", (125, 2, 0.50, ""), (375, 1, 0.32, "")),
    "up": ("Cycle up · fast", (62.5, 1, 0.65, ""), (125, 2, 0.48, ""), (187.5, 3, 0.38, "")),
    "down": (
        "Cycle down · fast",
        (62.5, -1, 0.65, ""),
        (125, -2, 0.48, ""),
        (187.5, -3, 0.38, ""),
    ),
    "swing": ("Swing the echo", (166.67, 0, 0.6, "")),
    "roll": (
        "Snare roll",
        (62.5, 0, 0.25, "snare"),
        (125, 0, 0.35, "snare"),
        (187.5, 0, 0.49, "snare"),
    ),
    "fan": ("Strum", (26, 1, 0.56, ""), (53, 2, 0.48, ""), (80, 3, 0.41, "")),
    "stack": ("Chord stack", (0, 1, 0.42, ""), (0, 2, 0.42, ""), (0, 3, 0.42, "")),
    "split": ("Split the chord", (0, 2, 0.51, ""), (125, 1, 0.5, ""), (125, 3, 0.44, "")),
    "ghost": ("Ghost note", (62.5, -1, 0.5, "Hollow")),
    "flare": ("Ember flare", (125, 2, 0.55, "Ember")),
    "answer": ("Two steps back", (125, -1, 0.56, ""), (250, -2, 0.45, "")),
    "mirror": ("Return home", (125, 1, 0.5, ""), (250, 0, 0.43, "")),
}
# Room link, recommended voice, and the two most useful variations for each drawing.
GALLERY = {
    "lesson": ("one-note-early", "Glass", "pickup", "slap"),
    "duet": ("duet", "Halo", "pair", "double"),
    "loops": ("phase", "Silk", "orbit", "mirror"),
    "answers": ("relay", "Velvet", "answer", "pickup"),
    "space": ("one-space-left", "Silk", "last", "brush"),
    "hits": ("routing", "Hollow", "kick", "rim"),
    "harmony": ("voicing", "Velvet", "glow", "hold"),
    "ending": ("windows", "Ember", "last", "answer"),
    "echo": ("listening", "Afterglow", "echo", "bounce"),
    "beat": ("interlock", "Hollow", "hat", "kick"),
    "circles": ("selector", "Silk", "mirror", "orbit"),
    "takes": ("sketch", "Velvet", "double", "ghost"),
    "delays": ("stream", "Glass", "slap", "swing"),
    "order": ("patchbay", "Afterglow", "bounce", "rim"),
    "breakbeat": ("rack", "Hollow", "roll", "hat"),
    "chords": ("atlas", "Halo", "stack", "fan"),
    "changes": ("seven", "Ember", "split", "flare"),
    "revisions": ("window-seat", "Halo", "double", "glow"),
    "drift": ("modulation", "Sweep", "swing", "orbit"),
    "ties": ("patterns", "Afterglow", "rim", "glow"),
    "chorus": ("families", "Silk", "hold", "stack"),
    "verses": ("tapes", "Hollow", "ghost", "answer"),
    "pairing": ("decisions", "Ember", "pair", "split"),
    "arpeggio": ("arpeggio", "Afterglow", "open", "fall", "skip", "mirror", "up", "down"),
    "curve": ("soundscapes", "Ember", "flare", "down"),
}
