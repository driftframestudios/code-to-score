"""Render both layouts of Did the hit land? from one performance."""

import argparse
from functools import partial
from pathlib import Path

from hit_music import mix
from hit_picture import picture
from hits import plan
from render_pair import render_pair


def render(directory: Path):
    takes = plan()
    render_pair(
        directory,
        "Did the hit land?",
        "did-the-hit-land",
        mix(takes),
        partial(picture, takes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
