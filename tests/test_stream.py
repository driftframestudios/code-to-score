"""Follow the same four tones from wire boundaries to the final usable beat."""

import doctest
import unittest

from score import stream


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(stream))
    return suite


class ReleaseTest(unittest.TestCase):
    def test_first_fragment_waits_and_retry_keeps_the_original_attack(self):
        take = stream.replay(stream.recording(retry=True))
        self.assertEqual(take["arrivals"], [270, 600, 600, 900])
        self.assertEqual(take["stream"], [500, 1000, 1500, 2000])
        self.assertEqual(take["batch"], [1000, 1500, 2000, 2500])
        self.assertEqual(tuple(take["notes"]), stream.TONES)

    def test_last_beat_accepts_one_note_or_leaves_a_rest(self):
        delayed = stream.replay(stream.recording(1850))
        self.assertEqual(delayed["batch"], [2000, 2500, 3000, 3500])
        last = stream.replay(stream.recording(3400))
        missed = stream.replay(stream.recording(3401))
        self.assertEqual(last["stream"], [500, 1000, 1500, 3500])
        self.assertEqual(missed["stream"], last["stream"][:-1])
        self.assertEqual(last["batch"], missed["batch"])
        self.assertEqual(missed["batch"], [])

    def test_untrusted_or_unfinished_messages_cannot_form_a_phrase(self):
        first, rest, pair, final = stream.recording()
        wire = first[1] + rest[1]
        for invalid in (
            wire.replace(b'"rev":1', b'"rev":0'),
            wire.replace(b'"seq":1', b'"seq":true'),
            wire.replace(b'"seq":1', b'"seq":2'),
            wire.replace(b'"pitch":66', b'"pitch":63'),
            wire.replace(b"{", b'{"seq":1,'),
            wire + wire.replace(b"66", b"70"),
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                stream.replay([(270, invalid), pair, final])
        with self.assertRaisesRegex(ValueError, "Finish"):
            stream.replay([first, rest, pair, (900, final[1][:-1])])
        with self.assertRaisesRegex(ValueError, "48 bytes"):
            stream.replay([(0, b" " * 48), first, rest, pair, final])
