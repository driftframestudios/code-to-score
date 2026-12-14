import doctest
import unittest
from dataclasses import replace

from score import ranking
from score.library import Library, examples


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(ranking))
    return suite


class Ranking(unittest.TestCase):
    def test_the_visible_pickup_must_survive_the_proposal(self):
        sources = examples()
        other = replace(sources[0], id="private-fill", rights="project", audience="solo")
        with Library() as lib:
            lib.rebuild((*sources, other))
            eligible = lib.eligible("studio")
            report = ranking.benchmark(eligible, True)
            cases = report["queries"]
            self.assertEqual(cases["new-key"]["structured"]["shown"], ["ending:6-10"])
            self.assertTrue(cases["absent-order"]["checked"]["abstained"])
            hits = cases["pickup"]
            self.assertEqual(hits["fusion"]["first_rank"], 2)
            self.assertFalse(ranking.pickup(lib, eligible, hits["fusion"])["pickup"])
            self.assertEqual(
                ranking.pickup(lib, eligible, hits["checked"])["slots"], (1, 2, 5, 7)
            )
            lib.revoke("studio", "window-57")
            with self.assertRaisesRegex(ValueError, "current Window Seat"):
                ranking.pickup(lib, eligible, hits["checked"])
