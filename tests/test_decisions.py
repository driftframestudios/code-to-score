"""Trace a shared guitar attack from the recorded offer to the sampler."""

import doctest
import unittest
from dataclasses import asdict

from score import decisions
from score.arrangement import parts
from score.band import instruments
from score.window_seat import Rhythm


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(decisions))
    return suite


class ComparisonTest(unittest.TestCase):
    def test_only_the_shared_plucks_drop_out(self):
        data, _ = instruments()
        bar = data["bars"][8]

        # Isolate the direct sound. Echoes can also land on an eighth.
        direct = {name: taps[:1] for name, taps in data["gains"].items()}

        def attacks(branch):
            trial = decisions.experiment(73, branch)
            events = parts(bar, Rhythm(**trial["pattern"]), direct)
            return [(frame, key) for frame, key, *_ in events if key in bar["plucks"]]

        original = asdict(decisions.ORIGINAL[4])
        both = attacks("if")
        self.assertEqual(attacks("elif"), [both[1], both[-1]])
        self.assertEqual(asdict(decisions.ORIGINAL[4]), original)
