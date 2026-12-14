"""Run with the optional LangChain packages. The provider stays offline."""

import unittest
from importlib.util import find_spec
from types import SimpleNamespace


@unittest.skipUnless(find_spec("langchain_ollama"), "Run with the local reply dependencies")
class ReplyReview(unittest.TestCase):
    def test_a_valid_bar_from_another_brief_cannot_enter_the_preview(self):
        from answer import Phrases, Reply, suggest, validate

        sparse = suggest("sparse", local=False)
        self.assertEqual(sparse["slots"], (1, 4))
        self.assertEqual(sparse["origin"], "Example")
        unrelated = Reply(source_bar=65, level_db=-3, attack_ms=10)
        with self.assertRaisesRegex(ValueError, "current selection"):
            validate("sparse", Phrases().invoke("sparse"), unrelated)

    def test_require_the_complete_original_result(self):
        from answer import read_reply

        text = '{"source_bar":89,"level_db":-2,"attack_ms":8}'

        def receive(content, reason="stop"):
            msg = SimpleNamespace(
                content=content, response_metadata={"done_reason": reason}
            )
            return read_reply({"raw": msg})

        self.assertEqual(receive(text).source_bar, 89)
        with self.assertRaises(ValueError):
            receive(text, "length")
        for malformed in (
            text[:-1],
            text.replace("89", "89.0"),
            text.replace("89", '89,"source_bar":93'),
        ):
            with self.assertRaises(ValueError):
                receive(malformed)
