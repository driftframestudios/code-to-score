"""Render one interlude or all nine Learn by Playing scores."""

import argparse
from pathlib import Path

from tools.scores import save_new

from .cues import CUES
from .render import excerpts, render


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cue", choices=(*CUES, "all"))
    parser.add_argument("--cuts", action="store_true", help="also render the film excerpts")
    parser.add_argument("--out", type=Path, default=Path("rehearsals/bumpers"))
    args = parser.parse_args()
    tasks = {}
    for name in CUES if args.cue == "all" else (args.cue,):
        cue = CUES[name]
        stem = f"{cue.number:02d}-{name}"
        bed = args.out / f"{stem}.wav"
        cuts = (
            {
                cut.film_start: args.out / f"{stem}-{cut.film_start:02d}s.wav"
                for cut in cue.cuts
            }
            if args.cuts
            else {}
        )
        for path in (bed, *cuts.values()):
            if path.exists() or path.is_symlink():
                parser.error(f"{path} already exists. Choose a fresh folder with --out.")
        tasks[bed] = (cue, cuts)
    for path, (cue, cuts) in tasks.items():
        audio = render(cue)
        try:
            save_new(path, audio.astype(float))
            if cuts:
                for at, clip in excerpts(cue, audio):
                    save_new(cuts[at], clip)
        except OSError as error:
            parser.error(f"{error}. Choose a writable folder with --out.")
        print(path)


if __name__ == "__main__":
    main()
