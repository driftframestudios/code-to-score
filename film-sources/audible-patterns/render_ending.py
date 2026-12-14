"""Render both layouts of Where did the ending go?"""

import argparse
from functools import partial
from pathlib import Path

from ending import plan
from ending_music import mix
from ending_picture import picture
from render_pair import render_pair


def render(directory: Path):
    passages = plan()
    render_pair(
        directory,
        "Where did the ending go?",
        "where-did-the-ending-go",
        mix(passages),
        partial(picture, passages),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
