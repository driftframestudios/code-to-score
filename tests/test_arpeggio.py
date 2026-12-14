import doctest
import unittest

from score import arpeggio


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(arpeggio))
    return tests


class Return(unittest.TestCase):
    def test_chord_change_uses_positions_spent_before_the_downbeat(self):
        def change(**edit):
            return arpeggio.phrase("bounce", **edit)[8]

        self.assertEqual(change(), (96000, 2, 70))
        self.assertEqual(change(silence="hold"), (96000, 1, 66))
        self.assertEqual(change(silence="spend"), change())
        self.assertEqual(change(phase="reset"), (96000, 0, 63))
