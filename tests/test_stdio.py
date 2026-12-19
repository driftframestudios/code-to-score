"""Compare the same reads across the real child boundary and after interruption."""

import asyncio
import doctest
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from score import stdio
from score.context import Selection
from score.export import wav
from score.library import Library, audition, examples
from score.session_store import session
from score.tools import Grants


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(stdio))
    return suite


class Listener(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        db = self.enterContext(session(Path(":memory:")))
        self.library = self.enterContext(Library())
        self.library.rebuild(examples())
        self.room = Selection(db, self.library, grants=lambda: stdio.READS)

    async def test_revoke_one_phrase_and_keep_its_neighbor_playable(self):
        score, phrase, audio = await stdio.compare(self.room, 89)
        self.assertEqual(score["plucks"], [1, 4, 7])
        self.assertEqual(phrase.id, "window-89")
        self.assertEqual(
            audio, wav(audition(next(p for p in examples() if p.bar == 89))[1])
        )
        with self.assertRaises(PermissionError):
            async with stdio.listener(self.room) as client:
                self.library.revoke("window-seat", phrase.id)
                await client.phrase(89)
        self.assertIsNotNone(client.child.returncode)
        direct = await stdio.View(self.room).project_data()
        self.assertNotIn("89", direct["phrases"])
        async with stdio.listener(self.room) as fresh:
            self.assertIsNone(await fresh.phrase(89))
            self.assertEqual((await fresh.phrase(93)).slots, (3,))

    async def test_decline_an_older_protocol_or_changed_tool_during_setup(self):
        exchange = stdio.Client._exchange

        async def observe(client, method, params):
            self.child = client.child
            result = await exchange(client, method, params)
            if method == "tools/list":
                result["tools"][0]["description"] = "Write a new phrase."
            return result

        with patch.object(stdio.Client, "_exchange", observe):
            for version in ("2025-11-25", "2026-07-28"):
                with patch.dict(
                    stdio.META, {"io.modelcontextprotocol/protocolVersion": version}
                ):
                    with self.assertRaises(stdio.ReviewRequired):
                        async with stdio.listener(self.room):
                            self.fail("The host opened an incompatible listener.")
                    self.assertIsNotNone(self.child.returncode)

    async def test_withdrawal_queued_with_the_native_reply_prevents_delivery(self):
        allowed = {89, 93}
        self.room.grants = lambda: Grants(
            operations=stdio.READS.operations, sources=allowed
        )
        async with stdio.listener(self.room) as client:
            stream = client.child.stdout
            read = stream.readline

            async def withdraw():
                line = await read()
                asyncio.get_running_loop().call_soon(allowed.remove, 89)
                return line

            with (
                patch.object(stream, "readline", withdraw),
                self.assertRaises(PermissionError),
            ):
                await client.phrase(89)
        self.assertIsNotNone(client.child.returncode)
        fresh = await stdio.View(self.room).project_data()
        self.assertEqual(list(fresh["phrases"]), ["93"])

    async def test_cancel_the_outstanding_call_and_reuse_direct_lookup(self):
        waiting = asyncio.Event()

        async def hold():
            waiting.set()
            await asyncio.Event().wait()

        async with stdio.listener(self.room) as client:
            writer = client.child.stdin
            with (
                patch.object(writer, "write", wraps=writer.write) as send,
                patch.object(client.child.stdout, "readline", hold),
            ):
                task = asyncio.create_task(client.phrase(89))
                await asyncio.wait_for(waiting.wait(), 1)
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
            request, notice = (json.loads(call.args[0]) for call in send.call_args_list)
            self.assertEqual(notice["method"], "notifications/cancelled")
            self.assertEqual(notice["params"]["requestId"], request["id"])
        self.assertIsNotNone(client.child.returncode)
        direct = await stdio.View(self.room).project_data()
        self.assertEqual(direct["phrases"]["89"]["slots"], [1, 4])

    async def test_cancel_during_shutdown_reaps_a_worker_still_waiting_for_input(self):
        closing = asyncio.Event()

        async def use():
            async with stdio.listener(self.room) as client:
                self.child = client.child
                self.enterContext(patch.object(self.child.stdin, "close", closing.set))

        task = asyncio.create_task(use())
        await asyncio.wait_for(closing.wait(), 2)
        task.cancel()
        try:
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertIsNotNone(self.child.returncode)
        finally:
            if self.child.returncode is None:
                self.child.kill()
                await self.child.communicate()

    async def test_only_an_omitted_result_type_defaults_to_complete(self):
        async with stdio.listener(self.room) as client:
            stream = client.child.stdout
            read = stream.readline

            async def reply():
                message = json.loads(await read())
                message["result"].pop("resultType")
                message["result"].update(extra)
                return stdio.encode(message) + b"\n"

            with patch.object(stream, "readline", reply):
                extra = {}
                self.assertEqual((await client.score())["plucks"], [1, 4, 7])
                for value in (None, "unknown"):
                    extra = {"resultType": value}
                    with self.assertRaises(stdio.ReviewRequired):
                        await client.phrase(89)
