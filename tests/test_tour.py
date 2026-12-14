"""Keep the tour's visual and audible changes on the same clock."""

import doctest
import unittest
from base64 import b64decode

import numpy as np

from score import tour


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(tour))
    return suite


def stereo(take):
    data = b64decode(take["audio"])
    return np.frombuffer(data, "<i2").reshape(-1, 2) / 32767


class TourTest(unittest.TestCase):
    def test_one_more_millisecond_costs_the_last_note_but_the_band_plays_on(self):
        ready, late = tour.streamed()
        self.assertEqual(ready["notes"][-1], {"at": 3.5, "label": "E♯"})
        self.assertEqual(ready["notes"][:-1], late["notes"])
        before, after = stereo(ready), stereo(late)
        entry = round(3.5 * tour.RATE)
        np.testing.assert_array_equal(before[:entry], after[:entry])
        self.assertGreater(np.max(np.abs(before[entry:] - after[entry:])), 0.1)
        self.assertGreater(np.max(np.abs(after[entry:])), 0.1)
