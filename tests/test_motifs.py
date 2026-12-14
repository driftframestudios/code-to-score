import doctest
import unittest

import numpy as np

from score import motifs
from score.accompaniment import Attack, mix
from score.reference.lesson import STEP_SAMPLES


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(motifs))
    return tests


class MotifTest(unittest.TestCase):
    def test_transposed_notes_share_the_attack_and_replay_keeps_the_original(self):
        chord = motifs.pick("chord", 2)
        take = [Attack(1, "glass", note) for note in chord.slots[0]]
        audio = mix(take, ("bare",))[:, 0]
        self.assertFalse(audio[:STEP_SAMPLES].any())
        # Resolve each fundamental from the first half second of the sounded chord.
        part = audio[STEP_SAMPLES : 3 * STEP_SAMPLES]
        spectrum = abs(np.fft.rfft(part * np.hanning(len(part))))
        for note in (55, 60, 63, 70):
            center = round(220 * 2 ** ((note - 69) / 12))
            self.assertGreater(
                max(spectrum[center - 1 : center + 2]), spectrum.max() * 0.12
            )
        with self.assertRaises(ValueError):
            motifs.pick("chord", -12)
        self.assertEqual(motifs.pick("chord").slots[0], (53, 58, 61, 68))
