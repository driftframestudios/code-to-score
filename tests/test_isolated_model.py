"""Exercise the model boundary without a runtime, installation or live requests."""

import asyncio
import doctest
import json
import unittest
from base64 import b64encode
from contextlib import asynccontextmanager
from importlib.util import find_spec
from io import BytesIO
from unittest.mock import MagicMock, patch

from score.inference import model_worker as worker
from score.inference.models import Model
from score.inference.protocol import Problem, Unavailable
from score.inference.replies import choice_schema


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(worker))
    return suite


class Worker(unittest.TestCase):
    def test_fixed_loopback_and_one_bounded_read_without_redirects(self):
        process = MagicMock()
        process.poll.return_value = None
        with patch.object(worker, "HTTPConnection") as connect:
            client = connect.return_value
            response = client.getresponse.return_value.__enter__.return_value
            response.getheader.return_value = "identity"
            response.status = 200
            response.read.return_value = b"{}"
            result = BytesIO()
            worker.serve(BytesIO(b"1 \n"), result, process)
            connect.assert_called_once_with("127.0.0.1", 11434, timeout=45)
            client.request.assert_called_once_with(
                "GET", "/api/tags", b"", {"Content-Type": "application/json"}
            )
            response.read.assert_called_once_with(262145)
            self.assertEqual(result.getvalue(), b"1 200 e30=\n")
            response.status = 307
            self.assertEqual(worker.request(1, b"", process), (307, b""))
            self.assertEqual(client.request.call_count, 2)
            response.status = 200
            response.read.return_value = b"x" * 262145
            with self.assertRaises(ValueError):
                worker.request(1, b"", process)
            response.getheader.return_value = "gzip"
            with self.assertRaises(ValueError):
                worker.request(1, b"", process)

    def test_order_and_request_bound_before_contacting_ollama(self):
        for raw in (b"1 ", b"4 \n", b"1 e30=\n", b"1 " + b"x" * 6000 + b"\n"):
            with patch.object(worker, "request") as request:
                with self.assertRaises(ValueError):
                    worker.serve(BytesIO(raw), BytesIO(), None)
                request.assert_not_called()
        for extra in ({"stream": True}, {"tools": ["unknown"]}, {"url": "invalid"}):
            chat = {"model": "keys:3b", "stream": False, **extra}
            with self.assertRaises(ValueError):
                worker.body_for(4, b"4 " + b64encode(json.dumps(chat).encode()) + b"\n")


@unittest.skipUnless(find_spec("langchain_ollama"), "Use the local studio dependencies")
class ModelJob(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        from score import studio_server
        from score.inference import isolated

        self.enterContext(patch.dict("os.environ", OLLAMA_API_KEY=""))
        self.enterContext(patch.object(isolated, "job", self.job))
        self.native = self.enterContext(
            patch("httpx.AsyncHTTPTransport.handle_async_request")
        )
        self.load = self.enterContext(patch.object(studio_server, "load"))
        self.preferences = self.enterContext(patch("score.inference.session.save"))
        self.studio = studio_server.start(isolated_model=True)
        self.isolated = isolated
        self.model = Model("keys:3b", "a" * 64)
        self.steps = []
        self.closed = 0
        self.after = {}
        self.plan = {
            "harmony": "Sunrise",
            "groove": "House",
            "direction": "up",
            "reply": "Space",
        }
        self.trip = None
        self.stall = asyncio.Event()
        self.stopped = False
        self.broken = None

    def tearDown(self):
        self.assertEqual(len(self.steps), self.closed)
        self.native.assert_not_awaited()
        self.load.assert_not_called()
        self.preferences.assert_not_called()

    @asynccontextmanager
    async def job(self, kind):
        self.assertEqual(kind, "model")
        self.steps.append([])
        try:
            yield self
        finally:
            self.closed += 1

    async def send(self, raw):
        steps = self.steps[-1]
        body = worker.body_for(len(steps) + 1, raw)
        steps.append(json.loads(body) if body else None)

    async def read(self):
        step = len(self.steps[-1])
        if self.broken:
            if isinstance(self.broken, Exception):
                raise self.broken
            return self.broken
        row = {"name": self.model.name, "digest": self.model.digest, "size": 2048}
        if step == 5:
            row.update(self.after)
        result = {"models": [row] if step in (1, 5) else []}
        if step == 3:
            if self.trip:
                asyncio.get_running_loop().call_soon(self.trip)
            result = {
                "model_info": {"general.architecture": "test", "test.context_length": 2048},
                "capabilities": ["completion", "thinking"],
            }
        if step == 4:
            if self.stopped:
                self.stall.set()
                await asyncio.Future()
            result = {
                "model": self.model.name,
                "done": True,
                "done_reason": "stop",
                "message": {"role": "assistant", "content": json.dumps(self.plan)},
                "prompt_eval_count": 128,
                "eval_count": 12,
            }
        return f"{step} 200 ".encode() + b64encode(json.dumps(result).encode()) + b"\n"

    def soundcheck(self):
        return self.studio.command(
            json.dumps(
                {
                    "action": "test",
                    "ticket": self.studio.ticket,
                    "provider": "Ollama",
                    "profile": "Standard",
                    "id": self.model.key,
                    "identity": self.model.digest,
                }
            )
        )

    async def test_fresh_selection_no_default_native_provider_or_disk_preferences(self):
        before = self.studio.report()
        self.assertEqual(before["pin"], "")
        self.assertEqual(before["providers"], {"Ollama": 11434})
        self.assertEqual(before["profiles"], {"Compact": 3, "Standard": 6})
        self.assertEqual(before["suggested"], "Standard")
        with self.assertRaises(Unavailable), self.studio.turn(before["ticket"]):
            self.fail("A default model received the first turn")
        with self.assertRaises(Unavailable):
            await self.studio.lane.run()
        with self.assertRaises(Unavailable):
            await self.studio.command(
                '{"action":"scan","provider":"MLX","profile":"Standard"}'
            )
        with self.assertRaises(Unavailable) as capacity:
            await self.studio.command(
                '{"action":"scan","provider":"Ollama","profile":"Large"}'
            )
        self.assertIs(capacity.exception.problem, Problem.CAPACITY)
        self.assertFalse(self.steps)
        active = await self.soundcheck()
        self.assertEqual(active["demo"]["plan"]["reply"], "Space")
        self.assertEqual(active["pin"], self.model.digest)
        self.assertEqual([len(job) for job in self.steps], [1, 6])
        self.assertEqual(self.steps[1][2], {"model": self.model.name})
        self.assertFalse(self.steps[1][3]["stream"])
        self.assertNotIn("authorization", self.steps[1][3])
        with self.assertRaises(Unavailable), self.studio.turn(before["ticket"]):
            self.fail("The old ticket was reused")
        with self.studio.turn(active["ticket"]) as lane:
            self.assertEqual(await lane.run(), self.model.digest)
        self.assertEqual([len(job) for job in self.steps], [1, 6, 3])

    async def test_recheck_identity_schema_and_grant_and_release_on_cancel(self):
        lane = self.isolated.IsolatedLane(self.model)
        prompt = [("human", "Choose one reply.")]
        schema = choice_schema({"reply": ["Space"]})
        self.plan = {"reply": "Space"}
        revoked = asyncio.Event()
        self.trip = revoked.set
        with self.assertRaises(Unavailable):
            await lane.run(prompt, schema, check=lambda: not revoked.is_set())
        self.assertEqual(len(self.steps[-1]), 3)
        self.trip = None
        self.after = {"digest": "b" * 64}
        with self.assertRaises(Unavailable) as changed:
            await lane.run(prompt, schema)
        self.assertIs(changed.exception.problem, Problem.IDENTITY)
        self.after = {}
        self.plan = {"reply": "unlisted"}
        with self.assertRaises(Unavailable) as invalid:
            await lane.run(prompt, schema)
        self.assertIs(invalid.exception.problem, Problem.REPLY)
        self.stopped = True
        turn = asyncio.create_task(lane.run(prompt, schema))
        await asyncio.wait_for(self.stall.wait(), timeout=2)
        turn.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await turn
        self.assertEqual(lane.stats()["pending"], 0)
        self.stopped = False
        self.plan = {"reply": "Space"}
        self.assertEqual(json.loads((await lane.run(prompt, schema)).content), self.plan)

    async def test_reject_credentials_and_unexpected_destinations_before_send(self):
        import httpx

        for url, headers in [
            ("http://127.0.0.1:11434/api/tags", {"Authorization": "example"}),
            ("http://127.0.0.1:11434/api/tags?query=1", {}),
            ("http://127.0.0.1:11434/api/pull", {}),
            ("http://example.invalid/api/tags", {}),
        ]:
            with self.assertRaises(Unavailable):
                await self.isolated._Transport(self).handle_async_request(
                    httpx.Request("GET", url, headers=headers)
                )
        self.assertFalse(self.steps)

    async def test_redacted_failures_leave_the_last_good_selection_and_allow_retry(self):
        initial = await self.soundcheck()
        for reply in (
            b"1 200 malformed",
            b"2 200 e30=\n",
            b"1 200 " + b64encode(b"x" * 262145) + b"\n",
            self.isolated.IsolationError("malformed model setup"),
        ):
            self.broken = reply
            with self.assertRaises(Unavailable) as failure:
                await self.soundcheck()
            self.assertIn(failure.exception.problem, (Problem.REPLY, Problem.OFFLINE))
            self.assertNotIn("malformed", str(failure.exception))
            self.assertEqual(self.studio.ticket, initial["ticket"])
            self.assertEqual(self.studio.lane.model, self.model)
        self.broken = None
        self.assertNotEqual((await self.soundcheck())["ticket"], initial["ticket"])

    async def test_busy_and_uncertain_cleanup_need_different_recovery(self):
        from score import sandbox

        initial = await self.soundcheck()
        for error, problem in (
            (sandbox.WorkerBusy(), Problem.BUSY),
            (sandbox.CleanupRequired(), Problem.CLEANUP),
        ):
            with patch.object(self.isolated, "job", side_effect=error):
                with self.assertRaises(Unavailable) as stop:
                    await self.isolated.scan("Ollama", "Standard")
                self.assertIs(stop.exception.problem, problem)
                self.assertEqual(self.studio.ticket, initial["ticket"])

    async def test_startup_uses_the_same_deadline_and_never_retries_on_the_host(self):
        started = asyncio.Event()

        @asynccontextmanager
        async def stalled(kind):
            started.set()
            await asyncio.Future()
            yield

        lane = self.isolated.IsolatedLane(self.model)
        with (
            patch.object(self.isolated, "job", stalled),
            self.assertRaises(Unavailable) as stop,
        ):
            await lane.run(seconds=0.02)
        self.assertTrue(started.is_set())
        self.assertIs(stop.exception.problem, Problem.DEADLINE)
        self.assertEqual(lane.stats()["pending"], 0)
        self.assertEqual(await lane.run(), self.model.digest)
