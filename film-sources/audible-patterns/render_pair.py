"""Render the same stereo performance and its meters in two layouts."""

from array import array
from pathlib import Path

import numpy as np

from duet_picture import FPS
from lesson import RATE
from render import Profile, write_movie


def render_pair(directory: Path, title: str, slug: str, audio, draw):
    channels = [array("f", side.tobytes()) for side in audio.T]
    peaks = np.max(np.abs(audio.reshape(-1, RATE // FPS, 2)), axis=1)
    history = np.pad(peaks, ((19, 0), (0, 0)))
    for portrait, size, suffix in (
        (False, (1920, 1080), ""),
        (True, (1080, 1350), "-4x5"),
    ):
        profile = Profile(
            title, 9_000_000, 256_000, size=size, fps=FPS, sample_rate=RATE
        )
        write_movie(
            directory / f"{slug}{suffix}.mp4",
            profile,
            len(peaks),
            lambda frame, portrait=portrait: draw(
                frame, portrait, history[frame : frame + 20]
            ),
            *channels,
        )
