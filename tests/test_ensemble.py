"""Check ordering and ownership at the join, then check a real staged take."""

import asyncio
import doctest
import json
import unittest
import wave
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from score import ensemble
from score.context import Selection
from score.library import Library, examples
from score.session_store import head, session


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(ensemble))
    return suite


class EnsembleTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = self.enterContext(session(Path(":memory:")))
        library = self.enterContext(Library())
        library.rebuild(examples())
        self.selection = Selection(self.db, library, retrieval="hybrid")
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch("score.suggestion.ROOT", self.root))

    def stats(self):
        return {"availability": "available"}

    async def test_second_worker_finishes_first_and_only_reviewed_answer_is_staged(self):
        finished = asyncio.Event()

        async def run(messages, schema, **_):
            bars = schema["properties"]["source_bar"]["enum"]
            if 89 in bars:
                await finished.wait()
                bar = 89
            else:
                finished.set()
                bar = 49
            return SimpleNamespace(content=json.dumps({"source_bar": bar}))

        lane = SimpleNamespace(stats=self.stats, run=run)
        owner = ensemble.Ensemble(self.selection, lane)
        result = await owner.compare("take", base=0, seconds=5)
        self.assertEqual([t.chosen for t in result.takes], [89, 49])
        self.assertFalse(self.db.execute("SELECT name FROM takes").fetchall())
        lane.run = self.fail  # Staging must reuse the reviewed answer.
        staged = await owner.stage(result, "push")
        self.assertEqual(staged.proposal.score[4].plucks, (1, 3, 6))
        with (
            wave.open(str(staged.path)) as song,
            wave.open(BytesIO(result.clips[2])) as clip,
        ):
            song.setpos(8 * ensemble.BAR)
            self.assertEqual(
                song.readframes(2 * ensemble.BAR), clip.readframes(clip.getnframes())
            )
        self.assertEqual(head(self.db), 0)

    async def test_failed_join_releases_the_other_worker_and_invalidates_review(self):
        running, stopped = asyncio.Event(), asyncio.Event()

        async def run(messages, schema, **_):
            if 89 in schema["properties"]["source_bar"]["enum"]:
                running.set()
                try:
                    await asyncio.Future()
                finally:
                    stopped.set()
            await running.wait()
            return SimpleNamespace(
                content='{"source_bar":89}'
            )  # Outside the pickup worker's scope.

        owner = ensemble.Ensemble(
            self.selection, SimpleNamespace(stats=self.stats, run=run)
        )
        with self.assertRaises(ValueError):
            await owner.compare("crossed", base=0, seconds=2)
        self.assertTrue(stopped.is_set())
        self.assertFalse(self.db.execute("SELECT name FROM takes").fetchall())
        self.assertFalse(any(self.root.iterdir()))
