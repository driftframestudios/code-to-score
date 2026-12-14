"""Render Which change survives? with the Halo or plain voicing."""

import argparse
from functools import partial
from pathlib import Path

from change_music import soundtrack
from change_picture import picture
from changes import plan
from render_pair import render_pair


def render(directory: Path, plain=False):
    scenes = tuple(plan())
    suffix = "-plain" if plain else ""
    render_pair(
        directory,
        "Which change survives?",
        "which-change-survives" + suffix,
        soundtrack(scenes, plain),
        partial(picture, scenes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--plain", action="store_true", help="Play keys, bass and clicks."
    )
    args = parser.parse_args()
    render(args.directory, args.plain)
