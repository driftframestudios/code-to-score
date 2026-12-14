"""Render both layouts of Are we going in circles?"""

import argparse
from functools import partial
from pathlib import Path

from circle_music import mix
from circle_picture import picture
from circles import plan
from render_pair import render_pair


def render(directory: Path):
    takes = plan()
    render_pair(
        directory,
        "Are we going in circles?",
        "are-we-going-in-circles",
        mix(takes),
        partial(picture, takes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
