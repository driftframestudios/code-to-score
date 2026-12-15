"""Exercise the real LangChain adapter on synthetic loopback responses."""

import asyncio
import doctest
import json
import os
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

from score import gateway
from score.context import Selection
from score.library import Library, examples
from score.session_store import head, session
from score.suggestion import Request
from tools import compare_mlx


def load_tests(loader, suite, pattern):
    for module in (gateway, compare_mlx):
        suite.addTests(doctest.DocTestSuite(module))
    if find_spec("langchain_ollama"):
        from score import local_ollama

        suite.addTests(doctest.DocTestSuite(local_ollama))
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
        self.resident = []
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
                data = {"models": self.resident}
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

    async def test_second_sdk_send_stops_before_dispatch_and_a_new_turn_can_play(self):
        local = self.local
        lane = local.ManagedLane(gateway.Model(), transport=self.lane.transport)
        invoke = local.ChatOllama.ainvoke

        async def repeat(model, *args, **kwargs):
            await invoke(model, *args, **kwargs)
            return await invoke(model, *args, **kwargs)

        send = self.lane.transport.handle_async_request
        prompt = [("human", "Choose one source.")]
        schema = gateway.schema((89,))
        with (
            patch.object(self.lane.transport, "handle_async_request", wraps=send) as sent,
            patch.object(local.ChatOllama, "ainvoke", repeat),
            self.assertRaises(local.Unavailable) as stopped,
        ):
            await lane.run(prompt, schema)
        paths = [call.args[0].url.path for call in sent.await_args_list]
        self.assertEqual(paths.count("/api/chat"), 1)
        self.assertEqual(stopped.exception.code, "exhausted")
        self.assertEqual(lane.stats()["last_outcome"], "exhausted")
        self.assertEqual((await lane.run(prompt, schema)).content, self.reply)
        self.unchanged()

    async def test_resident_alias_must_match_the_selected_digest(self):
        self.resident = [{**self.model, "digest": "0" * 64}]
        with self.assertRaises(self.local.Unavailable):
            await self.lane.run()
        self.resident[0]["name"] = "other:3b"
        self.assertEqual(await self.lane.run(), self.lane.model.digest)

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

    @unittest.skipUnless(find_spec("aiohttp"), "Use the local studio dependencies")
    async def test_studio_distinguishes_an_invalid_request_from_a_rejected_reply(self):
        from aiohttp.test_utils import make_mocked_request

        from score import duet
        from score.studio_server import ADDRESS, routes

        lane = self.local.ManagedLane(
            gateway.Model(), transport=self.lane.transport, clock=lambda: 10
        )
        app = routes(lane, {"/duet": duet.reply})
        headers = {
            "Host": ADDRESS,
            "Origin": f"http://{ADDRESS}",
            "Content-Type": "application/json",
        }

        async def visit(body=None):
            method, path = ("POST", "/duet") if body else ("GET", "/diagnostics")
            request = make_mocked_request(method, path, headers=headers)
            request.read = AsyncMock(return_value=body)
            route = await app.router.resolve(request)
            return await route.handler(request)

        self.assertEqual(json.loads((await visit(b"{}")).text)["code"], "input")
        self.assertIsNone(self.chat)
        call = (
            b'{"key":"C","mode":"trade","start":3,"bars":1,"call":[[1,2]],'
            b'"density":"same","register":"middle","rhythm":"echo","intent":"private"}'
        )
        self.reply = '{"shape":"private"}'
        rejected = await visit(call)
        self.assertEqual(json.loads(rejected.text), {"code": "reply", "retry_after_ms": 0})
        self.assertIsNotNone(self.chat)
        self.assertEqual(json.loads((await visit()).text)["last_reason"], "choice")
        self.reply = '{"shape":"rise"}'
        self.assertEqual((await visit(call)).status, 200)
        recovered = json.loads((await visit()).text)
        self.assertEqual(
            (recovered["last_outcome"], recovered["last_reason"]), ("answered", None)
        )
        with patch.object(
            lane.transport, "handle_async_request", side_effect=OSError("private")
        ):
            self.assertEqual(json.loads((await visit(call)).text)["code"], "offline")
            paused = await visit(call)
        self.assertEqual(paused.status, 503)
        self.assertEqual(paused.headers["Retry-After"], "10")
        report = await visit()
        self.assertEqual(json.loads(report.text)["availability"], "waiting")
        self.assertIsNone(json.loads(report.text)["last_reason"])
        self.assertNotIn("private", report.text + paused.text)

    async def test_voicing_counts_only_replies_that_fit_its_source_budget(self):
        from score import voicing

        lane = self.local.ManagedLane(self.lane.model, transport=self.lane.transport)
        source = voicing.sources()[0]
        request = json.dumps({
            "scope": voicing.SCOPE,
            "revision": 4,
            "chord": "D♯m7",
            "register": "close",
            "pin": lane.model.digest,
            "sources": {source["id"]: source["digest"]},
        })
        self.reply = json.dumps({"source": source["id"]}).ljust(129)
        with self.assertRaises(self.local.Unavailable):
            await voicing.reply(lane, request)
        report = lane.stats()
        self.assertEqual((report["succeeded"], report["last_reason"]), (0, "too_large"))
        self.reply = self.reply[:-1]
        self.assertEqual(await voicing.reply(lane, request), {"source": source["id"]})
        self.assertEqual(lane.stats()["succeeded"], 1)

    async def test_offline_runner_releases_one_real_probe_after_the_pause(self):
        import httpx

        gate = asyncio.Event()
        reached = asyncio.Event()
        chats = []

        async def runner(request):
            if request.url.path == "/api/chat":
                chats.append(now)
                reached.set()
                await gate.wait()
                if now < 22:
                    return httpx.Response(503)
            return await self.serve(request)

        local = self.local
        now = 12
        lane = local.ManagedLane(
            gateway.Model(), transport=httpx.MockTransport(runner), clock=lambda: now
        )

        def ask():
            return lane.run([("human", "Private request")], gateway.schema((89,)))

        async def refused(turn, problem):
            with self.assertRaises(local.Unavailable) as stopped:
                await turn
            self.assertIs(stopped.exception.problem, problem)

        gate.set()
        await refused(ask(), local.Problem.OFFLINE)
        gate.clear()
        reached.clear()
        failing = asyncio.create_task(ask())
        await asyncio.wait_for(reached.wait(), 2)
        waiting = asyncio.create_task(ask())
        await asyncio.sleep(0)
        gate.set()
        await refused(failing, local.Problem.OFFLINE)
        await refused(waiting, local.Problem.COOLING)
        now = 21
        await refused(ask(), local.Problem.COOLING)
        self.assertEqual(lane.stats()["retry_after_ms"], 1000)
        now = 22
        await refused(lane.run(), local.Problem.COOLING)
        reached.clear()
        gate.clear()
        probe = asyncio.create_task(ask())
        await asyncio.wait_for(reached.wait(), 2)
        await refused(ask(), local.Problem.BUSY)
        self.assertEqual(lane.stats()["availability"], "probing")
        now = 22.25
        gate.set()
        self.assertEqual((await probe).content, self.reply)
        self.assertEqual(lane.stats()["last_ms"], 250)
        self.assertEqual(lane.stats()["circuit"], "closed")
        self.assertEqual((await ask()).content, self.reply)
        self.assertEqual(chats, [12, 12, 22, 22.25])
        self.assertNotIn("Private request", json.dumps(lane.stats()))

    async def test_reject_stale_authority_and_unknown_choices_without_tripping(self):
        local = self.local
        lane = local.ManagedLane(gateway.Model(), transport=self.lane.transport)
        prompt = [("human", "Choose a rhythm")]
        schema = gateway.schema((89,))
        with self.assertRaises(local.Unavailable) as stale:
            await lane.run(prompt, schema, check=lambda: self.chat is None)
        self.assertIs(stale.exception.problem, local.Problem.STALE)
        self.reply = '{"source_bar":93}'
        with self.assertRaises(local.Unavailable) as rejected:
            await lane.run(prompt, schema)
        self.assertIs(rejected.exception.problem, local.Problem.REPLY)
        self.assertEqual(lane.stats()["circuit"], "closed")
        self.reply = '{"source_bar":89}'
        self.assertEqual((await lane.run(prompt, schema)).content, self.reply)

    async def test_stop_reading_at_the_byte_limit_or_deadline_and_release_the_lane(self):
        import httpx

        self.lane = self.local.ManagedLane(gateway.Model(), transport=self.lane.transport)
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
