import unittest

from score.compare import Request, replay, report
from score.suggestion import recorded


class Compare(unittest.TestCase):
    def test_find_the_first_reason_a_pickup_changed(self):
        request = Request("pickup", 0, 9, "push")

        def displaced(_):
            return '{"source_bar":49}'

        chosen = next(replay(request, displaced))
        lost = next(replay(request, displaced, lookup=lambda _: (49,)))
        self.assertEqual(chosen.result, "reply chose another rhythm")
        self.assertEqual(lost.result, "lookup changed the options")
        self.assertEqual(lost.slots, (1, 3, 6))
        self.assertEqual(next(replay(request)).slots, (1, 2, 5, 7))

    def test_repair_once_and_keep_the_written_ending_after_a_timeout(self):
        attempts = iter(["{}", '{"source_bar":89}', "{}", "{}"])
        results = report("sparse", lambda _: next(attempts))
        repaired, exhausted = results["runs"]
        self.assertEqual(repaired[0]["steps"], ("lookup", "reply", "validation"))
        self.assertEqual(repaired[-1]["slots"], (1, 4))
        self.assertEqual(exhausted[-1]["slots"], (1, 4, 7))
        self.assertEqual((results["first_pass"], results["after_repair"]), (0, 1))
        request = Request("space", 0, 9, "sparse")
        late = next(replay(request, recorded, clock=iter([0, 1, 46, 46]).__next__))
        self.assertEqual(
            (late.result, late.steps, late.slots), ("late", ("lookup", "reply"), (1, 4, 7))
        )

        def delayed_rejection(_):
            raise ValueError("Incomplete reply")

        stopped = replay(request, delayed_rejection, clock=iter([0, 1, 46]).__next__)
        self.assertEqual(next(stopped), late)
        self.assertIsNone(next(stopped, None))
        paused = replay(request, delayed_rejection, clock=iter([0, 1, 2, 46]).__next__)
        self.assertEqual(next(paused).result, "rejected")
        self.assertIsNone(next(paused, None))
