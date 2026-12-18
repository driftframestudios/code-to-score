"""Check the host and real MCP workers over in-memory pipes. No runtime required."""

import asyncio
import json
import unittest
from contextlib import asynccontextmanager
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, patch

from score import mcp_mix, mix_worker, producer, sandbox, stdio, stdio_server
from score.context import Selection
from score.inference.protocol import Unavailable
from score.library import Library, examples
from score.session_store import session


class Pipe:
    def __init__(self):
        self.sent = []
        self.events = []
        self.replies = BytesIO()

    @asynccontextmanager
    async def job(self, kind):
        self.events.append(kind)
        try:
            yield self
        finally:
            self.events.append("closed")

    async def send(self, data):
        self.sent.append(data)

    async def read(self):
        if self.events[-1] == "mix":
            return self.replies.readline()
        request = json.loads(self.sent[-1])
        view = json.loads(self.sent[0])
        response = stdio_server.dispatch(request["method"], request["params"], view)
        response.update(jsonrpc="2.0", id=request["id"])
        return json.dumps(response).encode() + b"\n"


class IsolatedCalls(unittest.IsolatedAsyncioTestCase):
    query = "https://private.example/freeplay?call=036&reply=Ripple&arp=16-01213212"

    def setUp(self):
        self.pipe = Pipe()
        self.enterContext(patch.object(sandbox, "job", self.pipe.job))

    def room(self):
        db = self.enterContext(session(Path(":memory:")))
        library = self.enterContext(Library())
        library.rebuild(examples())
        return Selection(db, library, grants=lambda: stdio.READS)

    @unittest.skipUnless(find_spec("mcp"), "Use the mcp extra for real SDK calls")
    async def test_external_client_has_three_scoped_reads_per_session(self):
        from mcp import Client

        from score.mcp import isolated_mix

        for _ in range(3):
            self.pipe.replies.write(
                mix_worker.frame(
                    {
                        "id": 1,
                        "result": mcp_mix.read_mix(
                            mcp_mix.describe(mcp_mix.parse_mix(self.query)), {}
                        ),
                    },
                    reply=True,
                )
            )
        self.pipe.replies.seek(0)
        async with Client(isolated_mix(self.query)) as client:
            rows = [await client.call_tool("read_mix", {}) for _ in range(4)]
        self.assertEqual([row.is_error for row in rows], [False, False, False, True])
        self.assertEqual(self.pipe.events, ["mix", "closed"] * 3)
        self.assertNotIn(b"private", b"".join(self.pipe.sent))

    async def test_checked_phrases_match_native_and_exclude_withdrawn_source(self):
        room = self.room()
        for bar in (89, 93):
            self.pipe.sent.clear()
            self.assertEqual(
                await stdio.compare(room, bar, isolated=True),
                await stdio.compare(room, bar),
            )
            self.assertEqual(len(self.pipe.sent), 6)  # View, three lists and two reads.
        room.library.revoke("window-seat", "window-89")
        self.pipe.sent.clear()
        async with stdio.listener(room, isolated=True) as client:
            self.assertIsNone(await client.phrase(89))
            self.assertEqual((await client.phrase(93)).slots, (3,))
        self.assertEqual(list(json.loads(self.pipe.sent[0])["phrases"]), ["93"])
        self.assertEqual(self.pipe.events, ["phrase", "closed"] * 3)

    async def test_withdrawal_during_admission_exposes_neither_projection(self):
        room = self.room()

        revoked = asyncio.Event()

        @asynccontextmanager
        async def wait(kind):
            loop = asyncio.get_running_loop()
            if kind == "phrase":
                loop.call_soon(room.library.revoke, "window-seat", "window-89")
            else:
                loop.call_soon(revoked.set)
            yield self.pipe

        with patch.object(sandbox, "job", wait):
            with self.assertRaises(PermissionError):
                await stdio.compare(room, 89, isolated=True)
            with self.assertRaises(Unavailable):
                await producer.produce(
                    self.query,
                    "space",
                    isolated=True,
                    current=lambda: not revoked.is_set(),
                )
        self.assertFalse(self.pipe.sent)

    async def test_withdrawal_before_phrase_delivery_prevents_render(self):
        room = self.room()
        read = self.pipe.read

        async def withdraw():
            reply = await read()
            if json.loads(self.pipe.sent[-1])["method"] == "tools/call":
                asyncio.get_running_loop().call_soon(
                    room.library.revoke, "window-seat", "window-89"
                )
            return reply

        self.pipe.read = withdraw
        with patch.object(stdio, "audition") as render, self.assertRaises(PermissionError):
            await stdio.compare(room, 89, isolated=True)
        render.assert_not_called()
        self.assertEqual(self.pipe.events, ["phrase", "closed"])

    async def test_budget_includes_waiting_for_a_job(self):
        @asynccontextmanager
        async def blocked(kind):
            await asyncio.Event().wait()
            yield self.pipe

        with (
            patch.object(sandbox, "job", blocked),
            patch.object(producer, "REVIEW_SECONDS", 0.01),
            self.assertRaises(TimeoutError),
        ):
            await producer.produce(self.query, "space", isolated=True)
        self.assertFalse(self.pipe.sent)

    def test_frame_limits_include_the_newline_before_decoding(self):
        for reply, size in ((False, 2048), (True, 65536)):
            data = {"x": "a" * (size - len(b'{"x":""}\n'))}
            raw = mix_worker.frame(data, reply=reply)
            self.assertEqual(len(raw), size)
            if not reply:
                self.assertEqual(mix_worker.read(BytesIO(raw)), data)
            with self.assertRaises(ValueError):
                mix_worker.frame({"x": data["x"] + "a"}, reply=reply)
        for line in (b" " * 2048 + b"\n", b'{"x":{},"y":{}}\n', b"[" * 2000 + b"\n"):
            with (
                patch.object(json, "loads", side_effect=AssertionError),
                self.assertRaises(ValueError),
            ):
                mix_worker.read(BytesIO(line))

    async def test_cancellation_leaves_the_job_without_dispatching_again(self):
        waiting = asyncio.Event()

        async def block():
            waiting.set()
            await asyncio.Event().wait()

        self.pipe.read = block
        for kind, use in (
            ("phrase", stdio.compare(self.room(), 89, isolated=True)),
            ("mix", producer.produce(self.query, "space", isolated=True)),
        ):
            waiting.clear()
            self.pipe.sent.clear()
            task = asyncio.create_task(use)
            await asyncio.wait_for(waiting.wait(), 2)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertEqual(len(self.pipe.sent), 2)
            self.assertEqual(self.pipe.events[-2:], [kind, "closed"])

    async def test_only_a_supported_operation_can_reach_the_pipe(self):
        for name, args in (
            ("write", {}),
            ("read_drop", {"bar": True}),
            ("read_mix", {"arp": ["Lift"]}),
            ("read_arrangement", {"tape": "loop", "intent": "transition", "brief": "x"}),
            ("try_arrangement", {"reply": "Offbeats"}),
        ):
            self.pipe.sent.clear()
            with self.subTest(name=name), self.assertRaises(ValueError):
                async with producer.mix_client(self.query, isolated=True) as client:
                    await client.call(name, args)
            self.assertEqual(len(self.pipe.sent), 1)
            self.assertNotIn(b"private", self.pipe.sent[0])

    async def test_malformed_music_and_changed_links_stop_before_an_offer(self):
        base = mcp_mix.describe(mcp_mix.parse_mix(self.query))
        valid = mix_worker.frame(
            {"id": 1, "result": mcp_mix.read_mix(base, {})}, reply=True
        )
        listen = AsyncMock()
        for altered in (
            valid.replace(b"freeplay.html?", b"https://elsewhere.example/?"),
            valid.replace(b'"id":1', b'"id":true'),
            valid.replace(b'"id":1', b'"id":1,"id":1'),
            valid.replace(b'"pitch":66', b'"pitch":67'),
            b"[" * 65536 + b"\n",
        ):
            self.pipe.sent.clear()
            self.pipe.replies = BytesIO(altered)
            with self.assertRaises(sandbox.IsolationError):
                await producer.produce(self.query, "space", listen=listen, isolated=True)
            self.assertEqual(len(self.pipe.sent), 2)
        listen.assert_not_awaited()

    async def test_withdrawal_before_a_mix_reply_stops_the_turn(self):
        revoked = asyncio.Event()

        async def withdraw():
            asyncio.get_running_loop().call_soon(revoked.set)
            original = mcp_mix.describe(json.loads(self.pipe.sent[0]))
            row = mcp_mix.read_mix(original, {})
            return mix_worker.frame({"id": 1, "result": row}, reply=True)

        self.pipe.read = withdraw
        with self.assertRaises(Unavailable):
            await producer.produce(
                self.query, "space", current=lambda: not revoked.is_set(), isolated=True
            )
        self.assertEqual(len(self.pipe.sent), 2)

    @unittest.skipUnless(find_spec("mcp"), "Use the mcp extra for real SDK calls")
    async def test_a_muted_answer_stops_at_comparison_even_with_a_dense_arp(self):
        self.query += "&mute=00001"
        expected = await self.replies([("read_mix", {}), ("compare_replies", {})])
        listen = AsyncMock()
        result = await producer.produce(self.query, "space", listen=listen, isolated=True)
        self.assertEqual(result["status"], "ask_musician")
        self.assertEqual(mcp_mix.parse_mix(result["link"])["mute"], "00001")
        self.assertEqual(list(map(json.loads, self.pipe.sent)), expected)
        listen.assert_not_awaited()

    async def replies(self, calls):
        mix = mcp_mix.parse_mix(self.query)
        messages = [mix] + [
            {"id": i, "name": name, "arguments": args}
            for i, (name, args) in enumerate(calls, 1)
        ]
        stream = BytesIO(b"".join(mix_worker.frame(m) for m in messages))
        await mix_worker.serve(stream, self.pipe.replies)
        self.pipe.replies.seek(0)
        return messages

    @unittest.skipUnless(find_spec("mcp"), "Use the mcp extra for real SDK calls")
    async def test_three_approved_operations_in_one_job_without_a_model(self):
        plan = {
            "harmony": "Turnaround",
            "direction": "bounce",
            "groove": "Half-time",
            "reply": "Space",
        }
        calls = [("read_mix", {}), ("compare_replies", {}), ("try_arrangement", plan)]
        expected = await self.replies(calls)
        listen = AsyncMock(return_value="groove")
        direct = await producer.produce(self.query, "space", listen=listen)
        with patch.object(producer, "mix_server", side_effect=AssertionError):
            result = await producer.produce(
                self.query, "space", isolated=True, listen=listen
            )
        self.assertEqual(result, direct)
        self.assertEqual((result["answer_slots"], result["models"]), ([7], 0))
        self.assertEqual(list(map(json.loads, self.pipe.sent)), expected)
        self.assertEqual(self.pipe.events, ["mix", "closed"])

    @unittest.skipUnless(find_spec("mcp"), "Use the mcp extra for real SDK calls")
    async def test_previews_drop_order_and_tape_choices_share_one_fixed_mix(self):
        calls = [
            ("read_mix", {"arp": "Lift"}),
            ("read_drop", {"bar": 8, "bars": 2, "finish": True, "approach": 69}),
            ("read_arrangement", {"tape": "loop", "intent": "transition"}),
        ]
        messages = await self.replies(calls)
        async with producer.mix_client(self.query) as direct:
            native = [await direct.call(*call) for call in calls]
        async with producer.mix_client(self.query, isolated=True) as client:
            rows = [await client.call(*call) for call in calls]
            with self.assertRaises(Unavailable) as denied:
                await client.call("read_mix")
        self.assertEqual(denied.exception.code, "exhausted")
        self.assertEqual(rows, native)
        self.assertEqual(rows[0]["written"]["arp"][0]["pitch"], 66)
        self.assertEqual([bar["bar"] for bar in rows[1]["passage"]], [8, 1])
        self.assertEqual(rows[1]["finish"]["arp"], "16-01213212")
        self.assertEqual(rows[2]["choices"]["length"], [1, 2, 4])
        self.assertEqual(list(map(json.loads, self.pipe.sent)), messages)
