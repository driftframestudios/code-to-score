"""Render Why did the second verse vanish? in two layouts."""

import argparse
from functools import partial
from pathlib import Path

from render_pair import render_pair
from verse_music import soundtrack
from verse_picture import picture
from verses import plan


def render(directory: Path, plain=False):
    scenes = plan()
    suffix = "-plain" if plain else ""
    render_pair(
        directory,
        "Why did the second verse vanish?",
        "why-did-the-second-verse-vanish" + suffix,
        soundtrack(scenes, plain),
        partial(picture, scenes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--plain", action="store_true", help="Keep the mallet and a drum pulse."
    )
    args = parser.parse_args()
    render(args.directory, args.plain)
