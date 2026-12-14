"""Trace a missed ending, competing notes and a failed arrangement."""

import doctest
import unittest

from score import atlas


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(atlas))
    return tests


class AtlasTests(unittest.TestCase):
    def test_tie_order_preserves_the_chord_until_a_single_winner_is_requested(self):
        written, flipped, first, last = atlas.sequences()["Order"]

        def chord(take):
            return [(i, pitch) for i, step, pitch, _ in take["notes"] if step == 2]

        self.assertEqual(chord(written), [(1, 65), (2, 69)])
        self.assertEqual(chord(flipped), [(2, 69), (1, 65)])
        self.assertEqual(chord(first), [(1, 65)])
        self.assertEqual(chord(last), [(2, 69)])
        self.assertEqual(last["notes"][4], (5, 5, None, 1))

    def test_lookup_and_reranking_recover_the_same_source_occurrences(self):
        search = atlas.search()
        skip, overlap, index = search["Window"]
        first, _, four, backwards = search["Rank"]
        self.assertFalse(skip["notes"])
        self.assertEqual(first["notes"][0][:2], (0, 0))
        for take in (overlap, index, four, backwards):
            self.assertEqual(
                [(i, step, n) for i, step, n, _ in take["notes"]],
                [(10, 12, 62), (11, 13, 69), (12, 14, 65)],
            )

    def test_cycle_blocks_the_whole_mix_and_leaves_the_original_route_available(self):
        before = atlas.render_order(False)
        invalid = atlas.render_order(True)
        self.assertTrue(invalid["blocked"])
        self.assertFalse(invalid["notes"])
        self.assertIn("Mix", invalid["guide"])
        self.assertEqual(atlas.render_order(False), before)
        self.assertEqual(before["notes"][-1][:3], (12, 11, 65))
