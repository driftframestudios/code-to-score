"""Audition one recorded glass rhythm against a saved Window Seat revision."""

import argparse
import json
import sqlite3
from dataclasses import dataclass
from time import monotonic

from .briefs import BRIEFS, EXAMPLES, SOURCES
from .export import publish
from .inference.protocol import Refusal
from .inference.replies import read_object
from .session import ROOT, audition, differences
from .session_store import (
    Proposal,
    Score,
    change,
    label,
    read,
    require_current,
    session,
    stage,
)
from .window_seat import LENGTH, rhythm


@dataclass(frozen=True)
class Request:
    name: str
    base: int
    bar: int
    mood: str

    def __post_init__(self):
        label(self.name)
        if type(self.base) is not int or not 0 <= self.base < 2**63:
            raise ValueError("Use the accepted revision from session status.")
        if type(self.bar) is not int or self.bar not in range(1, LENGTH, 2):
            raise ValueError("Choose an odd start bar from 1 through 95.")
        if self.mood not in BRIEFS:
            raise ValueError("Choose sparse, push or together.")


def matches(request: Request) -> tuple[int, ...]:
    return tuple(bar for bar, tags in SOURCES.items() if request.mood in tags.split())


def recorded(request: Request) -> str:
    return json.dumps({"source_bar": EXAMPLES[request.mood]})


def source(request: Request, eligible: tuple[int, ...], raw: str) -> int:
    """Admit one complete object. Keep duplicate fields visible until validated."""
    fields = read_object(raw)
    if fields.keys() != {"source_bar"}:
        raise Refusal.FIELDS.error()
    bar = fields["source_bar"]
    if type(bar) is not int:
        raise Refusal.BAR.error()
    if bar not in eligible or bar not in matches(request):
        raise Refusal.SOURCE.error()
    return bar


def propose(request: Request, score: Score, matches: tuple[int, ...], raw: str) -> Proposal:
    """Only the pluck positions travel. The selected bars keep their own harmony.

    >>> q = Request("space", 0, 9, "sparse")
    >>> from .session_store import ORIGINAL
    >>> take = propose(q, ORIGINAL, matches(q), recorded(q))
    >>> ORIGINAL[4].plucks, take.score[4].plucks, take.score[5] == ORIGINAL[5]
    ((1, 4, 7), (1, 4), True)
    """
    start = source(request, matches, raw)
    slots = rhythm(start).plucks
    guitar = score[request.bar // 2].guitar
    if request.mood == "together" and (not guitar or not set(guitar).issubset(slots)):
        raise ValueError("Choose bars with guitar attacks that the glass can double.")
    changed = change(score, request.bar, "plucks", slots)
    if changed == score:
        raise ValueError("These plucks already play here. Try another mood.")
    return Proposal(request.name, request.base, "arranger", changed)


def render(proposal: Proposal) -> bytes:
    from .arrangement import samples
    from .band import instruments

    data, bank = instruments()
    return audition(proposal.score, data, samples(bank))


def publish_preview(
    db, proposal: Proposal, rendered: bytes, check, *, prepared=None, create_only=False
):
    path = ROOT / f"preview-{proposal.name}.wav"
    # The coordinator prepares the WAV separately. Acquire the write lock before
    # moving it so a busy reader can postpone the entire handoff.
    with stage(db, proposal, exclusive=prepared is not None, create_only=create_only):
        check()
        if create_only:
            if prepared is None:
                raise ValueError("Prepare the WAV before reserving a new take.")
            # Link the complete file under an unused name. Another editor may
            # have written a WAV while the coordinator rendered the arrangement.
            try:
                path.hardlink_to(prepared)
            except FileExistsError:
                raise ValueError("Choose an unused preview name.") from None
        elif prepared is None:
            publish(path, rendered, before_replace=check)
        else:
            prepared.replace(path)
    return path


def review(
    db, request: Request, *, reply=recorded, clock=monotonic, cancelled=lambda: False
):
    deadline = clock() + 45

    def check():
        if cancelled():
            raise InterruptedError("Request cancelled.")
        if clock() >= deadline:
            raise TimeoutError("Review window ended. Start a fresh preview.")

    check()
    require_current(db, request.base)
    original = read(db, request.base)
    eligible = matches(request)
    raw = reply(request)
    check()
    require_current(db, request.base)
    proposal = propose(request, original, eligible, raw)
    audio = render(proposal)
    path = publish_preview(db, proposal, audio, check)
    return proposal, path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("mood", choices=BRIEFS)
    parser.add_argument("--base", type=int, required=True)
    parser.add_argument("--bar", type=int, default=9)
    args = parser.parse_args()
    try:
        request = Request(args.name, args.base, args.bar, args.mood)
        with session(ROOT / "history.sqlite3") as db:
            proposal, path = review(db, request)
            print(f"Recorded · source bar {EXAMPLES[request.mood]} · base {request.base}")
            print(*differences(read(db, request.base), proposal.score), sep="\n")
            print(path.resolve().as_uri())
    except (ValueError, sqlite3.Error, OSError) as exc:
        parser.exit(1, f"Preview stopped. {exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Check session status before retrying.\n")


if __name__ == "__main__":
    main()
