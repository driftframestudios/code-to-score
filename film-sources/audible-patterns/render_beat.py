"""Render both layouts of Who gets the next beat?"""

import argparse
from functools import partial
from pathlib import Path

from beat import plan
from beat_music import mix
from beat_picture import picture
from render_pair import render_pair


def render(directory: Path):
    takes = plan()
    render_pair(
        directory,
        "Who gets the next beat?",
        "who-gets-the-next-beat",
        mix(takes),
        partial(picture, takes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
