"""Render the original short scores as stereo 48 kHz WAV files."""

import argparse
from pathlib import Path

from . import SCORES, render, save_new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", choices=(*SCORES, "all"))
    parser.add_argument(
        "--backing",
        action="store_true",
        help="leave out the saved AI lead notes while keeping the band",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("rehearsals/scores"),
        help="choose a fresh output folder (default: rehearsals/scores)",
    )
    args = parser.parse_args()
    suffix = "-backing.wav" if args.backing else ".wav"
    targets = {
        slug: args.out / (slug + suffix)
        for slug in (SCORES if args.score == "all" else (args.score,))
    }
    for path in targets.values():
        if path.exists() or path.is_symlink():
            parser.error(f"{path} already exists. Choose a fresh folder with --out.")
    for slug, path in targets.items():
        try:
            save_new(path, render(slug, backing=args.backing))
        except OSError as error:
            parser.error(f"{error}. Choose a writable folder with --out.")
        print(path)


if __name__ == "__main__":
    main()
