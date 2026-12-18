"""A reply can use gaps in the call while the musician keeps the lead sound."""

import doctest
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from score import cloud_music, directions, drop_context, freeplay


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(freeplay))
    tests.addTests(doctest.DocTestSuite(cloud_music))
    tests.addTests(doctest.DocTestSuite(directions))
    tests.addTests(doctest.DocTestSuite(drop_context))
    return tests


class FreePlay(unittest.IsolatedAsyncioTestCase):
    def test_a_triplet_divides_the_last_beat_evenly_and_leaves_the_next_bar_clear(self):
        step = freeplay.STEP_SAMPLES
        frames = [hit[0] for hit in freeplay.FILLS["Triplet"]]
        self.assertEqual(frames[0], 6 * step)
        self.assertEqual(
            {b - a for a, b in zip(frames, frames[1:] + [8 * step])}, {2 * step // 3}
        )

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

    async def test_arrangement_keeps_the_named_groove_and_asks_for_the_other_parts(self):
        song = {
            "intent": "transition",
            "tape": "slipstream",
            "style": "Original",
            "bars": 4,
            "bpm": 120,
            "meter": "4/4",
            "seed": 4055,
        }
        request = {
            "brief": "Use Drift phonk. Bell lead.",
            "palette": "Velvet",
            "call": [0, 3],
            "song": song,
        }
        plan = {k: v[0] for k, v in directions.FIGURE.items() if k != "groove"}
        answer = SimpleNamespace(content=json.dumps(plan))
        lane = SimpleNamespace(run=AsyncMock(return_value=answer))
        propose = directions.composer(freeplay.propose)
        self.assertEqual(
            await propose(lane, json.dumps(request)), dict(plan, groove="Drift phonk")
        )
        self.assertEqual(
            lane.run.call_args.kwargs["temperature"], directions.DROP_TEMPERATURE
        )
        answer.content = json.dumps(dict(plan, groove="Cloud rap"))
        with self.assertRaises(ValueError):
            await propose(lane, json.dumps(request))
        request["brief"] = "Blend Drift phonk and Cloud rap."
        self.assertEqual((await propose(lane, json.dumps(request)))["groove"], "Cloud rap")

    async def test_drop_follows_the_call_and_excludes_muted_drums(self):
        song = {
            "intent": "drop",
            "style": "Half-time",
            "bars": 8,
            "meter": "4/4",
            "bpm": 120,
            "seed": 42,
            "tonic": "F",
            "mode": "Original",
            "harmony": "Sunrise",
            "direction": "up",
            "reply": "Offbeats",
            "drums": False,
        }
        plan = {
            "transition": "Echo",
            "lead": "Silk",
            "accent": "glass",
            "articulation": "Slide",
            "rhythm": "Triplet",
            "a": "1",
            "b": "5",
            "c": "2",
            "d": "8",
        }
        response = SimpleNamespace(content=json.dumps(plan))
        lane = SimpleNamespace(run=AsyncMock(return_value=response))
        route = directions.composer(freeplay.propose)

        async def play(**changes):
            request = {
                "brief": "A glassy slide",
                "call": [0, 3, 6],
                "palette": "Halo",
                "song": song | changes,
            }
            return await route(lane, json.dumps(request))

        for invalid in ({"drums": 1}, {"harmony": "Other"}, {"temperature": 1}):
            with self.assertRaises(ValueError):
                await play(**invalid)
        lane.run.assert_not_awaited()
        self.assertEqual(await play(), plan)
        lane.run.assert_awaited_once()
        prompt, schema = lane.run.call_args.args
        evidence = json.loads(prompt[-1][1])
        self.assertEqual(evidence["bars"][1], [36, 64, 67, 70, 72])
        self.assertEqual(evidence["replySteps"], [1, 5, 7])
        self.assertNotIn("Roll", schema["properties"]["transition"]["enum"])
        self.assertIn(directions.EFFECTS["Echo"], prompt[0][1])
        self.assertNotIn(directions.EFFECTS["Roll"], prompt[0][1])
        self.assertGreater(lane.run.call_args.kwargs["temperature"], 0)
        turn = {
            "version": 1, "bars": 4, "sound": "Double tide", "route": "Auto",
            "pulse": "3-3-2", "fill": "Triplet", "suggested": "Low tide",
            "bass": True, "callOn": True, "silence": False,
        }
        lane.run.reset_mock()
        for bad in ({"bars": True}, {"bars": 1}, {"route": "Other"}, {"bass": 1}):
            with self.assertRaises(ValueError):
                await play(turn=turn | bad)
        for arp in (
            None, 8, ["8-01213212"], "4-01213212", "16-xxxxxxx", "8-xxxxxxxx",
            "8-012132124", "16-xxxxxxx4", "8-01213212\n", "8-0121321X",
        ):
            with self.subTest(arp=arp), self.assertRaises(ValueError):
                await play(turn=turn | {"arp": arp})
        with self.assertRaises(ValueError):
            await play(turn=turn | {"bars": 1, "route": "Fill", "arp": "8-01213212"})
        lane.run.assert_not_awaited()
        response.content = json.dumps(plan | {"route": "Split time"})
        self.assertEqual((await play(turn=turn))["route"], "Split time")
        lane.run.assert_awaited_once()
        with self.assertRaises(ValueError):
            await play(turn=turn | {"route": "Low tide"})
        response.content = json.dumps(plan)
        self.assertEqual(await play(turn=turn | {"bars": 1, "route": "Fill"}), plan)
        self.assertNotIn(directions.ARP_GUIDE, lane.run.call_args.args[0][0][1])
        for selected in (
            turn | {"bars": 2, "arp": "8-xxxxxxx0", "route": "Low tide"},
            turn | {"arp": "16-01213212", "silence": True},
        ):
            offered = plan | ({"route": "Split time"} if selected["route"] == "Auto" else {})
            response.content = json.dumps(offered)
            lane.run.reset_mock()
            self.assertEqual(await play(turn=selected), offered)
            lane.run.assert_awaited_once()
            prompt, schema = lane.run.call_args.args
            self.assertIn(directions.ARP_GUIDE, prompt[0][1])
            self.assertEqual(json.loads(prompt[-1][1])["song"]["turn"], selected)
            self.assertEqual(schema["properties"].keys(), offered.keys())
            response.content = json.dumps(offered | {"arp": "8-00000000"})
            with self.assertRaises(ValueError):
                await play(turn=selected)
        for invalid in ({"transition": "Roll"}, {"c": "9"}, {"a": 1}, {"tempo": 60}):
            response.content = json.dumps(plan | invalid)
            with self.assertRaises(ValueError):
                await play()
