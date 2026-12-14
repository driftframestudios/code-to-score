"""Exercise the real LangChain adapter on synthetic loopback responses."""

import asyncio
import doctest
import json
import os
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from score import gateway
from score.context import Selection
from score.library import Library, examples
from score.session_store import head, session
from score.suggestion import Request
from tools import compare_mlx


def load_tests(loader, suite, pattern):
    for module in (gateway, compare_mlx):
        suite.addTests(doctest.DocTestSuite(module))
    return suite


@unittest.skipUnless(find_spec("langchain_ollama"), "Run with the local reply dependencies")
class LocalReply(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        import httpx

        from score import local_ollama as local

        self.enterContext(patch.dict(os.environ, OLLAMA_API_KEY=""))
        self.local = local
        self.lane = local.Lane(gateway.Model(), transport=httpx.MockTransport(self.serve))
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch("score.suggestion.ROOT", self.root))
        self.db = self.enterContext(session(Path(":memory:")))
        library = self.enterContext(Library())
        library.rebuild(examples())
        self.room = Selection(self.db, library)
        library.revoke("window-seat", "window-93")
        self.packet = self.room.pack(Request("room", 0, 9, "sparse"))
        self.model = {
            "name": "qwen3:8b",
            "size": 5225388164,
            "digest": self.lane.model.digest,
        }
        self.chat = None
        self.reply = '{"source_bar":89}'
        self.reply_tokens = 8
        self.after = {}
        self.body = None
        self.withdraw = False

    async def serve(self, request):
        import httpx

        match request.url.path:
            case "/api/tags":
                data = {"models": [self.model] if self.model else []}
            case "/api/ps":
                data = {"models": []}
            case "/api/show":
                if self.withdraw:
                    asyncio.get_running_loop().call_soon(
                        self.room.library.revoke, "window-seat", "window-89"
                    )
                data = {
                    "model_info": {
                        "general.architecture": "test",
                        "test.context_length": 2048,
                    },
                    "capabilities": ["completion"],
                }
            case "/api/chat":
                self.chat = json.loads(request.content)
                self.model.update(self.after)
                if self.body:
                    return httpx.Response(200, stream=self.body)
                data = {
                    "model": self.model["name"],
                    "done": True,
                    "done_reason": "stop",
                    "message": {"role": "assistant", "content": self.reply},
                    "prompt_eval_count": 128,
                    "eval_count": self.reply_tokens,
                }
            case _:
                self.fail("Unexpected endpoint")
        return httpx.Response(200, stream=httpx.ByteStream(json.dumps(data).encode()))

    async def play(self):
        return await gateway.audition(self.room, self.packet, self.lane)

    def unchanged(self):
        self.assertEqual(head(self.db), 0)
        self.assertIsNone(
            self.db.execute("SELECT name FROM takes WHERE name='room'").fetchone()
        )
        self.assertFalse(any(self.root.iterdir()))

    async def test_withdraw_a_phrase_between_readiness_and_sending_the_prompt(self):
        self.withdraw = True
        result = await self.play()
        self.assertIsNone(self.chat, "The withdrawn phrase reached the provider.")
        self.assertEqual(result.status, "rejected")
        self.unchanged()

    async def test_check_the_pin_on_both_sides_of_inference(self):
        saved = self.model.copy()
        for row in ({}, {**saved, "remote_host": "cloud"}, {**saved, "digest": "0" * 64}):
            self.model = row
            with self.assertRaises(self.local.Unavailable) as failure:
                await self.play()
            self.assertIs(failure.exception.problem, self.local.Problem.IDENTITY)
            self.assertIsNone(self.chat)
        self.model = saved
        self.after = {"digest": "0" * 64}
        with self.assertRaises(self.local.Unavailable) as failure:
            await self.play()
        self.assertIs(failure.exception.problem, self.local.Problem.IDENTITY)
        self.assertEqual(self.chat["format"], gateway.schema((89,)))
        self.unchanged()

    async def test_refuse_incomplete_or_withdrawn_answers_then_preview_the_allowed_bar(
        self,
    ):
        for self.reply in ('{"source_bar":89', '{"source_bar":93}'):
            with self.assertRaises(self.local.Unavailable) as failure:
                await self.play()
            self.assertIs(failure.exception.problem, self.local.Problem.REPLY)
            self.unchanged()
        self.reply = '{"source_bar":89}'
        self.reply_tokens = 8
        result = await self.play()
        self.assertEqual(result.proposal.score[4].plucks, (1, 4))
        self.assertEqual(head(self.db), 0)
        self.assertTrue(result.path.is_file())

    async def test_a_split_worker_cannot_spend_the_whole_reply_budget(self):
        self.reply_tokens = 49
        schema = gateway.schema((89,))
        prompt = [("human", "Choose a rhythm")]
        with self.assertRaises(self.local.Unavailable) as failure:
            await self.lane.run(prompt, schema, limits=(1024, 48))
        self.assertIs(failure.exception.problem, self.local.Problem.CAPACITY)
        options = self.chat["options"]
        self.assertEqual((options["num_ctx"], options["num_predict"]), (1024, 48))
        self.assertEqual((await self.lane.run(prompt, schema)).content, self.reply)
        with self.assertRaises(ValueError):
            await self.lane.run(prompt, schema, limits=(2048, 97))

    async def test_stop_reading_at_the_byte_limit_or_deadline_and_release_the_lane(self):
        import httpx

        reading = asyncio.Event()
        closed = asyncio.Event()

        class Body(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield self.first
                reading.set()
                await asyncio.Event().wait()

            async def aclose(self):
                closed.set()

        self.body = Body()
        self.body.first = b" " * 8193
        with self.assertRaises(self.local.Unavailable) as failure:
            await self.play()
        self.assertIs(failure.exception.problem, self.local.Problem.REPLY)
        self.assertTrue(closed.is_set())
        self.assertFalse(reading.is_set())
        closed.clear()
        self.body.first = b"{"
        turn = asyncio.create_task(
            self.lane.run([("human", "test")], gateway.schema((89,)), seconds=1)
        )
        await asyncio.wait_for(reading.wait(), 2)
        queued = asyncio.create_task(self.lane.run())
        await asyncio.sleep(0)
        with self.assertRaises(self.local.Unavailable) as failure:
            await self.lane.run()
        self.assertIs(failure.exception.problem, self.local.Problem.BUSY)
        queued.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await queued
        with self.assertRaises(self.local.Unavailable) as failure:
            await turn
        self.assertIs(failure.exception.problem, self.local.Problem.DEADLINE)
        self.assertTrue(closed.is_set())
        self.assertEqual(await self.lane.run(), self.model["digest"])
        self.unchanged()
