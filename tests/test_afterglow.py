"""Listen for one displaced lead while keeping the other instruments on the clock."""

import doctest
import unittest

import numpy as np

from score import afterglow, afterglow_songs
from score.afterglow import RATE, arrange, render, voice
from score.afterglow_cues import ARPEGGIO, MELODIES


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(afterglow))
    suite.addTests(doctest.DocTestSuite(afterglow_songs))
    return suite


class Afterglow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse only the written score. Each edited take has its own samples.
        cls.written = arrange()
        for sample in cls.written.samples:
            sample.setflags(write=False)
        cls.addClassCleanup(delattr, cls, "written")

    def test_each_song_has_its_own_opening_and_timed_parts(self):
        score = self.written
        player = score.player()
        self.assertEqual(
            tuple(player["edits"]),
            ("Encore", "Black Ice", "Rain Room", "Folded Light", "Night Signal"),
        )
        for title, order in player["edits"].items():
            with self.subTest(title=title):
                bars = [player["bars"][i] for i in order]
                self.assertTrue(all(hit[0] >= 0 for hit in bars[0]["hits"]))
                self.assertTrue(bars[-1]["fade"])
                self.assertEqual(
                    {hit[-1] for b in bars for hit in b["hits"]}, set(player["parts"])
                )
        rain = player["edits"]["Rain Room"]

        def direct(bar, part):
            return min(
                i for i, *_, track in score.hits[rain[bar]] if track == part and i >= 0
            )

        self.assertEqual([direct(b, "Pluck") for b in (11, 12)], [RATE // 4, 0])
        self.assertEqual([direct(b, "Guitar") for b in (11, 12)], [0, 0])

    def test_drum_trade_gives_way_to_four_kicks_and_an_octave_answer(self):
        score = self.written
        order = afterglow.bars("Night Signal")
        self.assertEqual(
            {part for t, *_, part in score.hits[order[9]] if t >= 0}, {"Kit", "Hats"}
        )
        quarter = 22_500
        refrain = score.hits[order[16]]
        self.assertEqual(
            [t for t, *_, part in refrain if part == "Kit" and t >= 0][:4],
            [quarter * i for i in range(4)],
        )
        pitches = {index: note.pitch for note, (index, _) in score.pitched.items()}
        reply = [
            pitches[k]
            for t, k, *_, part in refrain
            if part == "Guitar" and t >= 13 * quarter // 4
        ]
        self.assertEqual(reply, [66, 64, 62])

    def test_fast_roll_carries_its_last_snare_across_the_downbeat(self):
        score = self.written
        song = "Folded Light"
        order = afterglow.bars(song)
        size = afterglow.bar_frames(song)
        self.assertEqual(len(render(score, song)), 96 * RATE)
        hit = next(
            h for h in score.hits[order[27]] if h[-1] == "Kit" and h[0] == 31 * size // 32
        )
        self.assertIn((hit[0] - size, *hit[1:]), score.hits[order[28]])
        self.assertFalse(any(h[0] >= 0 and h[-1] == "Kit" for h in score.hits[order[56]]))

    def test_social_carries_the_edited_lead_and_the_original_drum_return(self):
        written = self.written
        moved = arrange({22: ((0.5, 78), *MELODIES[2][1:])})
        for score in (written, moved):
            self.assertFalse(any(hit[-1] == "Kit" for hit in score.hits[21]))
            for bar in (22, 60):
                self.assertTrue(
                    any(
                        offset == 0 and part == "Kit"
                        for offset, *_, part in score.hits[bar]
                    )
                )
        before, after = (render(score, "Social") for score in (written, moved))
        np.testing.assert_array_equal(before[: 20 * RATE], after[: 20 * RATE])
        self.assertGreater(
            np.max(abs(before[20 * RATE : 21 * RATE] - after[20 * RATE : 21 * RATE])), 0.05
        )
        # The displaced lead starts 258 ms in. Its last echo starts another
        # 320 ms later and rings for 720 ms.
        end = round(21.298 * RATE)
        np.testing.assert_array_equal(before[end:], after[end:])
        for second in (12, 28):
            cut = second * RATE
            self.assertTrue(np.all(before[cut - 1 : cut + 1] == 0))

    def test_the_fourth_pluck_and_its_echo_return_to_the_written_figure(self):
        higher = (*ARPEGGIO[:3], 3, *ARPEGGIO[4:])
        before, after = (
            render(score, "Encore") for score in (self.written, arrange(dance={0: higher}))
        )
        start = round(120.375 * RATE)
        np.testing.assert_array_equal(before[:start], after[:start])
        # The direct note lasts 320 ms. Only its echo still differs at 400 ms.
        for offset in (0, 0.4):
            i = start + round(offset * RATE)
            self.assertGreater(
                np.max(abs(before[i : i + 2400] - after[i : i + 2400])), 0.001
            )
        end = start + round((0.188 + 0.32) * RATE)
        np.testing.assert_array_equal(before[end:], after[end:])

    def test_a_shaped_note_keeps_the_attack_in_time_and_the_dry_take_available(self):
        dry = voice("pluck", 78, 0.7)
        shaped = voice("pluck", 78, 0.7, glitch=1)
        pulse = RATE // 8
        np.testing.assert_allclose(shaped[:pulse], dry[:pulse])
        self.assertGreater(
            np.linalg.norm(shaped[pulse : 2 * pulse]),
            np.linalg.norm(dry[pulse : 2 * pulse]),
        )
        np.testing.assert_array_equal(voice("pluck", 78, 0.7), dry)
