"""Read the same bass roots and chord inversions as the Free Play renderer."""

from .freeplay import CHORDS, MIX_HARMONIES
from .gallery import TONICS, voicings

SHAPES = voicings(CHORDS)
WRITTEN = TONICS.index("Fs")


def bars(tonic: str, mode: str, harmony: str) -> tuple[tuple[int, ...], ...]:
    """Give each bar's bass and four lead pitches in MIDI order.

    The second Sunrise chord keeps its inversion. Lowering the key one semitone
    lowers all five pitches, including the root under the upper voices.

    >>> bars("Fs", "Original", "Sunrise")[1]
    (37, 65, 68, 71, 73)
    >>> bars("F", "Original", "Sunrise")[1]
    (36, 64, 67, 70, 72)
    """
    shift = TONICS.index(tonic) - WRITTEN
    shapes = SHAPES[mode]
    voiced = (shapes[symbol] for symbol in MIX_HARMONIES[harmony])
    return tuple(tuple(n + shift for n in (bar["root"], *bar["notes"])) for bar in voiced)
