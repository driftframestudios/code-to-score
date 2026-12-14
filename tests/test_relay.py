"""Check which reply reaches the player and which edit survives a retry."""

import doctest
import unittest

from score import relay


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(relay))
    return suite


class RelayTest(unittest.TestCase):
    def test_due_beat_can_rank_a_phrase_or_hold_it_back(self):
        priority = relay.queue("Due-time heap", "On time", 4)
        delayed = relay.queue("Delayed queue", "On time", 4)
        self.assertEqual((priority[1].sound, delayed[1].sound), (11, 13))
        self.assertEqual(priority[2].sound, delayed[2].sound)
        full = relay.queue("FIFO", "Stalled", 2)
        self.assertEqual((full[1].state, full[2].state), ("Waiting", "Full"))
        self.assertTrue(all(row.sound is None for row in full))

    def test_a_late_partner_holds_only_the_joined_reply(self):
        def sounds(route, limit):
            return tuple(row.sound for row in relay.rendezvous(route, 2, limit))

        self.assertEqual(sounds("Fan-out", 1), (5, None, 11, None))
        self.assertEqual(sounds("Barrier", 1), (None, None, None, None))
        self.assertEqual(sounds("Barrier", 3), (7, 7, 13, 13))
        self.assertEqual(sounds("Competing", 3), (5, None, None, 13))

    def test_receipt_survives_a_later_edit_and_a_cancelled_turn(self):
        desk = relay.Desk()
        first = relay.Edit("S1", 1, "snare")
        second = relay.Edit("S2", 2, "rim")
        desk.send(first)
        desk.send(first)
        desk.finish(first)
        desk.send(second)
        desk.finish(second)
        self.assertIn("r2", desk.send(first))
        self.assertEqual((desk.version, desk.fill), (3, "rim"))
        stale = relay.Edit("S3", 2, "snare")
        desk.send(stale)
        self.assertEqual(desk.finish(stale), "Stale base")
        pending = relay.Edit("S4", 3, "snare")
        desk.send(pending)
        desk.cancel(pending)
        desk.finish(pending)
        self.assertEqual((desk.version, desk.fill), (3, "rim"))
