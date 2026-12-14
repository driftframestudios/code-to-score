"""Render Who edited the old take? with the Velvet or plain voicing."""

import argparse
from functools import partial
from pathlib import Path

from render_pair import render_pair
from revision_music import soundtrack
from revision_picture import picture
from revisions import plan


def render(directory: Path, plain=False):
    scenes = tuple(plan())
    suffix = "-plain" if plain else ""
    render_pair(
        directory,
        "Who edited the old take?",
        "who-edited-the-old-take" + suffix,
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
