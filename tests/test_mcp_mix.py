"""Compare a musician's Free Play mix with a new arrangement using the local SDK."""

import doctest
import unittest
from importlib.util import find_spec

from score import directions, mcp_mix, mix_trace
from score.freeplay import ARP_SHAPES, OPENINGS


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(mcp_mix))
    tests.addTests(doctest.DocTestSuite(mix_trace))
    return tests


class MixLinks(unittest.TestCase):
    def test_preview_keeps_the_answer_muted_and_the_next_lookup_unchanged(self):
        original = mcp_mix.describe(mcp_mix.parse_mix("call=036&mute=00001"))
        trial = mcp_mix.read_mix(original, {"arp": "Cascade"})
        self.assertEqual(trial["written"]["arp"], [])
        self.assertEqual(trial["mix"], original["mix"] | {"arp": "16-321x2101"})
        self.assertNotIn("arp", mcp_mix.read_mix(original, {})["mix"])
        self.assertNotIn("chords", mcp_mix.read_mix(original, {}))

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
            "call=036&arp=",
            "call=036&arp=4-01213212",
            "call=036&arp=8-0121321",
            "call=036&arp=8-012132123",
            "call=036&arp=8-01213214",
            "call=036&arp=16-xxxxxxxx",
            "call=036&arp=16-01213212&%61rp=8-01213212",
            "https:///freeplay?call=036",
            "https://studio.example:bad/freeplay?call=036",
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError) as failed:
                mcp_mix.parse_mix(raw)
            self.assertEqual(str(failed.exception), mcp_mix.BAD_LINK)

    def test_finish_uses_the_shared_voicing_and_copies_the_directions(self):
        mix = mcp_mix.parse_mix("call=036")
        self.assertNotIn("arp", mix_trace.trace(mix))
        for length in (2, 4):
            args = {"bar": 8, "bars": length}
            plain = mcp_mix.read_drop(mix, args)
            self.assertNotIn("finish", plain)
            self.assertIn("Roll", plain["effects"])
            muted = mcp_mix.parse_mix("call=036&mute=00100")
            quiet = mcp_mix.read_drop(muted, args)
            self.assertEqual(set(quiet["effects"]), {"Air", "Echo", "Rewind"})
            self.assertEqual(quiet["current"], plain["current"])
            self.assertIsNot(plain["directions"], directions.TURN_ROLES[length])
            plain["directions"].clear()
            move = mcp_mix.read_drop(mix, args | {"finish": True})
            self.assertEqual(len(move["directions"]), 4)
            self.assertEqual(move["finish"]["arp"], "16-01213212")
            notes = move["finish"]["notes"]
            self.assertEqual([n["index"] for n in notes], [3, 2, 1, 2])
            self.assertEqual([n["step"] for n in notes], [12, 13, 14, 15])
            self.assertEqual([n["ms"] for n in notes], [1500, 1625, 1750, 1875])
            self.assertTrue(all(n["bar"] == length - 1 for n in notes))

    def test_last_beat_can_be_silent_without_silencing_the_whole_pattern(self):
        args = {"bar": 8, "bars": 4, "finish": True}
        for arp in ("16-0123xxxx", "8-012321xx"):
            mix = mcp_mix.parse_mix("call=036&arp=" + arp)
            self.assertTrue(mix_trace.trace(mix)["arp"])
            turn = mcp_mix.read_drop(mix, args)
            self.assertEqual(turn["finish"], {"arp": arp, "notes": []})
        muted = mcp_mix.parse_mix("call=036&arp=16-01213212&mute=00001")
        self.assertEqual(mix_trace.trace(muted)["arp"], [])
        self.assertEqual(mcp_mix.read_drop(muted, args)["finish"]["notes"], [])

    def test_sixteenths_cycle_twice_per_bar_and_resolve_before_a_rest(self):
        mix = mcp_mix.parse_mix("call=036&arp=16-0xxx03xx")
        notes = mix_trace.trace(mix)["arp"]
        self.assertEqual([n["step"] for n in notes], [0, 4, 5, 8, 12, 13] * 2)
        turn = mcp_mix.read_drop(mix, {"bar": 8, "bars": 4, "finish": True})
        self.assertEqual(
            turn["finish"]["notes"],
            [
                {"bar": 3, "step": 12, "ms": 1500, "index": 0, "pitch": 66},
                {"bar": 3, "step": 13, "ms": 1625, "index": 3, "pitch": 78},
            ],
        )
        self.assertEqual(turn["current"]["notes"][3], 77)
        self.assertNotIn("landing", turn)


@unittest.skipUnless(find_spec("mcp"), "Install the mcp extra for the client rehearsal.")
class MixServer(unittest.IsolatedAsyncioTestCase):
    async def test_read_mix_previews_one_shape_or_pattern_without_replacing_the_mix(self):
        from mcp import Client

        query = "call=036&arp=8-0121323x&tonic=C&mode=Dorian&harmony=Veil"
        async with Client(mcp_mix.mix_server(query)) as client:
            tool = next(
                t for t in (await client.list_tools()).tools if t.name == "read_mix"
            )
            self.assertTrue(tool.annotations.read_only_hint)
            self.assertFalse(tool.annotations.open_world_hint)
            schema = tool.input_schema["properties"]["arp"]
            self.assertEqual(schema["anyOf"][0]["enum"], list(ARP_SHAPES))
            before = (await client.call_tool("read_mix")).structured_content
            for name, pattern in (*ARP_SHAPES.items(), ("8-x1xxxxxx", "8-x1xxxxxx")):
                preview = await client.call_tool("read_mix", {"arp": name})
                data = preview.structured_content
                self.assertEqual(data["original_link"], before["link"])
                self.assertEqual(data["mix"], before["mix"] | {"arp": pattern})
                self.assertEqual(mcp_mix.parse_mix(data["link"]), data["mix"])
                self.assertEqual(data["chords"][0]["name"], "Cm7")
                self.assertEqual(data["written"]["notes"], before["written"]["notes"])
                self.assertTrue(data["written"]["arp"])
                if name == "8-x1xxxxxx":
                    self.assertEqual([n["ms"] for n in data["written"]["arp"]], [250, 250])
                for note in data["written"]["arp"]:
                    chord = data["chords"][note["bar"] - 1]
                    self.assertEqual(note["pitch"], chord["notes"][note["index"]])
                    self.assertEqual(note["ms"], note["step"] * 125)
            for bad in (
                {"arp": "Rise"},
                {"arp": "8-xxxxxxxx"},
                {"arp": "16-00123456"},
                {"arp": ["Tour"]},
                {"arp": None},
                {"arp": "Tour", "mute": "00000"},
                {"call": "047"},
            ):
                with self.subTest(bad=bad):
                    result = await client.call_tool("read_mix", bad)
                    self.assertTrue(result.is_error)
                    self.assertEqual(result.structured_content["code"], "scope")
            self.assertEqual(
                (await client.call_tool("read_mix")).structured_content, before
            )
            drop = await client.call_tool(
                "read_drop", {"bar": 1, "bars": 2, "finish": True}
            )
            self.assertEqual(drop.structured_content["finish"]["arp"], "8-0121323x")

    async def test_arp_is_preserved_and_only_the_finishing_note_resolves(self):
        from mcp import Client

        async with Client(mcp_mix.mix_server("call=036&arp=8-0121323x")) as client:
            before = (await client.call_tool("read_mix")).structured_content
            notes = before["written"]["arp"]
            self.assertEqual(len(notes), 14)
            self.assertEqual([notes[i]["pitch"] for i in (6, 13)], [75, 73])
            trial = (await client.call_tool("compare_replies")).structured_content
            for proposal in trial["alternatives"]:
                self.assertEqual(mcp_mix.parse_mix(proposal["link"])["arp"], "8-0121323x")
                self.assertEqual(proposal["written"]["arp"], notes)
            args = {"bar": 8, "bars": 2, "finish": True, "approach": 69}
            turn = (await client.call_tool("read_drop", args)).structured_content
            self.assertEqual(turn["landing"]["pitch"], 68)
            self.assertEqual(
                turn["finish"]["landing"], {"approach": 75, "pitch": 73, "semitones": -2}
            )
            self.assertEqual(
                turn["finish"]["notes"],
                [{"bar": 1, "step": 12, "ms": 1500, "index": 3, "pitch": 73}],
            )
            self.assertEqual(
                (await client.call_tool("read_mix")).structured_content, before
            )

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
            move = await client.call_tool(
                "read_drop", {"bar": 8, "bars": 4, "approach": 59}
            )
            result = move.structured_content
            self.assertEqual([chord["bar"] for chord in result["passage"]], [8, 1, 2, 3])
            self.assertEqual(result["current"], result["passage"][-1])
            self.assertEqual(result["following"]["bar"], 4)
            self.assertEqual(result["directions"], directions.TURN_ROUTES)
            for bad in (
                {"bar": 1, "bars": True},
                {"bar": 1, "bars": 3},
                {"bar": 1, "finish": True},
                {"bar": 1, "bars": 2, "finish": 1},
                {"bar": 1, "bars": 4, "finish": "true"},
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
