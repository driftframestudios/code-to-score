"""Render one arrangement of Does the order matter? in both layouts."""

import argparse
from functools import partial
from pathlib import Path

from arrangements import ARRANGEMENTS
from order import plan
from order_music import soundtrack
from order_picture import picture
from render_pair import render_pair


def render(directory: Path, mix="halo", plain=False):
    scenes = plan()
    arr = ARRANGEMENTS[mix]
    suffix = "" if mix == "halo" else "-" + mix
    if plain:
        suffix += "-plain"
    render_pair(
        directory,
        "Does the order matter?",
        "does-the-order-matter" + suffix,
        soundtrack(scenes, arr, plain),
        partial(picture, scenes, arr),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--mix", choices=ARRANGEMENTS, default="halo")
    parser.add_argument(
        "--plain", action="store_true", help="Use keys, bass and clicks for this meter."
    )
    args = parser.parse_args()
    render(args.directory, args.mix, args.plain)
