"""Check instrument labels in the HTML before playback starts."""

import doctest
import unittest
from html import escape

from score import export
from score.home import ROOMS
from score.topics import TOPICS


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(export))
    return suite


class InstrumentTopics(unittest.TestCase):
    def test_each_instrument_has_one_closing_note(self):
        templates = {
            "one-note-early": "lesson",
            "one-space-left": "queue",
            "window-seat": "studio",
        }
        instruments = {templates.get(room, room) for room in ROOMS if room != "freeplay"}
        self.assertEqual(instruments, TOPICS.keys())
        for name in (*sorted(instruments), "home", "tour", "freeplay"):
            with self.subTest(name=name):
                page = export.page(name, {}).decode()
                if name in instruments:
                    topic, example = TOPICS[name]
                    main = page.split("<main>", 1)[1].split("</main>", 1)[0].rstrip()
                    self.assertEqual(main.count('<footer class="cs-topic">'), 1)
                    self.assertIn(f"Computer science</span> {escape(topic)}</h2>", main)
                    self.assertTrue(main.endswith(f"<p>{escape(example)}</p></footer>"))
                else:
                    self.assertNotIn("cs-topic", page)
