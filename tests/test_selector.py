import doctest
import unittest

from score import selector
from score.reference.lesson import STEP_SAMPLES


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(selector))
    return suite


class Selector(unittest.TestCase):
    def test_change_only_the_motif_and_recover_the_stack_pickup(self):
        takes = selector.player()["takes"]
        first = takes["Reply"]["Queue"]
        last = takes["Reply"]["Stack"]
        tide = takes["Tide"]["Stack"]
        self.assertEqual(first["hits"][0][:2], (STEP_SAMPLES, "glass-73"))
        self.assertEqual(last["hits"][0][:2], (STEP_SAMPLES, "glass-70"))
        self.assertEqual(tide["hits"][0][:2], (0, "glass-73"))
        self.assertEqual(last["hits"][-1][:2], (7 * STEP_SAMPLES, "glass-73"))
        self.assertEqual(last["steps"][-1], (73, ()))
