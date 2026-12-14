import doctest
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from score import library
from score.library import Library, audition, examples
from score.reference.lesson import STEP_SAMPLES, plan
from score.reference.music import tone


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(library))
    return tests


class LibraryTest(unittest.TestCase):
    def test_reader_keeps_old_take_until_commit_and_rechecks_rights(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "phrases.db"
            with Library(path) as writer, Library(path) as reader:
                answer, ending = examples()[0], examples()[-2]
                writer.rebuild((answer, ending))
                previous = reader.version
                revision = replace(
                    answer, revision="new-take", audience="blue", rights="project"
                )

                def interrupted():
                    yield revision
                    self.assertEqual(reader.read("red", answer.id, answer.digest), answer)
                    raise KeyboardInterrupt

                with self.assertRaises(KeyboardInterrupt):
                    writer.rebuild(interrupted())
                self.assertEqual(reader.version, previous)
                self.assertEqual(reader.read("red", ending.id, ending.digest), ending)
                writer.revoke("blue", ending.id)
                writer.rebuild((revision, ending))
                self.assertGreater(reader.version, previous)
                self.assertIsNone(reader.read("blue", answer.id, answer.digest))
                self.assertIsNone(reader.read("blue", ending.id, ending.digest))
                self.assertEqual(reader.eligible("blue"), (revision,))
                self.assertEqual(reader.eligible("red"), (ending,))

    def test_rebuilt_pickup_sounds_before_the_downbeat_and_rings_across_it(self):
        with Library() as library:
            pickup = examples()[-1]
            library.rebuild((pickup,))
            row = library.read("studio", pickup.id, pickup.digest)
            self.assertEqual(row.notes, tuple(c.pitch for c in plan()[71:78]))
            self.assertTrue(row.source.endswith("lesson.py#L30-L34"))
            origin, audio = audition(row, 0, 2)
            _, other = audition(row, 1, 2)
            # Both takes emphasize the same downbeat. Only the pickup changes.
            index = (71 - origin) * STEP_SAMPLES
            self.assertTrue(np.array_equal(audio[:index], other[:index]))
            attack = tone(78, 0.62, 0.004, 7, 0.56)
            difference = (audio - other)[index:, 0]
            np.testing.assert_allclose(
                difference[: len(attack)],
                (0.24 - 0.055) * attack,
                atol=1e-12,
            )
            self.assertGreater(np.abs(difference[STEP_SAMPLES:]).max(), 0.01)
            library.rebuild(())
            self.assertIsNone(library.read("studio", pickup.id, pickup.digest))
            self.assertEqual(library.eligible("studio"), ())
