"""A local interpreter proposes pitches. The studio retains the timing and voices."""

import doctest
import json
import unittest
from itertools import cycle
from pathlib import Path
from tempfile import TemporaryDirectory

from score import exchange


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(exchange))
    return suite


class PitchExchange(unittest.TestCase):
    def test_transformed_note_keeps_its_original_range_and_snapshot(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "part.json"
            path.write_bytes(b'["pattern-pitches/1",3,"tab",[],[[9,"glass",61,68]]]')
            take = exchange.load(path)
            with self.assertRaises(ValueError):
                take.propose([75])  # Within an octave of 68, outside the bank for 61.
            with self.assertRaises(ValueError):
                take.propose(cycle(take.pitches))
            result = take.propose([73])
            self.assertEqual(json.loads(result)[1:], [3, take.digest, [73]])
            self.assertEqual(exchange.load(path).pitches, (68,))
