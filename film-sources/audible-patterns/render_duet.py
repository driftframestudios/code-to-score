"""Render both cuts from one arrangement and stereo mix."""

import argparse
from array import array
from pathlib import Path

from duet import arrange
from duet_music import mix
from duet_picture import FPS, levels, picture
from lesson import RATE
from render import Profile, write_movie


def render(directory: Path):
    bars = arrange()
    stereo = mix(bars)
    peaks = levels(stereo)
    samples = [array("f", channel.tobytes()) for channel in stereo.T]
    for portrait, size, suffix in [
        (False, (1920, 1080), ""),
        (True, (1080, 1350), "-4x5"),
    ]:
        profile = Profile(
            "Two parts, one downbeat",
            9_000_000,
            256_000,
            size=size,
            fps=FPS,
            sample_rate=RATE,
        )
        write_movie(
            directory / f"two-parts-one-downbeat{suffix}.mp4",
            profile,
            len(stereo) * FPS // RATE,
            lambda n, portrait=portrait: picture(bars, n, portrait, peaks),
            *samples,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
