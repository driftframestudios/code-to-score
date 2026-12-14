"""Compare a 7/8 edit with the same passage inside continuous playback."""

import doctest
import unittest
from dataclasses import asdict

import numpy as np

from score import clock, seven
from score.arrangement import render


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(clock))
    return tests


class Seven(unittest.TestCase):
    def test_pickup_advances_one_eighth_and_the_last_echo_reaches_bar_one(self):
        song, bank = seven.loop()
        written = render(song, bank)
        repeated = render(
            {**song, "bars": song["bars"] * 2, "patterns": song["patterns"] * 2}, bank
        )
        # A last-bar echo starts after the seam. Compare its actual samples.
        np.testing.assert_allclose(
            repeated[178407 : 178407 + 4800], written[:4800], atol=1e-6
        )
        # Hold the previous pair fixed so its ringing notes stay identical.
        edited = render(
            {
                **song,
                "bars": song["bars"] * 2,
                "patterns": [*song["patterns"], asdict(seven.EARLIER)],
            },
            bank,
        )
        self.assertGreater(np.max(np.abs(written[:4800] - edited[:4800])), 0.001)
        shift = np.flatnonzero(np.any(edited[178407:] != repeated[178407:], axis=1))
        self.assertLessEqual(abs(shift[0] - 63717), 2)
