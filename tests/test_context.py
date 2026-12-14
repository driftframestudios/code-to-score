import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from score.context import RESULT_BYTES, Selection, arrange
from score.library import Library, examples
from score.session_store import head, session
from score.suggestion import Request


class Evidence(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch("score.suggestion.ROOT", root))
        self.db = self.enterContext(session(root / "history.sqlite3"))
        self.lib = self.enterContext(Library())
        self.lib.rebuild(examples())
        self.room = Selection(self.db, self.lib, "cello")
        self.request = Request("echo", 0, 9, "sparse")

    async def test_forgetting_and_revocation_change_what_the_worker_receives(self):
        other = Selection(self.db, self.lib, "brass")
        self.room.save("space")
        old = self.room.pack(self.request)
        self.assertEqual(json.loads(arrange(json.loads(old.content))), {"source_bar": 93})
        self.assertIsNone(other.preference())
        self.room.forget()
        with self.assertRaises(ValueError):
            await self.room.rehearse(old)
        self.lib.revoke("cello", "window-93")
        fresh = self.room.pack(Request("fresh", 0, 11, "sparse"))
        received = []

        def capture(context):
            received.append(context)
            return arrange(context)

        result = await self.room.rehearse(fresh, adapter=capture)
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.proposal.score[5].plucks, (1, 4))
        self.assertIsNone(received[0]["preference"])
        self.assertEqual(received[0]["chords"], ["G♯m7", "C♯7"])
        self.assertEqual([e["id"] for e in received[0]["examples"]], ["window-89"])
        self.assertEqual(head(self.db), 0)

    async def test_a_tight_budget_protects_the_score_and_a_rebuilt_source_needs_review(
        self,
    ):
        competing = tuple(
            replace(examples()[0], id=f"other-{i}", summary="sparse sparse sparse")
            for i in range(3)
        )
        self.lib.rebuild((*examples(), *competing))
        packet = self.room.pack(self.request, limit=800)
        self.assertLessEqual(len(packet.content.encode()) + RESULT_BYTES, 800)
        self.assertEqual(packet.omitted, ("window-89",))
        data = json.loads(packet.content)
        self.assertEqual((data["target"], data["guitar"]), ("plucks only", [0, 3, 6]))
        self.lib.rebuild(examples())
        with self.assertRaises(ValueError):
            await self.room.rehearse(packet)
        with self.assertRaises(ValueError):
            self.room.pack(self.request, limit=300)
