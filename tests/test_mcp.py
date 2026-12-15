"""Read a saved selection and review a draft over the actual stdio connection."""

import doctest
import json
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

from score import mcp
from score.session_store import ORIGINAL, change, head, keep, read, session


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(mcp))
    return suite


@unittest.skipUnless(find_spec("mcp"), "Install the mcp extra for the client rehearsal.")
class Peer(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))

    def connect(self, *extra):
        from mcp import Client, StdioServerParameters

        return Client(
            StdioServerParameters(
                command=sys.executable,
                cwd=self.folder,
                env={"PYTHONPATH": str(Path(mcp.__file__).resolve().parents[1])},
                args=[
                    "-B",
                    "-m",
                    "score.mcp",
                    "--base",
                    "0",
                    "--bar",
                    "9",
                    "--mood",
                    "sparse",
                    *extra,
                ],
            ),
            read_timeout_seconds=50,
        )

    async def test_default_reads_only_the_pair_and_writes_nothing(self):
        async with self.connect() as client:
            tools = await client.list_tools()
            self.assertEqual(
                {t.name for t in tools.tools}, {"read_selection", "find_phrase"}
            )
            current = await client.read_resource(mcp.URI)
            self.assertEqual(
                json.loads(current.contents[0].text)["eighths_from_zero"], [1, 4, 7]
            )
            result = await client.call_tool("find_phrase")
            self.assertEqual(
                [p["source_bar"] for p in result.structured_content["phrases"]], [89, 93]
            )
            reply = await client.call_tool("preview_phrase", {"source_bar": 89})
            self.assertTrue(reply.is_error)
        self.assertFalse((self.folder / mcp.HISTORY).exists())

    async def test_editor_keeps_only_the_named_preview_then_the_old_scope_expires(self):
        async with self.connect("--take", "glass-room") as client:
            for invalid in (
                {"source_bar": 57},
                {"source_bar": 89, "bar": 11},
                {"source_bar": "89"},
            ):
                answer = await client.call_tool("preview_phrase", invalid)
                self.assertTrue(answer.is_error)
            self.assertFalse((self.folder / mcp.HISTORY).exists())
            result = await client.call_tool("preview_phrase", {"source_bar": 89})
            self.assertFalse(result.is_error, result)
            receipt = result.structured_content
            self.assertEqual(receipt["eighths_from_zero"], [1, 4])
            path = self.folder / receipt["file"]
            self.assertEqual(path.name, "preview-glass-room.wav")
            before = path.stat()
            self.assertGreater(before.st_size, 44)
            another = await client.call_tool("preview_phrase", {"source_bar": 93})
            self.assertTrue(another.is_error)
            self.assertEqual(path.stat().st_mtime_ns, before.st_mtime_ns)
            with session(self.folder / mcp.HISTORY) as db:
                self.assertEqual(head(db), 0)
                self.assertEqual(keep(db, "glass-room", 0, "player"), 1)
                self.assertEqual(read(db, 1), change(ORIGINAL, 9, "plucks", (1, 4)))
            stale = await client.call_tool("read_selection")
            self.assertTrue(stale.is_error)
            self.assertEqual(stale.structured_content["code"], "stale")
