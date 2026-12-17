import doctest
import unittest

from score import arpeggio


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(arpeggio))
    return tests


class Return(unittest.TestCase):
    def test_encore_repeats_the_tour_figure_over_each_chord(self):
        figure = (0, 1, 2, 1, 3, 2, 1, 2)
        notes = arpeggio.phrase("encore", steps=16)
        self.assertEqual(tuple(i for _, i, _ in notes), figure * 4)
        self.assertEqual(notes[3:5], ((18000, 1, 70), (24000, 3, 77)))
        self.assertEqual(notes[16], (96000, 0, 63))
        upper = arpeggio.phrase("encore", span=2, steps=16)
        self.assertEqual(upper[:8], notes[:8])
        self.assertEqual(upper[8], (48000, 4, 78))
        with self.assertRaises(ValueError):
            arpeggio.indices(3, "encore")

    def test_chord_change_uses_positions_spent_before_the_downbeat(self):
        def change(**edit):
            return arpeggio.phrase("bounce", **edit)[8]

        self.assertEqual(change(), (96000, 2, 70))
        self.assertEqual(change(silence="hold"), (96000, 1, 66))
        self.assertEqual(change(silence="spend"), change())
        self.assertEqual(change(phase="reset"), (96000, 0, 63))
