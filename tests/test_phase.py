import doctest
import unittest

from score import phase


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(phase))
    return tests


class OddBar(unittest.TestCase):
    def test_carry_the_unfinished_pulse_and_the_rounding_remainder(self):
        chart = phase.arrangement("eighth", 3, "7/8", 135)
        bars = chart["bars"]
        self.assertEqual(bars[1]["notes"][0], (0, 1))
        self.assertEqual(bars[1]["pulses"][0], 10666)
        self.assertEqual(sum(row["edges"][-1] for row in bars), 448000)

        # Three against four at 135 BPM returns musically before the exact
        # integer-frame cycle. The second pass must absorb a one-frame carry.
        cross = phase.arrangement("cross", 3, "4/4", 135)["bars"]
        self.assertEqual([bar["edges"][-1] for bar in cross], [85333, 85334, 85333])
