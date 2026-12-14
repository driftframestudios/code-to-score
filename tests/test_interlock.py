"""Trace rests back to a dispatch or a missing partner."""

import doctest
import unittest

from score import interlock


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(interlock))
    return suite


class InterlockTest(unittest.TestCase):
    def test_urgent_guitar_can_play_without_losing_the_bell(self):
        jobs = interlock.score(19, "On time", "Current take")
        turns, deadlines = (
            interlock.schedule(jobs, rule, "Guitar", 4, "Each step", False)
            for rule in interlock.POLICIES
        )
        self.assertEqual((turns[8], turns[11]), ((None, "Expired"), (8, "Plays")))
        self.assertEqual((deadlines[8], deadlines[11]), ((8, "Plays"), (9, "Plays")))
        self.assertGreater(
            interlock.summarize(jobs, deadlines, False)["wait"][1],
            interlock.summarize(jobs, turns, False)["wait"][1],
        )

    def test_a_missing_reply_silences_its_partner_only_at_the_barrier(self):
        for fault, reason in (
            ("Old reply for B5", "Old take"),
            ("Cancel bells in bar 2", "Cancelled"),
        ):
            jobs = interlock.score(41, "On time", fault)
            sent = interlock.schedule(
                jobs, "Round robin", "Guitar", 4, "Each step", reason == "Cancelled"
            )
            ready = interlock.summarize(jobs, sent, False)
            joined = interlock.summarize(jobs, sent, True)
            self.assertEqual(ready["notes"][8:10], [(8, "Plays"), (None, reason)])
            self.assertEqual(joined["notes"][8], (8, "Barrier"))
            self.assertEqual(joined["wait"], ready["wait"])

    def test_stall_fills_queue_and_leaves_a_full_loop_of_rests(self):
        jobs = interlock.score(19, "On time", "Current take")
        sent = interlock.schedule(jobs, "Round robin", "Guitar", 1, "Stalled", False)
        self.assertEqual((sent[3][1], sent[0][1]), ("Expired", "Queue full"))
        self.assertEqual(interlock.summarize(jobs, sent, False)["gap"], 4000)
        self.assertEqual(interlock.longest_gap([False, True, True, False]), 2)
