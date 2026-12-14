"""Render When loops split in landscape and portrait."""

import argparse
from functools import partial
from pathlib import Path

from loop_music import mix
from loop_picture import picture
from loops import plan
from render_pair import render_pair


def render(directory: Path):
    score = plan()
    render_pair(
        directory,
        "When loops split",
        "when-loops-split",
        mix(score),
        partial(picture, score),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
