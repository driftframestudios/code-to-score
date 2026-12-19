"""Follow a held note, a reused motif and the final echo through Double Take."""

import doctest
import hashlib
import json
import unittest
from base64 import b64decode

from score import patchbay as bay
from score.release_audit import _rice
from score.routes import asset_url


def load_tests(loader, suite, pattern):
    suite.addTests(doctest.DocTestSuite(bay))
    return suite


class PatchBay(unittest.TestCase):
    def test_pickup_and_note_off_keep_their_positions(self):
        pickup, *_, held = bay.adapt(bay.CALL)
        self.assertEqual((pickup.pitch, pickup.beat, pickup.duration), (64, -0.5, 0.5))
        self.assertEqual((held.beat, held.duration), (3, 1.5))
        self.assertEqual(bay.pickup(127)["level"], 1)
        self.assertEqual(bay.pickup(42)["level"], 42 / 127)
        # Releasing a higher pitch first must not reverse the two attacks.
        chord = ((0, 60, 90), (120, 72, 80), (240, 72, 0), (480, 60, 0))
        self.assertEqual([n.duration for n in bay.adapt(chord)], [1, 0.25])
        for broken in (chord[:-1], chord[1:], chord[:1] + chord, chord[::-1]):
            with self.assertRaises(ValueError):
                bay.adapt(broken)

    def test_the_same_motif_keeps_four_addresses_when_the_parent_shrinks(self):
        def timeline(parallel):
            plan = bay.patch(parallel=parallel)
            positions = {n["id"]: n["beat"] for n in plan["notes"]}
            self.assertEqual(len(positions), len(plan["notes"]))
            return positions

        sequence, parallel = timeline(False), timeline(True)
        self.assertEqual(sequence.keys(), parallel.keys())
        for timeline, starts in (
            (sequence, [4, 6, 12, 14]),
            (parallel, [4, 4, 10, 10]),
        ):
            ids = ("1/Reply/A/1", "1/Reply/B/1", "2/Reply/A/1", "2/Reply/B/1")
            self.assertEqual([timeline[key] for key in ids], starts)
        self.assertEqual((sequence["2/Call/1"], parallel["2/Call/1"]), (7.5, 5.5))

    def test_the_outer_gate_catches_the_echo_without_retiming_the_dry_notes(self):
        opened, closed = bay.patch(), bay.patch(cut=True)
        delayed, gated = closed["stages"][-2:]
        self.assertIn("B/3·2", {hit["id"] for hit in delayed})
        self.assertNotIn("B/3·2", {hit["id"] for hit in gated})
        self.assertIn("A/3·2", {hit["id"] for hit in gated})
        audible = {n["id"]: n for n in opened["notes"]}
        cut = {n["id"]: n for n in closed["notes"]}
        self.assertEqual(audible["2/Reply/B/3·2"]["beat"], 17.5)
        self.assertNotIn("2/Reply/B/3·2", cut)
        self.assertEqual({k: audible[k] for k in cut}, cut)
        sustained = bay.Phrase(2, (bay.Note("x", 1, 2, 72, 0.7),))
        self.assertEqual(bay.gate(bay.dry)(sustained)[-1][0].duration, 1)
        self.assertEqual(sustained.notes[0].duration, 2)

    def test_the_extra_instrument_is_a_separate_request(self):
        script = bay.cloud_module()
        html = bay.desk(asset_url("patchbay-cloud.js", script))
        index, encoded = json.loads(script.split(b"'")[1])
        self.assertEqual({int(key) for key, _, _ in index}, set(bay.pitches()))
        self.assertNotIn(encoded.encode(), html)
        waves = _rice(b64decode(encoded), index)
        for (pitch, channels, size), wave in zip(index, waves, strict=True):
            self.assertEqual((channels, size), (1, 2 * round(1.5 * bay.RATE)))
            self.assertEqual(wave, bay.pcm(bay.voice(int(pitch), True)))
            self.assertNotEqual(wave, bay.pcm(bay.voice(int(pitch))))
        self.assertLess(html.index(b'id="data"'), html.index(b'type="module"'))
        digest = hashlib.sha256(script).hexdigest()[:24]
        self.assertIn(f"patchbay-cloud.js?v={digest}".encode(), html)
