"""Compare the permitted answer with the nearest figure and the released sources."""

import doctest
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from score import voicing
from score.gateway import Model


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(voicing))
    return tests


class ChordChange(unittest.IsolatedAsyncioTestCase):
    def test_closest_shape_keeps_the_first_four_plucks(self):
        match = voicing.sources()[0]
        self.assertEqual(match["id"], "dance")
        notes = voicing.lead("D♯m7")
        answer = tuple(notes[i] for i in match["path"])
        self.assertEqual(answer[:5], (66, 70, 73, 70, 75))
        self.assertEqual(voicing.lead("Bmaj7"), (66, 70, 71, 75))

    async def test_withdrawal_changes_both_the_prompt_and_the_allowed_reply(self):
        dance = next(s for s in voicing.sources() if s["id"] == "dance")
        request = {
            "scope": voicing.SCOPE,
            "revision": 4,
            "chord": "D♯m7",
            "register": "close",
            "pin": "3" * 64,
            "sources": {"dance": dance["digest"]},
        }
        lane = SimpleNamespace(
            model=Model("other:3b", "3" * 64),
            run=AsyncMock(return_value=SimpleNamespace(content='{"source":"turn"}'))
        )
        with self.assertRaises(ValueError):
            await voicing.reply(lane, json.dumps(request))
        prompt, schema = lane.run.call_args.args
        self.assertEqual(
            json.loads(prompt[-1][1])["choices"], {"dance": list(voicing.FIGURE)}
        )
        self.assertEqual(schema["properties"]["source"]["enum"], ["dance"])

        lane.run.reset_mock()
        request["sources"]["dance"] = "old"
        with self.assertRaises(ValueError):
            await voicing.reply(lane, json.dumps(request))
        lane.run.assert_not_awaited()
