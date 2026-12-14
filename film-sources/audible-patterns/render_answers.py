"""Render Who answers first? in landscape and portrait."""

import argparse
from functools import partial
from pathlib import Path

from answer_music import mix
from answer_picture import picture
from answers import plan
from render_pair import render_pair


def render(directory: Path):
    score = plan()
    render_pair(
        directory,
        "Who answers first?",
        "who-answers-first",
        mix(score),
        partial(picture, score),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    render(parser.parse_args().directory)
