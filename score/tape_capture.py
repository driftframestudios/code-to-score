"""Capture the two cameras and one stereo master before the film encoder."""

import importlib
import sys
import wave
from pathlib import Path

import numpy as np


def capture(source, output, key, name, flags, frames):
    sys.path.insert(0, source)
    renderer = importlib.import_module("render" if key == "lesson" else "render_" + key)
    layouts = []

    def write(path, profile, count, draw, left, right):
        width, height = profile.size
        layout = "portrait" if width < height else "wide"
        if profile.sample_rate != 48_000 or len(left) != len(right):
            raise ValueError("Check the source clock and channel lengths.")
        pcm = np.column_stack((left, right))
        data = (
            np.rint(np.clip(pcm.astype(np.float64), -1, 1) * 32767).astype("<i2").tobytes()
        )
        audio = output / (name + ".wav")
        if not layouts:
            with wave.open(str(audio), "wb") as stream:
                stream.setparams((2, 2, profile.sample_rate, 0, "NONE", ""))
                stream.writeframes(data)
        else:
            with wave.open(str(audio)) as stream:
                if data != stream.readframes(stream.getnframes()):
                    raise ValueError("The two cameras received different performances.")
        layouts.append(layout)
        for frame in frames:
            if frame >= count:
                raise ValueError(f"Frame {frame} falls outside the film.")
            image = draw(frame)
            if image.size != (width, height):
                raise ValueError("The image and camera sizes disagree.")
            image.save(output / f"{name}-{layout}-{frame}.webp", lossless=True, method=2)

    if key == "lesson":
        renderer.write_movie = write
        for portrait in (False, True):
            renderer.render(output / "lesson.mp4", portrait)
    else:
        writer = renderer if key == "duet" else importlib.import_module("render_pair")
        writer.write_movie = write
        args = []
        if flags.startswith("--mix"):
            args.append(flags.split()[1])
        if "--plain" in flags:
            args.append(True)
        renderer.render(output, *args)
    if layouts != ["wide", "portrait"]:
        raise ValueError("Both cameras must supply their frames.")


if __name__ == "__main__":
    _, source, output, key, name, flags, *frames = sys.argv
    capture(source, Path(output), key, name, flags, [int(f) for f in frames])
