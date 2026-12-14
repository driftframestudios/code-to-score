"""Render both layouts of Which take wins?"""

import argparse
from functools import partial
from pathlib import Path

from render_pair import render_pair
from take_music import mix
from take_picture import picture
from takes import plan


def render(directory: Path):
    scenes = plan()
    render_pair(
        directory,
        "Which take wins?",
        "which-take-wins",
        mix(scenes),
        partial(picture, scenes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
