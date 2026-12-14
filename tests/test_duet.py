"""Check the late eighth, the ringing guitar and the bounded answer."""

import doctest
import unittest
from base64 import b64decode

from score import duet


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(duet))
    return suite


class DuetTest(unittest.TestCase):
    def test_the_call_rings_into_the_gap_but_the_final_answer_releases(self):
        _, bank = duet.instruments()
        slot, pad = duet.phrase(9)[-1]
        self.assertEqual(slot, 15)
        pitch = duet.ROOTS["C"] + duet.DEGREES[pad]
        guitar = b64decode(bank[f"call-{pitch}"])
        harmony = b64decode(bank[f"reply-{pitch + 7}"])
        edge = 2 * duet.STEP_SAMPLES
        self.assertTrue(any(guitar[edge:]))
        self.assertTrue(any(harmony[:edge]))
        self.assertFalse(any(harmony[edge - 2 :]))


class LocalReplyTest(unittest.IsolatedAsyncioTestCase):
    async def test_keep_the_model_out_of_the_score(self):
        import json
        from unittest.mock import AsyncMock

        lane = AsyncMock()
        call = {
            "key": "C",
            "start": 3,
            "bars": 2,
            "mode": "trade",
            "register": "middle",
            "density": "same",
            "rhythm": "echo",
            "call": [[1, 2], [4, 1], [9, 0]],
            "intent": "Turn the melody upside down.",
        }
        with self.assertRaises(ValueError):
            await duet.reply(lane, json.dumps(dict(call, start=2)))
        lane.run.assert_not_called()
        lane.run.return_value.content = '{"shape":"mirror","start":1}'
        with self.assertRaises(ValueError):
            await duet.reply(lane, json.dumps(call))
        lane.run.return_value.content = '{"shape":"mirror"}'
        self.assertEqual(await duet.reply(lane, json.dumps(call)), {"shape": "mirror"})
