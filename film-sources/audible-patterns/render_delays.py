"""Render the two layouts of What did the average hide?"""

import argparse
from functools import partial
from pathlib import Path

from delay_music import MIXES, soundtrack
from delay_picture import picture
from delays import plan
from render_pair import render_pair


def render(directory: Path, arrangement="dub"):
    scenes = plan()
    mix = MIXES[arrangement]
    suffix = "" if arrangement == "dub" else f"-{arrangement}"
    render_pair(
        directory,
        "What did the average hide?",
        "what-did-the-average-hide" + suffix,
        soundtrack(scenes, mix),
        partial(picture, scenes, mix, mix.ensemble == "nylon"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--mix", choices=MIXES, default="dub")
    args = parser.parse_args()
    render(args.directory, args.mix)
