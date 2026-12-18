import json
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from score.reference.lesson import RATE, STEP_SAMPLES
from score.trace import replay
from score.window_seat import BAR


class Trace(unittest.IsolatedAsyncioTestCase):
    async def test_choose_the_missing_pickup_and_retry_keep_once(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            target = await replay("push", "target", 9, 7, root / "target.wav")
            other = await replay("push", "other", 9, 7, root / "other.wav")
            repeat = await replay("push", "duplicate", 10, 2, root / "duplicate.wav")
            self.assertEqual((target.source, target.pitch), (57, "glass-73"))
            self.assertEqual((other.source, other.pitch), (49, None))
            self.assertEqual(
                target.report["source_revision"], other.report["source_revision"]
            )
            self.assertNotEqual(target.report["source"], other.report["source"])
            self.assertEqual(repeat.pitch, "glass-75")
            self.assertEqual(repeat.receipts, (1, 1))
            self.assertEqual(repeat.report["revision"], 1)
            self.assertEqual(target.path.read_bytes(), repeat.path.read_bytes())
            with wave.open(str(target.path)) as a, wave.open(str(other.path)) as b:
                self.assertEqual(a.getframerate(), RATE)
                self.assertEqual(a.readframes(BAR), b.readframes(BAR))
                for clip in (a, b):
                    clip.setpos(BAR + 7 * STEP_SAMPLES)
                self.assertNotEqual(a.readframes(STEP_SAMPLES), b.readframes(STEP_SAMPLES))

    async def test_fallback_keeps_the_mix_and_trace_off_keeps_the_decision(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            original = await replay(
                "sparse", "permission", 9, 7, root / "private.wav", trace=False
            )
            self.assertIsNone(original.report)
            self.assertEqual((original.status, original.pitch), ("rejected", "glass-70"))
            # The excerpt starts at bar 8. Compare each fallback to a sounding pickup at bar 9.
            with wave.open(str(original.path)) as clip:
                self.assertEqual(
                    (clip.getframerate(), clip.getnchannels(), clip.getnframes()),
                    (RATE, 2, 4 * BAR),
                )
                clip.setpos(BAR + 7 * STEP_SAMPLES)
                self.assertTrue(any(clip.readframes(STEP_SAMPLES)), "Silent fallback pickup")
            reference = original.path.read_bytes()
            for case, stop in (
                ("permission", "rejected"),
                ("stale", "rejected"),
                ("late", "deadline"),
            ):
                target = root / f"observed-{case}.wav"
                take = await replay("sparse", case, 9, 7, target)
                self.assertEqual(take.path, target)
                self.assertTrue(target.is_file(), case)
                report = take.report
                self.assertEqual(report["stop"], stop)
                self.assertTrue(reference == target.read_bytes(), f"Fallback changed for {case}")
                self.assertIsNone(report["audio_ready_ms"])
                self.assertIsNone(report["device_onset_ms"])
                self.assertIsNone(report["proposal"])
                self.assertNotIn(take.path.name, json.dumps(report))
                self.assertEqual(
                    report["source_revision"] != report["indexed_revision"], case == "stale"
                )
