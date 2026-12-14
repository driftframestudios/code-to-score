"""Render both formats of The late harmony."""

import argparse
from functools import partial
from pathlib import Path

from harmony import plan
from harmony_mixes import DEFAULT, MIXES
from harmony_picture import picture
from render_pair import render_pair


def render(directory: Path, arrangement: str = DEFAULT):
    bars = plan()
    render_pair(
        directory,
        "The late harmony",
        f"the-late-harmony-{arrangement}",
        MIXES[arrangement](bars),
        partial(picture, bars),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--mix", choices=MIXES, default=DEFAULT)
    args = parser.parse_args()
    render(args.directory, args.mix)
