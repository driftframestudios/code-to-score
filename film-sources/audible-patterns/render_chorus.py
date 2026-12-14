"""Render Who muted the chorus? in two layouts from the same Python edits."""

import argparse
from functools import partial
from pathlib import Path

from chorus import plan
from chorus_music import soundtrack
from chorus_picture import picture
from render_pair import render_pair


def render(directory: Path, plain=False):
    scenes = tuple(plan())
    suffix = "-plain" if plain else ""
    render_pair(
        directory,
        "Who muted the chorus?",
        "who-muted-the-chorus" + suffix,
        soundtrack(scenes, plain),
        partial(picture, scenes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--plain", action="store_true", help="Isolate the melody and bass."
    )
    args = parser.parse_args()
    render(args.directory, args.plain)
