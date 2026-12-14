"""Resolve eighth-note positions on the sample timeline before scheduling."""

from fractions import Fraction

from .reference.lesson import BPM, RATE


def eighth_edges(count: int, meter=(4, 4), bpm=BPM):
    """Each row gives local onsets and the exclusive end of a bar.

    Compute each boundary from beat zero. At 113 BPM two consecutive bars of
    seven eighths differ by a frame. Rounding one bar and repeating it drifts.

    >>> first, second = eighth_edges(2, (7, 8), 113)
    >>> first[-1], second[-1], first[-1] + second[-1]
    (89204, 89203, 178407)
    """
    numerator, denominator = meter
    if (
        type(count) is not int
        or not 1 <= count <= 128
        or type(numerator) is not int
        or not 2 <= numerator <= 12
        or type(denominator) is not int
        or denominator not in (4, 8)
        or type(bpm) is not int
        or not 40 <= bpm <= 240
    ):
        raise ValueError("Check the number of bars, quarter-note tempo and meter.")
    steps = numerator * 8 // denominator
    step = Fraction(30 * RATE, bpm)
    absolute = [round(i * step) for i in range(count * steps + 1)]
    return tuple(
        tuple(absolute[start + i] - absolute[start] for i in range(steps + 1))
        for start in range(0, count * steps, steps)
    )
