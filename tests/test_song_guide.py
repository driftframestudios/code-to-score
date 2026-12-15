"""Check the file musicians download against the studio catalog and schema."""

import json
import unittest
from importlib.util import find_spec

from score import directions, reading, second_wind_score


class SongGuide(unittest.TestCase):
    def test_choices_match_the_player(self):
        schema = json.loads(reading.approved(reading.SONG_SCHEMA))
        tapes = second_wind_score.catalog()
        self.assertEqual(schema["properties"]["tape"]["enum"], [t["key"] for t in tapes])
        fields = schema["$defs"]["change"]["properties"]
        for key, values in directions.CHOICES.items():
            allowed = fields[key]
            if "$ref" in allowed:
                allowed = schema["$defs"][key]
            extra = ["Straight"] if key == "transition" else []
            self.assertEqual(allowed["enum"], extra + list(values))

    @unittest.skipUnless(find_spec("jsonschema"), "Install the MCP extra for JSON Schema")
    def test_example_and_tape_limits(self):
        from jsonschema import Draft202012Validator

        schema = json.loads(reading.approved(reading.SONG_SCHEMA))
        Draft202012Validator.check_schema(schema)
        check = Draft202012Validator(schema)
        song = json.loads(reading.approved(reading.SONG_EXAMPLE))
        check.validate(song)
        for tape in second_wind_score.catalog():
            bpm = max(50, (tape["bpm"] + 1) // 2)
            version = dict(song, tape=tape["key"], bpm=bpm)
            check.validate(version)
            self.assertFalse(check.is_valid(dict(version, bpm=bpm - 1)))
            version["clips"]["0"]["section"] = len(tape["sections"])
            self.assertFalse(check.is_valid(version))
            version["clips"]["0"]["section"] = 0
