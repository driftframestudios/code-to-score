"""Compare a musician's Free Play mix with a new arrangement using the local SDK."""

import doctest
import unittest
from importlib.util import find_spec

from score import directions, mcp_mix, mix_trace
from score.freeplay import OPENINGS


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(mcp_mix))
    tests.addTests(doctest.DocTestSuite(mix_trace))
    return tests


class MixLinks(unittest.TestCase):
    def test_openings_and_muted_tracks_are_readable_without_a_provider(self):
        for preset in OPENINGS.values():
            mix = mcp_mix.parse_mix(preset["mix"])
            original = mix_trace.trace(mix)
            self.assertTrue(original["notes"] and original["kick"])
            self.assertEqual(
                mix_trace.trace(mix | {"mute": "00101"}),
                {"notes": [], "kick": [], "snare": []},
            )

    def test_invalid_or_ambiguous_music_stays_out_of_the_session(self):
        for raw in (
            "call=036&call=047",
            "call=036&%63all=047",
            "call=003",
            "call=01234567",
            "call=036&mute=10",
            "call=036&brief=private",
            "call=036&direction=sideways",
            "call=036&pulse=3-3-3",
            "call=036&fill=Surprise",
            "call=036&camera=auto",
            "https:///freeplay?call=036",
            "https://studio.example:bad/freeplay?call=036",
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError) as failed:
                mcp_mix.parse_mix(raw)
            self.assertEqual(str(failed.exception), mcp_mix.BAD_LINK)


@unittest.skipUnless(find_spec("mcp"), "Install the mcp extra for the client rehearsal.")
class MixServer(unittest.IsolatedAsyncioTestCase):
    async def test_a_comparison_preserves_the_original_and_shares_only_music(self):
        from mcp import Client

        source = (
            "https://private.example/freeplay?call=036&palette=Halo&camera=echo"
            "&display=curve&mute=10000&bassline=House&harmony=Drift&pulse=3-3-2&fill=Rush"
        )
        async with Client(mcp_mix.mix_server(source)) as client:
            current = (await client.call_tool("read_mix")).structured_content
            self.assertEqual(current["answer_slots"], [1, 5, 7])
            trial = await client.call_tool("compare_replies")
            self.assertEqual(trial.structured_content["next"], "audition")
            choices = trial.structured_content["alternatives"]
            self.assertEqual([c["answer_slots"] for c in choices], [[7], [1, 2, 4, 5, 7]])
            for choice in choices:
                self.assertEqual(choice["mix"] | {"reply": "Offbeats"}, current["mix"])
            muted = mcp_mix.describe(mcp_mix.parse_mix("call=036&mute=00001"))
            self.assertEqual(mcp_mix.reply_options(muted), [])
            plan = {key: current["mix"][key] for key in current["choices"]}
            for bad in (plan, {**plan, "call": "2"}, {"reply": "Space"}):
                result = await client.call_tool("try_arrangement", bad)
                self.assertTrue(result.is_error)
                self.assertEqual(result.structured_content["code"], "scope")
            plan["reply"] = "Space"
            trial = await client.call_tool("try_arrangement", plan)
            data = trial.structured_content
            self.assertEqual(data["answer_slots"], [7])
            self.assertEqual(data["first_change"]["field"], "reply")
            self.assertTrue(data["link"].startswith("freeplay.html?"))
            self.assertNotIn("private", str(data))
            self.assertEqual(mcp_mix.parse_mix(data["link"]), current["mix"] | plan)
            self.assertEqual(
                (await client.call_tool("read_mix")).structured_content, current
            )

    async def test_arrangement_lookup_follows_the_intent_and_leaves_the_mix_alone(self):
        from mcp import Client

        async with Client(mcp_mix.mix_server("call=036")) as client:
            before = (await client.call_tool("read_mix")).structured_content
            for tape, intent in (("slipstream", "directions"), ("loop", "transition")):
                args = {"tape": tape, "intent": intent}
                result = (
                    await client.call_tool("read_arrangement", args)
                ).structured_content
                self.assertEqual(result["style"], directions.TAPE_STYLES[tape])
                self.assertEqual(result["profiles"], directions.PROFILES)
                self.assertEqual(
                    result["choices"],
                    {k: list(v) for k, v in directions.arrangement_choices(args).items()},
                )
            for bad in (
                {"tape": "loop"},
                {"tape": "unknown", "intent": "transition"},
                {"tape": ["loop"], "intent": "transition"},
                {"tape": "loop", "intent": "drop"},
                {"tape": "loop", "intent": "directions", "brief": "extra"},
            ):
                with self.subTest(bad=bad):
                    result = await client.call_tool("read_arrangement", bad)
                    self.assertTrue(result.is_error)
                    self.assertEqual(result.structured_content["code"], "scope")
            self.assertEqual(
                (await client.call_tool("read_mix")).structured_content, before
            )

    async def test_drop_wraps_to_the_shared_key_and_preserves_the_mix(self):
        from mcp import Client

        source = "call=036&harmony=Veil&tonic=C&mode=Dorian"
        async with Client(mcp_mix.mix_server(source)) as client:
            before = (await client.call_tool("read_mix")).structured_content
            turn = await client.call_tool("read_drop", {"bar": 8, "approach": 59})
            self.assertEqual(
                turn.structured_content["following"],
                {"bar": 1, "name": "Cm7", "root": 36, "notes": [58, 60, 63, 67]},
            )
            self.assertEqual(turn.structured_content["landing"]["pitch"], 58)
            for bad in (
                {"bar": True},
                {"bar": 9},
                {"bar": 1, "approach": 128},
                {"bar": 1, "approach": None},
                {"bar": 1, "tonic": "D"},
            ):
                with self.subTest(bad=bad):
                    failed = await client.call_tool("read_drop", bad)
                    self.assertTrue(failed.is_error)
                    self.assertEqual(failed.structured_content["code"], "scope")
            first = (await client.call_tool("read_drop", {"bar": 1})).structured_content
            self.assertEqual(first["current"], turn.structured_content["following"])
            self.assertNotIn("landing", first)
            self.assertEqual(
                (await client.call_tool("read_mix")).structured_content, before
            )

    async def test_one_gap_makes_the_other_reply_rhythms_sound_identical(self):
        from mcp import Client

        async with Client(mcp_mix.mix_server("call=0123456")) as client:
            trial = (await client.call_tool("compare_replies")).structured_content
            self.assertEqual(trial["alternatives"], [])
            self.assertEqual(trial["next"], "ask_musician")
            plan = {
                "harmony": "Turnaround",
                "direction": "bounce",
                "groove": "Two-step",
                "reply": "Space",
            }
            self.assertTrue((await client.call_tool("try_arrangement", plan)).is_error)
