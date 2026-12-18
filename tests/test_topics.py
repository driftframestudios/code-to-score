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
    def test_each_instrument_has_an_intro_and_an_application(self):
        templates = {
            "one-note-early": "lesson",
            "one-space-left": "queue",
            "window-seat": "studio",
        }
        instruments = {templates.get(room, room) for room in ROOMS if room != "freeplay"}
        self.assertEqual(instruments, TOPICS.keys())
        for room, (_, card) in ROOMS.items():
            if room != "freeplay":
                self.assertEqual(card, TOPICS[templates.get(room, room)].card)
        for name in (*sorted(instruments), "home", "tour", "freeplay"):
            with self.subTest(name=name):
                page = export.page(name, {}).decode()
                if name in instruments:
                    topic = TOPICS[name]
                    main = page.split("<main>", 1)[1].split("</main>", 1)[0].rstrip()
                    self.assertEqual(main.count('<footer class="cs-topic">'), 1)
                    self.assertEqual(main.count(escape(topic.intro)), 1)
                    self.assertIn(f"Computer science</span> {escape(topic.concept)}</h2>", main)
                    self.assertIn('<h3 id="at-work">Where this comes up</h3>', main)
                    self.assertIn(escape(topic.application), main)
                    label, url = topic.reference
                    self.assertTrue(main.endswith(f'<a href="{escape(url)}">{escape(label)}</a></footer>'))
                else:
                    self.assertNotIn("cs-topic", page)
                    self.assertNotIn('class="instrument-intro"', page)
