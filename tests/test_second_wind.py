import doctest
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from score import deadline_parts, second_wind, second_wind_score
from tools.bumpers import cues
from tools.scores import chart


def load_tests(loader, tests, pattern):
    for module in (second_wind_score, cues, chart, deadline_parts):
        tests.addTests(doctest.DocTestSuite(module))
    return tests


class LeadComparison(unittest.TestCase):
    def test_an_edit_changes_only_the_edited_tapes_url(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        bars = {"low-orbit": 8, "lead-sounds": 2}

        def export():
            with (
                patch.object(
                    second_wind, "catalog", return_value=[{"key": k} for k in bars]
                ),
                patch.object(
                    second_wind, "render", lambda t: ({"bars": bars[t["key"]]}, [])
                ),
            ):
                return {t["key"]: t["bankUrl"] for t in second_wind.publish(folder)}

        original = export()
        bars["lead-sounds"] = 12
        revised = export()
        self.assertEqual(original["low-orbit"], revised["low-orbit"])
        self.assertNotEqual(original["lead-sounds"], revised["lead-sounds"])
        bank = folder / "wind-lead-sounds.js"
        digest = hashlib.sha256(bank.read_bytes()).hexdigest()[:24]
        self.assertEqual(revised["lead-sounds"], f"{bank.name}?v={digest}")

    def test_switching_leads_preserves_the_phrase_over_three_separate_parts(self):
        loop = next(t for t in second_wind.catalog() if t["key"] == "lead-sounds")
        bank, peaks = second_wind.render(loop)
        leads = bank["leads"]
        silk, chords, bass, kit = bank["rows"]
        self.assertEqual(silk, leads["silk"])
        self.assertEqual({row[0][4] for row in (silk, chords, bass)}, {60, 48, 36})
        # Every generated attack must play the pitch shown on its track.
        for track in (chords, bass):
            for _, voice, _, _, note, _ in track:
                self.assertEqual(bank["voices"][voice][4][1], note)
        self.assertEqual(kit[0][0], 0)
        # Bar 12 leaves the lead exposed on beat three, then rolls into the return.
        frames = bank["bar"] * bank["rate"]

        def attacks(track):
            return [round(24 * (hit[0] / frames - 11)) for hit in track if hit[5] == 11]

        self.assertEqual(
            (attacks(silk), attacks(kit)), ([0, 12, 21], [0, 18, 19, 20, 21, 22, 23])
        )
        self.assertTrue(all(max(track) > 0 for track in peaks))
        self.assertEqual(len({row[0][1] for row in leads.values()}), 4)
        for name in ("acid", "hollow", "ember"):
            with self.subTest(lead=name):
                self.assertEqual(
                    [(hit[0], hit[4]) for hit in leads[name]],
                    [(hit[0], hit[4]) for hit in silk],
                )


class FilmArrangement(unittest.TestCase):
    def test_cirrus_keeps_the_two_answers_separate_from_the_band_and_lands_on_a_pickup(
        self,
    ):
        tape = next(t for t in second_wind.catalog() if t["key"] == "cirrus")
        bank, _ = second_wind.render(tape)
        rate = bank["rate"]
        hook, _, bass, _, reply = bank["rows"]
        original = [
            (round((2 * bar + offset) * rate), pitch)
            for bar, cell in enumerate(chart.cells("cirrus"))
            for offset, pitch, _ in cell.reply
        ]
        self.assertEqual([(event[0], event[4]) for event in reply], original)
        # A short unison pickup closes the new ending after the film would have faded.
        pickup = round((64 - 1 / 3) * rate)
        self.assertEqual((hook[-1][0], bass[-1][0], bank["kicks"][-1]), (pickup,) * 3)
        self.assertEqual(hook[-1][4] - bass[-1][4], 36)


class Counterlight(unittest.TestCase):
    def test_piano_hand_off_to_drums_and_double_time_return(self):
        tape = next(t for t in second_wind.catalog() if t["key"] == "counterlight")
        bank, _ = second_wind.render(tape)
        melody, backing, bass, kit = bank["rows"]
        self.assertEqual(len(tape["chords"]), 72)
        pickup = tape["sections"][7]
        self.assertEqual((pickup["name"], pickup["bar"]), ("Pickup", 68))
        self.assertEqual(bank["fx"]["arrival"], 32)
        bar = round(bank["rate"] * bank["bar"])

        def notes(track, index):
            return [(e[0] - index * bar, e[4]) for e in track if e[5] == index]

        first = notes(melody, 0)
        self.assertEqual([p for _, p in first], [67, 70, 74, 70, 75, 74, 70, 74])
        self.assertEqual([t for t, _ in first], list(range(0, bar, bar // 8)))
        for i in range(20, 24):
            self.assertTrue(notes(kit, i))
            for part in (melody, backing, bass):
                self.assertFalse(notes(part, i))
        for i in range(24, 31):
            self.assertFalse(notes(kit, i))
            self.assertFalse(notes(bass, i))
        figure = [(t, p) for t, p in notes(backing, 32) if t % (bar // 16) == 0]
        # The pad and first pluck strike together.
        self.assertEqual(figure[1:9], [(t // 2, p - 12) for t, p in first])
        # The second breakdown leaves the last beat to four rising plucks.
        lift = [(t, p) for t, p in notes(backing, 43) if t >= 3 * bar // 4]
        self.assertEqual(
            lift, list(zip(range(3 * bar // 4, bar, bar // 16), [67, 74, 77, 83]))
        )
        self.assertTrue(all(t < 3 * bar // 4 for t, _ in notes(kit, 43)))

        # The broken kick becomes a four-on-the-floor pattern for eight bars.
        dance = [frame for frame in bank["kicks"] if 56 * bar <= frame < 64 * bar]
        self.assertEqual(dance, list(range(56 * bar, 64 * bar, bar // 4)))
        for index in range(56, 64):
            self.assertEqual(
                [t for t, _ in notes(melody, index)], list(range(0, bar, bar // 16))
            )
        self.assertEqual(notes(melody, 64), first)
        self.assertEqual([t for t, _ in notes(melody, 67)], [0, 3 * bar // 8, 3 * bar // 4])
        self.assertEqual(notes(melody, 71)[-1], (3 * bar // 4, 71))
