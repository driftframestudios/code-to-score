"""A trace records the checked tool returns, including protective stops."""

import doctest
import unittest
from importlib.util import find_spec
from unittest.mock import patch

from tools import trajectory


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(trajectory))
    return suite


@unittest.skipUnless(find_spec("langgraph"), "Use the evals extra")
class Rehearsal(unittest.IsolatedAsyncioTestCase):
    async def test_trace_shows_retrieval_order_and_actual_source_without_audio(self):
        trace = await trajectory.rehearse("space")
        self.assertEqual(
            trace.public(),
            {
                "steps": [
                    {"tool": "read_selection", "outcome": "ok"},
                    {"tool": "find_phrase", "outcome": "ok", "hits": [93, 89]},
                    {"tool": "answer", "outcome": "ok", "source": 89},
                    {"tool": "preview", "outcome": "ok"},
                ],
                "stop": "review",
            },
        )

    async def test_budget_grants_and_empty_search_stop_before_drafting(self):
        with patch("score.suggestion.change") as edit:
            for case, stop in (
                ("check", "checked"),
                ("limit", "limit"),
                ("empty", "empty"),
                ("denied", "refused"),
            ):
                trace = await trajectory.rehearse(case, mood="together")
                self.assertEqual(trace.stop, stop)
                self.assertEqual(trace.steps[1].hits, () if case == "empty" else (65, 73))
                self.assertEqual(len(trace.steps), 3 if case == "denied" else 2)
            edit.assert_not_called()
