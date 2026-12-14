"""Render the drum variation of Does the order matter?"""

import argparse
from functools import partial
from pathlib import Path

from breakbeat_music import soundtrack
from breakbeat_picture import picture
from order import plan
from render_pair import render_pair


def render(directory: Path):
    scenes = plan()
    render_pair(
        directory,
        "Does the order matter? · Breakbeat",
        "does-the-order-matter-breakbeat",
        soundtrack(scenes),
        partial(picture, scenes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
