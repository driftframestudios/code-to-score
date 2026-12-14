"""Render One space left in both aspect ratios."""

import argparse
import asyncio
from functools import partial
from pathlib import Path

from render_pair import render_pair
from space import plan
from space_music import mix
from space_picture import picture


def render(directory: Path):
    turns = asyncio.run(plan())
    render_pair(
        directory,
        "One space left",
        "one-space-left",
        mix(turns),
        partial(picture, turns),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
