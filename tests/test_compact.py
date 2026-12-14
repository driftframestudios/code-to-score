"""Protect the stereo image and the boundary between published and local files."""

import base64
import doctest
import json
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

from score import compact, reading


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(compact))
    return suite


class PortableStudio(unittest.TestCase):
    def test_the_tour_and_mono_instruments_keep_different_channel_histories(self):
        clip = "AQAJAAIACAA="
        take = {"audio": clip}
        rooms = {
            "tour": {"scenes": [{"takes": [take]}]},
            "keys": {"bank": {"lead": clip}},
            "pluck": {"bank": {"reply": clip}},
        }
        groups = compact.group(rooms)
        self.assertEqual(rooms["keys"]["bank"]["lead"], rooms["pluck"]["bank"]["reply"])
        self.assertNotEqual(take["audio"], rooms["keys"]["bank"]["lead"])
        for readers, expected in (
            (("keys", "pluck"), [1, 8, 249, 6, 0, 0, 255, 0]),
            (("tour",), [1, 9, 1, 255, 0, 0, 0, 255]),
        ):
            script = compact.bundle(groups[readers])
            _, body = json.loads(script.split(b"'")[1])
            self.assertEqual(zlib.decompress(base64.b64decode(body)), bytes(expected))

    def test_a_draft_beside_a_guide_stays_in_the_checkout(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            site = root / "site"
            for name in (
                "score/web/developer.html",
                "score/reference/LICENSE",
                "LICENSE",
                "planning/ai-systems-service-blueprint.html",
                "score/draft.md",
                "score/guide.md",
            ):
                source = root / name
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text(name, encoding="utf8")
            with (
                patch.object(reading, "ROOT", root),
                patch.object(reading, "READINGS", {"score": ["guide"]}),
            ):
                reading.guides(site)
            self.assertIn("score/guide.md", (site / "score/guide.md.html").read_text())
            for output in site.rglob("*"):
                if output.is_file():
                    self.assertNotIn(b"score/draft.md", output.read_bytes())
