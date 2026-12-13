import doctest
import unittest

import numpy as np

from score import window_seat
from score.arrangement import parts, render, samples
from score.band import instruments
from score.reference import duet
from score.window_seat import BAR, Rhythm


def load_tests(loader, tests, pattern):
    for module in (duet, window_seat):
        tests.addTests(doctest.DocTestSuite(module))
    return tests


class WindowSeat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.song, cls.waves = instruments()

    def test_move_the_plucks_onto_the_guitar_then_change_the_second_condition(self):
        bar = self.song["bars"][8]

        def dry(pattern):
            return [
                (time, key)
                for time, key, left, _ in parts(bar, pattern, self.song["gains"])
                if left > 0.1
            ]

        aligned = Rhythm(plucks=(0, 3, 6))
        self.assertEqual(dry(Rhythm())[1], (12000, "glass-73"))
        self.assertEqual(dry(aligned)[:2], [(0, bar["guitar"][0]), (0, "glass-73")])
        self.assertEqual(
            dry(Rhythm(plucks=(0, 3, 6), branch="elif")),
            dry(Rhythm(plucks=())),
        )
        self.assertEqual(self.song["patterns"][4]["plucks"], (1, 4, 7))

    def test_last_rim_crosses_the_seam_at_the_same_sample_as_continuous_play(self):
        first = self.song["bars"][0]
        last = self.song["bars"][-1]
        bank = samples(self.waves)
        # Isolate the rim tail from a deliberately empty melodic pattern.
        empty = {"guitar": (), "plucks": (), "branch": "if"}
        loop = render({**self.song, "bars": [first, last], "patterns": [empty]}, bank)
        continuous = render({**self.song, "bars": [last, first], "patterns": [empty]}, bank)
        np.testing.assert_allclose(loop[:4800], continuous[BAR : BAR + 4800], atol=1e-6)
        clean = {**last, "drums": [hit for hit in last["drums"] if hit[1] != "rim"]}
        without = render({**self.song, "bars": [first, clean], "patterns": [empty]}, bank)
        self.assertGreater(float(np.max(abs(loop[:4800] - without[:4800]))), 0.001)
