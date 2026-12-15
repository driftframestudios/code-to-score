"""Check the harmony a musician hears and what comes back from a shared link."""

import doctest
import unittest

import numpy as np

from score import freeplay, gallery, mcp_mix
from score.catalog import TAPES
from score.home import ROOMS


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(gallery))
    return tests


class Gallery(unittest.TestCase):
    def test_chord_names_match_transposed_roots(self):
        for mode, shapes in gallery.voicings(freeplay.CHORDS).items():
            for root, tonic in enumerate(gallery.TONICS):
                labels = gallery.spellings(mode, tonic)
                for shape in shapes.values():
                    pitch = (shape["root"] + root - 6) % 12
                    label = labels[pitch]
                    natural = "C D EF G A B".index(label[0])
                    self.assertEqual((natural + label.count("♯") - label.count("♭")) % 12, pitch)
                if mode != "Original":
                    self.assertEqual({n[0] for n in labels if n}, set("ABCDEFG"))

    def test_the_root_and_all_four_notes_follow_the_mode(self):
        modes = gallery.voicings(freeplay.CHORDS)
        for name, scale in gallery.SCALES.items():
            for chord in modes[name].values():
                actual = {(n - 66) % 12 for n in chord["notes"]}
                self.assertEqual(len(actual), 4)
                self.assertTrue(actual.issubset(scale))
                self.assertIn((chord["root"] - 66) % 12, actual)

    def test_studio_links_and_shared_voices(self):
        self.assertEqual(set(gallery.GALLERY), set(TAPES) | {"arpeggio", "curve"})
        for room, lead, *styles in gallery.GALLERY.values():
            self.assertIn(room, ROOMS)
            self.assertIn(lead, gallery.LEADS)
            self.assertTrue(set(styles) <= gallery.GESTURES.keys())
        self.assertEqual(mcp_mix.parse_mix("palette=Acid&call=036")["palette"], "Sweep")
        shared = mcp_mix.parse_mix(
            "palette=Silk&call=036&camera=arpeggio&callFx=up&answerLead=Hollow"
            "&display=breakbeat&answerFx=roll&tonic=C&mode=Dorian"
        )
        self.assertEqual(mcp_mix.parse_mix(mcp_mix.describe(shared)["link"]), shared)
        with self.assertRaises(ValueError):
            mcp_mix.parse_mix("call=036&camera=arpeggio&callFx=roll")

    def test_lead_change_preserves_pitch_and_release(self):
        for voice in ("Silk", "Hollow", "Ember"):
            wave = gallery.lead(voice, 69)
            self.assertEqual(wave[-1], 0)
            spectrum = np.abs(np.fft.rfft(wave, freeplay.RATE))
            self.assertEqual(spectrum.argmax(), 440)
