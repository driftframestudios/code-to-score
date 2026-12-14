"""Check the released melody and its recovery against a fixed backing."""

import asyncio
import doctest
import unittest

import numpy as np

from score import queue_study as queue
from score.queue_music import mix


def load_tests(loader, tests, pattern):
    tests.addTests(doctest.DocTestSuite(queue))
    return tests


class QueueStudy(unittest.TestCase):
    def test_a_waiting_producer_can_leave_or_join_when_a_slot_opens(self):
        async def rehearse():
            async with asyncio.timeout(2):
                return await queue.study()

        takes = asyncio.run(rehearse())
        wait = takes["wait"]["beats"]
        self.assertEqual(wait[2]["slots"], ("F♯", "A♯"))
        self.assertEqual(wait[2]["action"], "C♯ waiting")
        self.assertEqual((wait[4]["note"], wait[4]["slots"]), ("F♯", ("A♯", "C♯")))
        self.assertEqual(takes["cancel"]["beats"][3]["action"], "C♯ cancelled")
        self.assertEqual(takes["drop"]["beats"][2]["action"], "C♯ dropped")

        # Drop and cancel sound the same. Both recover on the next beat.
        audio = mix(takes, queue.PITCH, plain=True)
        beats = audio.reshape(len(takes), -1, queue.BEAT, 2)
        parts = dict(zip(takes, beats, strict=True))
        np.testing.assert_array_equal(parts["cancel"], parts["drop"])
        self.assertEqual(takes["cancel"]["beats"][6]["note"], "")
        np.testing.assert_array_equal(parts["cancel"][7], parts["wait"][7])
        self.assertGreater(np.max(abs(parts["cancel"][6] - parts["wait"][6])), 0.1)
        for policy, notes in (
            ("wait", [66, 70, 73, 66]),
            ("stack", [70, 73, 66, 66]),
            ("due", [66, 70, 73, 66]),
            ("rank", [66, 73, 70, 66]),
        ):
            for beat, midi in zip(parts[policy][4:], notes, strict=True):
                wave = beat.mean(axis=1) * np.hanning(queue.BEAT)
                spectrum = np.abs(np.fft.rfft(wave))
                peak = np.argmax(spectrum[130:340]) + 130
                self.assertAlmostEqual(
                    peak * queue.RATE / queue.BEAT, 440 * 2 ** ((midi - 69) / 12), delta=2
                )
