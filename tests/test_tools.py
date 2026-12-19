"""An invalid request stops before the handler. A revoked grant stops the preview."""

import doctest
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

from score import tools
from score.session_store import head, session
from score.suggestion import Request, recorded
from score.tools import Answer, GrantDenied, Grants, Tools, Transpose


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(tools))
    return suite


class ToolBoundary(unittest.IsolatedAsyncioTestCase):
    async def test_a_withdrawn_source_cannot_answer_an_earlier_search(self):
        allowed = {89, 93}
        request = Request("answer", 0, 9, "sparse")
        with session(Path(":memory:")) as db:
            tools = Tools(
                db,
                request,
                deadline=monotonic() + 5,
                grants=lambda: Grants(sources=allowed),
            )
            self.assertEqual(await tools.call("find_phrase"), (89, 93))
            allowed.remove(89)
            with self.assertRaises(GrantDenied):
                await tools.call("answer", Answer(recorded(request)))
            self.assertIsNone(tools.draft)
            self.assertEqual(head(db), 0)

    def test_grants_use_names_and_whole_bar_numbers(self):
        for invalid in ({"tracks": "plucks"}, {"operations": {1}}, {"sources": {89.0}}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                Grants(**invalid)

    async def test_an_octave_shift_stays_on_the_open_track_and_fits_the_pair(self):
        with TemporaryDirectory() as root, session(Path(root) / "session.db") as db:
            tools = Tools(db, Request("solo", 0, 9, "sparse"), deadline=monotonic() + 5)
            phrase = await tools.call("transpose", Transpose("reply", -12))
            self.assertEqual(phrase.slots[1], (61,))
            with patch("score.tools.pick") as pick:
                for move, version in (
                    (Transpose("reply", 1, track="bass"), 1),
                    (Transpose("theme", 1, copies=2), 1),
                    (Transpose("reply", 1), 0),
                ):
                    with self.assertRaises(ValueError):
                        await tools.call("transpose", move, version=version)
                pick.assert_not_called()
            self.assertEqual(await tools.call("read_selection"), (1, 4, 7))

    async def test_a_source_must_stay_eligible_until_the_preview_returns(self):
        grant = Grants(sources=frozenset({89}))

        def revoke(_):
            nonlocal grant
            grant = Grants(sources=frozenset())
            return b"discard"

        with TemporaryDirectory() as root, session(Path(root) / "session.db") as db:
            request = Request("answer", 0, 9, "sparse")
            tools = Tools(
                db, request, deadline=monotonic() + 5, grants=lambda: grant, render=revoke
            )
            self.assertEqual(await tools.call("find_phrase"), (89,))
            for reply in (
                Answer(recorded(request), "length"),
                Answer('{"source_bar":89'),
                Answer('{"source_bar":89.0}'),
                Answer('{"source_bar":89,"source_bar":89}'),
                Answer('{"source_bar":93}'),
            ):
                with self.assertRaises(ValueError):
                    await tools.call("answer", reply)
                self.assertIsNone(tools.draft)
            draft = await tools.call("answer", Answer(recorded(request)))
            self.assertEqual(draft.score[4].plucks, (1, 4))
            with self.assertRaisesRegex(ValueError, "enabled"):
                await tools.call("preview")
            self.assertEqual(head(db), 0)
