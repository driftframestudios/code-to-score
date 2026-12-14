"""Exercise the signal and the independent score clocks."""

import doctest
import unittest

from score import modulation


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(modulation))
    return suite


class SignalRackTest(unittest.TestCase):
    def test_reverse_and_bypass_keep_the_centre_available(self):
        values = [modulation.cutoff(i) for i in range(5)]
        self.assertEqual(modulation.mapped(values, 4, 100, True), 400)
        self.assertEqual(modulation.mapped(values, 4, 0, True), 800)
        with self.assertRaises(ValueError):
            modulation.cutoff(5)

    def test_swing_moves_the_offbeat_and_seven_moves_the_next_bar(self):
        def anchors(groove):
            notes = modulation.answer(groove)
            return tuple(notes[i].ms for i in (0, 1, 4))

        self.assertEqual(anchors("Straight"), (250, 500, 2000))
        self.assertEqual(anchors("Swing"), (325, 500, 2000))
        self.assertEqual(anchors("Seven"), (250, 500, 1750))
        echo = modulation.section("Seven", "Echo", 418)
        self.assertEqual([hit.ms - 3500 for hit in echo if hit.ms >= 3500], [125, 312.5])
