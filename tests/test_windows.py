"""Follow a search result across the bar line into the player."""

import doctest
import unittest

from score import windows


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(windows))
    return suite


class TapeTest(unittest.TestCase):
    def test_preserve_the_selected_repeat_or_decline(self):
        tape = "GBDEGAGBDEGA"
        self.assertEqual(windows.fewer_windows(tape, "GBDE", start=6, stride=2), (6, 3))
        self.assertIsNone(windows.fewer_windows(tape, "AAAA", start=6, stride=2))

    def test_crossing_the_bar_swaps_the_last_two_attacks(self):
        song = windows.studio()

        def phrase(start):
            return [(at / song["rate"], note) for at, note, _, _ in song["hits"][start]]

        self.assertEqual(phrase(0), [(0, "G"), (0.5, "B"), (1, "E"), (1.5, "D")])
        self.assertEqual(phrase(6), [(0, "G"), (0.5, "B"), (1, "D"), (1.5, "E")])
