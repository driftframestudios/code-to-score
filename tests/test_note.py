import doctest
import unittest

from score import note, patterns


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(note))
    return suite


class NoteTrace(unittest.TestCase):
    def test_offer_moves_from_the_draft_and_stays_inside_the_sample_bank(self):
        self.assertEqual(note.suggestions(7), {"Fourth down": 2})
        self.assertEqual(note.suggestions(-7)["Fifth up"], 0)

    def test_editor_selects_the_sounding_voice_and_preserves_its_echo(self):
        score = patterns.studio()
        fifth = score["suggestions"][0]["Fifth up"]
        guitar, glass = [
            next(choice for choice in score["edits"][sound] if choice["value"] == fifth)
            for sound in ("guitar-73", "glass-61")
        ]
        self.assertEqual(glass["call"], "transpose(61, semitones=7)")
        sounds = score["sounds"]
        self.assertEqual(sounds[guitar["key"]][0][1], "guitar-80")
        first, echo = sounds[glass["key"]]
        self.assertEqual(first[1], "glass-68")
        self.assertEqual(echo[1], first[1])
        self.assertGreater(echo[0], first[0])
        self.assertIn(echo[1], score["bank"])
