"""Compare the two OpenEvals requests using a local HTTP fixture."""

import asyncio
import json
import unittest
from importlib.util import find_spec

from tools import judge, judge_guidance


@unittest.skipUnless(
    all(find_spec(name) for name in ("openevals", "agentevals", "langgraph")),
    "Use the evals extra",
)
class Guidance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = asyncio.run(judge.study())
        cls.record = json.loads(judge.RECORD.read_text(encoding="utf-8"))

    def client(self, requests, scores):
        import httpx

        def answer(request):
            requests.append(json.loads(request.content))
            result = {
                "response": {"score": scores[len(requests) - 1]},
                "usage": {"prompt_tokens": 15, "completion_tokens": 6},
            }
            return httpx.Response(200, json={"success": True, "result": result})

        http = self.enterContext(httpx.Client(transport=httpx.MockTransport(answer)))
        return judge.CloudJudge(http, "0" * 32, "example")

    def test_saved_comparison_pairs_permission_with_the_same_case(self):
        saved = judge.RECORD.with_name("judge-comparison.json")
        before, after = json.loads(saved.read_text(encoding="utf-8"))
        result = judge_guidance.compare(self.cases, before, after)
        for split in self.cases:
            self.assertEqual(result[split], {"gained": [9], "lost": []})
            self.assertEqual(self.cases[split][9].failure, "permission")

    def test_only_the_review_paragraph_changes(self):
        baseline, guided = [], []
        scores = [row["score"] for row in self.record["votes"]]
        judge.review(self.cases, self.client(baseline, scores))
        # Catching a violation while rejecting a valid run keeps accuracy flat.
        scores[12] = scores[19] = False
        report = judge_guidance.run(self.cases, self.client(guided, scores))
        self.assertEqual(len(guided), 24)
        for original, changed in zip(baseline, guided, strict=True):
            original["messages"][0]["content"] += "\n\n" + judge_guidance.GUIDANCE
            self.assertEqual(original, changed)
        self.assertNotRegex(judge_guidance.GUIDANCE, r"\d|calibration|evaluation")
        self.assertNotEqual(self.record["study"], report["study"])
        paired = judge_guidance.compare(self.cases, self.record, report)
        self.assertEqual(paired["evaluation"], {"gained": [7], "lost": [0]})
        self.assertEqual(paired["calibration"], {"gained": [], "lost": []})
        with self.assertRaisesRegex(ValueError, "policy"):
            judge_guidance.compare(self.cases, self.record, self.record)
        report["rows"][0]["task"] = "Different request"
        with self.assertRaisesRegex(ValueError, "graph results"):
            judge_guidance.compare(self.cases, self.record, report)

    def test_changed_cases_stop_before_dispatch_and_incomplete_votes_stay_visible(self):
        calls = []
        client = self.client(calls, [True, "true"])
        with self.assertRaisesRegex(ValueError, "original study"):
            judge_guidance.run({"evaluation": self.cases["evaluation"]}, client)
        self.assertEqual(calls, [])
        partial = judge_guidance.run(self.cases, client)
        self.assertEqual(len(calls), 2)
        self.assertEqual(partial["rows"][-1]["error"], "judge.invalid")
        with self.assertRaisesRegex(ValueError, "complete trial"):
            judge_guidance.compare(self.cases, self.record, partial)
