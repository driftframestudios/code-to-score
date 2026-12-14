import doctest
import unittest
from dataclasses import replace

from score import search as phrase_search
from score.library import Library, audition, examples
from score.reference.lesson import RATE, STEP_SAMPLES
from score.search import search


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(phrase_search))
    return tests


class SearchTest(unittest.TestCase):
    def test_motif_crosses_a_bar_and_retains_source_time(self):
        ending = examples()[-2]
        restricted = replace(ending, id="another", audience="solo", rights="project")
        with Library() as lib:
            lib.rebuild((restricted, ending))
            (exact,) = search(lib, "duet", "GBDE", mode="notes")
            (rearranged,) = search(lib, "duet", "GBED", mode="notes")
            self.assertEqual((exact.id, exact.start, exact.stop), ("ending", 6, 10))
            self.assertEqual(rearranged.start, 0)
            source = lib.read("duet", exact.id, exact.digest)
            origin, _ = audition(source, exact.start, exact.stop)
            self.assertEqual((source.onset(exact.start) - origin) * STEP_SAMPLES, 3 * RATE)
            self.assertEqual(source.notes[exact.start : exact.stop], (67, 71, 74, 76))
            self.assertEqual(search(lib, "duet", "another", mode="id"), ())
            lib.revoke("duet", exact.id)
            self.assertIsNone(lib.read("duet", exact.id, exact.digest))
            self.assertEqual(search(lib, "duet", "GBDE", mode="notes"), ())

    def test_rank_permitted_words_with_a_stable_tie_and_literal_operators(self):
        base = examples()[0]
        weaker = replace(base, id="a", summary="muted answer")
        tied = replace(base, id="c", summary="muted muted")
        strongest = replace(base, id="d", summary="muted muted muted", audience="solo")
        with Library() as lib:
            lib.rebuild((strongest, weaker, tied, replace(tied, id="b")))
            hits = search(lib, "duet", '"muted"')
            self.assertEqual([hit.id for hit in hits], ["b", "c", "a"])
            self.assertEqual(search(lib, "duet", "muted OR answer"), ())
            self.assertEqual(search(lib, "duet", "muted", limit=1), hits[:1])
            for query in ("", "**", "x " * 9, "q" * 121):
                with self.assertRaises(ValueError):
                    search(lib, "duet", query)
            changed = replace(tied, id="b", summary="rest", revision="revised")
            lib.rebuild((changed,))
            self.assertIsNone(lib.read("duet", "b", hits[0].digest))
            self.assertEqual(search(lib, "duet", "muted"), ())
            self.assertEqual(search(lib, "duet", "rest")[0].digest, changed.digest)
