import base64
import doctest
import io
import json
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from score import rehearsal
from score.export import encode, page, publish, wav
from score.reference import lesson


def load_tests(loader, tests, pattern):
    for module in (lesson, rehearsal):
        tests.addTests(doctest.DocTestSuite(module))
    return tests


class Rehearsal(unittest.TestCase):
    def test_embedded_mix_matches_the_highlight_before_and_after_the_repeat(self):
        data, audio = rehearsal.lesson()
        html = page("lesson", dict(data, audio=encode(wav(audio))))
        payload = html.split(b'id="data">')[1].split(b"</script>")[0]
        player = json.loads(payload)
        for still, expected in zip(
            player["stills"], [(425, 6, 6, 73), (426, 7, 0, 78)], strict=True
        ):
            event = player["events"][still["event"]]
            self.assertEqual(
                (still["frame"], event["slot"], event["index"], event["pitch"]), expected
            )
            self.assertEqual(still["sample"], expected[0] * 2000)
        with wave.open(io.BytesIO(base64.b64decode(player["audio"]))) as take:
            # Isolate the two frames at the wrap so a late attack cannot mask drift.
            for frame, hz in [(234, 698), (425, 554), (426, 740), (432, 554), (762, 698)]:
                cue = player["events"][frame // 6]
                self.assertEqual(cue["sample"], (frame // 6) * lesson.STEP_SAMPLES)
                take.setpos(frame * 2000)
                raw = np.frombuffer(
                    take.readframes(2000 if frame in (425, 426) else 9600), "<i2"
                )
                mono = raw.reshape(-1, 2).mean(axis=1)
                spectrum = abs(np.fft.rfft(mono * np.hanning(len(mono)), 48000))
                self.assertAlmostEqual(425 + np.argmax(spectrum[425:905]), hz, delta=4)
                self.assertAlmostEqual(440 * 2 ** ((cue["pitch"] - 69) / 12), hz, delta=1)

    def test_cancel_before_replacement_keeps_the_previous_take(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "take.wav"
            publish(path, b"original")
            with (
                patch("score.export.os.replace", side_effect=KeyboardInterrupt),
                self.assertRaises(KeyboardInterrupt),
            ):
                publish(path, b"draft")
            self.assertEqual(path.read_bytes(), b"original")
            self.assertEqual(list(path.parent.iterdir()), [path])
