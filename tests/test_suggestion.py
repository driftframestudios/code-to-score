import doctest
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from score import suggestion as music
from score.inference import replies
from score.session_store import ORIGINAL, head, keep, read, session, stage


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(music))
    tests.addTests(doctest.DocTestSuite(replies))
    return tests


class Review(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        root = Path(folder)
        self.enterContext(patch.object(music, "ROOT", root))
        self.db = self.enterContext(session(root / "history.sqlite3"))
        self.ask = music.Request("room", 0, 9, "sparse")

    def test_recall_after_comparing_the_original_and_retry_the_receipt(self):
        take, path = music.review(self.db, self.ask)
        self.assertEqual(read(self.db, head(self.db)), ORIGINAL)
        first = path.read_bytes()
        again, replayed = music.review(self.db, self.ask)
        self.assertEqual((take, path), (again, replayed))
        self.assertTrue(first == replayed.read_bytes(), "Retry changed the preview WAV")
        revision = keep(self.db, "room", 0, "editor")
        self.assertEqual(keep(self.db, "room", 0, "editor"), revision)
        kept = read(self.db, revision)
        self.assertEqual((kept[4].plucks, kept[4].guitar), ((1, 4), ORIGINAL[4].guitar))
        self.assertEqual(kept[5], ORIGINAL[5])
        self.assertTrue(
            first == music.render(take), "The first preview differs from the proposal"
        )

    def test_new_preview_respects_another_writers_file_or_reservation(self):
        take = music.propose(self.ask, ORIGINAL, (89,), music.recorded(self.ask))
        prepared = music.ROOT / "render.partial"
        prepared.write_bytes(b"new")
        target = music.ROOT / "preview-room.wav"
        target.write_bytes(b"first")

        def finish():
            music.publish_preview(
                self.db, take, b"", lambda: None, prepared=prepared, create_only=True
            )

        with self.assertRaises(ValueError):
            finish()
        self.assertEqual(target.read_bytes(), b"first")
        with self.assertRaises(ValueError):
            keep(self.db, "room", 0, "player")

        target.unlink()
        with stage(self.db, take):
            pass
        with self.assertRaises(ValueError):
            finish()
        self.assertFalse(target.exists())

    def test_a_manual_edit_wins_while_the_answer_is_in_flight(self):
        def edit(request):
            new = music.change(ORIGINAL, 9, "guitar", (0,))
            with stage(self.db, music.Proposal("solo", 0, "player", new)):
                pass
            keep(self.db, "solo", 0, "editor")
            return music.recorded(request)

        with self.assertRaisesRegex(ValueError, "revision 1"):
            music.review(self.db, self.ask, reply=edit)
        self.assertEqual(read(self.db, head(self.db))[4].guitar, (0,))
        self.assertFalse((music.ROOT / "preview-room.wav").exists())

    def test_doubling_needs_a_guitar_in_the_selected_bars(self):
        silent = music.Request("duet", 0, 41, "together")
        with self.assertRaisesRegex(ValueError, "guitar attacks"):
            music.review(self.db, silent)
        self.assertEqual(read(self.db, head(self.db))[20].plucks, ())

    def test_interruption_and_invalid_replies_leave_the_accepted_music_alone(self):
        for raw in (
            '{"source_bar":65}',
            '{"source_bar":89.0}',
            '{"source_bar":89,"source_bar":93}',
            '{"source_bar":89',
        ):
            with self.assertRaises(ValueError):
                music.review(self.db, self.ask, reply=lambda _, raw=raw: raw)
        with self.assertRaises(TimeoutError):
            music.review(self.db, self.ask, clock=iter([0, 0, 45]).__next__)
        with self.assertRaises(InterruptedError):
            music.review(
                self.db, self.ask, cancelled=iter([False, False, False, True]).__next__
            )
        self.assertFalse((music.ROOT / "preview-room.wav").exists())
        with self.assertRaisesRegex(ValueError, "Preview"):
            keep(self.db, "room", 0, "editor")
        self.assertEqual(read(self.db, head(self.db)), ORIGINAL)
