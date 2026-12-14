"""Compare the timing of two glass answers to one request on revision zero."""

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from time import monotonic

import numpy as np

from .arrangement import render, samples
from .band import instruments
from .briefs import BRIEFS, EXAMPLES
from .export import publish, wav
from .session_store import ORIGINAL
from .suggestion import Request, matches, propose, recorded, source
from .window_seat import BAR

TARGETS = {"sparse": (1, 4), "push": (1, 2, 5, 7), "together": (0, 3, 6)}
PROMPT = "window-seat-1"


@dataclass(frozen=True)
class Trial:
    attempt: int
    source_bar: int | None
    result: str
    elapsed_ms: int
    slots: tuple[int, ...]
    steps: tuple[str, ...]


def replay(request, respond=recorded, *, lookup=matches, clock=monotonic):
    """Compare the fixed target to the first admitted answer. Allow one repair."""
    if request.base != 0 or request.bar != 9:
        raise ValueError("Compare bar 9 on the written arrangement.")
    expected = EXAMPLES[request.mood]
    started = clock()
    original = ORIGINAL[4].plucks
    for attempt in (1, 2):
        if attempt > 1 and clock() - started >= 45:
            break
        step = ["lookup"]
        bar = None
        slots = original
        try:
            eligible = lookup(request)
            if clock() - started >= 45:
                raise TimeoutError
            step.append("reply")
            raw = respond(request)
            if clock() - started >= 45:
                raise TimeoutError
            step.append("validation")
            bar = source(request, eligible, raw)
            take = propose(request, ORIGINAL, eligible, raw)
            if clock() - started >= 45:
                raise TimeoutError
            slots = take.score[4].plucks
            step.append("preview")
            if slots == TARGETS[request.mood]:
                result = "target"
            elif expected not in eligible:
                result = "lookup changed the options"
            elif bar != expected:
                result = "reply chose another rhythm"
            else:
                result = "arrangement changed the rhythm"
        except TimeoutError:
            result = "late"
        except ValueError:
            result = "rejected"
        elapsed = clock() - started
        if result == "rejected" and elapsed >= 45:
            result = "late"
        yield Trial(attempt, bar, result, round(elapsed * 1000), slots, tuple(step))
        if result != "rejected":
            break


def comparison(first, second):
    """Render bars 9–10 and the next pair at matched stereo RMS, in both orders."""
    data, waves = instruments()
    bank = samples(waves)

    def clip(slots):
        pair = {**data["patterns"][4], "plucks": slots}
        # Keep the attack tails from bars 7–8 and let the ending ring past the cut.
        window = {
            **data,
            "bars": data["bars"][6:14],
            "patterns": [
                data["patterns"][3],
                pair,
                data["patterns"][5],
                {"guitar": (), "plucks": ()},
            ],
        }
        clip = render(window, bank)[2 * BAR : 6 * BAR].copy()
        fade = np.linspace(0, 1, 240, dtype=np.float32)[:, None]
        clip[: len(fade)] *= fade
        clip[-len(fade) :] *= fade[::-1]
        return clip

    a, b = clip(first), clip(second)
    levels = [np.sqrt(np.mean(x**2)) for x in (a, b)]
    for x, level in zip((a, b), levels, strict=True):
        x *= min(levels) / level
    gap = np.zeros((BAR // 4, 2), dtype=np.float32)
    return wav(np.concatenate((a, gap, b, gap, b, gap, a)))


def report(mood, other, *, model="fixture-v1", repeats=2):
    request = Request("listen", 0, 9, mood)
    reference = next(replay(request))
    runs = [list(replay(request, other)) for _ in range(repeats)]
    return {
        "mood": mood,
        "model": model,
        "prompt": PROMPT,
        "revision": 0,
        "bars": [9, 10],
        "reference": asdict(reference),
        "runs": [[asdict(t) for t in run] for run in runs],
        "first_pass": sum(r[0].result == "target" for r in runs),
        "after_repair": sum(len(r) > 1 and r[-1].result == "target" for r in runs),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mood", choices=BRIEFS)
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()

    def alternate(req):
        other = next(b for b in matches(req) if b != EXAMPLES[req.mood])
        return json.dumps({"source_bar": other})

    if args.local:
        try:
            import httpx
            from ollama import RequestError, ResponseError

            from answer import identity, suggest
        except ImportError:
            parser.exit(1, "Use the optional local reply environment.\n")
        try:
            digest = identity()

            def local(req):
                if identity() != digest:
                    raise RuntimeError
                bar = suggest(req.mood, True)["source"]
                if identity() != digest:
                    raise RuntimeError
                return json.dumps({"source_bar": bar})

            data = report(args.mood, local, model=digest)
        except (
            httpx.HTTPError,
            RequestError,
            ResponseError,
            ValueError,
            RuntimeError,
            KeyError,
            OSError,
            TypeError,
        ):
            parser.exit(1, "Check the local reply environment and installed model.\n")
    else:
        data = report(args.mood, alternate)
    dest = Path("rehearsals") / ("local" if args.local else "fixed") / args.mood
    track = dest / "listen.wav"
    publish(track, comparison(data["reference"]["slots"], data["runs"][0][-1]["slots"]))
    publish(dest / "comparison.json", json.dumps(data, indent=2).encode())
    print(track.resolve().as_uri())
    print("Listen in both orders, then open comparison.json in the same folder.")


if __name__ == "__main__":
    main()
