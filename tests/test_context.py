import doctest
import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from score import hybrid
from score.context import RESULT_BYTES, Selection, arrange
from score.library import Library, examples
from score.session_store import ORIGINAL, Proposal, change, head, keep, session, stage
from score.suggestion import Request
from score.tools import Grants


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(hybrid))
    return suite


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

    async def test_hybrid_ranks_before_packing_and_honors_the_saved_preference(self):
        room = Selection(self.db, self.lib, "cello", retrieval="hybrid")
        first = room.pack(self.request, limit=800)
        self.assertEqual(first.ranking[0].slots, (1, 4))
        other = Selection(self.db, self.lib, "cello", retrieval="hybrid")
        with self.assertRaises(ValueError):
            other.check(first)
        self.assertEqual(first.omitted, ("window-93",))
        room.save("space")
        with self.assertRaises(ValueError):
            await room.rehearse(first)
        compact = room.pack(self.request, limit=800)
        self.assertEqual(compact.omitted, ("window-89",))
        result = await room.rehearse(compact)
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.proposal.score[4].plucks, (3,))
        self.assertEqual(result.proposal.score[5], ORIGINAL[5])

    async def test_withdrawal_during_a_reply_and_revised_sources(self):
        room = Selection(self.db, self.lib, "cello", retrieval="hybrid")
        req = Request("lift", 0, 9, "push")

        async def withdraw(content, check):
            self.lib.revoke("cello", "window-57")
            return '{"source_bar":57}'

        result = await room.rehearse(room.pack(req), async_adapter=withdraw)
        self.assertEqual(result.status, "rejected")
        self.assertIsNone(result.path)
        self.assertEqual([hit.bar for hit in room.pack(req).ranking], [49])
        brass = Selection(self.db, self.lib, "brass", retrieval="hybrid")
        self.assertEqual(brass.pack(req).ranking[0].slots, (1, 2, 5, 7))
        self.lib.rebuild(
            replace(p, revision="changed") if p.bar == 49 else p for p in examples()
        )
        self.assertFalse(room.pack(req).ranking)

    async def test_a_changed_grant_expires_the_packed_examples_during_inference(self):
        allowed = {89, 93}
        room = Selection(self.db, self.lib, grants=lambda: Grants(sources=allowed))
        packet = room.pack(self.request)

        async def withdraw(content, check):
            allowed.remove(89)
            return '{"source_bar":89}'

        result = await room.rehearse(packet, async_adapter=withdraw)
        self.assertEqual(result.status, "rejected")
        self.assertIsNone(result.path)
        self.assertIsNone(self.db.execute("SELECT name FROM takes").fetchone())
        fresh = json.loads(room.pack(self.request).content)
        self.assertEqual([item["bar"] for item in fresh["examples"]], [93])

    def test_unison_uses_the_accepted_guitar_and_current_grant(self):
        score = change(ORIGINAL, 9, "guitar", (0, 2, 7))
        with stage(self.db, Proposal("turn", 0, "band", score)):
            pass
        revision = keep(self.db, "turn", 0, "band")
        request = Request("double", revision, 9, "together")
        granted = Grants()
        room = Selection(self.db, self.lib, grants=lambda: granted, retrieval="hybrid")
        self.assertEqual([hit.bar for hit in room.pack(request).ranking], [73])
        granted = Grants(sources=frozenset({65}))
        self.assertEqual(json.loads(room.pack(request).content)["examples"], [])
