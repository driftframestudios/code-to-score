"""Render from the same event sequence at either aspect ratio."""

import argparse
import sys
from array import array
from pathlib import Path

from camera import picture
from lesson import FPS, RATE, STEP_FRAMES, plan
from music import mix

# Reuse the checked PyAV writer and its temporary-file recovery policy.
sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "collaboration/impact-map-visual-variants/movie"
    ),
)
from movie_writer import Profile, write_movie


def render(output: Path, portrait: bool):
    if output.suffix.lower() != ".mp4":
        raise ValueError("Choose an .mp4 destination.")
    cues = plan()
    left, right = mix(cues).T
    size = (1080, 1350) if portrait else (1600, 900)
    profile = Profile(
        "One note early", 5_000_000, 192_000, size=size, fps=FPS, sample_rate=RATE
    )
    write_movie(
        output,
        profile,
        len(cues) * STEP_FRAMES,
        lambda frame: picture(cues, frame, portrait),
        array("f", left.tobytes()),
        array("f", right.tobytes()),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--portrait", action="store_true")
    args = parser.parse_args()
    render(args.output, args.portrait)
