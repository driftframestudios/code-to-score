"""Rehearse a lost receipt and an interrupted audition on local copies."""

import doctest
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from score import session_store
from score.session_store import ORIGINAL, Proposal, change, head, keep, read, session, stage


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(session_store))
    return tests


class ArrangementSession(unittest.TestCase):
    def test_reopen_after_a_lost_receipt_and_rehearse_the_other_track_again(self):
        first = change(ORIGINAL, 9, "plucks", (1, 4))
        alternate = change(ORIGINAL, 9, "plucks", (4,))
        guitar = change(ORIGINAL, 9, "guitar", (0, 3))
        with TemporaryDirectory() as root:
            path = Path(root) / "session.sqlite3"
            with session(path) as a, session(path) as b:
                with stage(a, Proposal("offbeat", 0, "arranger", first)):
                    pass
                with stage(b, Proposal("shorter", 0, "guest", alternate)):
                    pass
                with stage(b, Proposal("strum", 0, "guest", guitar)):
                    pass
                with (
                    self.assertRaisesRegex(ValueError, "another proposal"),
                    stage(b, Proposal("offbeat", 0, "arranger", alternate)),
                ):
                    self.fail("Another take could replace the reviewed preview")
                keep(a, "offbeat", 0, "player")
                for name in ("shorter", "strum"):
                    with self.assertRaisesRegex(ValueError, "--base 1"):
                        keep(b, name, 0, "guest")
                combined = change(read(b, 1), 9, "guitar", (0, 3))
                with stage(b, Proposal("second", 1, "guest", combined)):
                    pass
                keep(b, "second", 1, "player")

            with session(path) as db:
                self.assertEqual(keep(db, "offbeat", 0, "player"), 1)
                self.assertEqual(read(db, head(db)), combined)
                self.assertEqual(read(db, head(db))[4].plucks, (1, 4))
                with self.assertRaises(ValueError):
                    keep(db, "offbeat", 0, "guest")
                with stage(db, Proposal("restore", 2, "guest", read(db, 0), restored=0)):
                    pass
                restored = keep(db, "restore", 2, "player")
                self.assertEqual(read(db, restored), ORIGINAL)
                self.assertEqual(read(db, 1), first)

    def test_interrupted_preview_cannot_be_kept(self):
        edit = change(ORIGINAL, 9, "plucks", ())
        with TemporaryDirectory() as root, session(Path(root) / "local.db") as db:
            with (
                self.assertRaises(KeyboardInterrupt),
                stage(db, Proposal("rest", 0, "player", edit)),
            ):
                raise KeyboardInterrupt
            with self.assertRaisesRegex(ValueError, "Preview"):
                keep(db, "rest", 0, "player")
            self.assertEqual(read(db, head(db)), ORIGINAL)
