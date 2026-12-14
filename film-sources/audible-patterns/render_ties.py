"""Render Which hit goes first? with the dub arrangement or a plain reference."""

import argparse
from functools import partial
from pathlib import Path

from render_pair import render_pair
from tie_music import soundtrack
from tie_picture import PAGES, picture


def render(directory: Path, plain=False):
    suffix = "-plain" if plain else ""
    render_pair(
        directory,
        "Which hit goes first?",
        "which-hit-goes-first" + suffix,
        soundtrack(PAGES, plain),
        partial(picture, PAGES),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--plain", action="store_true", help="Keep the bass, kick and snare."
    )
    args = parser.parse_args()
    render(args.directory, args.plain)
