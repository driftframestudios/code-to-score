"""Protect a meter change, the selected phrase and the final echo over the seam."""

import doctest
import unittest
from base64 import b64decode
from dataclasses import replace

from score import soundscapes
from score.reference.lesson import RATE


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(soundscapes))
    return suite


class TapeTest(unittest.TestCase):
    def test_a_tape_cannot_relabel_the_written_backing(self):
        window = soundscapes.SHELF[0]
        written, bank = soundscapes.instruments()
        wrong_bass = (replace(window.form[0], bass="Rest"), *window.form[1:])
        for changed in (
            replace(window, bpm=100),
            replace(window, form=wrong_bass),
            replace(window, seed=1),
        ):
            with self.assertRaisesRegex(ValueError, "Window Seat"):
                soundscapes.recording(changed, written, bank)

    def test_the_beat_carries_through_meter_changes_and_the_last_echo_fits(self):
        score = soundscapes.studio()
        window, ferry, signal, exposure = score["tapes"]
        self.assertEqual(window["bars"][8]["slots"], (1, 4, 7))
        self.assertEqual(ferry["bars"][48]["frame"], 72 * RATE)
        bars = exposure["bars"]
        self.assertEqual(bars[32]["frame"], round(160 * 60 * RATE / 105))
        self.assertEqual(bars[48]["frame"], round(272 * 60 * RATE / 105))
        self.assertEqual(bars[-1]["frame"], 192 * RATE)
        last = signal["bars"][-2]
        onset = last["edges"][last["slots"][-1]]
        repeats = [onset + delay - last["edges"][-1] for delay, *_ in last["sends"]]
        self.assertEqual(repeats, [-11250, 5625, 22500])
        # An edit can put an attack in the last slot before even the shortest bar.
        lengths = {key: len(b64decode(raw)) // 2 for key, raw in score["bank"].items()}
        for tape in score["tapes"]:
            shortest = min(row["edges"][-1] for row in tape["bars"])
            for row in tape["bars"][:-1]:
                for i, key in enumerate(row["sounds"]):
                    end = row["edges"][i] + row["sends"][-1][0] + lengths[key]
                    self.assertLessEqual(end, row["edges"][-1] + shortest, key)
