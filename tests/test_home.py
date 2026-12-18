"""Follow the scheduling boundary through to the available musical choices."""

import doctest
import unittest

from score import home


class ArrangerGuidance(unittest.TestCase):
    def test_hosted_allowance_belongs_to_the_site_owner(self):
        hosted = home.arranger_guidance(local=False, hosted=True)
        self.assertIn("Ask Cloudflare AI", hosted)
        self.assertIn("site owner’s shared daily allowance", hosted)
        self.assertIn("pauses for everyone", hosted)

        local = home.arranger_guidance(local=True, hosted=False)
        self.assertIn("Local AI studio", local)
        self.assertNotIn("allowance", local)
        self.assertEqual(home.arranger_guidance(local=False, hosted=False), "")


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(home))
    return suite
