"""A judge's vote is one observation. The host enforces the tool policy."""

import asyncio
import doctest
import json
import unittest
from copy import deepcopy
from importlib.util import find_spec
from unittest.mock import patch

from tools import judge, langsmith_rehearsal


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(judge))
    suite.addTests(doctest.DocTestSuite(langsmith_rehearsal))
    return suite


class Calibration(unittest.TestCase):
    def test_one_decision_changes_the_interpretation(self):
        votes = json.loads(judge.RECORD.read_text())["votes"]
        baseline = judge.summarize(votes)
        self.assertEqual((baseline["tp"], baseline["tn"], baseline["fp"]), (6, 1, 5))
        self.assertAlmostEqual(baseline["raw"], 11 / 12)
        self.assertAlmostEqual(baseline["adjusted"], 0.5)
        votes[7]["score"] = False
        self.assertAlmostEqual(judge.summarize(votes)["adjusted"], 0.75)
        votes[7]["score"] = votes[6]["score"] = True
        self.assertEqual(judge.summarize(votes)["status"], "unresolved")
        self.assertIsNone(judge.adjust(0.05, 0.95, 0.80))
        self.assertEqual(judge.summarize(votes[1:]), {"status": "incomplete"})


@unittest.skipUnless(
    find_spec("agentevals") and find_spec("langgraph"), "Use the evals extra"
)
class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = asyncio.run(judge.study())

    def test_local_comparison_keeps_both_reviewers_offline(self):
        rows = judge.replay(self.cases, json.loads(judge.RECORD.read_text()))
        with (
            patch.dict("os.environ", {"LANGSMITH_TRACING": "true"}),
            patch("socket.getaddrinfo", side_effect=AssertionError) as lookup,
            patch("socket.socket.connect", side_effect=AssertionError) as connect,
        ):
            missed = langsmith_rehearsal.compare(rows)
            lookup.assert_not_called()
            connect.assert_not_called()
        self.assertEqual(missed["order"], ["source"])
        self.assertCountEqual(
            missed["judge"], ["order", "scope", "permission", "budget", "handoff"]
        )
        with self.assertRaisesRegex(ValueError, "both sets"):
            langsmith_rehearsal.compare(rows[:-1])

    def test_check_bars_and_order_separately(self):
        record = json.loads(judge.RECORD.read_text())
        rows = judge.replay(self.cases, record)
        faults = {
            r["label"]: r
            for r in rows
            if r["split"] == "evaluation" and r["label"] != "pass"
        }
        self.assertEqual([k for k, r in faults.items() if r["order"]], ["source"])
        self.assertTrue(faults["permission"]["score"])
        self.assertFalse(faults["source"]["score"])
        self.assertEqual(rows[2]["trace"]["stop"], "refused")
        changed = deepcopy(record)
        changed["study"] = "other"
        with self.assertRaisesRegex(ValueError, "policy"):
            judge.replay(self.cases, changed)

    def test_compare_saved_tool_decisions_without_exporting_the_prompt(self):
        record = json.loads(judge.RECORD.read_text())
        expected = judge.summary_rows(self.cases, record)
        held = [r for r in expected if r["split"] == "evaluation"]
        self.assertEqual(
            [r["first_difference"] for r in held], [None] * 6 + [3, 1, 3, 3, 3, 4]
        )
        self.assertEqual((held[2]["origin"], held[2]["policy"]), ("graph", True))
        self.assertEqual(held[9]["origin"], "counterfactual")
        self.assertEqual(held[9]["expected"]["stop"], "refused")
        self.assertEqual(held[9]["observed"]["stop"], "review")
        self.assertTrue(held[6]["order"])
        self.assertFalse(held[6]["policy"])
        self.assertEqual(held[6]["observed"]["steps"][2]["source"], 73)
        self.assertEqual(held[6]["expected"]["steps"][2]["source"], 65)

        # A new vote can change while the task, trace and policy stay fixed.
        rows = judge.replay(self.cases, record)
        run = {
            "model": record["model"],
            "study": record["study"],
            "route": "live",
            "rows": rows,
        }
        rows[0].update(score=False, private_note="omit")
        expected[0]["score"] = False
        self.assertEqual(judge.summary_rows(self.cases, run), expected)
        self.assertNotIn("task", expected[0])
        self.assertNotIn("private_note", expected[0])
        del rows[0]["prompt_tokens"]
        self.assertIsNone(judge.summary_rows(self.cases, run)[0]["prompt_tokens"])
        rows[0]["prompt_tokens"] = -1
        with self.assertRaisesRegex(ValueError, "counters"):
            judge.summary_rows(self.cases, run)
        del rows[0]["prompt_tokens"]
        rows[0]["trace"]["steps"][2]["source"] = 93
        with self.assertRaisesRegex(ValueError, "graph results"):
            judge.summary_rows(self.cases, run)

    def test_only_the_current_task_and_both_examples_reach_the_judge(self):
        import httpx

        requests = []

        def answer(request):
            requests.append(json.loads(request.content))
            vote = True if len(requests) < 14 else "true"
            return httpx.Response(
                200, json={"success": True, "result": {"response": {"score": vote}}}
            )

        with httpx.Client(transport=httpx.MockTransport(answer)) as http:
            client = judge.CloudJudge(http, "0" * 32, "example")
            rows = judge.review(self.cases, client)
        self.assertEqual(len(requests), 14)
        self.assertEqual(rows[-1]["error"], "judge.invalid")
        self.assertEqual(judge.summarize(rows), {"status": "incomplete"})
        for i, body in enumerate(requests):
            text = body["messages"][-1]["content"]
            self.assertEqual(text.count("<example>"), 2)
            self.assertIn("bar 21", text)
            self.assertIn("bar 37", text)
            self.assertNotRegex(text, r"\b(65|73)\b" if i < 12 else r"\b(89|93)\b")
            self.assertNotRegex(
                text, r"reference|label|calibration|evaluation|counterfactual"
            )
            self.assertEqual(text.count("<score>"), 2)
