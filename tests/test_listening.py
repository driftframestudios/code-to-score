"""Follow the missing pickup through retrieval, proposal and dispatch."""

import doctest
import unittest

from score import listening


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(listening))
    return suite


class Listening(unittest.IsolatedAsyncioTestCase):
    async def test_withdrawn_pickup_leaves_the_guitar_and_sparse_reply_intact(self):
        short = await listening.evaluate(without_pickup=True)
        restored = await listening.evaluate()
        miss = listening.evidence(short)["takes"][1]
        self.assertNotIn(57, miss["sources"])
        self.assertIn(7, miss["missing"])
        self.assertIn(7, listening.evidence(restored)["takes"][1]["played"])
        self.assertEqual(short.clips[:2], restored.clips[:2])
        self.assertNotEqual(short.clips[2], restored.clips[2])
