"""Follow one Window Seat pluck through a recorded request and its actual preview."""

import argparse
import asyncio
import hashlib
import io
import json
import sys
import wave
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from time import monotonic, sleep

from .arrangement import parts, samples
from .band import instruments
from .briefs import BRIEFS, EXAMPLES
from .compare import PROMPT, TARGETS
from .export import publish
from .orchestrator import Coordinator
from .reference.lesson import RATE, STEP_SAMPLES
from .session import audition
from .session_store import ORIGINAL, head, keep, session, stage
from .suggestion import Request, matches, recorded
from .tools import TOOLS, Grants
from .window_seat import BAR, rhythm

CASES = {
    "target": "Compare the reply with the written part.",
    "other": "The reply chose a different allowed rhythm. Ask for the target bar.",
    "permission": "The plucks grant changed. Reopen the track permissions.",
    "stale": "The source revision changed. Refresh the collection before lookup.",
    "duplicate": "The editor repeated Keep. Check both receipts against the revision.",
    "late": "The reply missed the cutoff. Start the request earlier.",
}
DEVICE = {"linux": "linux", "darwin": "macOS", "win32": "windows"}.get(
    sys.platform, "other"
)


@dataclass(frozen=True)
class Playback:
    path: Path
    status: str
    pitch: str | None
    slots: tuple[int, ...]
    source: int | None
    receipts: tuple[int, ...]
    report: dict | None


def _excerpt(full):
    """Keep the original mix from bar 8 through bar 11, including preceding tails."""
    output = io.BytesIO()
    with wave.open(io.BytesIO(full)) as song, wave.open(output, "wb") as clip:
        clip.setparams(song.getparams())
        song.setpos(7 * BAR)
        clip.writeframes(song.readframes(4 * BAR))
    return output.getvalue()


def _id(*fields):
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()[:20]


def _report(result, case, task, revision, seconds, event, slots, current, indexed):
    """Project only controlled codes, opaque references and observed durations."""
    last = result.trace[-1]
    starts = {e.stage: e.elapsed for e in result.trace if e.status == "started"}
    tools = {
        "selection": "read_selection",
        "retrieval": "find_phrase",
        "validation": "answer",
        "preview": "preview",
    }
    stages = [
        {"stage": a.stage, "ms": round(1000 * (b.elapsed - a.elapsed), 3)}
        for a, b in pairwise(result.trace)
    ]
    source = _id(current, last.source_bar) if last.source_bar else None
    return {
        "request": last.request_id,
        "task": task,
        "case": case,
        "device": DEVICE,
        "selection": _id(last.request_id, event),
        "source_revision": current,
        "indexed_revision": indexed,
        "source": source,
        "proposal": _id(last.request_id, source) if result.proposal else None,
        "base": last.base,
        "revision": revision,
        "events": _id(last.request_id, slots),
        "tools": {
            key: TOOLS[key].version for stage, key in tools.items() if stage in starts
        },
        "model": "recorded-v1",
        "brief_version": PROMPT,
        "attempts": sum(stage["stage"] == "proposal" for stage in stages),
        "stop": result.status,
        "stage": result.stage,
        "stage_ms": stages,
        "elapsed_ms": round(1000 * last.elapsed, 3),
        "cutoff_ms": round(1000 * seconds),
        "musical_deadline_ms": round(1000 * seconds) if case == "late" else None,
        "usable_plan_ms": round(1000 * starts["preview"], 3)
        if "preview" in starts
        else None,
        "audio_ready_ms": round(1000 * starts["handoff"], 3)
        if "handoff" in starts
        else None,
        "queue_ms": None,
        "packing_ms": None,
        "model_load_ms": None,
        "prompt_evaluation_ms": None,
        "generation_ms": None,
        "first_token_ms": None,
        "audible_preview_ms": None,
        "device_onset_ms": None,
    }


async def replay(task, case, bar, slot, path, *, trace=True):
    """Rehearse in a fresh editor. The saved arrangement stays outside the replay."""
    if (
        task not in BRIEFS
        or case not in CASES
        or type(bar) is not int
        or bar not in (9, 10)
        or type(slot) is not int
        or slot not in range(8)
    ):
        raise ValueError("Choose a recorded case and an eighth in bar 9 or 10.")
    request = Request("listen", 0, 9, task)
    access = Grants()
    cutoff = STEP_SAMPLES / RATE if case == "late" else 45
    receipts = ()
    preparing = monotonic()
    bank, waves = await asyncio.to_thread(instruments)
    raw = await asyncio.to_thread(samples, waves)
    prepared = monotonic() - preparing
    # The stale fixture indexes the written bar 9 in place of the source rhythms.
    candidates = matches(request)
    current = _id([(b, rhythm(b).plucks) for b in candidates])
    indexed = (
        _id([(b, ORIGINAL[4].plucks) for b in candidates]) if case == "stale" else current
    )

    def lookup(req):
        return matches(req) if indexed == current else ()

    def reply(req):
        nonlocal access
        if case == "permission":
            access = Grants(tracks=frozenset())
        if case == "late":
            sleep(cutoff + 0.05)
        if case == "other":
            bar = next(i for i in matches(req) if i != EXAMPLES[task])
            return json.dumps({"source_bar": bar})
        return recorded(req)

    def handoff(db, proposal, rendered, check):
        with stage(db, proposal):
            check()
            publish(path, _excerpt(rendered), before_replace=check)
        return path

    with session(Path(":memory:")) as db:
        async with Coordinator(
            db,
            lookup=lookup,
            propose_raw=reply,
            grants=lambda: access,
            render=lambda p: audition(p.score, bank, raw),
            publish=handoff,
        ) as owner:
            result = await owner.run(request, seconds=cutoff)
        fallback = None
        if result.proposal is None:
            started = monotonic()
            baseline = await asyncio.to_thread(audition, ORIGINAL, bank, raw)
            publish(path, _excerpt(baseline))
            fallback = round(1000 * (monotonic() - started), 3)
        elif case == "duplicate":
            receipts = tuple(keep(db, request.name, 0, "listener") for _ in range(2))
        score = result.proposal.score if result.proposal else ORIGINAL
        pair = score[(bar - 1) // 2]
        # Use the renderer's event iterator, selecting dry attacks only.
        direct = {"pluck": bank["gains"]["pluck"][:1], "guitar": ()}
        played = {
            offset // STEP_SAMPLES: name
            for offset, name, *_ in parts(bank["bars"][bar - 1], pair, direct)
        }
        report = (
            _report(
                result,
                case,
                task,
                head(db),
                cutoff,
                (bar, slot),
                tuple(played.items()),
                current,
                indexed,
            )
            if trace
            else None
        )
        if report is not None:
            report["bank_preparation_ms"] = round(1000 * prepared, 3)
            report["fallback_ms"] = fallback
        return Playback(
            path,
            result.status,
            played.get(slot),
            tuple(played),
            result.trace[-1].source_bar,
            receipts,
            report,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=BRIEFS)
    parser.add_argument("--case", choices=(*CASES, "all"), default="target")
    parser.add_argument("--bar", type=int, choices=(9, 10), default=9)
    parser.add_argument("--slot", type=int, choices=range(8), default=7)
    options = parser.add_mutually_exclusive_group()
    options.add_argument(
        "--export", action="store_true", help="Write a redacted JSON report."
    )
    options.add_argument("--off", action="store_true", help="Skip the report.")
    args = parser.parse_args()
    history = []
    for case in CASES if args.case == "all" else (args.case,):
        path = Path("rehearsals/trace") / f"{args.task}-{case}.wav"
        take = asyncio.run(
            replay(args.task, case, args.bar, args.slot, path, trace=not args.off)
        )
        at = (args.bar - 1) * BAR + args.slot * STEP_SAMPLES
        print(f"{args.task} · {case} · {take.status} · {path}")
        print(
            f"Bar {args.bar} eighth {args.slot} · score {at / RATE:g} s · clip {(at - 7 * BAR) / RATE:g} s · {take.pitch or 'no glass attack'}"
        )
        if take.report is None:
            continue
        report = take.report
        history.append(report)
        print(
            f"Source {take.source or 'original'} · target bar {EXAMPLES[args.task]} {TARGETS[args.task]} · preview {take.slots}"
        )
        print(
            f"Request {report['request']} · {DEVICE} · revision {report['revision']} · attempts {report['attempts']}"
        )
        print(" → ".join(f"{s['stage']} {s['ms']} ms" for s in report["stage_ms"]))
        print(f"Review cutoff {report['cutoff_ms']} ms · device onset unobserved")
        if take.receipts:
            print("Keep receipts", *take.receipts)
        if take.status == "failed":
            print("Check the local renderer and rehearsal folder.")
        elif take.status == "deadline" and case != "late":
            print("The review window closed. Check the last measured stage.")
        else:
            print(CASES[case])
    if args.export:
        dest = Path("traces") / f"{args.task}-{args.case}.json"
        publish(dest, json.dumps(history, indent=2).encode())
        print(dest)


if __name__ == "__main__":
    main()
