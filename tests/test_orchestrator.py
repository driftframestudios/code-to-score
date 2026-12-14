"""A change of selection cuts off earlier work. The editor alone keeps a take."""

import asyncio
import threading
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from score.orchestrator import Coordinator
from score.session_store import ORIGINAL, head, keep, read, session
from score.suggestion import Request, matches


class Arranger(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch("score.suggestion.ROOT", self.root))
        self.history = self.root / "history.sqlite3"
        self.db = self.enterContext(session(self.history))
        self.request = Request("quiet", 0, 9, "sparse")

    async def test_a_late_answer_can_neither_replace_nor_queue_behind_a_stopped_take(self):
        started = {n: threading.Event() for n in (9, 11, 13)}
        finish = {n: threading.Event() for n in started}

        def held(req):
            started[req.bar].set()
            if not finish[req.bar].wait(3):
                raise RuntimeError
            return matches(req)

        waiting = asyncio.Event()

        def listen(event):
            if event.bar == 13 and event.stage == "retrieval":
                waiting.set()

        async with Coordinator(self.db, lookup=held, record=listen) as owner:
            a = asyncio.create_task(owner.run(self.request))
            self.assertTrue(await asyncio.to_thread(started[9].wait, 2))
            b = asyncio.create_task(owner.run(Request("next", 0, 11, "push")))
            self.assertTrue(await asyncio.to_thread(started[11].wait, 2))
            self.assertEqual((await a).status, "superseded")
            owner.cancel()
            stopped = await b
            self.assertEqual((stopped.status, stopped.trace[-1].bar), ("cancelled", 11))

            c = asyncio.create_task(owner.run(Request("last", 0, 13, "push")))
            await asyncio.wait_for(waiting.wait(), 2)
            self.assertFalse(started[13].is_set())
            finish[11].set()
            self.assertTrue(await asyncio.to_thread(started[13].wait, 2))
            owner.cancel()
            finish[13].set()
            finish[9].set()
            self.assertEqual((await c).status, "cancelled")
        self.assertFalse(list(self.root.glob("*.wav")))
        self.assertEqual(read(self.db, head(self.db)), ORIGINAL)
        with self.assertRaises(ValueError):
            keep(self.db, "quiet", 0, "player")

    async def test_stop_while_another_editor_holds_the_write_lock(self):
        # A queued stop must run while the session waits for the write lock.
        loop = asyncio.get_running_loop()

        def queued_stop(sql):
            if sql.startswith("BEGIN"):
                loop.call_soon(owner.cancel)

        self.db.set_trace_callback(queued_stop)
        self.db.execute("PRAGMA busy_timeout = 100")
        with session(self.history) as editor:
            editor.execute("BEGIN IMMEDIATE")
            async with Coordinator(self.db) as owner:
                stopped = await owner.run(self.request)
        self.db.set_trace_callback(None)
        self.assertEqual((stopped.stage, stopped.status), ("handoff", "cancelled"))
        self.assertEqual(self.db.execute("PRAGMA busy_timeout").fetchone()[0], 100)
        self.assertEqual(set(self.root.iterdir()), {self.history})
        with self.assertRaises(ValueError):
            keep(self.db, "quiet", 0, "player")

    async def test_oversize_utf8_reply_spends_one_attempt(self):
        replies = iter(["é" * 128 + "a", "spare"])
        async with Coordinator(self.db, propose_raw=lambda _: next(replies)) as owner:
            result = await owner.run(self.request)
        self.assertEqual((result.stage, result.status), ("validation", "rejected"))
        self.assertEqual(next(replies), "spare")

    async def test_find_the_stop_while_the_original_keeps_playing(self):
        answers = iter(['{"source_bar": 49}', ' { "source_bar" :49} '])

        def reply(_):
            value = next(answers, None)
            if value is None:
                raise RuntimeError("Private provider text")
            return value

        async with Coordinator(self.db, propose_raw=reply) as owner:
            short = await owner.run(self.request, budget=1)
            repeat = await owner.run(self.request)
            failure = await owner.run(self.request)
        self.assertEqual((short.stage, short.status), ("proposal", "exhausted"))
        self.assertEqual((repeat.stage, repeat.status), ("validation", "repeated"))
        self.assertEqual((failure.stage, failure.status), ("proposal", "failed"))
        self.assertIsNone(failure.path)
        self.assertNotIn("Private provider text", repr(failure))

        now = 0

        def late(req):
            nonlocal now
            now = 46
            return matches(req)

        async with Coordinator(self.db, lookup=late, clock=lambda: now) as owner:
            result = await owner.run(self.request)
        self.assertEqual((result.stage, result.status), ("retrieval", "deadline"))
        self.assertEqual(head(self.db), 0)

    async def test_a_repaired_preview_needs_approval_and_resumes_with_the_same_receipt(
        self,
    ):
        seen = []
        answers = iter(['[["source_bar",89]]', '{"source_bar":89}'])
        async with Coordinator(
            self.db, propose_raw=lambda _: next(answers), record=seen.append
        ) as owner:
            result = await owner.run(self.request)
            self.assertEqual((result.status, seen[-1].source_bar), ("ready", 89))
            self.assertEqual(tuple(seen), result.trace)
            self.assertEqual(result.proposal.score[4].plucks, (1, 4))
            with wave.open(str(result.path)) as audio:
                self.assertEqual(audio.getnframes() / audio.getframerate(), 192)
            self.assertEqual(read(self.db, head(self.db))[4].plucks, (1, 4, 7))

            keep(self.db, "quiet", 0, "player")  # Drop the first acknowledgment.
            with session(self.history) as reopened:
                receipt = keep(reopened, "quiet", 0, "player")
                self.assertEqual(receipt, 1)
                self.assertEqual(read(reopened, head(reopened)), result.proposal.score)
            stale = await owner.run(self.request)
            self.assertEqual((stale.stage, stale.status), ("selection", "stale"))
