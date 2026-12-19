"""Compile the clock, vocabulary and possible replies for Glyphs & Grooves."""

from itertools import cycle, islice
from pathlib import Path

from .afterglow_voices import HARMONICS
from .band import kit
from .export import RATE, encode, page, publish
from .freeplay import CHOICES, CHORDS, GROOVES, PATHS, PROGRESSIONS, answer, sample
from .reference.lesson import STEP_SAMPLES

BARS = 8
BEATS = 4
LIMIT = 16
FPS = 24
BEAT = STEP_SAMPLES * 2

# Voice, palette colour and chord degree belong to the score. Classifier output
# is evidence for the comparison below and never chooses the instrument.
GLYPHS = {
    "🎸": ("Guitar", "Finger", "gold", 0),
    "🎺": ("Chime", "Chime", "coral", 1),
    "🎷": ("Slide", "Gaze", "lilac", 2),
    "🎻": ("Strings", "pad", "mint", 3),
    "🥁": ("Snare", "snare", "coral", 0),
    "🎤": ("Echo", "Electric", "mint", 2),
    "🎵": ("Pluck", "Pluck", "gold", 1),
    "🎹": ("Keys", "Electric", "lilac", 0),
    "🍌": ("Bend", "sub", "mint", 1),
    "🍕": ("Slice", "rim", "lilac", 0),
    "⚽": ("Kick", "kick", "coral", 0),
    "🍍": ("Shaker", "brush", "gold", 0),
    "☁️": ("Wash", "wash", "lilac", 0),
    "❤️‍🔥": ("Octave", "Gaze", "gold", 0),
    "💥": ("Burst", "Bell", "mint", 3),
    "⏸️": ("Rest", "", "paper", 0),
}

# Recorded top labels and scores, first light then dark. One image per
# background, Apple Color Emoji at 160 px in a 224 px square, ResNet-50.
CLASSIFICATIONS = {
    "🎸": (("Electric guitar", 0.99998), ("Electric guitar", 0.99996)),
    "🎺": (("Cornet", 0.99929), ("Cornet", 0.99989)),
    "🎷": (("Sax", 0.99984), ("Sax", 0.99998)),
    "🎻": (("Violin", 0.99973), ("Violin", 0.99972)),
    "🥁": (("Drum", 0.96653), ("Drum", 0.78683)),
    "🎤": (("Microphone", 1), ("Microphone", 1)),
    "🍌": (("Banana", 0.99991), ("Banana", 0.88325)),
    "🍕": (("Pizza", 0.38578), ("Pizza", 0.91901)),
    "⚽": (("Soccer ball", 1), ("Soccer ball", 1)),
    "🍍": (("Pineapple", 0.99943), ("Pineapple", 0.99999)),
    "🎵": (("Hook", 0.98554), ("Hook", 0.94051)),
    "💥": (("Wall clock", 0.21878), ("Magnetic compass", 0.46367)),
}


def timeline(pattern):
    """Repeat token positions over one pass, keeping rests on the clock.

    >>> keys = ("❤️‍🔥", "⏸️", "🎸")
    >>> [(keys[i], sample, frame) for i, sample, frame in timeline(keys)[:4]]
    [('❤️‍🔥', 0, 0), ('⏸️', 24000, 12), ('🎸', 48000, 24), ('❤️‍🔥', 72000, 36)]
    """
    if not 1 <= len(pattern) <= LIMIT:
        raise ValueError(f"Choose 1 to {LIMIT} symbols.")
    positions = islice(cycle(range(len(pattern))), BARS * BEATS)
    return tuple((i, t * BEAT, t * BEAT * FPS // RATE) for t, i in enumerate(positions))


def studio(local=False):
    """Share one integer clock between the transport and the frame export."""
    calls = [
        tuple(2 * b for b in range(BEATS) if mask & (1 << b)) for mask in range(1 << BEATS)
    ]
    return {
        "local": local,
        "rate": RATE,
        "fps": FPS,
        "drive": 1,
        "bank": {name: encode(sample(wave)) for name, wave in kit().items()},
        "harmonics": HARMONICS,
        "bars": [
            {
                "edges": list(range(0, BEATS * BEAT + 1, STEP_SAMPLES)),
                "bed": [],
                "drums": [],
            }
            for _ in range(BARS)
        ],
        "glyphs": GLYPHS,
        "classifications": CLASSIFICATIONS,
        "timelines": [timeline(range(n)) for n in range(1, LIMIT + 1)],
        "choices": CHOICES,
        "paths": PATHS,
        "chords": CHORDS,
        "harmony": PROGRESSIONS,
        "grooves": GROOVES,
        "calls": calls,
        "replies": {
            name: [answer(call, name) if call else () for call in calls]
            for name in CHOICES["reply"]
        },
    }


def desk(local=False):
    return page("glyphs", studio(local))


if __name__ == "__main__":
    target = Path("rehearsals/glyphs.html")
    publish(target, desk())
    print(target.resolve().as_uri())
