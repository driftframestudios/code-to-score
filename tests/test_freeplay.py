"""A reply can use gaps in the call while the musician keeps the lead sound."""

import doctest
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from score import cloud_music, directions, freeplay


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(freeplay))
    tests.addTests(doctest.DocTestSuite(cloud_music))
    tests.addTests(doctest.DocTestSuite(directions))
    return tests


class FreePlay(unittest.IsolatedAsyncioTestCase):
    def test_a_triplet_divides_the_last_beat_evenly_and_leaves_the_next_bar_clear(self):
        step = freeplay.STEP_SAMPLES
        frames = [hit[0] for hit in freeplay.FILLS["Triplet"]]
        self.assertEqual(frames[0], 6 * step)
        self.assertEqual(set(b - a for a, b in zip(frames, frames[1:] + [8 * step])), {2 * step // 3})

    async def test_reply_can_fill_the_gaps_but_cannot_replace_the_palette(self):
        call = {"brief": "A rising answer", "palette": "Halo", "call": [0, 2, 4, 6, 7]}
        choices = {
            "harmony": "Sunrise",
            "direction": "up",
            "groove": "House",
            "reply": "Ripple",
        }
        result = SimpleNamespace(content=json.dumps(choices))
        lane = SimpleNamespace(run=AsyncMock(return_value=result))
        plan = await freeplay.propose(lane, json.dumps(call))
        prompt, schema = lane.run.call_args.args
        self.assertEqual(json.loads(prompt[-1][1])["replies"][plan["reply"]], [1, 3, 5])
        self.assertNotIn("palette", schema["properties"])
        self.assertEqual(plan, {**choices, "palette": "Halo"})

        result.content = json.dumps({**choices, "palette": "Velvet"})
        with self.assertRaises(ValueError):
            await freeplay.propose(lane, json.dumps(call))

    async def test_call_needs_a_free_step_before_sending_the_brief(self):
        lane = SimpleNamespace(run=AsyncMock())
        for taps in (list(range(8)), [True, 3], [1, 1]):
            request = {"brief": "Jazzy", "palette": "Glass", "call": taps}
            with self.assertRaises(ValueError):
                await freeplay.propose(lane, json.dumps(request))
        lane.run.assert_not_awaited()

    async def test_one_direction_keeps_section_limits_and_validates_the_reply(self):
        song = {
            "intent": "directions",
            "style": "Original",
            "bars": 8,
            "bpm": 96,
            "meter": "6/8",
            "seed": 23,
        }
        request = {
            "brief": "Change on the pickup",
            "palette": "Halo",
            "call": [0, 3, 6],
            "song": song,
        }
        plan = {
            "groove": "Trap",
            "lead": "Ember",
            "contour": "rise",
            "transition": "Air",
            "accent": "glass",
            "color": "minor",
        }
        response = SimpleNamespace(content=json.dumps(plan))
        lane = SimpleNamespace(run=AsyncMock(return_value=response))
        propose = directions.composer(freeplay.propose)
        for invalid in (dict(song, bars=True), dict(song, instrument="extra"), None):
            with self.assertRaises(ValueError):
                await propose(lane, json.dumps(dict(request, song=invalid)))
        with self.assertRaises(ValueError):
            await propose(lane, json.dumps(dict(request, call=[3, 3])))
        lane.run.assert_not_awaited()

        self.assertEqual(await propose(lane, json.dumps(request)), plan)
        lane.run.assert_awaited_once()
        prompt, schema = lane.run.call_args.args
        self.assertEqual(json.loads(prompt[-1][1]), request)
        self.assertEqual(set(schema["properties"]), plan.keys())
        response.content = json.dumps(dict(plan, transition="Unexpected"))
        with self.assertRaises(ValueError):
            await propose(lane, json.dumps(request))
