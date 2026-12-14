"""Render Why did the duet end early? in two layouts."""

import argparse
from functools import partial
from pathlib import Path

from pair_music import soundtrack
from pair_picture import picture
from pairing import plan
from render_pair import render_pair


def render(directory: Path, plain=False):
    scenes = plan()
    suffix = "-plain" if plain else ""
    render_pair(
        directory,
        "Why did the duet end early?",
        "why-did-the-duet-end-early" + suffix,
        soundtrack(scenes, plain),
        partial(picture, scenes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--plain", action="store_true", help="Hear the two instruments alone."
    )
    args = parser.parse_args()
    render(args.directory, args.plain)
