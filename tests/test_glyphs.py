import doctest
import unittest

from score import glyphs


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(glyphs))
    return tests


class Reel(unittest.TestCase):
    def test_three_symbol_pattern_crosses_barlines_on_the_audio_clock(self):
        book = glyphs.studio()
        clock = book["timelines"][2]
        self.assertEqual(len(clock), 32)
        self.assertEqual(clock[4], (1, book["bars"][0]["edges"][-1], 48))
        self.assertEqual(clock[-1], (1, 744000, 372))
        for _, sample, frame in clock:
            self.assertEqual(sample * book["fps"], frame * book["rate"])

        # Bar 1 of heart, rest, guitar, heart. A reply can use the rest at beat 2.
        self.assertEqual(book["calls"][0b1101], (0, 4, 6))
        self.assertEqual(book["replies"]["Ripple"][0b1101], (1, 2, 3, 5, 7))
        self.assertEqual(book["replies"]["Ripple"][0], ())
