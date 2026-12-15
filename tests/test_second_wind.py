import doctest
import unittest

from score import second_wind, second_wind_score


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(second_wind_score))
    return tests


class LeadComparison(unittest.TestCase):
    def test_switching_leads_preserves_the_phrase_over_three_separate_parts(self):
        loop = next(t for t in second_wind.catalog() if t["key"] == "lead-sounds")
        bank, peaks = second_wind.render(loop)
        leads = bank["leads"]
        silk, chords, bass, kit = bank["rows"]
        self.assertEqual(silk, leads["silk"])
        self.assertEqual({row[0][4] for row in (silk, chords, bass)}, {60, 48, 36})
        # Every generated attack must play the pitch shown on its track.
        for track in (chords, bass):
            for _, voice, _, _, note, _ in track:
                self.assertEqual(bank["voices"][voice][4][1], note)
        self.assertEqual(kit[0][0], 0)
        self.assertTrue(all(max(track) > 0 for track in peaks))
        self.assertEqual(len({row[0][1] for row in leads.values()}), 4)
        for name in ("acid", "hollow", "ember"):
            with self.subTest(lead=name):
                self.assertEqual(
                    [(hit[0], hit[4]) for hit in leads[name]],
                    [(hit[0], hit[4]) for hit in silk],
                )
