"""Give two arrangers one score, one clock and separate pluck proposals."""

import argparse
import asyncio
import json
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from . import gateway, suggestion
from .arrangement import render, samples
from .band import instruments
from .context import Packet, Selection, compact
from .export import wav
from .library import Library, examples
from .search import TextSearchUnavailable
from .session import ROOT
from .session_store import Proposal, Score, read, session
from .tools import Answer, Tools
from .window_seat import BAR

ROLES = ("sparse", "push")


def alternatives(examples, current):
    """Omit rhythms the listener already has. Keep the retriever's order.

    >>> choices = [{"bar": 57, "slots": [1, 2, 5, 7]}, {"bar": 49, "slots": [1, 3, 6]}]
    >>> [e["bar"] for e in alternatives(choices, (1, 2, 5, 7))]
    [49]
    """
    return [row for row in examples if tuple(row["slots"]) != tuple(current)]


@dataclass(frozen=True, slots=True)
class Take:
    packet: Packet
    sources: tuple[int, ...]
    chosen: int
    draft: Proposal
    elapsed_ms: int

    @property
    def role(self):
        return self.packet.request.mood


@dataclass(frozen=True, slots=True)
class Comparison:
    route: str
    before: Score
    takes: tuple[Take, ...]
    clips: tuple[bytes, ...]
    elapsed_ms: int


def excerpts(bar: int, scores: tuple[Score, ...]) -> tuple[bytes, ...]:
    """Render just the chosen pair with two lead-in bars for tails across the seam."""
    data, waves = instruments()
    bank = samples(waves)
    bars = data["bars"]
    selected = [bars[i % len(bars)] for i in range(bar - 3, bar + 1)]
    index = bar // 2
    clips = []
    for score in scores:
        patterns = [asdict(score[index - 1]), asdict(score[index])]
        audio = render({**data, "bars": selected, "patterns": patterns}, bank)
        clips.append(wav(audio[2 * BAR :]))
    return tuple(clips)


def prompt(content, offered):
    """Translate a musical request to slot criteria without naming a winning bar."""
    messages = gateway.messages({**content, "examples": offered})
    role, body = messages[-1]
    criteria = {
        "sparse": "Two plucks, first on an offbeat, leave the last three slots empty.",
        "push": "The last slot (7) is the pickup into the next bar. Keep that attack.",
    }
    facts = json.loads(body)
    facts["listen_for"] = criteria[content["brief"]]
    messages[-1] = role, compact(facts)
    return messages


class Ensemble:
    """One review at a time. Workers can propose notes. Only the host can stage one."""

    def __init__(self, selection: Selection, lane=None):
        self.selection = selection
        self.lane = lane
        self._review = None
        self._busy = False

    async def _arrange(self, packet: Packet, deadline: float) -> Take:
        started = monotonic()
        request = packet.request
        content = json.loads(packet.content)

        def check():
            if monotonic() >= deadline:
                raise TimeoutError
            if asyncio.current_task().cancelling():
                raise asyncio.CancelledError
            return self.selection.check(packet)

        offered = alternatives(content["examples"], content["plucks"])
        eligible = tuple(item["bar"] for item in offered)
        tools = Tools(
            self.selection.db,
            request,
            deadline=deadline,
            grants=check,
            lookup=lambda _: eligible,
        )
        await tools.call("read_selection")
        sources = await tools.call("find_phrase")
        if not sources:
            raise ValueError(f"Choose a pair with another {request.mood} rhythm.")
        if self.lane is None:
            raw = compact({"source_bar": sources[0]})
        else:
            check()
            reply = await self.lane.run(
                prompt(content, offered),
                gateway.schema(sources),
                check=check,
                seconds=deadline - monotonic(),
            )
            raw = reply.content
        draft = await tools.call("answer", Answer(raw))
        tools.check_preview()
        source = suggestion.source(request, sources, raw)
        return Take(packet, sources, source, draft, round(1000 * (monotonic() - started)))

    async def _parallel(self, packets, deadline):
        # Gather in role order. Cancel and drain the sibling on any failure.
        jobs = [asyncio.create_task(self._arrange(packet, deadline)) for packet in packets]
        try:
            return tuple(await asyncio.gather(*jobs))
        finally:
            for job in jobs:
                job.cancel()
            await asyncio.gather(*jobs, return_exceptions=True)

    async def compare(
        self, name: str, *, base: int, bar: int = 9, seconds=45
    ) -> Comparison:
        """Return a complete A/B comparison. No worker stages or exports its own take."""
        if self._busy:
            raise ValueError("Finish the current comparison first.")
        if type(seconds) not in (int, float) or not 0 < seconds <= 45:
            raise ValueError("Choose a review window up to 45 seconds.")
        if type(name) is not str:
            raise ValueError("Choose a name for the comparison.")
        self._busy = True
        self._review = None
        try:
            async with asyncio.timeout(seconds):
                started = monotonic()
                deadline = started + seconds
                packets = [
                    self.selection.pack(
                        suggestion.Request(f"{name}-{mood}", base, bar, mood)
                    )
                    for mood in ROLES
                ]
                before = read(self.selection.db, base)
                # A half-open circuit admits one real request. Wait for it to
                # finish before asking for its sibling on the same provider.
                if self.lane and self.lane.stats()["availability"] == "probe due":
                    first = await self._arrange(packets[0], deadline)
                    second = await self._arrange(packets[1], deadline)
                    takes = (first, second)
                else:
                    takes = await self._parallel(packets, deadline)
                for packet in packets:
                    self.selection.check(packet)
                clips = await asyncio.to_thread(
                    excerpts, bar, (before, *(take.draft.score for take in takes))
                )
                for packet in packets:
                    self.selection.check(packet)
                if monotonic() >= deadline:
                    raise TimeoutError
                self._review = Comparison(
                    "local model" if self.lane is not None else "hybrid rule",
                    before,
                    takes,
                    clips,
                    round(1000 * (monotonic() - started)),
                )
                return self._review
        finally:
            self._busy = False

    async def stage(self, review: Comparison, role: str):
        """Revalidate and render the exact chosen rhythm without calling a model again."""
        if (
            self._busy
            or self._review is None
            or review is not self._review
            or role not in ROLES
        ):
            raise ValueError("Choose a part from the current comparison.")
        selected = next(t for t in review.takes if t.role == role)
        self._busy = True
        self._review = None
        try:
            self.selection.check(selected.packet)
            locked = compact({"source_bar": selected.chosen})
            return await self.selection.rehearse(selected.packet, adapter=lambda _: locked)
        finally:
            self._busy = False


def write_clips(review, destination):
    """Make all three clips visible together in a new rehearsal folder."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise ValueError("Choose a new comparison name to preserve the earlier clips.")
    with TemporaryDirectory(dir=destination.parent) as tmp:
        path = Path(tmp) / "takes"
        path.mkdir()
        for role, clip in zip(("original", *ROLES), review.clips, strict=True):
            (path / f"{role}.wav").write_bytes(clip)
        path.rename(destination)


async def rehearse(args, lane):
    with Library() as library, session(ROOT / "history.sqlite3") as db:
        library.rebuild(examples())
        owner = Ensemble(Selection(db, library, retrieval="hybrid"), lane)
        review = await owner.compare(args.name, base=args.base, bar=args.bar)
        folder = ROOT / "comparisons" / args.name
        write_clips(review, folder)
        print(folder.resolve().as_uri())
        print(f"{review.route} · {review.elapsed_ms} ms · revision {args.base}")
        for take in review.takes:
            print(
                f"{take.role} · offered {take.sources} · chose {take.chosen} · {take.elapsed_ms} ms"
            )
        if args.review:
            choice = input(
                "Stage sparse or push for review? Enter to leave both as clips. "
            ).strip()
            if choice:
                outcome = await owner.stage(review, choice)
                if outcome.path is None:
                    raise ValueError(outcome.reason)
                print(outcome.path.resolve().as_uri())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="new lowercase comparison name, up to 33 characters")
    parser.add_argument("--base", required=True, type=int)
    parser.add_argument("--bar", type=int, default=9)
    parser.add_argument("--model", action="store_true", help="use the selected local model")
    parser.add_argument("--review", action="store_true", help="offer to stage one result")
    args = parser.parse_args()
    try:
        if args.model:
            from .local_ollama import ManagedLane, Unavailable

            try:
                asyncio.run(rehearse(args, ManagedLane(gateway.selected())))
            except Unavailable as exc:
                parser.exit(1, exc.problem.value + "\n")
        else:
            asyncio.run(rehearse(args, None))
    except ImportError:
        parser.exit(1, "Use the optional local packages in score/gateway.md.\n")
    except TimeoutError:
        parser.exit(1, "The comparison timed out. Try another pass.\n")
    except (ValueError, OSError, sqlite3.Error, TextSearchUnavailable) as exc:
        parser.exit(1, f"Check the requested pair. {exc}\n")
    except (EOFError, KeyboardInterrupt):
        parser.exit(130, "Stopped. Check session status before retrying.\n")


if __name__ == "__main__":
    main()
