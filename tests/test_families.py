"""Compare a shared control and a replacement voice at the next attack."""

import doctest
import unittest

from score import families as f


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(f))
    return suite


class StudioTest(unittest.TestCase):
    def test_shared_attack_changes_both_projects_but_preserves_the_built_take(self):
        patch = f.family(f.Afterglow())
        builder = f.Builder(patch).add("envelope")
        held = builder.build()
        copy = patch.variation(independent=False)
        copy.attack.attack_ms = 96
        next_take = builder.add("delay").build()
        self.assertEqual((held.attack.attack_ms, held.delay_ms), (32, 0))
        self.assertEqual((next_take.attack.attack_ms, next_take.delay_ms), (96, 125))
        self.assertEqual(next_take.lead, held.lead)
