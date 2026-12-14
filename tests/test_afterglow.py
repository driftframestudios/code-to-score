"""Listen for one displaced lead while keeping the other instruments on the clock."""

import doctest
import unittest

import numpy as np

from score import afterglow
from score.afterglow import RATE, arrange, render, voice
from score.afterglow_cues import ARPEGGIO, MELODIES


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(afterglow))
    return suite


class Afterglow(unittest.TestCase):
    def test_social_carries_the_edited_lead_and_the_original_drum_return(self):
        written = arrange()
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
            render(score, "Encore") for score in (arrange(), arrange(dance={0: higher}))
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
