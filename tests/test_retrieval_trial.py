"""Rehearse a remote shortlist using local, synthetic replies."""

import doctest
import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from score import retrieval_trial as trial
from score.library import Library, examples


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(trial))
    return tests


class RetrievalTrial(unittest.TestCase):
    def setUp(self):
        self.library = self.enterContext(Library())
        self.library.rebuild(examples())
        self.offered = trial.Trial(self.library)

    def test_only_reviewed_public_spans_survive_a_fresh_rights_check(self):
        phrases = examples()
        other = replace(
            phrases[0],
            id="draft",
            summary="unreleased",
            audience="studio",
            rights="project",
        )
        self.library.rebuild((*phrases, other))
        self.assertEqual(trial.Trial(self.library).public, self.offered.public)
        early = self.offered.ids["one-note-early:0-7"]
        self.assertEqual(self.offered.checked("symbol", [early]), ["one-note-early:0-7"])
        self.library.rebuild([replace(p, revision="new") for p in phrases])
        self.assertEqual(self.offered.checked("symbol", [early]), [])
        self.assertNotEqual(trial.Trial(self.library).generation, self.offered.generation)

    def test_a_repeat_counts_once_and_a_wrong_pickup_stays_out(self):
        uid = self.offered.ids["window-57:0-4"]
        wrong = self.offered.ids["window-49:0-3"]
        rows = [
            {"id": name, "ids": ["unknown", wrong, uid, uid], "ms": 20}
            for name in trial.TRIALS
        ]
        path = Path(self.enterContext(TemporaryDirectory())) / "results.json"
        payload = {"generation": self.offered.generation, "results": rows}
        path.write_text(json.dumps(payload))
        results = trial.read_results(path, self.offered.generation)
        report = trial.measure(self.offered, results)
        checks = report["vectorize"]["rankings"]
        self.assertEqual(checks["pickup"], [["window-57:0-4"]])
        self.assertEqual(checks["wrong-meter"], [[]])
        self.assertEqual(checks["wrong-family"], [[]])
        self.assertEqual(report["vectorize"]["first_hit_rate"], 0.1)
        self.assertEqual(report["vectorize"]["recall_at_5"], 0.1)
        self.assertGreaterEqual(report["vectorize"]["median_ms"], 20)
        self.assertEqual(report["hybrid"]["rankings"]["boundary"], [["ending:6-10"]])
        with self.assertRaises(ValueError):
            trial.read_results(path, "earlier")
        rows.append(rows[0])
        path.write_text(json.dumps(payload))
        with self.assertRaises(ValueError):
            trial.read_results(path, self.offered.generation)
