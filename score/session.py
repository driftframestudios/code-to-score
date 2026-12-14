"""Audition a pair of bars and keep a local Window Seat revision."""

import argparse
import sqlite3
from dataclasses import asdict
from pathlib import Path

from .reference.lesson import RATE
from .session_store import (
    TRACKS,
    Proposal,
    Score,
    change,
    head,
    keep,
    label,
    read,
    require_current,
    session,
    stage,
)
from .window_seat import BAR

ROOT = Path("rehearsals/window-seat-v1")


def differences(before: Score, after: Score):
    for i, (old, new) in enumerate(zip(before, after, strict=True)):
        for track in TRACKS:
            a, b = getattr(old, track), getattr(new, track)
            if a != b:
                start = i * 2 + 1
                seconds = i * 2 * BAR / RATE
                yield f"Bars {start}–{start + 1} at {seconds:g}s · {track} {a} → {b}"


def audition(score: Score, data, bank) -> bytes:
    from .arrangement import render
    from .export import wav

    song = {**data, "patterns": [asdict(pair) for pair in score]}
    return wav(render(song, bank))


def preview(db, args):
    from .arrangement import samples
    from .band import instruments
    from .export import publish

    require_current(db, args.base)
    before = read(db, args.base)
    if args.restore is not None:
        if args.bar is not None:
            raise ValueError("Restore uses all bars. Omit --bar for this preview.")
        after = read(db, args.restore)
    else:
        track = next(t for t in TRACKS if getattr(args, t) is not None)
        after = change(before, args.bar, track, getattr(args, track))
    if before == after:
        raise ValueError("This take already plays those steps. Choose a different rhythm.")
    offer = Proposal(args.name, args.base, args.by, after, args.restore)
    print(f"Window Seat · {offer.name} by {offer.author} · base {offer.base}")
    print(*differences(before, after), sep="\n")

    data, waves = instruments()
    bank = samples(waves)
    original = ROOT / f"revision-{offer.base}.wav"
    publish(original, audition(before, data, bank))
    proposed = ROOT / f"preview-{offer.name}.wav"
    rendered = audition(after, data, bank)
    with stage(db, offer):
        publish(proposed, rendered)
    print("Accepted", original.resolve().as_uri())
    print("Proposed", proposed.resolve().as_uri())


def slots(text: str):
    if text == "rest":
        return ()
    if len(text) > 15 or any(len(s) != 1 or s not in "01234567" for s in text.split(",")):
        raise argparse.ArgumentTypeError("Use eighths like 1,4,7 or rest.")
    return tuple(map(int, text.split(",")))


def render_revision(db, revision):
    from .arrangement import samples
    from .band import instruments
    from .export import publish

    score = read(db, revision)
    data, waves = instruments()
    path = ROOT / f"revision-{revision}.wav"
    publish(path, audition(score, data, samples(waves)))
    print(path.resolve().as_uri())


def arguments():
    parser = argparse.ArgumentParser(prog="python -m score.session", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="see accepted takes and current proposals")
    replay = commands.add_parser("render", help="export an accepted take as a stereo WAV")
    replay.add_argument("--revision", type=int, help="default to the latest revision")
    draft = commands.add_parser("preview", help="compare two full songs before keeping")
    accept = commands.add_parser("keep", help="accept a reviewed proposal")
    for command in (draft, accept):
        command.add_argument("name", type=label, help="unique lowercase proposal name")
        command.add_argument("--base", type=int, required=True)
    draft.add_argument("--by", type=label, required=True, help="musician or agent alias")
    draft.add_argument("--bar", type=int, help="odd start bar of a pair")
    edits = draft.add_mutually_exclusive_group(required=True)
    for track in TRACKS:
        edits.add_argument(
            "--" + track, type=slots, help="ordered eighths, e.g. 1,4 or rest"
        )
    edits.add_argument("--restore", type=int, help="recover the full named revision")
    accept.add_argument("--editor", type=label, required=True)
    accept.add_argument(
        "--confirm", action="store_true", required=True, help="approve this take"
    )
    return parser


def main():
    parser = arguments()
    args = parser.parse_args()
    try:
        with session(ROOT / "history.sqlite3") as db:
            if args.command == "preview":
                preview(db, args)
            elif args.command == "render":
                render_revision(db, head(db) if args.revision is None else args.revision)
            elif args.command == "keep":
                revision = keep(db, args.name, args.base, args.editor)
                print(f"Revision {revision} · {args.name} kept by {args.editor}")
            else:
                db.execute("BEGIN")
                latest = head(db)
                print(f"Window Seat · current revision {latest} · original 0")
                for row in db.execute(
                    "SELECT revision, editor, name, author, base FROM takes "
                    "WHERE revision IS NOT NULL OR base = ? ORDER BY rowid",
                    (latest,),
                ):
                    state = (
                        f"Revision {row['revision']} kept by {row['editor']}"
                        if row["revision"]
                        else "Preview"
                    )
                    print(
                        f"{state} · {row['name']} from {row['author']} · base {row['base']}"
                    )
    except (ValueError, OSError, sqlite3.Error, OverflowError) as exc:
        parser.exit(1, f"Session stopped. {exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Interrupted. Check status before retrying the same command.\n")


if __name__ == "__main__":
    main()
