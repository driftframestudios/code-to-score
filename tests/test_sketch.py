"""A borrowed rhythm follows the chord. A model can choose only reviewed forms."""

import doctest
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from score import sketch


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(sketch))
    return tests


class Arrangement(unittest.IsolatedAsyncioTestCase):
    async def test_only_the_requested_answer(self):
        lane = AsyncMock()
        lane.run.return_value = SimpleNamespace(
            content='{"C":"space","B":"lift","D":"drift","A":"groove"}'
        )
        request = {
            "direction": "Warm groove, sparse second half",
            "intent": "Leave space at the end",
            "start": 8,
            "end": 8,
            "parts": ["Answer"],
            "locks": ["Drums"],
            "chords": [row[0] for row in sketch.HARMONY] * 2,
            "reference": "window-89",
        }
        self.assertEqual(
            await sketch.arrange(lane, json.dumps(request)),
            ["groove", "lift", "space", "drift"],
        )
        for invalid in (
            '{"A":"groove","B":"lift","C":"space","D":"groove"}',
            '{"A":"lift","A":"space","B":"lift","C":"drift","D":"lift"}',
            '{"A":"lift","B":"lift","C":"drift","D":"other"}',
        ):
            lane.run.return_value = SimpleNamespace(content=invalid)
            with self.assertRaises(ValueError):
                await sketch.arrange(lane, json.dumps(request))
        lane.run.reset_mock()
        request["parts"].append("Drums")
        with self.assertRaises(ValueError):
            await sketch.arrange(lane, json.dumps(request))
        lane.run.assert_not_awaited()
