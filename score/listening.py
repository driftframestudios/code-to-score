"""Measure and play the plucks the score actually dispatches at bar nine."""

import argparse
import asyncio
import json
from collections.abc import Iterable
from hashlib import sha256
from pathlib import Path

from .compare import TARGETS
from .compose import distinct
from .context import Selection
from .ensemble import Comparison, Ensemble, excerpts
from .entry import run_sync
from .export import encode, page, publish
from .library import Library, examples
from .session_store import Score, change, session
from .window_seat import RULES, Rhythm, rhythm


def heard(part: Rhythm):
    """Trace actual pluck triggers after applying the guitar branch.

    >>> heard(Rhythm(plucks=(0, 1, 3)))
    (0, 1, 3)
    >>> heard(Rhythm(plucks=(0, 1, 3), branch="elif"))
    (1,)
    """
    trigger = RULES[part.branch]
    return tuple(i for i in range(8) if "pluck" in trigger(i, part.guitar, part.plucks))


def evidence(review: Comparison):
    """Keep exact target, sourced notes and rendered attacks separate."""
    rows = []
    for take in review.takes:
        part = take.draft.score[4]
        played = heard(part)
        target = TARGETS[take.role]
        rows.append(
            {
                "role": take.role,
                "sources": take.sources,
                "chosen": take.chosen,
                "proposed": part.plucks,
                "played": played,
                "target": target,
                "missing": sorted(set(target) - set(played)),
                "extra": sorted(set(played) - set(target)),
                "ms": take.elapsed_ms,
            }
        )
    return {
        "route": review.route,
        "total": review.elapsed_ms,
        "original": heard(review.before[4]),
        "takes": rows,
    }


async def evaluate(lane=None, *, without_pickup=False):
    """Rebuild the same isolated score before each counterfactual."""
    with Library() as library, session(Path(":memory:")) as db:
        library.rebuild(examples())
        if without_pickup:
            library.revoke("window-seat", "window-57")
        owner = Ensemble(Selection(db, library, retrieval="hybrid"), lane)
        return await owner.compare("desk", base=0)


def audition(review):
    """Send fingerprints of the actual mixes. The browser already has the allowed audio."""
    return {
        **evidence(review),
        "clips": [sha256(clip).hexdigest() for clip in review.clips],
    }


async def propose(lane, raw: bytes):
    request = json.loads(raw, object_pairs_hook=distinct)
    if (
        not isinstance(request, dict)
        or request.keys() != {"omit"}
        or type(request["omit"]) is not bool
    ):
        raise ValueError("Choose whether to include the pickup.")
    review = await evaluate(lane, without_pickup=request["omit"])
    return {**audition(review), "gateway": lane.stats()}


async def source_clips(
    before: Score, bars: Iterable[int]
) -> dict[int, tuple[Rhythm, bytes]]:
    """Render all alternate plucks at bar nine with one instrument bank."""
    sources = tuple(dict.fromkeys(bars))
    scores = tuple(change(before, 9, "plucks", rhythm(b).plucks) for b in sources)
    clips = await asyncio.to_thread(excerpts, 9, scores)
    return {
        bar: (score[4], clip)
        for bar, score, clip in zip(sources, scores, clips, strict=True)
    }


def desk(local=False):
    return run_sync(adesk, local)


async def adesk(local=False):
    # Both rule passes share the same guitar. Store matching audio once.
    bank = {}
    sources = {}
    passes = []
    for omit in (False, True):
        review = await evaluate(without_pickup=omit)
        result = audition(review)
        for key, clip in zip(result["clips"], review.clips, strict=True):
            bank[key] = encode(clip)
        passes.append(result)
        if local and not omit:
            # Include alternatives that the rule pass did not choose. A live reply
            # must identify the same notes and the same recording for that source.
            bars = (bar for take in review.takes for bar in take.sources)
            choices = await source_clips(review.before, bars)
            for bar, (part, clip) in choices.items():
                key = sha256(clip).hexdigest()
                bank[key] = encode(clip)
                sources[bar] = {"clip": key, "slots": part.plucks}
    return await asyncio.to_thread(
        page,
        "listening",
        {"local": local, "performances": bank, "passes": passes, "sources": sources},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--evaluate", action="store_true", help="print one machine-readable comparison"
    )
    parser.add_argument("--model", action="store_true", help="ask the pinned local runner")
    parser.add_argument(
        "--without-pickup", action="store_true", help="withdraw bar 57 from the search"
    )
    args = parser.parse_args()
    if not args.evaluate:
        if args.model or args.without_pickup:
            parser.error("Add --evaluate to run a comparison.")
        path = Path("rehearsals/listening.html")
        publish(path, desk())
        print(path.resolve().as_uri())
        return
    lane = None
    if args.model:
        try:
            from .inference.models import selected
            from .local_ollama import ManagedLane
        except ImportError:
            parser.exit(1, "Install the optional packages in score/gateway.md.\n")
        lane = ManagedLane(selected())
    try:
        report = evidence(asyncio.run(evaluate(lane, without_pickup=args.without_pickup)))
    except (RuntimeError, ValueError, TimeoutError) as exc:
        parser.exit(1, f"Comparison stopped. {exc or 'Check the local runner.'}\n")
    if lane is not None:
        report["gateway"] = lane.stats()
    print(json.dumps(report))


if __name__ == "__main__":
    main()
