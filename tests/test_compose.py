import doctest
import unittest
from pathlib import Path

from score import compose
from score.motifs import pick


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(compose))
    return tests


class ArrangementTest(unittest.TestCase):
    def test_same_phrase_as_call_and_duet_then_move_the_gate(self):
        source = Path(__file__).parents[1] / "scores" / "night-train.json"
        song, _ = compose.load(source)

        def entries(bar, voice):
            return [
                (n.step % 8, n.pitch)
                for n in song.notes
                if n.step // 8 == bar - 1 and n.voice == voice
            ]

        self.assertEqual(entries(1, "guitar"), entries(5, "guitar"))
        self.assertEqual(entries(2, "glass"), entries(5, "glass"))
        self.assertEqual(entries(10, "glass"), [(1, 73)])
        self.assertEqual(entries(12, "glass"), [(1, 73), (4, 73)])
        self.assertEqual(pick("reply").slots[4], (78,))

    def test_reject_cycles_and_an_expanding_shared_part_before_audio(self):
        with self.assertRaisesRegex(ValueError, "Circular"):
            compose.arrange({"a": "b", "b": "a"}, "a")
        node = {"play": "theme", "voice": "glass"}
        with self.assertRaisesRegex(ValueError, "attacks"):
            compose.arrange(
                {"a": node, "b": {"together": ["a"] * 64}}, {"together": ["b"] * 64}
            )
