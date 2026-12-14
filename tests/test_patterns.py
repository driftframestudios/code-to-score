import doctest
import unittest

from score import patterns


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(patterns))
    return suite


class PatternEditor(unittest.TestCase):
    def test_move_the_answer_while_the_call_and_source_stay_put(self):
        down = patterns.build("reply", "Visitor", "Octave down")
        pair = [(n.lane, n.step, n.pitch) for n in down.notes if n.step % 8 == 1]
        self.assertEqual(pair, [("call", 1, 73), ("answer", 9, 61)])
        self.assertEqual(patterns.pick("reply").slots[1], (73,))

    def test_change_the_voice_without_moving_the_melody(self):
        take = patterns.build("tide", "Factory", "Glass")
        dry = patterns.build("tide", "Factory", "Guitar")
        self.assertEqual(
            [(n.step, n.pitch) for n in take.notes],
            [(n.step, n.pitch) for n in dry.notes],
        )
        self.assertEqual(take.notes[0], dry.notes[0])
        glass = next(n for n in take.notes if n.lane == "answer")
        guitar = next(n for n in dry.notes if n.lane == "answer")
        _, glass_sends = patterns.instrument(glass.voice, glass.pitch)
        _, guitar_sends = patterns.instrument(guitar.voice, guitar.pitch)
        self.assertTrue(any(offset > 0 for offset, *_ in glass_sends))
        self.assertFalse(any(offset > 0 for offset, *_ in guitar_sends))
