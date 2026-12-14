"""Rehearse One note early with the original Python and stereo mix."""

import argparse
from pathlib import Path

from .reference.lesson import RATE
from .rehearsal import lesson, transcript


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--trace", action="store_true", help="print each eighth")
    options.add_argument("-o", "--output", type=Path, help="write an .html or .wav file")
    args = parser.parse_args()
    if args.trace:
        for e in transcript():
            print(
                f"{e['sample'] / RATE:5.2f}s  {e['action']:7}  bar {e['bar']:2}  "
                f"slot {e['slot']}  player[{e['index']}] → {e['note']} ({e['pitch']})"
            )
        return

    from .export import encode, page, publish, wav

    target = args.output or Path("rehearsals/one-note-early.html")
    if target.suffix.lower() not in (".html", ".wav"):
        parser.error("Choose an .html or .wav file.")
    try:
        data, audio = lesson()
        content = wav(audio)
        if target.suffix.lower() == ".html":
            content = page("lesson", dict(data, audio=encode(content)))
        publish(target, content)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Could not save {target}. {exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Export interrupted. Check the destination before retrying.\n")
    print(target.resolve().as_uri())


if __name__ == "__main__":
    main()
