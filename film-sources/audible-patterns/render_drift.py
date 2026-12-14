"""Render Why did the drums drift? with the shuffle or plain voicing."""

import argparse
from functools import partial
from pathlib import Path

from drift import plan
from drift_music import soundtrack
from drift_picture import picture
from render_pair import render_pair


def render(directory: Path, plain=False):
    scenes = tuple(plan())
    suffix = "-plain" if plain else ""
    render_pair(
        directory,
        "Why did the drums drift?",
        "why-did-the-drums-drift" + suffix,
        soundtrack(scenes, plain),
        partial(picture, scenes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--plain",
        action="store_true",
        help="Play the bass pulse with the kick and snare.",
    )
    args = parser.parse_args()
    render(args.directory, args.plain)
