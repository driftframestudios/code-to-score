import doctest
import unittest

from score import tape_parts, transfer
from score.tape_references import cuts


def load_tests(loader, tests, pattern):
    for module in (transfer, tape_parts):
        tests.addTests(doctest.DocTestSuite(module))
    return tests


class TapeTest(unittest.TestCase):
    def test_velvet_keeps_the_effect_order_when_the_voice_changes(self):
        full, plain = (
            transfer.arrangement(c) for c in cuts("order") if "velvet" in c.flags
        )
        self.assertEqual(full["choices"], plain["choices"])
        self.assertEqual(full["starts"][:2], (13.5, 18))
        a, b = (c["notes"] for c in full["choices"][:2])
        self.assertEqual((a[1], b[1]), ((600, 72), (500, 72)))
        self.assertEqual(a[2:], b[2:])

    def test_keeping_both_pitches_preserves_the_two_attacks_on_beat_five(self):
        mix = transfer.arrangement(next(cuts("changes")))

        def beat_five(choice):
            return [note for ms, note in choice["notes"] if ms == 2000]

        self.assertEqual([beat_five(c) for c in mix["choices"]], [[79], [72], [72, 79]])
