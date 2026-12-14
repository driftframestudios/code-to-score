"""Render both formats of Whose echo is it?"""

import argparse
from functools import partial
from pathlib import Path

from echo import plan
from echo_music import mix
from echo_picture import picture
from render_pair import render_pair


def render(directory: Path):
    takes = plan()
    render_pair(
        directory,
        "Whose echo is it?",
        "whose-echo-is-it",
        mix(takes),
        partial(picture, takes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
