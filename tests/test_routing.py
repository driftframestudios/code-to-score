"""Distinguish a second interpretation from a spent iterator."""

import doctest
import unittest

from score import routing


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(routing))
    return suite


class Performance(unittest.TestCase):
    def test_preview_and_playback_can_share_a_reader_or_a_phrase(self):
        def play(reader):
            return routing.sequence(
                "(1.35)2", "Fifth to root", reader, "Lift bar 2", "Delay offbeats"
            )

        preview = play("Preview takes one")
        self.assertEqual(preview[0], ("×", None, 0))
        self.assertEqual(preview[8], ("1", 51, 8))
        self.assertEqual(preview[15], ("1", 51, 15.5))
        used = play("Reuse spent reader")
        self.assertEqual(used[0], ("1", 42, 0))
        self.assertEqual(used[8], ("×", None, 8))
        self.assertEqual(used[7], preview[7])
