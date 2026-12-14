"""A reply can use gaps in the call while the musician keeps the lead sound."""

import doctest
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from score import cloud_music, freeplay


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(freeplay))
    tests.addTests(doctest.DocTestSuite(cloud_music))
    return tests


class FreePlay(unittest.IsolatedAsyncioTestCase):
    async def test_reply_can_fill_the_gaps_but_cannot_replace_the_palette(self):
        call = {"brief": "A rising answer", "palette": "Halo", "call": [0, 2, 4, 6, 7]}
        choices = {
            "harmony": "Sunrise",
            "direction": "up",
            "groove": "House",
            "reply": "Ripple",
        }
        result = SimpleNamespace(content=json.dumps(choices))
        lane = SimpleNamespace(run=AsyncMock(return_value=result))
        plan = await freeplay.propose(lane, json.dumps(call))
        prompt, schema = lane.run.call_args.args
        self.assertEqual(json.loads(prompt[-1][1])["replies"][plan["reply"]], [1, 3, 5])
        self.assertNotIn("palette", schema["properties"])
        self.assertEqual(plan, {**choices, "palette": "Halo"})

        result.content = json.dumps({**choices, "palette": "Velvet"})
        with self.assertRaises(ValueError):
            await freeplay.propose(lane, json.dumps(call))

    async def test_call_needs_a_free_step_before_sending_the_brief(self):
        lane = SimpleNamespace(run=AsyncMock())
        for taps in (list(range(8)), [True, 3], [1, 1]):
            request = {"brief": "Jazzy", "palette": "Glass", "call": taps}
            with self.assertRaises(ValueError):
                await freeplay.propose(lane, json.dumps(request))
        lane.run.assert_not_awaited()
