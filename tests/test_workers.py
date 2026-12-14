import asyncio
import doctest
import json
import unittest
from time import monotonic
from types import SimpleNamespace

import numpy as np

from score import workers


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(workers))
    return suite


class Workers(unittest.IsolatedAsyncioTestCase):
    async def test_keep_valid_suggestions_in_score_order_and_reject_crossed_lanes(self):
        ready = asyncio.Event()

        async def respond(prompt, schema, *, timing, seconds, limits):
            self.assertEqual(limits, (1024, 48))
            self.assertEqual(prompt[1][1], workers.SNAPSHOT)
            if schema["required"] == ["rhythm"]:
                await ready.wait()
                change = {"rhythm": "sparse"}
            else:
                ready.set()
                change = {"harmony": "rise"}
            return SimpleNamespace(content=json.dumps(change), usage_metadata={})

        parts, _ = await workers.drafts(
            "split", SimpleNamespace(run=respond), monotonic() + 1
        )
        self.assertEqual(parts, [{"rhythm": "sparse"}, {"harmony": "rise"}])
        for reply in ('{"bass":"root"}', '{"rhythm":"late","rhythm":"echo"}'):
            with self.assertRaises(ValueError):
                workers.read(reply, ("rhythm",))

        async def stall(prompt, schema, **kwargs):
            if schema["required"] == ["rhythm"]:
                await asyncio.Event().wait()
            return await respond(prompt, schema, **kwargs)

        partial, _ = await workers.drafts(
            "split", SimpleNamespace(run=stall), monotonic() + 0.05
        )
        self.assertEqual(partial, [{"harmony": "rise"}])

    def test_the_sparse_reply_keeps_the_call_and_drops_the_last_attack(self):
        bank = workers.instruments()
        echo = workers.clip(bank, workers.answer("echo", "mirror"))
        sparse = workers.clip(bank, workers.answer("sparse", "mirror"))
        start = workers.STEP_SAMPLES * 20
        np.testing.assert_array_equal(sparse[:start], echo[:start])
        self.assertFalse(np.array_equal(sparse[start:], echo[start:]))
        self.assertEqual(workers.answer("sparse", "mirror")[-1], (28, 62))
