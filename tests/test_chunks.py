"""Check source identity, position and access alongside retrieval coverage."""

import doctest
import unittest
from dataclasses import replace

from score import chunks
from score.chunk_trial import study
from score.library import Library, examples
from score.ranking import passages
from score.search import search


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(chunks))
    return tests


class MotifSearch(unittest.TestCase):
    def test_overlapping_candidates_keep_each_source_occurrence_once(self):
        for length in range(4, 33):
            self.assertEqual(
                list(chunks.Chunks(8, 5).spans(length)),
                [(i, i + 4) for i in range(length - 3)],
            )
        ending = replace(examples()[-2], id="renamed")
        rows = dict(passages([ending], context=True))
        source, slots, notes, _ = rows["renamed:5-9"]
        self.assertEqual(
            list(dict(passages([ending], True, chunks=None))), ["renamed:0-12"]
        )
        self.assertEqual(source.digest, ending.digest)
        self.assertEqual((slots, notes), ((10, 12, 14, 16), (69, 67, 71, 74)))

    def test_exact_key_wins_and_a_revoked_hit_leaves_its_neighbor(self):
        ending, early = examples()[-2:]
        private = replace(ending, id="draft", audience="solo", rights="project")
        with Library() as lib:
            lib.rebuild([private, early, ending])

            def find():
                return search(lib, "duet", "69 67 71 74", mode="motif")

            first, second = find()
            self.assertEqual((first.id, first.start), ("ending", 5))
            self.assertEqual((second.id, second.start), ("one-note-early", 3))
            lib.revoke("duet", first.id)
            self.assertIsNone(lib.read("duet", first.id, first.digest))
            self.assertEqual([hit.id for hit in find()], [second.id])
            with self.assertRaises(ValueError):
                search(lib, "duet", "69 67 71 128", mode="motif")

    def test_any_hit_can_hide_a_missed_ending(self):
        report = study()
        by_policy = {(r["size"], r["overlap"]): r for r in report["held_out"]}
        narrow = by_policy[8, 2]
        self.assertEqual(narrow["with_hit"], narrow["queries"])
        self.assertEqual(narrow["missed"], [("ending", 5, 9)])
        full = by_policy[8, 3]
        self.assertEqual(full["recall_at_3"], 1.0)
        self.assertEqual(full["abstained"], 2)
