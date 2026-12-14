"""Hear an echo on the same pitch without moving the underlying phrase."""

import doctest
import unittest

from score import rack
from score.arrangement import parts
from score.window_seat import Rhythm, rhythm


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(rack))
    return tests


class RackTest(unittest.TestCase):
    def test_echo_follows_each_pluck_and_leaves_the_guitar_on_its_beat(self):
        song, bank = rack.rack()
        bar = song["bars"][0]
        take = Rhythm(**song["patterns"][0])
        self.assertEqual(take, rhythm(9))

        def hits(ms):
            gains = dict(song["gains"], pluck=song["echoes"][ms // song["step"]])
            return list(parts(bar, take, gains))

        plain, delayed = hits(0), hits(125)
        guitar = [hit for hit in delayed if hit[1] in bar["guitar"]]
        self.assertEqual(guitar, [hit for hit in plain if hit[1] in bar["guitar"]])
        lead = bar["plucks"][0]
        self.assertEqual([t for t, k, *_ in plain if k == lead], [12000])
        self.assertEqual([t for t, k, *_ in delayed if k == lead], [12000, 18000, 24000])
        # One preceding bar supplies all release tails at the loop seam.
        for t, key, *_ in hits(rack.MAX_MS):
            self.assertLessEqual(t + len(bank[key]) // 2, 2 * bar["edges"][-1])
