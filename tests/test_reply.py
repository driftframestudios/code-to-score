"""Run with the optional LangChain packages. The provider stays offline."""

import asyncio
import doctest
import sqlite3
import unittest
from importlib.util import find_spec
from types import SimpleNamespace
from unittest.mock import patch

from score.inference.protocol import ReplyError

LOCAL = find_spec("langchain_ollama")


def load_tests(loader, suite, pattern):
    if LOCAL:
        import answer

        suite.addTests(doctest.DocTestSuite(answer))
    return suite


@unittest.skipUnless(LOCAL, "Run with the local reply dependencies")
class ReplyReview(unittest.TestCase):
    def test_a_valid_bar_from_another_brief_cannot_enter_the_preview(self):
        from answer import Phrases, Reply, suggest, validate

        sparse = suggest("sparse", local=False)
        self.assertEqual(sparse["slots"], (1, 4))
        self.assertEqual(sparse["origin"], "Example")
        unrelated = Reply(source_bar=65, level_db=-3, attack_ms=10)
        with self.assertRaisesRegex(ReplyError, "current selection") as rejected:
            validate("sparse", Phrases().invoke("sparse"), unrelated)
        self.assertEqual(rejected.exception.reason, "source")
        with self.assertRaises(ReplyError) as changed:
            validate("sparse", Phrases().invoke("together"), unrelated)
        self.assertEqual(changed.exception.code, "stale")

    def test_require_the_complete_original_result(self):
        from answer import read_reply

        text = '{"source_bar":89,"level_db":-2,"attack_ms":8}'

        def receive(content, reason="stop"):
            msg = SimpleNamespace(
                content=content, response_metadata={"done_reason": reason}
            )
            return read_reply({"raw": msg})

        self.assertEqual(receive(text).source_bar, 89)
        for content, finish, reason in (
            (text, "length", "incomplete"),
            (text[:-1], "stop", "malformed"),
            (text.replace("89", "89.0"), "stop", "bar"),
            (text.replace("89", '89,"source_bar":93'), "stop", "duplicate"),
            (text.replace("-2", '"private"'), "stop", "sound"),
            ("é" * 513, "stop", "too_large"),
        ):
            with self.subTest(reason=reason):
                with self.assertRaises(ReplyError) as caught:
                    receive(content, finish)
                error = caught.exception
                self.assertEqual((error.code, error.reason), ("reply", reason))
                self.assertNotIn("private", str(error))


@unittest.skipUnless(LOCAL, "Run with the local reply dependencies")
class PhraseSession(unittest.IsolatedAsyncioTestCase):
    async def test_batch_shares_one_ranking_and_refreshes_a_changed_catalog(self):
        import answer

        answer._ranked_phrases.cache_clear()
        self.addCleanup(answer._ranked_phrases.cache_clear)
        with patch("answer.sqlite3.connect", wraps=sqlite3.connect) as connect:
            results = await answer.Phrases().abatch(["push", "sparse", "together"])
            self.assertEqual(
                [[d.metadata["bar"] for d in docs] for docs in results],
                [[57, 49], [89, 93], [65, 73]],
            )
            results[0][0].metadata["bar"] = 89
            self.assertEqual(answer.Phrases().invoke("push")[0].metadata["bar"], 57)
            self.assertEqual(connect.call_count, 1)
            with patch.dict(answer.SOURCES):
                del answer.SOURCES[57]
                (remaining,) = await answer.Phrases().ainvoke("push")
                self.assertEqual(remaining.metadata["bar"], 49)

    async def test_retagged_bar_leaves_the_search_and_a_pending_reply(self):
        import answer

        phrases = answer.Phrases()
        matches = await phrases.ainvoke("push")
        choice = answer.Reply(source_bar=57, level_db=-2, attack_ms=8)
        self.assertEqual(answer.validate("push", matches, choice)["source"], 57)

        with patch.dict(answer.SOURCES, {57: "late two-step pickup"}):
            (remaining,) = await phrases.ainvoke("push")
            self.assertEqual(remaining.metadata["bar"], 49)
            with self.assertRaises(ReplyError) as refused:
                answer.validate("push", matches, choice)
            self.assertEqual(refused.exception.code, "stale")

    async def test_local_prompt_and_identity_run_on_the_callers_loop(self):
        import answer
        from score.inference.models import Model

        loop = asyncio.get_running_loop()

        async def run(lane, prompt=None, schema=None, *, seconds=45):
            self.assertIs(asyncio.get_running_loop(), loop)
            if prompt is None:
                self.assertEqual(seconds, 5)
                return lane.model.digest
            self.assertEqual(schema["properties"]["source_bar"]["enum"], [89, 93])
            return SimpleNamespace(
                content='{"source_bar":89,"level_db":-2,"attack_ms":8}',
                response_metadata={"done_reason": "stop"},
            )

        with (
            patch("answer.configured", return_value=Model()),
            patch.object(answer.Lane, "run", run),
        ):
            self.assertEqual(await answer.aidentity(), Model().digest)
            reply = await answer.asuggest("sparse", local=True)
            self.assertEqual((reply["origin"], reply["slots"]), ("Local model", (1, 4)))
            with self.assertRaisesRegex(RuntimeError, "await asuggest"):
                answer.suggest("sparse", local=True)
